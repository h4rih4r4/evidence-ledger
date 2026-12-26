# Evidence Ledger engineering guide

## Problem and scope

An analyst reviewing endpoint, network, and identity exports needs to answer three separate questions. What does each source say? Where are the original bytes? Which parts of the chronology or relationship remain uncertain? Evidence Ledger is an offline, standard-library Python CLI that turns exported records into an auditable UTC timeline, a record of what could not be placed or parsed, and narrowly scoped relationship hypotheses. It produces JSON for programmatic review and Markdown for reading.

The portfolio already covered an AI SOC platform, Linux XDR, Sigma testing, and AI-agent monitoring. The recorded choice was to add the downstream investigation and evidence-review step. Evidence Ledger consumes files supplied by an analyst. Sensor deployment, live collection, native EVTX parsing, executing Sigma rules, alert scoring, and incident verdicts are outside this implementation. It uses no service or model at runtime.

## Recorded decisions and retrospective rationale

| Choice | What the project record says | Engineering tradeoff |
| --- | --- | --- |
| Evidence ledger over a Sigma robustness lab or high-volume replay benchmark | The project brief records all three options and the selection of the artifact-grounded timeline suggested by Gemini. | The ledger can demonstrate how a reviewer verifies a claim against exports. The Sigma lab would deepen detection-rule testing, and replay would quantify throughput and backpressure. The current evidence supports claims about traceability and processing behavior only. |
| Standard library, local file inputs, JSON and Markdown outputs | These were explicit MVP requirements. | Retrospectively, a CLI keeps installation and operation simple and makes two runs easy to compare. A data store or dashboard could support repeated querying and larger cases, with added storage, dependency, and deployment decisions. |
| Preserve bytes alongside parsed fields | The brief required exact references, hashes, original values, and visible malformed input. The OTRF follow-up required a projection tied to the original file. | Retrospectively, storing both costs disk and memory and exposes raw sensitive fields in the reports. A normalized-only representation is smaller and easier to query, but a reviewer could not recover original lexemes, terminators, or rejected bytes from it. |
| Use known UTC instants, preserve ambiguity, and scope hypotheses to exact host and typed identifiers | The brief explicitly required conservative exact matching, ties, and timestamp uncertainty. The hardening follow-up clarified RFC 3339 `-00:00`. | Retrospectively, grouping exact times and exact identifiers makes the mechanism easy to reproduce. A time window, fuzzy host alias, or clock repair might recover additional relationships and could also manufacture apparent agreement. Any such mechanism would need explicit evidence and a separately evaluated contract. |
| Add one named, versioned OTRF adapter | The follow-up requested offline validation on a local emulated sample and original byte references through conversion. | Retrospectively, a narrow in-memory projection is easier to audit than a general format detector or two-stage export. Supporting more exporters would require explicit field and clock semantics for each one. |

Gemini and Claude provided design critiques only. The record identifies the timeline recommendation with Gemini. The specific Claude recommendations are unspecified here. Neither contribution was a code audit or part of the runtime. The table labels engineering explanations inferred from current behavior as retrospective where the project record did not state the motivation.

## Architecture and data flow

```mermaid
flowchart TD
    A[Ordered input files] --> B[Check final path component and read original bytes]
    B --> C[Hash bytes and assign source ID]
    B --> D[Parse physical lines and retain record references]
    D --> E[Accepted records and optional OTRF projection]
    D --> F[Rejected records or unparsed spans]
    E --> G[Normalize timestamp and retain warnings]
    G --> H[UTC groups and untimed events]
    E --> I[Host and identifier hypotheses]
    C --> J[Ledger schema v1]
    F --> J
    H --> J
    I --> J
    J --> K[Exclusive writes of JSON and Markdown]
```

- [`main`](../evidence_ledger.py) parses inputs, calls `build_ledger`, serializes both reports, and creates the destination. `build_ledger` assigns source IDs by CLI input order. It checks each input's final path component with `lstat`, reads the full file, hashes those bytes with SHA-256, and splits the same bytes on physical lines using `io.BytesIO`.
- `read_jsonl` parses one object per physical line. `read_csv` uses Python's strict Excel CSV dialect and tracks the physical lines consumed by each logical record. `record_ref` keeps the original span alongside the parsed representation. Both readers route unusable input into explicit rejected records or unparsed spans.
- `event` copies the original timestamp value, normalizes it if possible, and stores warnings. `build_ledger` groups equal UTC times and keeps untimed records in a separate list. `correlate` uses accepted events, including those without UTC placement. Each pass uses the same in-memory records.
- The CLI derives both reports from the resulting ledger. [`demo.py`](../demo.py) runs the CLI on the ordered synthetic fixtures and compares the bytes with the checked-in reports. The [case verifier](../cases/verify_otrf_case.py) separately reads the pinned OTRF export and report without importing the adapter.

