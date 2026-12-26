"""Build an offline timeline from exported JSONL and CSV evidence."""

import argparse
import base64
import csv
import hashlib
import io
import json
import math
import re
import stat
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path


TIMESTAMP = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"(?:\.[0-9]{1,6})?(?P<offset>Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])?"
)
GUID = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")
NIL_GUID = "00000000-0000-0000-0000-000000000000"
LINK_FIELDS = ("process_guid", "session_guid")
OTRF_FORMAT = "otrf-psh-python-webserver"
OTRF_FIELD_MAP = {
    "timestamp": "@timestamp",
    "host": "Hostname",
    "channel": "Channel",
    "event_code": "EventID",
}
LINK_RATIONALE = (
    "These records share an exact identifier of the same type on the same host "
    "across input files with different SHA-256 digests. The match suggests a shared entity. "
    "It establishes neither causation nor event order."
)


def json_text(value):
    return json.dumps(value, ensure_ascii=True, allow_nan=False, indent=2, sort_keys=True)


def normalize_timestamp(value):
    if value is None or value == "":
        return None, ["missing_timestamp"]
    match = TIMESTAMP.fullmatch(value) if isinstance(value, str) else None
    if match is None:
        return None, ["invalid_timestamp"]
    try:
        iso_value = value[:-1] + "+00:00" if match["offset"] == "Z" else value
        parsed = datetime.fromisoformat(iso_value)
        if match["offset"] is None:
            return None, ["naive_timestamp"]
        normalized = parsed.astimezone(timezone.utc).isoformat(timespec="microseconds")
    except (ValueError, OverflowError):
        return None, ["invalid_timestamp"]
    warnings = ["unknown_local_offset"] if match["offset"] == "-00:00" else []
    return normalized.removesuffix("+00:00") + "Z", warnings


def record_ref(source_id, number, first_line, physical_lines, *, byte_start=None):
    raw_bytes = b"".join(physical_lines)
    record = {
        "ref": {
            "source_id": source_id,
            "record_number": number,
            "line_start": first_line,
            "line_end": first_line + len(physical_lines) - 1,
        }
    }
    if byte_start is not None:
        record["ref"]["byte_start"] = byte_start
        record["ref"]["byte_end_exclusive"] = byte_start + len(raw_bytes)
    try:
        record["raw_text"] = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        record["raw_bytes_base64"] = base64.b64encode(raw_bytes).decode("ascii")
    return record


def event(record, values, *, mapped=None):
    timestamp_values = values if mapped is None else mapped
    timestamp = timestamp_values.get("timestamp")
    timestamp_utc, warnings = normalize_timestamp(timestamp)
    ref = record["ref"]
    item = {
        **record,
        "event_id": f"S{ref['source_id']}:R{ref['record_number']}",
        "raw_values": values,
        "timestamp_original": timestamp,
        "timestamp_utc": timestamp_utc,
        "warnings": warnings,
    }
    if mapped is not None:
        item["mapped_values"] = mapped
    return item


def rejected(record, reason, detail):
    return {**record, "reason": reason, "detail": detail}


def unique_json_object(pairs):
    values = {}
    for key, value in pairs:
        if key in values:
            raise ValueError(f"Duplicate JSON key {key!r}")
        values[key] = value
    return values


def finite_float(token):
    value = float(token)
    if not math.isfinite(value):
        raise ValueError("JSON number is outside the finite float range")
    return value


def reject_constant(token):
    raise ValueError(f"Nonstandard JSON constant {token}")


def check_json_depth(value, depth=0):
    if isinstance(value, dict):
        children = value.values()
    elif isinstance(value, list):
        children = value
    else:
        return
    if depth > 64:
        raise ValueError("JSON nesting exceeds the supported depth of 64")
    for child in children:
        check_json_depth(child, depth + 1)


