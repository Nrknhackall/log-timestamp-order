# Log Timestamp Order

Check the order of ISO 8601 timestamps at the beginning of local log lines. The tool reports only line numbers and codes; it never emits log text. It streams the input and does not modify it. Python 3.11+; standard library only.

## Usage

```powershell
python log_timestamp_order.py .\server.log
python -m unittest discover -s tests -v
```

Recognized prefixes look like `2025-06-01T12:30:45Z` or `2025-06-01T21:30:45+09:00`, followed by whitespace, `|`, or end of line. Lines not starting with an ISO date are ignored (for example, stack-trace continuation lines). Date-shaped but invalid timestamps are reported. The tool flags time reversals and a change in UTC offset. Comparisons use actual instants.

Exit codes: `0` no findings, `1` findings, `2` read/encoding failure.

## License

MIT. See [LICENSE](LICENSE).
