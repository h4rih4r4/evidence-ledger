import base64
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from demo import ROOT
from evidence_ledger import build_ledger


ADAPTER = "otrf-psh-python-webserver"


class OtrfAdapterTests(unittest.TestCase):
    def setUp(self):
        self.work = Path(self.enterContext(tempfile.TemporaryDirectory(dir=ROOT)))
        self.source = self.work / "emulated.json"

    def ingest(self, data):
        self.source.write_bytes(data)
        return build_ledger([self.source], input_format=ADAPTER)

    def test_mapping_preserves_raw_values_and_uses_only_exported_timestamp(self):
        original = {
            "@timestamp": "2020-01-01T22:00:01.125-05:00", "TimeCreated": "other clock",
            "UtcTime": "2020-01-01 20:00:00.500", "Hostname": "Lab-Host", "Channel": "Test Channel",
            "EventID": 12, "ProcessGuid": "{2f31eacb-4193-4fd3-b663-65127a250701}",
            "LogonGuid": "{405c4b28-ade6-4a3f-9023-4647ee222d13}",
            "timestamp": "shadow", "host": "shadow",
        }
        fallback_trap = {"TimeCreated": "2020-01-02T03:05:03Z", "HostName": "wrong key"}
        data = b"\r\n".join(json.dumps(obj).encode() for obj in (original, fallback_trap))
        ledger = self.ingest(data)
        source, = ledger["sources"]
        self.assertEqual(source["sha256"], hashlib.sha256(data).hexdigest())
        self.assertEqual(source["adapter"]["name"], ADAPTER)
        self.assertEqual(source["adapter"]["version"], 1)
        item, = ledger["timeline"][0]["events"]
        self.assertEqual(item["raw_values"], original)
        self.assertEqual(item["mapped_values"], {
            "timestamp": original["@timestamp"], "host": "Lab-Host", "channel": "Test Channel",
            "event_code": 12,
        })
        self.assertEqual(item["timestamp_original"], original["@timestamp"])
        self.assertEqual(item["timestamp_utc"], "2020-01-02T03:00:01.125000Z")
        unplaced, = ledger["untimed_events"]
        self.assertEqual(unplaced["mapped_values"], {})
        self.assertEqual(unplaced["warnings"], ["missing_timestamp"])
        self.assertEqual(ledger["link_hypotheses"], [])

    def test_byte_spans_cover_malformed_and_valid_records_in_input_order(self):
        lines = [
            '{"Hostname":"café","@timestamp":"2020-01-01T00:00:00"}\r\n'.encode(),
            b'{"Hostname":\r\n', b'\xff\r\n', b'[]\r\n', b'\r\n',
            b'{"Hostname":"lab","Hostname":"duplicate"}\r\n',
            b'{"@timestamp":7}\r\n', b'{"@timestamp":"2019-01-01T00:00:00Z"}',
        ]
        data = b"".join(lines)
        ledger = self.ingest(data)
        rejected = ledger["rejected_records"]
        self.assertEqual([record["reason"] for record in rejected], [
            "invalid_json", "invalid_utf8", "invalid_json_shape", "invalid_json", "invalid_json",
        ])
        self.assertEqual([record["warnings"] for record in ledger["untimed_events"]], [
            ["naive_timestamp"], ["invalid_timestamp"],
        ])
        timed = ledger["timeline"][0]["events"]
        self.assertEqual(timed[0]["event_id"], "S1:R8")
        items = sorted(rejected + ledger["untimed_events"] + timed,
                       key=lambda item: item["ref"]["byte_start"])
        self.assertEqual(len(items), len(lines))
        offset = 0
        for number, (item, line) in enumerate(zip(items, lines), 1):
            end = offset + len(line)
            self.assertEqual(item["ref"], {
                "source_id": 1, "record_number": number, "line_start": number, "line_end": number,
                "byte_start": offset, "byte_end_exclusive": end,
            })
            retained = (item["raw_text"].encode() if "raw_text" in item
                        else base64.b64decode(item["raw_bytes_base64"]))
            self.assertEqual(retained, data[offset:end])
            offset = end
        self.assertEqual(offset, ledger["sources"][0]["byte_count"])

    def test_adapter_requires_explicit_format_and_exactly_one_original(self):
        self.source.write_bytes(b'{}\r\n')
        with self.assertRaisesRegex(ValueError, "Unsupported input extension"):
            build_ledger([self.source])
        with self.assertRaisesRegex(ValueError, "one original"):
            build_ledger([self.source, self.source], input_format=ADAPTER)
        with self.assertRaisesRegex(ValueError, "one original"):
            build_ledger([self.source.with_suffix(".jsonl")], input_format=ADAPTER)

    def test_adapter_cli_reports_are_byte_identical(self):
        self.source.write_bytes(b'{"@timestamp":"2020-01-01T00:00:00Z"}\r\ninvalid\r\n')
        first, second = self.work / "first", self.work / "second"
        for directory in (first, second):
            result = subprocess.run([
                sys.executable, "evidence_ledger.py", "--input-format", ADAPTER,
                "--output-dir", str(directory), str(self.source),
            ], cwd=ROOT, capture_output=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr.decode())
        for name in ("timeline.json", "timeline.md"):
            self.assertEqual((first / name).read_bytes(), (second / name).read_bytes())


if __name__ == "__main__":
    unittest.main()
