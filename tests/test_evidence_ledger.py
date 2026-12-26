import base64
import hashlib
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from demo import INPUTS, ROOT
from evidence_ledger import build_ledger, normalize_timestamp, render_markdown


def timed_events(ledger):
    return [event for group in ledger["timeline"] for event in group["events"]]


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.work = Path(self.enterContext(tempfile.TemporaryDirectory(dir=ROOT)))
        self.fixture_paths = [ROOT / path for path in INPUTS]

    def write(self, name, data):
        path = self.work / name
        path.write_bytes(data)
        return path

    def run_cli(self, destination, *inputs):
        return subprocess.run(
            [sys.executable, "evidence_ledger.py", "--output-dir", str(destination), *map(str, inputs)],
            cwd=ROOT, capture_output=True, check=False,
        )

    def test_provenance_and_csv_multiline_span(self):
        ledger = build_ledger(self.fixture_paths)
        records = timed_events(ledger) + ledger["untimed_events"] + ledger["rejected_records"]
        for source, path in zip(ledger["sources"], self.fixture_paths):
            original = path.read_bytes()
            self.assertEqual(source["sha256"], hashlib.sha256(original).hexdigest())
            self.assertEqual(source["byte_count"], len(original))
            self.assertEqual(source["path"], path.as_posix())
            source_records = [item for item in records if item["ref"]["source_id"] == source["source_id"]]
            if "header" in source:
                source_records.append(source["header"])
            ordered = sorted(source_records, key=lambda item: item["ref"]["line_start"])
            self.assertEqual(b"".join(item["raw_text"].encode() for item in ordered), original)
        csv_event = next(item for item in timed_events(ledger) if item["event_id"] == "S2:R1")
        self.assertEqual(csv_event["ref"], {
            "source_id": 2, "record_number": 1, "line_start": 2, "line_end": 3,
        })
        original_lines = self.fixture_paths[1].read_bytes().splitlines(keepends=True)
        self.assertEqual(csv_event["raw_text"].encode(), b"".join(original_lines[1:3]))
        self.assertIn("\nquery observed", csv_event["raw_values"]["notes"])
        self.assertEqual(ledger["sources"][1]["header"]["raw_text"].encode(), original_lines[0])

    def test_offsets_and_tie_display_order(self):
        ledger = build_ledger(self.fixture_paths)
        ties = ledger["timeline"][1]
        self.assertEqual(ties["timestamp_utc"], "2025-02-03T14:14:22.170000Z")
        self.assertEqual([item["event_id"] for item in ties["events"]], ["S1:R1", "S2:R1"])
        self.assertEqual(ties["events"][0]["timestamp_original"], "2025-02-03T09:14:22.170-05:00")
        self.assertEqual(ledger["timeline"][0]["timestamp_utc"], "2025-02-03T14:14:21.900000Z")
        self.assertEqual(normalize_timestamp("2025-01-01T00:00:00+05:30"),
                         ("2024-12-31T18:30:00.000000Z", []))
        self.assertEqual(normalize_timestamp("0001-01-01T00:00:00+00:01"),
                         (None, ["invalid_timestamp"]))

    def test_minus_zero_offset_preserves_the_known_instant_and_warns(self):
        stamps = ["2025-01-02T03:04:05.120-00:00", "2025-01-02T03:04:05.120Z",
                  "2025-01-02T03:04:05.120+00:00"]
        lines = [(json.dumps({"timestamp": stamp}) + "\n").encode() for stamp in stamps]
        ledger = build_ledger([self.write("unknown-offset.jsonl", b"".join(lines))])
        group, = ledger["timeline"]
        self.assertEqual(group["timestamp_utc"], "2025-01-02T03:04:05.120000Z")
        self.assertEqual([item["event_id"] for item in group["events"]], ["S1:R1", "S1:R2", "S1:R3"])
        self.assertEqual([item["timestamp_original"] for item in group["events"]], stamps)
        self.assertEqual([item["raw_text"].encode() for item in group["events"]], lines)
        self.assertEqual([item["warnings"] for item in group["events"]], [["unknown_local_offset"], [], []])
        self.assertEqual(ledger["untimed_events"], [])
        self.assertIn('"unknown_local_offset"', render_markdown(ledger))

    def test_missing_invalid_and_naive_timestamps_are_untimed(self):
        jsonl = self.write("times.jsonl", (
            b'{}\n{"timestamp":null}\n{"timestamp":""}\n{"timestamp":0}\n'
            b'{"timestamp":"2025-02-03T09:14:25"}\n'
            b'{"timestamp":"2025-02-30T09:14:25"}\n'
            b'{"timestamp":"2025-02-03T09:14:25.1234567Z"}\n'
        ))
        csv_file = self.write("missing.csv", b"host,event_type\nlab,heartbeat\n")
        ledger = build_ledger([jsonl, csv_file])
        self.assertEqual(ledger["timeline"], [])
        self.assertEqual([item["warnings"][0] for item in ledger["untimed_events"]], [
            "missing_timestamp", "missing_timestamp", "missing_timestamp", "invalid_timestamp",
            "naive_timestamp", "invalid_timestamp", "invalid_timestamp", "missing_timestamp",
        ])
        self.assertNotIn("timestamp", ledger["untimed_events"][0]["raw_values"])
        self.assertEqual(ledger["untimed_events"][3]["timestamp_original"], 0)

    def test_bad_records_keep_exact_bytes_and_later_json_lines(self):
        path = self.write("bad.jsonl", (
            b'{"timestamp":\r\n\xff\n[]\n{"key":1,"key":2}\n\n'
            b'{"key":NaN}\n{"key":1e900}\n'
            + b'{"key":' + b'[' * 65 + b'0' + b']' * 65 + b'}\n{}'
        ))
        ledger = build_ledger([path])
        rejected = ledger["rejected_records"]
        self.assertEqual([item["reason"] for item in rejected], [
            "invalid_json", "invalid_utf8", "invalid_json_shape", "invalid_json",
            "invalid_json", "invalid_json", "invalid_json", "invalid_json",
        ])
        self.assertEqual([item["ref"]["line_start"] for item in rejected], list(range(1, 9)))
        self.assertEqual(rejected[0]["raw_text"], '{"timestamp":\r\n')
        self.assertEqual(base64.b64decode(rejected[1]["raw_bytes_base64"]), b"\xff\n")
        self.assertEqual(ledger["untimed_events"][0]["event_id"], "S1:R9")

    def test_json_depth_limit_counts_containers_but_not_scalars(self):
        lines = [
            b'{"root":' + b'[' * 64 + b'0' + b']' * 64 + b'}\n',
            b'{"root":' + b'[' * 64 + b']' * 64 + b'}\n',
            b'{"root":' * 64 + b'{"value":true}' + b'}' * 64 + b'\n',
            b'{"root":' + b'[' * 65 + b']' * 65 + b'}\n',
        ]
        ledger = build_ledger([self.write("depth.jsonl", b"".join(lines))])
        self.assertEqual([item["raw_text"].encode() for item in ledger["untimed_events"]], lines[:3])
        rejected, = ledger["rejected_records"]
        self.assertEqual(rejected["reason"], "invalid_json")
        self.assertIn("nesting exceeds", rejected["detail"])
        self.assertEqual(rejected["ref"]["line_start"], 4)
        self.assertEqual(rejected["raw_text"].encode(), lines[3])

    def test_bad_csv_width_recovers_but_broken_quoting_preserves_tail(self):
        path = self.write("bad.csv", b'host,timestamp\r\nshort\r\nlab,\r\n"open\r\nlab,\r\n')
        ledger = build_ledger([path])
        width, suffix = ledger["rejected_records"]
        self.assertEqual(width["reason"], "csv_wrong_field_count")
        self.assertEqual(width["raw_values"], ["short"])
        self.assertEqual(ledger["untimed_events"][0]["event_id"], "S1:R2")
        self.assertEqual(suffix["reason"], "csv_unparsed")
        self.assertEqual(suffix["ref"], {
            "source_id": 1, "record_number": None, "line_start": 4, "line_end": 5,
        })
        self.assertEqual(suffix["raw_text"], '"open\r\nlab,\r\n')

    def test_invalid_csv_header_retains_all_lines(self):
        path = self.write("duplicate.csv", b"host,host\nlab,lab\n")
        ledger = build_ledger([path])
        source = ledger["sources"][0]
        self.assertEqual(source["warnings"], ["invalid_csv_header"])
        self.assertEqual(source["header"]["raw_text"], "host,host\n")
        self.assertEqual(ledger["rejected_records"][0]["raw_text"], "lab,lab\n")

    def test_csv_rejects_bom_markers_and_padded_header_names(self):
        headers = [b'\xef\xbb\xbftimestamp,host\r\n', b'timestamp,"\xef\xbb\xbfhost"\r\n',
                   b' timestamp,host\r\n', b'timestamp,"host "\r\n', b'   ,host\r\n']
        row = b'2025-01-01T00:00:00Z,lab\r\n'
        for header in headers:
            with self.subTest(header=header):
                ledger = build_ledger([self.write("header.csv", header + row)])
                source, = ledger["sources"]
                self.assertEqual(source["warnings"], ["invalid_csv_header"])
                self.assertEqual(source["header"]["raw_text"].encode(), header)
                span, = ledger["rejected_records"]
                self.assertEqual(span["reason"], "csv_unparsed")
                self.assertEqual(span["ref"]["line_start"], 2)
                self.assertEqual(span["raw_text"].encode(), row)
                self.assertEqual(ledger["timeline"], [])
                self.assertEqual(ledger["untimed_events"], [])

    def test_host_scoped_hypotheses_and_rationale(self):
        hypotheses = build_ledger(self.fixture_paths)["link_hypotheses"]
        self.assertEqual(len(hypotheses), 2)
        process, session = hypotheses
        self.assertEqual(process["host"], "acct-ws07.lab.example")
        self.assertEqual(process["identifier_field"], "process_guid")
        self.assertEqual(process["event_ids"], ["S1:R1", "S1:R2", "S2:R1"])
        self.assertEqual(session["event_ids"], ["S1:R1", "S3:R1"])
        for link in hypotheses:
            self.assertEqual(link["status"], "hypothesis")
            self.assertIn("neither causation nor event order", link["rationale"])

    def test_exact_identifier_rules_and_identical_copies(self):
        guid = "2f31eacb-4193-4fd3-b663-65127a250701"
        original = json.dumps({"host": "lab", "process_guid": guid}).encode() + b"\n"
        fixtures = [self.write("first.jsonl", original), self.write("copy.jsonl", original)]
        variants = [
            {"host": "LAB", "process_guid": guid},
            {"host": "lab ", "process_guid": guid},
            {"process_guid": guid},
            {"host": "lab", "process_guid": guid.upper()},
            {"host": "lab", "session_guid": guid},
            {"host": "lab", "process_guid": "42"},
            {"host": "lab", "process_guid": "00000000-0000-0000-0000-000000000000"},
        ]
        fixtures.append(self.write("variations.jsonl", b"".join(
            json.dumps(item).encode() + b"\n" for item in variants
        )))
        fixtures.append(self.write("placeholders.jsonl", json.dumps(variants[-1]).encode()))
        self.assertEqual(build_ledger(fixtures)["link_hypotheses"], [])

    def test_markdown_keeps_untrusted_content_in_literal_blocks(self):
        markdown = render_markdown(build_ledger(self.fixture_paths))
        for token in ("<img", "[label]", "```", "https://untrusted.example/"):
            matching = [line for line in markdown.splitlines() if token in line]
            self.assertTrue(matching)
            self.assertTrue(all(line.startswith("    ") for line in matching))

    def test_cli_reports_are_byte_identical_and_match_expected(self):
        first, second = self.work / "first", self.work / "second"
        for destination in (first, second):
            result = self.run_cli(destination, *INPUTS)
            self.assertEqual(result.returncode, 0, result.stderr.decode())
        for name in ("timeline.json", "timeline.md"):
            first_report = (first / name).read_bytes()
            self.assertEqual(first_report, (second / name).read_bytes())
            self.assertEqual(first_report, (ROOT / "expected" / name).read_bytes())

    def test_cli_refuses_input_path_and_existing_output_without_overwrite(self):
        data = b'{}\n'
        input_path = self.write("timeline.jsonl", data)
        self.assertEqual(self.run_cli(input_path, input_path).returncode, 1)
        self.assertEqual(input_path.read_bytes(), data)

        destination = self.work / "existing"
        destination.mkdir()
        existing = destination / "timeline.json"
        existing.write_bytes(b"previous report")
        self.assertEqual(self.run_cli(destination, input_path).returncode, 1)
        self.assertEqual(existing.read_bytes(), b"previous report")
        self.assertFalse((destination / "timeline.md").exists())

    def test_input_file_check_rejects_final_component_symlink_before_read(self):
        source = self.write("alias.jsonl", b'{}\n')
        target_stat = source.stat()
        link_stat = os.stat_result((stat.S_IFLNK | 0o777, *target_stat[1:]))

        def stat_result(*, follow_symlinks=True):
            return target_stat if follow_symlinks else link_stat

        # Model follow/no-follow results on systems that restrict symlink creation.
        with (patch.object(Path, "stat", side_effect=stat_result) as path_stat,
              patch.object(Path, "read_bytes") as read_bytes):
            with self.assertRaisesRegex(ValueError, "no final-component symlink"):
                build_ledger([source])
            path_stat.assert_called_once_with(follow_symlinks=False)
            read_bytes.assert_not_called()


if __name__ == "__main__":
    unittest.main()
