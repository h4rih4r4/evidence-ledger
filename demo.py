"""Run the synthetic case and verify both reports against checked-in expectations."""

import argparse
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
INPUTS = (
    "fixtures/endpoint.synthetic.jsonl",
    "fixtures/network.synthetic.csv",
    "fixtures/identity.synthetic.jsonl",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "demo-output")
    args = parser.parse_args()
    destination = args.output_dir.absolute()
    result = subprocess.run(
        [sys.executable, "evidence_ledger.py", "--output-dir", str(destination), *INPUTS],
        cwd=ROOT, check=False,
    )
    if result.returncode:
        return result.returncode
    for name in ("timeline.json", "timeline.md"):
        if (destination / name).read_bytes() != (ROOT / "expected" / name).read_bytes():
            print(f"Demo output differs from expected/{name}", file=sys.stderr)
            return 1
    print("Both synthetic reports match the checked-in expected outputs byte for byte.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
