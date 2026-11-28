"""Streaming audit of ISO 8601 timestamps at the start of log lines."""
from __future__ import annotations
import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import TextIO

PREFIX_RE = re.compile(r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2}))(?=$|[\s|])")
DATE_CANDIDATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}")

@dataclass
class Issue:
    line: int
    code: str

@dataclass
class Report:
    lines: int
    timestamped: int
    ignored: int
    issues: list[Issue]

def audit_stream(stream: TextIO) -> Report:
    issues: list[Issue] = []
    count = timestamped = ignored = 0
    previous: datetime | None = None
    first_offset = None
    timezone_reported = False
    for count, line in enumerate(stream, 1):
        line = line.rstrip("\r\n")
        if not DATE_CANDIDATE_RE.match(line):
            ignored += 1
            continue
        match = PREFIX_RE.match(line)
        if not match:
            issues.append(Issue(count, "invalid_timestamp"))
            continue
        token = match.group(1)
        try:
            stamp = datetime.fromisoformat(token[:-1] + "+00:00" if token.endswith("Z") else token)
        except ValueError:
            issues.append(Issue(count, "invalid_timestamp"))
            continue
        timestamped += 1
        offset = stamp.utcoffset()
        if first_offset is None:
            first_offset = offset
        elif offset != first_offset and not timezone_reported:
            issues.append(Issue(count, "mixed_timezone"))
            timezone_reported = True
        if previous is not None and stamp < previous:
            issues.append(Issue(count, "time_reversal"))
        previous = stamp
    return Report(count, timestamped, ignored, issues)

def audit_file(path: Path) -> Report:
    with path.open("r", encoding="utf-8-sig", errors="strict", newline="") as stream:
        return audit_stream(stream)

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Check ISO 8601 log timestamp order without echoing log lines.")
    parser.add_argument("file", type=Path)
    args = parser.parse_args(argv)
    try:
        with args.file.open("r", encoding="utf-8-sig", errors="strict", newline="") as stream:
            report = audit_stream(stream)
    except UnicodeError:
        print("error: input is not valid UTF-8", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"error: cannot read input ({exc.__class__.__name__})", file=sys.stderr)
        return 2
    print(json.dumps(asdict(report), ensure_ascii=False, indent=2))
    return 1 if report.issues else 0

if __name__ == "__main__":
    raise SystemExit(main())
