# Evidence Ledger interview preparation

## Start with a defensible account

**30-second explanation.** “Evidence Ledger is a local Python CLI for reviewing exported security logs. It puts records with usable timestamps on a UTC timeline and keeps the original text, file hash, and source location available for each claim. It separates unreadable rows from valid rows with uncertain time. Its cross-file matches are labeled hypotheses with the exact fields that caused them. We checked the synthetic expectations and verified one emulated OTRF export down to the original byte spans.”

**Two-minute structure.** Start with the gap in the portfolio: the other projects cover collection, monitoring, or detection workflows, and this project covers investigation after export. Explain one concrete design choice and its cost, such as exact matching and the resulting coverage loss. Show the synthetic timestamp tie and the same identifier on another host. Then show one pinned OTRF citation and explain what the verifier actually compared. End with what would be required to validate across independent exports. This gives the interviewer room to probe the implementation and the evidence separately.

Use verbs that match the evidence. The **CLI implements** a behavior, the **fixture demonstrates** a case, the **verifier compared** outputs against a pinned input, and a **reviewer would need to establish** a real relationship. When asked for a metric, name the numerator, denominator, and test context. When asked about a hypothetical extension, describe it in the future tense.

## Design and provenance

### 1. Why choose a ledger over the Sigma lab or replay benchmark?

**Answer framework.** The project brief records three options. The Sigma lab would deepen detection-rule testing. Replay would measure throughput and behavior under load. The ledger supports another part of incident response: can a reviewer reconstruct the basis of a timeline claim from the exports? The requirement for offline, standard-library Python and explicit uncertainty followed from that scoped project. Name the tradeoff. The ledger gives an auditable account of processing but has neither measured detection performance nor benchmark results.

**Probe:** “Why both JSON and Markdown?” Derive both from the same ledger object. JSON preserves structured fields for checks and downstream tools. Markdown makes review possible without building an interface. Full raw records in both reports increase size and sensitivity. An indexed viewer or on-disk store would be a different operating model.

### 2. Trace a timeline row to the original source.

**Answer framework.** Use `S2:R1`. Source 2 is `fixtures/network.synthetic.csv` for the documented input order. `ref.line_start` and `line_end` are 2 and 3, inclusive, because a quoted cell spans two physical lines. Record 0 is the header and record 1 is the first data record. Compare the manifest `byte_count` and `sha256` with the original, then compare that physical span with `raw_text` re-encoded as UTF-8. If the bytes were invalid UTF-8, use the Base64 representation. `raw_values` is the parsed view and can be easier to inspect, but raw content is the source for byte comparison.

**Probes:** “What happens if the source is renamed?” The manifest path label changes, and the digest stays the same if the bytes do. Reordering inputs changes source IDs and tie presentation. “Can you prove authenticity from the digest?” It identifies the bytes reviewed. Proving upstream origin, signer, collection chain, original completeness, or capture policy would require other evidence.

### 3. Why add byte offsets to the OTRF adapter? What exactly do they index?

**Answer framework.** The adapter processes one original line-delimited JSON file whose extension is `.json`. Offsets are counted from byte zero over that file, including original CRLF terminators. A start is inclusive and an end is exclusive. They advance by the original bytes even when parsing fails. `S1:R1244` in the case points to line 1244, bytes `[1452085, 1454954)`, and the original entry reports a process creation with `NewProcessName` ending in `python.exe`. The case spot check used that direct slice. The verifier separately splits the original into physical lines and compares calculated offsets and original content with the report. Normal JSONL and CSV reports expose line ranges; the adapter adds byte offsets.

**Probe:** “Why not convert to another file and hash that?” That would identify the derivative bytes. This adapter hashes the same original bytes it reads, projects four keys in memory and retains the full original values. An export transformation may have its own digest, but it would need a separate binding to the original and its record locations.

### 4. Explain the OTRF mapping and why there are zero hypotheses.

**Answer framework.** Adapter v1 copies `@timestamp`, `Hostname`, `Channel`, and `EventID` to `timestamp`, `host`, `channel`, and `event_code`. The ledger's `event_id` remains a source/record label. Original keys and values stay in `raw_values`; present mapped values are copied without coercion. `TimeCreated`, `UtcTime`, and any original GUID fields are available for review but are outside the projection. The sample has one original source file and two channel labels. The adapter does not count channel labels as separate files and does not map link identifiers from this export. Zero hypotheses is the observed and expected result for this run.

