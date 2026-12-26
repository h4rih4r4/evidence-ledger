# Evidence Ledger

Evidence Ledger is an offline SOC and DFIR command-line tool for turning exported event records into an auditable timeline. Every event has a physical source location, its original timestamp and values, and the SHA-256 digest of the supplied file in its source entry. Two reports carry the same evidence in machine-readable JSON and reviewable Markdown.

The [documentation index](docs/README.md) links to the engineering guide, beginner walkthrough, and interview preparation.

## Why this project

The portfolio already covers SOC automation, Linux XDR, Sigma rule testing, and AI-agent monitoring. An evidence ledger adds an investigation workflow that an analyst can independently audit. Its strongest demonstration is reconciling several exports while keeping timestamp gaps, ambiguous ordering, and rejected input visible. A hash identifies the bytes reviewed. It cannot establish who collected them or whether the export is complete.

A Sigma robustness lab would deepen existing detection-rule work. A high-volume replay benchmark would measure throughput and backpressure. This MVP prioritizes the investigation trail and gives up those measurements. Exact host-scoped matches are easy to audit and miss legitimate relationships when exporters disagree about identifiers or hostnames. A polished timeline can also imply too much certainty, so equal timestamps share a group and unplaceable events stay outside the chronology.

## Run locally

Use Python 3.11 or newer. Run these commands from the project root. Use `python3` in place of `python` if that is how your system exposes Python. The project has no dependency installation or network step.

```text
python demo.py
python -m unittest discover -s tests -v
```

The demo writes `demo-output/timeline.json` and `demo-output/timeline.md` and checks both byte for byte against [the expected JSON](expected/timeline.json) and [the expected Markdown](expected/timeline.md). The destination must be new. Use `python demo.py --output-dir demo-output-repeat` for another run.

For your own exports, put files in the order you want used for tie display and source IDs. The parent of the output directory must already exist.

```text
python evidence_ledger.py --output-dir synthetic-review fixtures/endpoint.synthetic.jsonl fixtures/network.synthetic.csv fixtures/identity.synthetic.jsonl
```

The CLI writes two fixed filenames using exclusive creation. It refuses an existing output directory, including one that is also an input path. A completed run exits `0` even when records have warnings or were rejected. Usage errors exit `2`, and fatal ingestion or output errors exit `1`. An I/O error during report creation may leave an incomplete new directory. Check the exit status before using the reports.

The optional `--input-format otrf-psh-python-webserver` adapter accepts one extracted `.json` file in the observed line-delimited format. It projects four fields in memory, preserves the original values, and adds original byte offsets to every event and rejection. The [OTRF validation case](cases/otrf-psh-python-webserver.md) documents the versioned mapping, attribution and license status, and offline reproduction commands. The sample and raw reports are local working data.

## Input schema

Inputs are regular `.jsonl` or `.csv` files in UTF-8 without a BOM, with LF or CRLF physical lines. The final line may omit its terminator. One invocation may mix formats. Column names and JSON keys are case-sensitive. All recognized fields are optional. Other keys and columns are retained as exported values.

The pre-read file check also applies to the OTRF adapter. `lstat` requires the final path component to be a regular file and rejects file symlinks there. Parent components may resolve through links. Supply stable paths and files for the duration of the run because the check and read are separate filesystem operations.

| Field | Meaning |
| --- | --- |
| `timestamp` | Exported time. Accepted syntax is `YYYY-MM-DDTHH:MM:SS[.ffffff]` with `Z` or `±HH:MM` for UTC placement. Fractional seconds may have one to six digits. |
| `host` | Host label used for exact matching. It must be a nonempty string with no surrounding whitespace to participate. |
| `process_guid`, `session_guid` | Optional hyphenated hexadecimal GUIDs with the `8-4-4-4-12` shape. All-zero GUIDs are excluded. Values must match case-sensitively within the same field. |
| `event_type` | Optional exporter event label for human review. |

- **JSONL** uses one JSON object per physical line. Blank lines, malformed objects, duplicate keys at any level, nonstandard numbers and non-object values are reported as rejected. The root object is at depth 0. Nested objects and arrays may reach depth 64 and may contain scalar values at that boundary. Parsed floating-point values follow Python precision. `raw_text` preserves original number spellings and all other lexemes.
- **CSV** uses Python’s `csv` Excel dialect with strict parsing, comma delimiters, double-quoted fields, and doubled quotes inside quoted fields. Its first logical record is a header with unique, nonempty names free of surrounding whitespace or U+FEFF. Header names are used verbatim. All parsed cells are strings, including empty cells. Quoted multiline cells retain physical line references. A row with the wrong field count is rejected and parsing continues. A syntax error quarantines the remaining physical span because the next logical boundary may be ambiguous. If the header is unusable, its raw record and warning remain in the source manifest where its boundary is known, and the data after it is quarantined. A syntax error in the header quarantines the entire file.
- **Time warnings** use `missing_timestamp` for an absent, JSON `null`, or empty value, `naive_timestamp` for a valid local timestamp without an offset, and `invalid_timestamp` for other values, including impossible dates, UTC overflow, leap seconds, and unsupported precision. Numeric offsets are applied as recorded. RFC 3339 `-00:00` gives a known UTC instant with an unknown local offset. The event remains in the UTC timeline with its original timestamp and the `unknown_local_offset` warning. `Z` and `+00:00` do not trigger that warning.