## Input and output contract

Default `--input-format auto` selects by extension, case-insensitively. One run can mix `.jsonl` and `.csv`. The supported input is UTF-8 without a BOM, with LF or CRLF physical lines and an optional missing final newline. JSON objects can carry arbitrary extra keys. CSV uses comma delimiters, double quotes, and doubled quotes within quoted fields. Header names are unique, nonempty, case-sensitive, and free of surrounding whitespace and U+FEFF. They are used verbatim. All CSV cells are strings, including empty cells. JSON retains parsed value types. Exact spelling lives in the raw text, which matters for numeric lexemes and floating-point rounding.

`timestamp`, `host`, `process_guid`, and `session_guid` drive placement or hypotheses when usable. No field is required for an accepted object or correctly shaped CSV data row. `event_type` is an optional label for a reader, and the program retains other fields without an interpretation. The JSON reader rejects duplicate keys, including those in nested objects, nonstandard constants, and floats outside the finite range. The root object is depth 0. Objects and arrays can reach depth 64 and hold scalar children there. The parser applies this depth check after decoding.

| JSON top-level key | Contents |
| --- | --- |
| `schema_version` | Integer `1`. The adapter has its own `version` within source metadata. |
| `sources` | One entry per input argument with `source_id`, `path`, `format`, `byte_count`, `sha256`, and source `warnings`. `path` is the supplied path label rendered with forward slashes and may be relative to the working directory. CSV can include a `header` record. Adapter runs include `adapter` with name, version, and field map. |
| `timeline` | Ordered objects containing a `timestamp_utc` and its `events` array. |
| `untimed_events` | Parsed events without a usable UTC instant, in input and record order. |
| `rejected_records` | Rejected records or unparsed physical spans, with `reason`, `detail`, provenance, and retained raw bytes. The number of entries in this array can differ from the number of affected logical records. |
| `link_hypotheses` | Groups with `status`, `host`, `identifier_field`, `identifier`, `event_ids`, and `rationale`. |

An accepted event has an `event_id` of the form `S2:R1`, a `ref`, a raw representation, `raw_values`, `timestamp_original`, `timestamp_utc`, and `warnings`. An OTRF event adds `mapped_values`. Parsed null and missing timestamps both produce `timestamp_original: null`; only `raw_values` shows whether the original key was absent. The ledger event ID is a position label for this run. An exporter-supplied event code or record number remains separate.

### Byte provenance and adapter v1

Follow `event.ref.source_id` to the source manifest. Check `byte_count` and the source `sha256` against the original file, then inspect the inclusive, one-based range `line_start` through `line_end`. `record_number` counts data records from 1, including rejects where the boundary is known. A CSV header with a known boundary is record 0. A span with uncertain record boundaries has `record_number: null`. For example, `S2:R1` in the [synthetic report](../expected/timeline.json) is one network CSV data record across lines 2 and 3. Line 1 is its header. Sorting all fixture spans back into original source-line order, including the header and rejects, allows the original fixture files to be reconstructed.

For valid UTF-8, encoding `raw_text` back to UTF-8 recovers the span with its original line terminators. Otherwise, Base64-decoding `raw_bytes_base64` recovers the original bytes. The base JSONL and CSV modes expose line bounds. The OTRF adapter additionally records zero-based `byte_start` and end-exclusive `byte_end_exclusive` for every accepted or rejected line. Offsets advance by original byte lengths before parsing success is known. A verifier can slice `original[byte_start:byte_end_exclusive]` directly. The hash identifies the input bytes the tool read. It provides neither origin authentication nor a collection history, and it cannot establish that the exporter captured everything.

The named `otrf-psh-python-webserver` adapter takes exactly one extracted `.json` file in the observed line-delimited format. The manifest records its actual parsing format as `jsonl` and the name and version of the adapter separately. It projects `@timestamp` → `timestamp`, `Hostname` → `host`, `Channel` → `channel`, and `EventID` → `event_code`. It copies present keys without coercion, preserves the full original object and text, and uses only `@timestamp` for placement. The original `TimeCreated`, `UtcTime`, process and GUID fields remain for inspection. The two channel names in the sample remain within one source. The adapter reads the extracted bytes directly, with no intermediate file to hash. The [case report](../cases/otrf-psh-python-webserver.md) records the pinned original and ZIP digests, six cited byte ranges, attribution, and license uncertainty.