def read_jsonl(source, lines, events, rejected_records, *, field_map=None):
    byte_start = 0 if field_map is not None else None
    for number, line in enumerate(lines, start=1):
        record = record_ref(source["source_id"], number, number, [line], byte_start=byte_start)
        if byte_start is not None:
            byte_start += len(line)
        if "raw_text" not in record:
            rejected_records.append(rejected(record, "invalid_utf8", "Record is not UTF-8"))
            continue
        try:
            values = json.loads(
                record["raw_text"], object_pairs_hook=unique_json_object,
                parse_float=finite_float, parse_constant=reject_constant,
            )
            check_json_depth(values)
        except (ValueError, RecursionError) as error:
            rejected_records.append(rejected(record, "invalid_json", str(error)))
            continue
        if not isinstance(values, dict):
            rejected_records.append(rejected(record, "invalid_json_shape", "Expected a JSON object"))
            continue
        mapped = None if field_map is None else {
            target: values[key] for target, key in field_map.items() if key in values
        }
        events.append(event(record, values, mapped=mapped))


def read_csv(source, lines, events, rejected_records):
    # Decode individual lines losslessly so a non-UTF-8 row can be retained and reported.
    reader = csv.reader((line.decode("utf-8", "surrogateescape") for line in lines), strict=True)
    source_id = source["source_id"]
    if not lines:
        return
    try:
        header = next(reader)
    except csv.Error as error:
        span = record_ref(source_id, None, 1, lines)
        rejected_records.append(rejected(span, "csv_unparsed", f"CSV header failed: {error}"))
        return

    header_record = record_ref(source_id, 0, 1, lines[:reader.line_num])
    source["header"] = header_record
    valid_header = (
        "raw_text" in header_record and header and len(set(header)) == len(header)
        and all(name and name == name.strip() and "\ufeff" not in name for name in header)
    )
    if not valid_header:
        source["warnings"].append("invalid_csv_header")
        if reader.line_num < len(lines):
            span = record_ref(source_id, None, reader.line_num + 1, lines[reader.line_num:])
            rejected_records.append(rejected(span, "csv_unparsed", "CSV header is unusable"))
        return
    header_record["raw_values"] = header

    number = 1
    while reader.line_num < len(lines):
        start = reader.line_num
        try:
            values = next(reader)
        except csv.Error as error:
            span = record_ref(source_id, None, start + 1, lines[start:])
            rejected_records.append(rejected(
                span, "csv_unparsed", f"CSV parse stopped at candidate record {number}: {error}",
            ))
            return
        record = record_ref(source_id, number, start + 1, lines[start:reader.line_num])
        if "raw_text" not in record:
            rejected_records.append(rejected(record, "invalid_utf8", "Record is not UTF-8"))
        elif len(values) != len(header):
            rejected_records.append(rejected(
                {**record, "raw_values": values}, "csv_wrong_field_count",
                f"Expected {len(header)} fields, found {len(values)}",
            ))
        else:
            events.append(event(record, dict(zip(header, values))))
        number += 1


def correlate(events, sources):
    digests = {source["source_id"]: source["sha256"] for source in sources}
    matches = defaultdict(list)
    for item in events:
        values = item.get("mapped_values", item["raw_values"])
        host = values.get("host")
        if not isinstance(host, str) or not host or host != host.strip():
            continue
        for field in LINK_FIELDS:
            identifier = values.get(field)
            if isinstance(identifier, str) and GUID.fullmatch(identifier) and identifier != NIL_GUID:
                matches[(host, field, identifier)].append(item)
    return [
        {
            "status": "hypothesis",
            "host": host,
            "identifier_field": field,
            "identifier": identifier,
            "event_ids": [item["event_id"] for item in items],
            "rationale": LINK_RATIONALE,
        }
        for (host, field, identifier), items in sorted(matches.items())
        if len({digests[item["ref"]["source_id"]] for item in items}) > 1
    ]