**Probes:** “Are those channels independent observations?” The code and case establish they came through one export. Independence and whether any particular pair describes the same action require collection context and reviewed evidence. “What if `@timestamp` is absent but `TimeCreated` is present?” The adapter does not fall back. A mapping test preserves the alternate field and expects `missing_timestamp`.

## Time, correlation, and duplicate evidence

### 5. What does `-00:00` say that a naive timestamp does not?

**Answer framework.** A naive value has a wall time and no offset, so the tool cannot convert it to a UTC instant. A valid RFC 3339 `-00:00` value has a known UTC instant and an unknown local offset. It appears in the timeline with `unknown_local_offset` and its exact original spelling. The regression puts the `-00:00`, `Z`, and `+00:00` versions of `2025-01-02T03:04:05.120` in the same UTC group and expects a warning only for `-00:00`.

**Probes:** “What about a malformed date without an offset?” Calendar validation precedes the naive warning. An impossible date is invalid. “Why reject timestamps with seven fractional digits?” The parser's supported subset is one to six digits. Rounding or truncating higher precision could create a tie or change ordering. Supporting more precision would require an explicit representation and comparison contract.

### 6. Can you establish that the process started before the DNS lookup?

**Answer framework.** In the synthetic fixture, `S1:R1` and `S2:R1` normalize to the same `2025-02-03T14:14:22.170000Z`. The process row appears first because of input order. Read the group as one recorded instant with two rows. Even for separated time groups, the tool can state recorded ordering only within the limits of the source clocks and time semantics.

**Probe:** “What if another source time differs by approximately eight hours?” In OTRF `S1:R2075`, `@timestamp` is `2020-10-29T12:16:10.372Z`, while `UtcTime` is `2020-10-29 04:16:10.367` without an offset. The numeric discrepancy alone does not establish why the clocks differ. The code uses the explicit-offset `@timestamp` and retains the alternate value. A correction would need evidence about those fields' meanings and the collection environment.

### 7. Describe the link rule precisely. What does it prove?

**Answer framework.** Bucket accepted events by exact `(host, identifier_field, identifier_value)`. A host must be a nonempty string with no surrounding whitespace. The identifier must be a hyphenated hexadecimal GUID of the `8-4-4-4-12` shape and cannot be all zero. `process_guid` and `session_guid` are separate namespaces. The group needs at least two distinct file digests. Membership means those exact values co-occur in these records. It gives an analyst a lead about a shared entity and does not establish an ordering, causal link, alert, or intent. The code can include untimed records and does not use a time window.

**Probes:** “What about the same GUID on another host?” `S2:R2` is the negative control. It has the same process GUID on `acct-ws09.lab.example` and lies outside the `acct-ws07.lab.example` group. “What about uppercasing GUIDs or aliasing two host labels?” Those rows can be missed. Changing the equality rule would require an exporter-aware normalization policy and tests that the repair does not join unrelated identities.

### 8. Does Evidence Ledger deduplicate? Why require distinct digests?

**Answer framework.** It retains each accepted record, including repeated rows and repeated inputs. Identical files alone cannot satisfy the two-digest hypothesis gate. A group that also contains another digest may include members from both identical copies. Different files or file versions can carry the same observation, and different bytes are not a test of independent collection. The OTRF `S1:R1250` and `S1:R1251` rows at `12:16:10.620Z` are both retained, with distinct raw spans. Matching time, application basename, and port alone are not enough to collapse one of them.

**Probe:** “How would you implement deduplication responsibly?” First define whether the goal is exact byte-duplicate suppression, export-overlap detection, or entity/event resolution. Preserve original refs for all observations, and keep any view-level collapse reversible. Measure how exporter record IDs are scoped and whether restarts or repeated collection can reuse them. Validate with known duplicates and known distinct rows that look alike. Deduplication is a proposed feature, not part of the current implementation.

## Failure classification, tests, and reproducibility

### 9. Separate a fatal run, a rejected record, and an untimed event.

**Answer framework.** A fatal failure, such as unreadable input or an existing output directory, exits `1` instead of delivering a complete new report. A record-level format failure preserves what the tool cannot parse and records why, such as `invalid_json` or `csv_wrong_field_count`. An untimed event is structurally usable and kept, but its missing, naive, or invalid timestamp prevents UTC placement. A valid `-00:00` is an example of a timed event with a warning. CLI syntax errors exit `2`; exit `0` means report processing completed, including permitted warnings and rejections.