## Time and hypotheses

The accepted timestamp subset requires `YYYY-MM-DDTHH:MM:SS`, optionally with one to six fractional digits. An explicit `Z` or `±HH:MM` gives a UTC placement if the date and conversion fit the runtime. Output times use six fractional digits and a final `Z`. An offset applies to the recorded wall time. UTC normalization leaves clock accuracy, drift, exporter clock choice, and collection delays unresolved.

| Input condition | Ledger treatment |
| --- | --- |
| No key, JSON `null`, or empty string | Untimed with `missing_timestamp`. |
| Valid wall time with no offset | Untimed with `naive_timestamp`. The tool leaves timezone assignment to external evidence. |
| Invalid type, format, date, unsupported precision, leap second, or UTC range overflow | Untimed with `invalid_timestamp`; raw input is retained. |
| Valid RFC 3339 `-00:00` | Timed with `unknown_local_offset`. The UTC instant is known and the offset of the local clock is unknown. The original spelling remains visible. |
| Valid `Z`, `+00:00`, or other supported numeric offset | Timed without the unknown-local-offset warning. |

In the synthetic run, `S1:R1` records `09:14:22.170-05:00` and `S2:R1` records `14:14:22.170Z` on the same date. Both are in the `14:14:22.170000Z` group. Sorting these fixed-width UTC values sorts their recorded instants. The array within a group follows source then record order for stable display. This display order can change if arguments are reordered; it carries no claim about which tied event happened first. A shared time also carries no evidence of a duplicate or a relationship. The hardening regression puts `-00:00`, `Z`, and `+00:00` forms of one instant in the same group and expects a warning only on the first.

Hypotheses use the tuple `(host, identifier_field, identifier_value)`. `host` must be a nonempty string with no surrounding whitespace. The identifier must be a nonzero, hyphenated `8-4-4-4-12` hexadecimal GUID in `process_guid` or `session_guid`. The match is case-sensitive in all parts and does not cross fields. At least two distinct file SHA-256 digests must be represented in a group. There is no time window. In the synthetic process group, `S1:R1`, `S1:R2`, and `S2:R1` share the exact host and process GUID. `S2:R2` uses the same GUID on `acct-ws09.lab.example` and stays outside it. The session hypothesis connects `S1:R1` and `S3:R1` through a different field.

The digest rule prevents identical file copies alone from qualifying a group. It neither deduplicates records nor assesses collection independence. Copy members can still appear in a group that qualifies through another digest, and differently encoded exports can repeat the same underlying observation. The output is an inspectable lead about a shared entity. Establishing event identity, sequence, causation, or actor intent requires further evidence.

## Failure handling and determinism

| Condition | Accounting |
| --- | --- |
| Empty file | Source `empty_source` warning, with a digest and zero bytes. |
| Invalid UTF-8 or bad JSON record | Per-line rejection. JSON reasons distinguish `invalid_utf8`, `invalid_json`, and `invalid_json_shape`. Later physical lines are still considered. |
| Bad CSV row with known boundary | Invalid UTF-8 or wrong field count rejects that logical record and parsing continues. A wrong-width row retains the parsed cell list as well as the original span. |
| Unusable CSV header with known boundary | The source retains the raw header and `invalid_csv_header`. A remaining suffix is a `csv_unparsed` span. |
| CSV reader failure, including ambiguous quoting | Preserve the full source as one unparsed span if the header failed. Otherwise quarantine from the failed record's first physical line through EOF. The tool cannot reliably count the logical records in that suffix. |
| Accepted event with time warning | An untimed event when placement is unavailable, or a timed event with `unknown_local_offset`. Neither is a parser rejection. |
| Invalid CLI syntax, fatal input or output failure, completed run | Argument errors exit `2`. Fatal ingestion or report errors exit `1`, including unreadable inputs and existing output directories. Completed runs exit `0`, including runs with warnings and rejections. Inspect the report sections as well as the exit status. |

