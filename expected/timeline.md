# Evidence Ledger

UTC reflects exported timestamps. Equal timestamps share a group. Display order
within a group follows input and record order and carries no sequence claim.
Clock accuracy and skew are unverified.

## Sources

    {
      "byte_count": 1015,
      "format": "jsonl",
      "path": "fixtures/endpoint.synthetic.jsonl",
      "sha256": "523c4c286ef947a930f0d877b99cd4f274e390a0c805cffedfdc5a9e7f2c79a5",
      "source_id": 1,
      "warnings": []
    }

    {
      "byte_count": 552,
      "format": "csv",
      "header": {
        "raw_text": "timestamp,host,event_type,process_guid,session_guid,destination,notes,synthetic\n",
        "raw_values": [
          "timestamp",
          "host",
          "event_type",
          "process_guid",
          "session_guid",
          "destination",
          "notes",
          "synthetic"
        ],
        "ref": {
          "line_end": 1,
          "line_start": 1,
          "record_number": 0,
          "source_id": 2
        }
      },
      "path": "fixtures/network.synthetic.csv",
      "sha256": "27c504631dda0e42e6bbfd7341ebf01e0ab87585d0f52b380eb86fdc9e7e4a2d",
      "source_id": 2,
      "warnings": []
    }

    {
      "byte_count": 463,
      "format": "jsonl",
      "path": "fixtures/identity.synthetic.jsonl",
      "sha256": "6337c01046f623d6365a28539c4edbbce58686a296572966b2a605a5038e5384",
      "source_id": 3,
      "warnings": []
    }


## Timeline (UTC)

### 2025-02-03T14:14:21.900000Z

#### S3:R1

    {
      "event_id": "S3:R1",
      "raw_text": "{\"synthetic\":true,\"timestamp\":\"2025-02-03T15:14:21.900+01:00\",\"host\":\"acct-ws07.lab.example\",\"event_type\":\"interactive_logon\",\"session_guid\":\"405c4b28-ade6-4a3f-9023-4647ee222d13\",\"account\":\"LAB\\\\finance-ops\",\"sensor_record_id\":10951}\n",
      "raw_values": {
        "account": "LAB\\finance-ops",
        "event_type": "interactive_logon",
        "host": "acct-ws07.lab.example",
        "sensor_record_id": 10951,
        "session_guid": "405c4b28-ade6-4a3f-9023-4647ee222d13",
        "synthetic": true,
        "timestamp": "2025-02-03T15:14:21.900+01:00"
      },
      "ref": {
        "line_end": 1,
        "line_start": 1,
        "record_number": 1,
        "source_id": 3
      },
      "timestamp_original": "2025-02-03T15:14:21.900+01:00",
      "timestamp_utc": "2025-02-03T14:14:21.900000Z",
      "warnings": []
    }

### 2025-02-03T14:14:22.170000Z

#### S1:R1

    {
      "event_id": "S1:R1",
      "raw_text": "{\"synthetic\":true,\"timestamp\":\"2025-02-03T09:14:22.170-05:00\",\"host\":\"acct-ws07.lab.example\",\"event_type\":\"process_start\",\"process_guid\":\"2f31eacb-4193-4fd3-b663-65127a250701\",\"session_guid\":\"405c4b28-ade6-4a3f-9023-4647ee222d13\",\"image\":\"C:\\\\Windows\\\\System32\\\\WindowsPowerShell\\\\v1.0\\\\powershell.exe\",\"sensor_record_id\":68104}\n",
      "raw_values": {
        "event_type": "process_start",
        "host": "acct-ws07.lab.example",
        "image": "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe",
        "process_guid": "2f31eacb-4193-4fd3-b663-65127a250701",
        "sensor_record_id": 68104,
        "session_guid": "405c4b28-ade6-4a3f-9023-4647ee222d13",
        "synthetic": true,
        "timestamp": "2025-02-03T09:14:22.170-05:00"
      },
      "ref": {
        "line_end": 1,
        "line_start": 1,
        "record_number": 1,
        "source_id": 1
      },
      "timestamp_original": "2025-02-03T09:14:22.170-05:00",
      "timestamp_utc": "2025-02-03T14:14:22.170000Z",
      "warnings": []
    }