def build_ledger(inputs, *, input_format="auto"):
    if input_format not in {"auto", OTRF_FORMAT}:
        raise ValueError(f"Unsupported input format: {input_format}")
    if input_format == OTRF_FORMAT:
        inputs = tuple(inputs)
        if len(inputs) != 1 or inputs[0].suffix.lower() != ".json":
            raise ValueError("The OTRF adapter requires one original .json file")
    sources, events, rejected_records = [], [], []
    for source_id, path in enumerate(inputs, start=1):
        file_format = "jsonl" if input_format == OTRF_FORMAT else path.suffix.lower().removeprefix(".")
        if file_format not in {"jsonl", "csv"}:
            raise ValueError(f"Unsupported input extension: {path}")
        if not stat.S_ISREG(path.lstat().st_mode):
            raise ValueError(f"Input must be a regular file, with no final-component symlink: {path}")
        data = path.read_bytes()
        lines = list(io.BytesIO(data))
        source = {
            "source_id": source_id,
            "path": path.as_posix(),
            "format": file_format,
            "byte_count": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "warnings": [] if lines else ["empty_source"],
        }
        sources.append(source)
        if input_format == OTRF_FORMAT:
            source["adapter"] = {"name": OTRF_FORMAT, "version": 1, "field_map": OTRF_FIELD_MAP.copy()}
            read_jsonl(source, lines, events, rejected_records, field_map=OTRF_FIELD_MAP)
        elif file_format == "jsonl":
            read_jsonl(source, lines, events, rejected_records)
        else:
            read_csv(source, lines, events, rejected_records)

    # Keep equal times in one group. Insertion order is source/record order.
    by_time = defaultdict(list)
    untimed = []
    for item in events:
        timestamp = item["timestamp_utc"]
        if timestamp is None:
            untimed.append(item)
        else:
            by_time[timestamp].append(item)
    groups = [{"timestamp_utc": stamp, "events": by_time[stamp]} for stamp in sorted(by_time)]
    return {
        "schema_version": 1,
        "sources": sources,
        "timeline": groups,
        "untimed_events": untimed,
        "rejected_records": rejected_records,
        "link_hypotheses": correlate(events, sources),
    }


def render_markdown(ledger):
    lines = [
        "# Evidence Ledger",
        "",
        "UTC reflects exported timestamps. Equal timestamps share a group. Display order",
        "within a group follows input and record order and carries no sequence claim.",
        "Clock accuracy and skew are unverified.",
    ]

    def add_block(value):
        lines.extend("    " + line for line in json_text(value).split("\n"))
        lines.append("")

    def add_section(title, items):
        lines.extend(["", "## " + title, ""])
        if not items:
            lines.append("None.")
        for item in items:
            add_block(item)

    add_section("Sources", ledger["sources"])
    lines.extend(["", "## Timeline (UTC)", ""])
    if not ledger["timeline"]:
        lines.append("None.")
    for group in ledger["timeline"]:
        lines.extend([f"### {group['timestamp_utc']}", ""])
        for item in group["events"]:
            lines.extend([f"#### {item['event_id']}", ""])
            add_block(item)
    add_section("Events with unresolved time", ledger["untimed_events"])
    add_section("Rejected records and unparsed spans", ledger["rejected_records"])
    add_section("Link hypotheses", ledger["link_hypotheses"])
    return "\n".join(lines).rstrip() + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path, help="new directory for the reports")
    parser.add_argument("--input-format", choices=("auto", OTRF_FORMAT), default="auto")
    parser.add_argument("inputs", nargs="+", type=Path, help="ordered exports (adapter mode takes one .json)")
    args = parser.parse_args(argv)
    try:
        ledger = build_ledger(args.inputs, input_format=args.input_format)
        reports = {
            "timeline.json": (json_text(ledger) + "\n").encode("utf-8"),
            "timeline.md": render_markdown(ledger).encode("utf-8"),
        }
        # Require a new directory, then create both fixed names without overwriting.
        args.output_dir.mkdir()
        for name, content in reports.items():
            with (args.output_dir / name).open("xb") as report:
                report.write(content)
    except (OSError, ValueError, RecursionError) as error:
        parser.exit(1, f"evidence-ledger: {ascii(str(error))}\n")
    timed = sum(len(group["events"]) for group in ledger["timeline"])
    print(
        f"{len(ledger['sources'])} sources, {timed} timed events, "
        f"{len(ledger['untimed_events'])} untimed events, "
        f"{len(ledger['rejected_records'])} rejected records or spans, "
        f"{len(ledger['link_hypotheses'])} link hypotheses."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