`json_text` sorts object keys, produces ASCII-safe JSON escapes, and disallows nonfinite output. Timeline groups sort by UTC, hypothesis groups sort by their exact key tuple, and members, untimed events, and rejections retain source/record order. Both reports are written as UTF-8 with LF line endings and a final newline. The output location and wall clock do not enter report content. Byte-identical reruns depend on the same ordered input path labels and source bytes on the same supported runtime. A renamed input, changed terminator, or reordered argument changes the evidence presentation. Parser diagnostic wording can vary by Python release. This is a documented repeatability contract, with no general cross-runtime canonical JSON claim.

## Safety and operating limits

- Pass local exports from an authorized source and keep them stable while the tool runs. `lstat` rejects nonregular final components, including file symlinks. Parent components can resolve through links. The metadata check and file read are separate operations, so they assume a stable filesystem path. The Windows regression used mocked metadata after native symlink creation was denied.
- The destination must be a fresh directory with an existing parent. The CLI creates it and opens the two fixed filenames in exclusive binary mode. There is no overwrite path through the CLI. If output fails after directory creation, an incomplete directory can remain. The two files are written separately, with no atomic two-report commit.
- Markdown presents export-controlled strings in indented literal blocks using JSON escaping. A viewer still needs normal handling for sensitive content. Reports include supplied path labels and original data, with no redaction. Keep their access scope aligned with the exports. SHA-256 is an integrity comparison for those bytes, and chain-of-custody attestations remain external.
- The tool materializes each file's bytes and physical lines, accumulates records and correlation groups, and serializes both reports in memory. Memory grows with original evidence, parsed records, indexing, and report sizes. Grouping uses dictionaries, then sorts the distinct timestamp and candidate hypothesis keys. There is no benchmark, configured source-size cap, streaming mode, or bounded-memory claim. Python's parser and serializer limits still apply, including CSV field size and JSON integer handling.

## Windows quickstart and case verification

Use Python 3.11 or newer and open PowerShell at the repository root. The demo flag below selects a fresh destination because `demo-output` may already exist. Expect the CLI to refuse any existing destination. Choose fresh names for subsequent runs.

```powershell
python --version
python -m unittest discover -s tests -v
python demo.py --output-dir demo-output-repeat
```

For direct CLI invocation on the same synthetic inputs, keep this exact order to reproduce source IDs and ties. Use the demo above when you want the built-in comparison against expected files.

```powershell
python evidence_ledger.py --output-dir synthetic-review fixtures/endpoint.synthetic.jsonl fixtures/network.synthetic.csv fixtures/identity.synthetic.jsonl
Get-FileHash -Algorithm SHA256 -LiteralPath .\fixtures\network.synthetic.csv
```

The case steps require the already extracted local OTRF file. Substitute its path, or use the ignored `local-evidence` directory shown below. Supply the ZIP only if you want the verifier to check its digest and compare the member with the original. The commands read files as data and create local reports.

```powershell
$LedgerSample = '.\local-evidence\psh_python_webserver_2020-10-2900161507.json'
$LedgerArchive = '.\local-evidence\psh_python_webserver.zip'
python evidence_ledger.py --input-format otrf-psh-python-webserver --output-dir case-output $LedgerSample
python evidence_ledger.py --input-format otrf-psh-python-webserver --output-dir case-output-repeat $LedgerSample
python cases/verify_otrf_case.py $LedgerSample case-output case-output-repeat --archive $LedgerArchive
```

Check both run exit codes before invoking the verifier. Supply its first three positional arguments alone when the ZIP is unavailable. It compares the two reports byte for byte in each format, checks the pinned source digest and, with `--archive`, the ZIP digest and original member, then compares each report event with independently parsed original lines. The named report directories and `local-evidence` are ignored by this repository. Keep any reports derived from external evidence as local working data.

## Evidence for the handoff

| Check | Established | Scope limit |
| --- | --- | --- |
| Post-hardening Windows test run | 19 tests passed. Tests cover byte provenance and CSV lines, timestamp boundaries and ties, malformed input and reject recovery, exact scoping and duplicate-copy gating, Markdown literal escaping, CLI overwrite refusal, the final-path symlink guard with mocked metadata, adapter mapping, and repeatability. | Synthetic test inputs and regression behavior. No live sensor, real incident, or native Windows symlink exercise. |
| Synthetic demo | 3 sources, 6 timed events, 3 untimed events, 2 rejected entries, and 2 link hypotheses. Both reports matched the checked-in expected bytes. | Fabricated records with useful known edge cases. Expected bytes describe the implementation's intended output. |
| Two OTRF runs and standalone verifier | 2,395 timed records and 3,574,188 original bytes. Both reports were byte-identical across the two runs. The verifier checked source hashes and byte spans, raw and projected values, UTC placement, and group order. Both runs had zero untimed records, rejects, and link hypotheses. Six examples were separately reviewed against original slices in the case work. | One pinned emulated export, two channel labels, one source file. This verifies processing of supplied data. It leaves collection coverage, incident facts, ground-truth relationships, and detection performance unmeasured. |