#### S2:R1

    {
      "event_id": "S2:R1",
      "raw_text": "2025-02-03T14:14:22.170Z,acct-ws07.lab.example,dns_query,2f31eacb-4193-4fd3-b663-65127a250701,,updates.lab.example,\"Enriched by endpoint sensor,\nquery observed on local resolver\",true\n",
      "raw_values": {
        "destination": "updates.lab.example",
        "event_type": "dns_query",
        "host": "acct-ws07.lab.example",
        "notes": "Enriched by endpoint sensor,\nquery observed on local resolver",
        "process_guid": "2f31eacb-4193-4fd3-b663-65127a250701",
        "session_guid": "",
        "synthetic": "true",
        "timestamp": "2025-02-03T14:14:22.170Z"
      },
      "ref": {
        "line_end": 3,
        "line_start": 2,
        "record_number": 1,
        "source_id": 2
      },
      "timestamp_original": "2025-02-03T14:14:22.170Z",
      "timestamp_utc": "2025-02-03T14:14:22.170000Z",
      "warnings": []
    }

### 2025-02-03T14:14:23.250000Z

#### S2:R2

    {
      "event_id": "S2:R2",
      "raw_text": "2025-02-03T14:14:23.250Z,acct-ws09.lab.example,dns_query,2f31eacb-4193-4fd3-b663-65127a250701,,updates.lab.example,Same identifier on a different host,true\n",
      "raw_values": {
        "destination": "updates.lab.example",
        "event_type": "dns_query",
        "host": "acct-ws09.lab.example",
        "notes": "Same identifier on a different host",
        "process_guid": "2f31eacb-4193-4fd3-b663-65127a250701",
        "session_guid": "",
        "synthetic": "true",
        "timestamp": "2025-02-03T14:14:23.250Z"
      },
      "ref": {
        "line_end": 4,
        "line_start": 4,
        "record_number": 2,
        "source_id": 2
      },
      "timestamp_original": "2025-02-03T14:14:23.250Z",
      "timestamp_utc": "2025-02-03T14:14:23.250000Z",
      "warnings": []
    }

### 2025-02-03T14:14:24.011000Z

#### S1:R2

    {
      "event_id": "S1:R2",
      "raw_text": "{\"synthetic\":true,\"timestamp\":\"2025-02-03T14:14:24.011Z\",\"host\":\"acct-ws07.lab.example\",\"event_type\":\"file_create\",\"process_guid\":\"2f31eacb-4193-4fd3-b663-65127a250701\",\"path\":\"C:\\\\Users\\\\analyst\\\\AppData\\\\Local\\\\Temp\\\\inventory.csv\",\"sensor_record_id\":68105}\n",
      "raw_values": {
        "event_type": "file_create",
        "host": "acct-ws07.lab.example",
        "path": "C:\\Users\\analyst\\AppData\\Local\\Temp\\inventory.csv",
        "process_guid": "2f31eacb-4193-4fd3-b663-65127a250701",
        "sensor_record_id": 68105,
        "synthetic": true,
        "timestamp": "2025-02-03T14:14:24.011Z"
      },
      "ref": {
        "line_end": 2,
        "line_start": 2,
        "record_number": 2,
        "source_id": 1
      },
      "timestamp_original": "2025-02-03T14:14:24.011Z",
      "timestamp_utc": "2025-02-03T14:14:24.011000Z",
      "warnings": []
    }

### 2025-02-03T14:14:27.000000Z

#### S3:R2

    {
      "event_id": "S3:R2",
      "raw_text": "{\"synthetic\":true,\"timestamp\":\"2025-02-03T14:14:27Z\",\"host\":\"acct-ws07.lab.example\",\"event_type\":\"account_label_observed\",\"display_name\":\"<img alt='untrusted'> [label](https://untrusted.example/)\\n```\",\"sensor_record_id\":10952}\n",
      "raw_values": {
        "display_name": "<img alt='untrusted'> [label](https://untrusted.example/)\n```",
        "event_type": "account_label_observed",
        "host": "acct-ws07.lab.example",
        "sensor_record_id": 10952,
        "synthetic": true,
        "timestamp": "2025-02-03T14:14:27Z"
      },
      "ref": {
        "line_end": 2,
        "line_start": 2,
        "record_number": 2,
        "source_id": 3
      },
      "timestamp_original": "2025-02-03T14:14:27Z",
      "timestamp_utc": "2025-02-03T14:14:27.000000Z",
      "warnings": []
    }


