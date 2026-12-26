# Evidence Ledger for a first-time reader

## What it does

Evidence Ledger reads files of activity records that someone has already exported. It makes a timeline and shows where each entry came from. A reader can check the line in the original file, see the time that was recorded, and understand why a row appears in the timeline, in the untimed section, or in the rejected section. A second report carries the same information in a format programs can read.

Suppose one export records that a program started and another records a lookup for a domain name. Before drawing a conclusion, you want to see the original rows, know whether the clocks are comparable, and check whether the two rows even refer to the same computer. Evidence Ledger shows those details. It is an offline review tool for exported data. It makes no verdict about whether an event was malicious.

## Walk through the synthetic case

Open the [expected Markdown report](../expected/timeline.md). The three inputs are fabricated examples of [endpoint](../fixtures/endpoint.synthetic.jsonl), [network](../fixtures/network.synthetic.csv), and [identity](../fixtures/identity.synthetic.jsonl) exports. The report IDs tell you where to look. In `S2:R1`, `S2` means the second source supplied to the program and `R1` means its first data record. The source list tells you which file that is. The event's `ref` tells you which lines to read.

| Find this in the report | What the original export says | What the ledger does |
| --- | --- | --- |
| `S3:R1`, identity file line 1 | It labels an interactive logon at `15:14:21.900+01:00` on `acct-ws07.lab.example`. | It places the row at `14:14:21.900000Z`, on a shared UTC time scale. |
| `S1:R1`, endpoint file line 1 | It labels a process start at `09:14:22.170-05:00` on the same host. | It places the row at `14:14:22.170000Z` and keeps the original time text. |
| `S2:R1`, network file lines 2–3 | It labels a DNS lookup at `14:14:22.170Z` with the same host and process identifier. A quoted notes cell spans the two lines. | It puts both records in the same timed group and lists the full two-line source range for the lookup. |
| `S2:R2`, network file line 4 | It uses the same process identifier on `acct-ws09.lab.example`. | Its host differs, so it stays outside the process hypothesis for `acct-ws07.lab.example`. It still appears as a timeline entry. |

All these times are on February 3, 2025 in the synthetic files. The reported process start and lookup in the tie show the same UTC instant after conversion. The program lists the endpoint row first because the endpoint file was supplied first. The tie leaves their actual order unresolved.

Next, scroll to **Link hypotheses**. One group brings together the process start, the DNS lookup, and `S1:R2`, which is a file-create record. Compare `host` and `process_guid` on all three rows. A second group links the identity logon and the process start through `session_guid`. A hypothesis points to a shared label that deserves review. These rows do not establish that the logon caused the program to start or that the program caused the DNS lookup. The match depends on the source labels being correct and meaningful.

Finally, look at the two sections that protect against losing awkward evidence.

- **Events with unresolved time.** Endpoint line 3 has a time with no offset. Endpoint line 5 has no timestamp key. Network line 5 gives February 30. Each row can be read, so it remains in the report with a warning, outside the timeline.
- **Rejected records and unparsed spans.** Endpoint line 4 contains broken JSON. Network line 6 has too few CSV fields. The report shows the original input and a reason for each rejection. You can see the evidence even though those rows could not become events.

There are three input files, six timed events, three untimed events, two rejected entries, and two hypotheses in this demonstration. The CSV header is listed in the source manifest and is not an event. To trace a claim, start at an event ID, open the file named in the source manifest, and compare the `raw_text` or `raw_values` with the cited line or lines. The file's SHA-256 lets you check whether your copy has the same bytes as the copy the ledger read.

## Three different kinds of uncertainty

**A time can lack information about the clock.** A recorded wall time such as `09:14:25` with no offset cannot be placed on the shared UTC timeline by this tool. There is also a special time notation, `-00:00`, that says the UTC instant is known and the local offset is unknown. In that case the row stays on the timeline with `unknown_local_offset`. This distinction is demonstrated by a regression test, separate from the three-file demo.

**The recorded time can differ from what really happened.** UTC conversion applies the offset the exporter gave. It cannot repair a clock that was wrong, drifting, or timestamping something after it happened. Counts, tie groups and display order describe the exported records.

**The records can leave gaps or use labels that are hard to compare.** A log can omit activity because of collection settings, filtering, or gaps in collection and export. A name or identifier can be reused or mislabeled. A hypothesis gives a reviewer a place to start. The ledger does not tell you whether an omitted activity happened or whether a person intended something.

## What was checked on an emulated export

The project also processed one local OTRF Security-Datasets sample from a Windows lab emulation. It contained a single original file with two kinds of logs. The verifier checked 2,395 records against 3,574,188 original bytes and confirmed byte-identical reports from two runs. One example in the [case report](../cases/otrf-psh-python-webserver.md) shows two separate rows at the same recorded time reporting a permitted local port bind. The rows are both preserved. They cannot tell us whether anyone sent an HTTP request, whether one event caused another, or how a detection system would perform. The exercise checks whether the ledger carried the supplied evidence through accurately. It provides no real-incident conclusions.

## Glossary

| Word | Plain-language meaning |
| --- | --- |
| SOC | Security operations center, a team or function that monitors and investigates security events. |
| DFIR | Digital forensics and incident response, the work of reviewing digital evidence and responding to incidents. |
| Export | A file containing records copied out of another tool or system. Evidence Ledger starts with these files. |
| Event, record, and line | An event is a row the ledger could read and represent. A record is an entry in the input. A single record can occupy more than one physical line. Broken records can appear in the rejected section. |
| Provenance | Information that points back to where a record came from, including its file and line range. The OTRF case also gives exact positions in the sequence of bytes. |
| SHA-256 digest | A value calculated from all bytes of a file. Matching the recorded digest checks that a copy matches the bytes the tool examined. The digest alone cannot tell you who collected it or whether it is complete. |
| UTC and offset | UTC is a shared time reference. An offset tells you how far a recorded wall time is ahead of or behind that reference. |
| Tie | Two or more records with the same converted timestamp. Their position on the page is for reading convenience. |
| Host and GUID | A host is the label for a computer in an export. A GUID is an identifier that a source can use to refer to something like a process or session. The ledger compares it within the same host and identifier field. |
| Hypothesis | A possible relationship supported by specified matching fields. Deciding what happened requires further evidence. |
| JSONL, CSV, and Markdown | JSONL stores one structured object per line in this project. CSV organizes fields and rows, sometimes with quoted multiline cells. Markdown is the text format used for the readable report. |

For an optional local run, use `python demo.py --output-dir demo-output-repeat` from the project root with Python 3.11 or newer and a fresh destination. The demo creates two reports and checks each against the checked-in expectations. The [engineering guide](ENGINEERING.md) explains setup and provenance in more detail. The [interview guide](INTERVIEW.md) shows how to discuss what the project demonstrates and where the evidence stops.