**Probe:** “What if the CSV parser loses record boundaries?” A known wrong width can be reported and parsing can continue. Ambiguous quoting may make the rest of the file untrustworthy as a sequence of records. One `csv_unparsed` span retains the bytes from the failing record start to EOF. Counting that span as a single lost logical record would misstate the evidence. An unusable but bounded header remains in the source manifest and the suffix is quarantined.

### 10. What did hardening change, and how did you test it?

**Answer framework.** Four regressions cover different boundaries. Negative-zero offset has a known instant with a new warning. JSON's depth ceiling counts containers, so an object or array at depth 64 can have scalar values. A CSV header with padding or a BOM marker is rejected while preserving its bytes and any suffix. `lstat` checks the final path component before reading and rejects a symlink there. The Windows session could not create a test symlink, so the regression supplies mocked filesystem metadata and confirms the guard rejects before a read.

**Probes:** “Is that a filesystem sandbox?” No. Parent links can resolve and validation and opening are separate operations. The command assumes stable paths and files. “Why reject padded header names instead of trimming them?” Exact header names are a contract. Silent trimming would change the field identity and could merge otherwise distinct columns. Retaining the raw invalid header gives the analyst something to inspect and fix at the export boundary.

### 11. Which checks matter most if the implementation changes?

**Answer framework.** Name a failure that each layer can catch. Unit fixtures check that invalid input and uncertainty are classified and preserved. The synthetic byte reconstruction checks that accepted spans, headers, and rejects account for the fixture files. Subprocess tests exercise normal CLI creation, overwrite refusal, and byte equality. Golden JSON and Markdown catch unexpected presentation changes. The separate OTRF verifier checks each original line, value projection, UTC group, and byte range against the pinned input and compares two report directories.

**Probes:** “Is an expected file a truth set?” It is a regression expectation for controlled inputs. It catches change; its interpretation still requires review. “Would you update it after a failure?” Read the diff and identify whether a contract change was intended. Fix regressions first. If the change is intentional, review the new bytes and update the documentation and affected tests alongside the expectation.

### 12. What makes the output deterministic? When will bytes differ legitimately?

**Answer framework.** Input order assigns source IDs and stable record order. UTC group keys and hypothesis keys are sorted, JSON keys are sorted, both reports are explicit UTF-8 with LF, and neither invocation time nor destination path goes into output. Two runs with the same ordered path labels and input bytes on the same supported runtime can be compared byte for byte. Renaming sources, altering line endings, changing input order, or changing parser diagnostic wording between Python versions can change the report bytes.

**Probe:** “Does that also establish order in the real world?” Repeatability describes the tool's output for the same inputs. The interpretation of those inputs still depends on recording clocks, export semantics, and evidence coverage.

### 13. How are suspicious input text and outputs handled safely?

**Answer framework.** Export-controlled fields are serialized as JSON and shown in indented literal blocks in Markdown. The regression checks that markup-like fixture text stays indented. Report files use fixed names, a newly created directory, and exclusive creation. The reports intentionally retain original data, so their handling scope must match the source exports. A write failure can leave an incomplete new directory because the writes are separate.

**Probes:** “What else would you do for a hosted service?” The current project is a local CLI with no hosted deployment. A hosted design would need an explicit trust boundary for input paths and content, resource quotas, access controls and rendering decisions, plus a reviewed plan for sensitive reports. “Could you do an atomic two-report write?” A future staged output design could define and test completion semantics. Current consumers should check the exit status and the presence of both reports.

## Results, limits, and future validation

### 14. What are the actual results, and what do they mean?

**Answer framework.** The recorded post-hardening Windows run passed 19 tests. The three-file synthetic demo had 6 timed events, 3 untimed events, 2 rejected entries, and 2 hypotheses, and both outputs matched their expected bytes. For the one emulated OTRF export, the verifier checked 2,395 of 2,395 original records and covered all 3,574,188 bytes. Two runs yielded byte-identical JSON and Markdown, with 2,395 timed records and zero untimed records, rejects, or hypotheses. Six citations were individually checked against original slices. State the scope in the same breath. These are checks of parsing, provenance, and repeatability on the supplied inputs.