## Events with unresolved time

    {
      "event_id": "S1:R3",
      "raw_text": "{\"synthetic\":true,\"timestamp\":\"2025-02-03T09:14:25\",\"host\":\"acct-ws07.lab.example\",\"event_type\":\"sensor_diagnostic\",\"message\":\"Exporter omitted timezone\",\"sensor_record_id\":68106}\n",
      "raw_values": {
        "event_type": "sensor_diagnostic",
        "host": "acct-ws07.lab.example",
        "message": "Exporter omitted timezone",
        "sensor_record_id": 68106,
        "synthetic": true,
        "timestamp": "2025-02-03T09:14:25"
      },
      "ref": {
        "line_end": 3,
        "line_start": 3,
        "record_number": 3,
        "source_id": 1
      },
      "timestamp_original": "2025-02-03T09:14:25",
      "timestamp_utc": null,
      "warnings": [
        "naive_timestamp"
      ]
    }

    {
      "event_id": "S1:R5",
      "raw_text": "{\"synthetic\":true,\"host\":\"acct-ws07.lab.example\",\"event_type\":\"sensor_status\",\"message\":\"Buffered event lacked timestamp\",\"sensor_record_id\":68108}\n",
      "raw_values": {
        "event_type": "sensor_status",
        "host": "acct-ws07.lab.example",
        "message": "Buffered event lacked timestamp",
        "sensor_record_id": 68108,
        "synthetic": true
      },
      "ref": {
        "line_end": 5,
        "line_start": 5,
        "record_number": 5,
        "source_id": 1
      },
      "timestamp_original": null,
      "timestamp_utc": null,
      "warnings": [
        "missing_timestamp"
      ]
    }

    {
      "event_id": "S2:R3",
      "raw_text": "2025-02-30T14:14:25Z,acct-ws07.lab.example,network_status,,,,Invalid date in export,true\n",
      "raw_values": {
        "destination": "",
        "event_type": "network_status",
        "host": "acct-ws07.lab.example",
        "notes": "Invalid date in export",
        "process_guid": "",
        "session_guid": "",
        "synthetic": "true",
        "timestamp": "2025-02-30T14:14:25Z"
      },
      "ref": {
        "line_end": 5,
        "line_start": 5,
        "record_number": 3,
        "source_id": 2
      },
      "timestamp_original": "2025-02-30T14:14:25Z",
      "timestamp_utc": null,
      "warnings": [
        "invalid_timestamp"
      ]
    }


## Rejected records and unparsed spans

    {
      "detail": "Expecting value: line 2 column 1 (char 98)",
      "raw_text": "{\"synthetic\":true,\"timestamp\":\"2025-02-03T14:14:26Z\",\"host\":\"acct-ws07.lab.example\",\"event_type\":\n",
      "reason": "invalid_json",
      "ref": {
        "line_end": 4,
        "line_start": 4,
        "record_number": 4,
        "source_id": 1
      }
    }

    {
      "detail": "Expected 8 fields, found 2",
      "raw_text": "2025-02-03T14:14:26Z,acct-ws07.lab.example\n",
      "raw_values": [
        "2025-02-03T14:14:26Z",
        "acct-ws07.lab.example"
      ],
      "reason": "csv_wrong_field_count",
      "ref": {
        "line_end": 6,
        "line_start": 6,
        "record_number": 4,
        "source_id": 2
      }
    }


## Link hypotheses

    {
      "event_ids": [
        "S1:R1",
        "S1:R2",
        "S2:R1"
      ],
      "host": "acct-ws07.lab.example",
      "identifier": "2f31eacb-4193-4fd3-b663-65127a250701",
      "identifier_field": "process_guid",
      "rationale": "These records share an exact identifier of the same type on the same host across input files with different SHA-256 digests. The match suggests a shared entity. It establishes neither causation nor event order.",
      "status": "hypothesis"
    }

    {
      "event_ids": [
        "S1:R1",
        "S3:R1"
      ],
      "host": "acct-ws07.lab.example",
      "identifier": "405c4b28-ade6-4a3f-9023-4647ee222d13",
      "identifier_field": "session_guid",
      "rationale": "These records share an exact identifier of the same type on the same host across input files with different SHA-256 digests. The match suggests a shared entity. It establishes neither causation nor event order.",
      "status": "hypothesis"
    }
