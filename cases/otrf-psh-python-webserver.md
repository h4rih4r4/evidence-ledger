# OTRF Python web server sample

This case checks evidence preservation and timestamp projection on one emulated atomic Windows execution export. The local `psh_python_webserver.zip` contained one member, `psh_python_webserver_2020-10-2900161507.json`. Despite its extension, the member is UTF-8 newline-delimited JSON with 2,395 CRLF-terminated objects. It contains two channel labels and one host label in a single source file. Attribution is to OTRF Security-Datasets. [Dataset directory and archive listing](https://github.com/OTRF/Security-Datasets/tree/master/datasets/atomic/windows/execution/host)

The supplied repository listing was reported as MIT. Offline inspection found no separate license or attribution file, ZIP comment, member comment, or event key labeled for a license, author, copyright or attribution. The upstream revision, repository license text and its applicability to this specific archive remain unverified. Local analysis used the supplied files as data. The archive, extracted export and raw reports were excluded from the project deliverables. [Repository and license listing](https://github.com/OTRF/Security-Datasets)

## Original bytes and mapping

| Local item | SHA-256 |
| --- | --- |
| Downloaded ZIP | `58a62e35ee7a78e88cfca86e628e988a7192ec7fb24013b9d3b86766b25c8a17` |
| Extracted JSON and byte-identical ZIP member | `6b0f02455ae86cc479011e530b4ae897a879fedb636c512cf5238215b8533af8` |

The adapter `otrf-psh-python-webserver`, version `1`, reads one original `.json` file directly. `sources[0].sha256` hashes those original bytes before parsing. Conversion is an in-memory projection, so no intermediate export hash enters the source manifest. The digest identifies the local bytes checked. Upstream authenticity was outside the verification scope.

| Source key | Ledger `mapped_values` key | Observed type and use |
| --- | --- | --- |
| `@timestamp` | `timestamp` | String. Sole clock used for placement. The raw timestamp is copied before UTC normalization. |
| `Hostname` | `host` | String. Exact exported label. |
| `Channel` | `channel` | String. Exact exported label. |
| `EventID` | `event_code` | Integer. Exact exported code, separate from the ledger’s source/record ID. |

All four fields appeared on 2,395 of 2,395 sample lines. The adapter copies present keys without coercion and leaves missing keys absent. `raw_values` retains the complete original object, and `raw_text` retains the original JSON spelling and terminator. Undecodable lines retain their original bytes as Base64. Every accepted or rejected line has a one-based original line and record number, a zero-based `byte_start` and a `byte_end_exclusive`. Those byte spans include terminators. Invalid UTF-8, malformed or duplicate-key JSON, and non-object values are reported per physical line. The adapter expects this line-delimited format and has no multiline JSON recovery. `TimeCreated`, `UtcTime`, process fields and GUIDs remain available in the original values. The adapter leaves them out of the projection and does not split channels into separate sources.

## Checks and denominators

- The standalone verifier independently decoded 2,395 of 2,395 original records and compared each report entry’s ID, line and byte bounds, raw text, parsed values, four mapped fields and UTC placement. The spans covered all 3,574,188 bytes from byte zero through EOF. The verifier also checked the ZIP digest and compared its sole member byte for byte to the extracted file.
- The adapter produced 2,395 timed events, zero untimed events, zero rejections and zero link hypotheses. The channel counts were 1,629 `Security` and 766 `Microsoft-Windows-Sysmon/Operational`. All 2,395 records shared one host label. The UTC range was `2020-10-29T12:16:07.257000Z` through `2020-10-29T12:16:27.433000Z`. There were 454 UTC groups, with 2,193 events in 252 tie groups. The largest tie held 41 events.
- All 2,395 `@timestamp` strings ended in `Z` and matched `TimeCreated` exactly. The 766 records with `UtcTime` all supplied it without a numeric offset. This check establishes agreement between two exported fields and exposes the alternate clock. Their clock accuracy, origin and offset relationship remain unverified.
- Two separate runs produced byte-identical JSON and Markdown. Malformed input and missing timestamps were exercised with synthetic unit-test data because the supplied export contained neither. The synthetic three-source demo also matched both checked-in expected reports.

### Individually checked examples

Each row was checked against a direct slice of the original and its matching ledger entry. Times below are from the exported `@timestamp` on 2020-10-29 UTC, displayed to milliseconds for readability. Byte intervals are end-exclusive. The file digest above identifies the source for all six citations.

| Original line and bytes | Ledger record | Checked observation |
| --- | --- | --- |
| 1 `[0, 498)` | `S1:R1` | `Security` 1102 at `12:16:07.900Z`. The message reports audit log clearing. This row supplies no motive or completeness evidence. |
| 1244 `[1452085, 1454954)` | `S1:R1244` | `Security` 4688 at `12:16:10.368Z`. The message reports process creation and `NewProcessName` ends in `python.exe`. |
| 2075 `[2859695, 2862271)` | `S1:R2075` | Sysmon 1 at `12:16:10.372Z`, physically later in the file. The message reports process creation, `Image` ends in `python.exe`, and `UtcTime` says `2020-10-29 04:16:10.367` without an offset. |
| 1250 `[1461298, 1462339)` | `S1:R1250` | `Security` 5158 at `12:16:10.620Z`. The message reports a permitted local bind and lists `python.exe`, `SourcePort` `8000`, and `Protocol` `6`. |
| 1251 `[1462339, 1463380)` | `S1:R1251` | A separate `Security` 5158 row reports the same application basename, port, protocol and exported time. Both rows remain in one tie group in source order. |
| 1252 `[1463380, 1464464)` | `S1:R1252` | `Security` 5154 at `12:16:10.651Z`. The message reports permission to listen, with the same application basename, port and protocol. |

These examples cover process and filtering-platform observations from the export. Establishing whether the two process-create observations describe one process would require further evidence. The case leaves HTTP request handling, client activity, causal relationships, event coverage and detection performance unmeasured. The single-file exercise also leaves cross-file hypothesis behavior to the synthetic tests.

## Reproduce offline

Use the already extracted file unchanged. Run from the project root with two fresh output directories. Substitute the local paths and omit `--archive` if only the extracted file is available.

```text
python evidence_ledger.py --input-format otrf-psh-python-webserver --output-dir case-output "/path/to/psh_python_webserver_2020-10-2900161507.json"
python evidence_ledger.py --input-format otrf-psh-python-webserver --output-dir case-output-repeat "/path/to/psh_python_webserver_2020-10-2900161507.json"
python cases/verify_otrf_case.py "/path/to/psh_python_webserver_2020-10-2900161507.json" case-output case-output-repeat --archive "/path/to/psh_python_webserver.zip"
```

The project ignores both output directories. Generated reports contain the original raw records and are for local review.