These are recorded prior results. The documentation pack was checked against repository files and command definitions. The [synthetic tests](../tests/test_evidence_ledger.py), [adapter tests](../tests/test_otrf_adapter.py), and [case report](../cases/otrf-psh-python-webserver.md) provide the detail behind each result.

## Source map

The following references came from the project discussion or the existing README and case notes. The links identify the sources as supplied. Current content and license terms were outside the offline documentation check.

| Source | Use in this project |
| --- | --- |
| [The DFIR Report reports](https://thedfirreport.com/reports/) | **Inspiration.** Evidence-backed case narratives motivated keeping statements traceable to specific observations. This repository includes no ingestion of their case data. |
| [SigmaHQ Sigma](https://github.com/SigmaHQ/sigma) | **Inspiration and alternative context.** Generic rules make log-field assumptions explicit. The ledger applies an evidence schema and exact group keys. Rule execution and Sigma compatibility are outside its scope. |
| [Velocidex Velociraptor](https://github.com/Velocidex/velociraptor) and [artifact documentation](https://docs.velociraptor.app/docs/artifacts/) | **Inspiration.** Endpoint collection and artifact schemas provide context for why an export's fields and collection path matter. Collection happens upstream. There is no native connector or Velociraptor-specific parser. |
| [WithSecure Chainsaw](https://github.com/WithSecureOpenSource/chainsaw) | **Inspiration.** Local first-response triage illustrates the value of useful tooling over collected evidence. Evidence Ledger accepts documented exports. EVTX parsing and Chainsaw integration are outside the project. |
| [SwiftOnSecurity Sysmon configuration](https://github.com/SwiftOnSecurity/sysmon-config) | **Inspiration.** Telemetry reflects collection configuration and coverage. An absent exported row is weak evidence about absence of activity. The configuration actually used for the supplied case is unknown here. |
| [OTRF Security-Datasets](https://github.com/OTRF/Security-Datasets) and [sample directory](https://github.com/OTRF/Security-Datasets/tree/master/datasets/atomic/windows/execution/host) | **Dataset processed.** One local emulated `psh_python_webserver` export revealed CRLF-delimited JSON, a distinct alternate timestamp field, and two channels in one original source. The case records attribution to OTRF Security-Datasets and reports an MIT label at repository level. License applicability to the archive and upstream authenticity remain unverified. Dataset bytes and raw case reports are excluded from the project deliverables. [Local case record](../cases/otrf-psh-python-webserver.md) |
| [Splunk BOTS v3](https://github.com/splunk/botsv3) | **Future validation.** The README identifies a possible bounded case using an authorized JSONL/CSV export from the pre-indexed dataset. BOTS data, tooling, and challenge results have not been used here. |

## Maintenance and next validation

For a parser change, retain the raw provenance path and add a fixture that distinguishes malformed records, parsable untimed events, and fatal file failures where relevant. Exercise the normal CLI, including rerun equality. If an intentional change affects the emitted schema or the OTRF projection, decide explicitly whether to version the schema or adapter and update the corresponding tests, case verifier, and documentation. Review golden-file differences before updating an expectation. For new export types, document names, types, timestamp semantics and coverage before treating a field as comparable across sources.

The next validation proposed in the README is a narrow BOTS export from a pinned release. Record the export query, field mapping, source digests, scope, and denominators. Have one reviewer write a claim sheet from the source material before seeing the ledger. Have a second trace the ledger entries back to original evidence and classify hypotheses as confirmed, contradicted, or unverifiable. Include cross-host and same-host-but-unrelated controls, and report coverage for missing identifiers. Even with that exercise, detection performance would require defined detection outputs and an appropriate labeled evaluation. For a future larger-case implementation, measure peak memory, runtime, and report bytes on controlled inputs before considering streaming spans, an on-disk record store, or external sorting. Any such change should preserve original references, failure accounting, and deterministic presentation.