**Probes:** “What was your precision or recall?” There is no detection output or labeled detection evaluation from which to calculate either. “Was the verifier independent?” It is a separate local script that reads the original and checks the reports without importing the adapter. It independently checks the processing against the supplied file and uses the same Python runtime facilities. It provides no independent ground truth about activity or clock accuracy at collection time.

### 15. What did you learn from the OTRF sample itself?

**Answer framework.** Inspect format and field semantics before deciding how to normalize. The `.json` file contained separate CRLF-delimited objects. The 2,395 `@timestamp` values agreed with `TimeCreated`, while 766 rows supplied a separate `UtcTime` without an offset. Two channel labels in one file should still be represented as one source. `S1:R1252` reports permission to listen on port `8000` for an application named `python.exe`. That row does not show that a request reached the application. The case leaves causation, clock correctness, and the capture of client activity open.

**Probe:** “Why keep the sample out of the repository?” The local archive contained no dataset-specific notice. A repository-level MIT label was reported, while its applicability to this particular archive and upstream authenticity were unverified offline. The checked-in case carries attribution, the digests, and commands; the sample and its raw reports stay local. For the six concrete examples, use the [case report](../cases/otrf-psh-python-webserver.md).

### 16. What will break first with a much larger export?

**Answer framework.** Files are read in full, physical lines and parsed objects are held in memory, and the raw record text is emitted in two materialized reports. Expect memory and output size to grow with the data. Exact-key grouping avoids pairwise comparisons, but both the distinct timeline groups and candidate link keys are sorted. No throughput, memory ceiling, or latency was measured for larger workloads.

**Probes:** “What would you change first?” Measure peak memory, report sizes, and time across input sizes and record distributions, including many ties and large rejects. Then consider streaming hash and parse accounting, a local record store and an external sort or ordered query. Preserve the original byte references and stable output ordering through the redesign. “Why not drop raw data?” A smaller report can be a view over a verifiable source store, but someone must retain and be able to retrieve the source bytes. That is a change in the provenance and handling contract.

### 17. How would you validate against BOTS without overstating the result?

**Answer framework.** BOTS v3 is a future idea. Obtain an authorized export for a pinned release and documented query with a narrow window and multiple relevant source types. Keep source digests, source IDs, time fields and field mappings. Have one reviewer create expected claims from the source material before seeing the ledger. Have another trace what the tool emitted back to each source. Compare parsed, unplaced, and rejected counts and investigate known joins and negative controls. Report confirmed, contradicted, and unverifiable hypotheses separately and state how many records carried comparable identifiers. Zero matches may reflect missing fields.

**Probes:** “Would you call that recall?” Only if the expected observation or relationship set and coverage are defined independently and the relevant denominators are known. “What would count as production evidence?” A defined use case, appropriate authorized exports, independently reviewed evidence, and measurements against stated criteria. No deployment or real-world detection outcome is claimed for this project.

### 18. How much was AI-assisted, and what did you personally verify?

**Answer framework.** Describe the roles separately. This was AI-assisted portfolio work. Gemini and Claude supplied design critiques only, with no code audit attributed to them. The implementation and documentation were produced with AI assistance. The project record includes separate Windows test and case-verifier reruns and spot checks of the six case citations. Attribute individual acts only when you can substantiate them. Point the interviewer to the test, artifact, or original record you can explain.

**Sample wording:** “This was an AI-assisted project. The design critiques helped frame the investigation workflow. I can walk through the actual parser, byte references, and two worked examples, and I can show the recorded verification results. For checks I personally reran, I can explain the command, expected output, and what I compared.” If pressed on authorship, audit, or deployment, describe the documented collaboration and validation. Avoid a solo authorship, independent code audit, or production operation claim based solely on the portfolio entry.

## Practice sequence

1. Open [the synthetic Markdown report](../expected/timeline.md). Point to `S2:R1`, walk from the source manifest to the two CSV lines, and explain why the process start and DNS lookup tie without asserting sequence.
2. Pick `S2:R2` as a negative comparison. Say out loud which part of the match key changed. Then find one untimed record and one reject and explain the difference.
3. In [the OTRF report](../cases/otrf-psh-python-webserver.md), choose `S1:R1250` and `S1:R1251`. Cite their distinct original spans, explain why the adapter retains both, and state what the port-bind messages leave unverified.
4. Give the exact verification results and one remaining question about each of clocks, source coverage, and scale. Finish by describing a bounded next validation with denominators and a human reference set. The [engineering guide](ENGINEERING.md) has the PowerShell commands and source map.