## Reading the reports

`timeline.json` uses schema version `1`. `sources` lists each ordered input with its path label, format, byte count, SHA-256 and source warnings. Paths use forward slashes. Relative paths are relative to the working directory at invocation. A CSV header with a known boundary has record number `0`. Data record numbers are one-based and include rejected records where the boundary is known. Physical line bounds are inclusive and one-based. Unparsed spans have a null record number. `raw_text` includes original line endings. Undecodable bytes are retained losslessly as `raw_bytes_base64`.

`timeline` groups events by normalized UTC time with six fractional digits. Equal timestamps share a group. Source order and record order determine display order within that group. The same display order applies to `untimed_events` and `rejected_records`. The ledger makes no sequence claim within a tie or about an event with unresolved time. Recorded times remain subject to clock skew, drift and collection delays.

`link_hypotheses` groups events that share an exact host string and an exact GUID in the same identifier field, with at least two distinct source SHA-256 digests represented. Identical copies alone cannot produce a hypothesis. There is no fuzzy matching, alert scoring, or inference across identifiers. Membership suggests a shared entity and establishes neither causation nor event order. Matching may include untimed events.

Markdown displays export-controlled text only in indented literal blocks with JSON escaping. Both reports are UTF-8 with LF line endings. The same ordered path labels and source bytes yield stable reports on the same supported runtime. The output directory and wall clock do not enter either report.

## Synthetic evidence walkthrough

The three files in `fixtures/` are fabricated endpoint, network and identity exports. Their host labels, account labels, and example Windows paths are fictional. The expected reports derive entirely from those files.

1. Start with `S3:R1`, the apparent interactive logon at `14:14:21.900000Z`. Source 3, line 1 records `15:14:21.900+01:00`. The session hypothesis connects it to `S1:R1` through their exact `session_guid` on `acct-ws07.lab.example`.
2. Find the `14:14:22.170000Z` tie. `S1:R1`, the endpoint process start, records `09:14:22.170-05:00` in source 1, line 1. `S2:R1`, a DNS observation, records UTC in source 2, lines 2–3. The process hypothesis groups these records with the later file-create event `S1:R2`. To reproduce the join, compare their `host` and `process_guid` fields. The group cannot tell you whether the process start preceded the DNS observation or caused it.
3. Check `S2:R2`. It carries the same process GUID on `acct-ws09.lab.example` and stays outside that hypothesis. The run also exposes three unplaced events with naive, missing and invalid timestamps. Source 1, line 4 contains broken JSON. Source 2, line 6 has a short CSV row. Both are retained in the rejected section.
4. Check any staff-facing claim against its original records. For example, compare source 2's manifest digest with `python -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('fixtures/network.synthetic.csv').read_bytes()).hexdigest())"` and inspect lines 2–3 as one CSV record.

## Limitations and independent validation

- The tool ingests exports as supplied. It performs no collection, timestamp repair, clock calibration, deduplication, or chain-of-custody attestation. Host labels and GUIDs are only as trustworthy as their exporters. Different hashes do not establish independent observations.
- Input bytes, records and reports are held in memory. This is a small-case workflow with no throughput claim. The parser and serializer use Python’s runtime limits, including the CSV field size limit. Parser diagnostics may vary between Python versions.
- Reports include raw record content and supplied path labels. Absolute input paths and sensitive export fields will appear in the output. Keep reports in the same handling scope as the source exports.
- This MVP has been exercised with synthetic exports and one emulated OTRF export. Public BOTS validation is future work. The linked BOTS v3 release is distributed as pre-indexed Splunk data, so validation starts with an authorized JSONL or CSV export from an existing instance or an independently supplied export. [Splunk Boss of the SOC v3](https://github.com/splunk/botsv3)

For independent BOTS validation, pin the dataset release, document the query and field mapping, record export hashes, and select a narrow time window spanning at least two source types. Keep original timestamps, host labels, and source record IDs in the export. Have one reviewer build a claim sheet directly from the query results or challenge material before showing them the ledger. Have a second reviewer trace ledger claims back to file hashes and record spans and compare UTC times, unplaced or rejected counts, and tie groups against that sheet. For links, count confirmed, contradicted, and unverifiable hypotheses and include negative checks for cross-host and same-host-but-unrelated records. If an export lacks compatible identifiers, record the resulting coverage gap.

## Inspirations

- Evidence-backed incident narratives and timelines. [The DFIR Report](https://thedfirreport.com/)
- Endpoint artifact collection and schema context. [Velociraptor Artifacts](https://docs.velociraptor.app/docs/artifacts/)
- Explicit, reviewable assumptions about log fields. [Sigma](https://sigmahq.io/docs/guide/about.html)
- Command-line forensic artifact triage. [Chainsaw](https://github.com/WithSecureOpenSource/chainsaw)
- Public investigation exercises and a candidate validation corpus. [BOTS](https://github.com/splunk/bots)

These projects informed the design. Evidence Ledger reads the documented JSONL and CSV exports, including the line-delimited OTRF sample through its named adapter.
