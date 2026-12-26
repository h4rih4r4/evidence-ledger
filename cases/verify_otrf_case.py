"""Check both ledger runs against the pinned OTRF sample, without importing the adapter."""

import argparse
import hashlib
import json
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


MEMBER = "psh_python_webserver_2020-10-2900161507.json"
ORIGINAL_SHA256 = "6b0f02455ae86cc479011e530b4ae897a879fedb636c512cf5238215b8533af8"
ARCHIVE_SHA256 = "58a62e35ee7a78e88cfca86e628e988a7192ec7fb24013b9d3b86766b25c8a17"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(original, first, second, archive):
    require(first.resolve() != second.resolve(), "Use two separate report directories")
    data = original.read_bytes()
    require(hashlib.sha256(data).hexdigest() == ORIGINAL_SHA256, "Unexpected original SHA-256")
    lines = data.splitlines(keepends=True)
    require(len(data) == 3574188 and len(lines) == 2395, "Unexpected original byte or line count")
    if archive is not None:
        require(hashlib.sha256(archive.read_bytes()).hexdigest() == ARCHIVE_SHA256, "Unexpected ZIP SHA-256")
        with zipfile.ZipFile(archive) as zipped:
            require(zipped.namelist() == [MEMBER] and zipped.read(MEMBER) == data, "ZIP member differs")
        print("ZIP SHA-256 and its sole member match the pinned sample and original file.")

    for name in ("timeline.json", "timeline.md"):
        require((first / name).read_bytes() == (second / name).read_bytes(), f"Reruns differ for {name}")
    report = json.loads((first / "timeline.json").read_bytes())
    require(len(report["sources"]) == 1, "Expected one original source")
    source = report["sources"][0]
    require(source["sha256"] == ORIGINAL_SHA256 and source["byte_count"] == len(data),
            "Original source manifest mismatch")
    require(source["adapter"]["name"] == "otrf-psh-python-webserver" and source["adapter"]["version"] == 1,
            "Unexpected adapter or version")
    require(not (report["untimed_events"] or report["rejected_records"] or report["link_hypotheses"]),
            "Expected zero unplaced records, rejects and hypotheses for the pinned sample")

    groups = report["timeline"]
    group_times = [group["timestamp_utc"] for group in groups]
    require(group_times == sorted(set(group_times)), "UTC group order or uniqueness mismatch")
    events = []
    for group in groups:
        members = group["events"]
        order = [item["ref"]["line_start"] for item in members]
        require(bool(order) and order == sorted(order), "Tie group order mismatch")
        require(all(item["timestamp_utc"] == group["timestamp_utc"] for item in members),
                "Event assigned to wrong UTC group")
        events.extend(members)
    require(len(events) == len(lines), "Record count mismatch")
    events.sort(key=lambda item: item["ref"]["line_start"])

    channels, offset, timestamp_agreement, alternate_count = Counter(), 0, 0, 0
    for number, (line, item) in enumerate(zip(lines, events), 1):
        record = json.loads(line)
        end = offset + len(line)
        require(item["ref"] == {
            "source_id": 1, "record_number": number, "line_start": number, "line_end": number,
            "byte_start": offset, "byte_end_exclusive": end,
        }, f"Original location mismatch at line {number}")
        require(item["event_id"] == f"S1:R{number}" and item["raw_text"].encode() == line,
                f"Original record mismatch at line {number}")
        require(item["raw_values"] == record and item["mapped_values"] == {
            "timestamp": record["@timestamp"], "host": record["Hostname"],
            "channel": record["Channel"], "event_code": record["EventID"],
        }, f"Value mapping mismatch at line {number}")
        timestamp = datetime.fromisoformat(record["@timestamp"])
        require(timestamp.utcoffset() is not None, f"Missing original UTC offset at line {number}")
        utc = timestamp.astimezone(timezone.utc)
        require(item["timestamp_original"] == record["@timestamp"] and not item["warnings"]
                and item["timestamp_utc"] == utc.isoformat(timespec="microseconds").replace("+00:00", "Z"),
                f"Timestamp mismatch at line {number}")
        offset = end
        channels[record["Channel"]] += 1
        timestamp_agreement += record["@timestamp"] == record["TimeCreated"]
        alternate_count += "UtcTime" in record
    require(offset == len(data), "Original byte coverage mismatch")

    tie_sizes = [len(group["events"]) for group in groups if len(group["events"]) > 1]
    print(f"Verified {len(lines)} records and {offset} original bytes, with two byte-identical report runs.")
    print(f"Channels: {dict(sorted(channels.items()))}")
    print(f"@timestamp equals TimeCreated on {timestamp_agreement}/{len(lines)} lines. UtcTime on {alternate_count}.")
    print(f"UTC range {group_times[0]} to {group_times[-1]}, {len(groups)} groups, "
          f"{len(tie_sizes)} tie groups with {sum(tie_sizes)} records, largest tie {max(tie_sizes, default=0)}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    try:
        verify(args.original, args.first, args.second, args.archive)
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        parser.exit(1, f"Case verification failed: {ascii(str(error))}\n")


if __name__ == "__main__":
    main()
