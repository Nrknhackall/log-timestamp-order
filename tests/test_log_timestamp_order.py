import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from log_timestamp_order import audit_stream, audit_file
import io

ROOT = Path(__file__).resolve().parents[1]

class TimestampAuditTests(unittest.TestCase):
    def test_monotonic_utc_timestamps(self):
        r = audit_stream(io.StringIO('2025-01-01T00:00:00Z start\n2025-01-01T00:00:01Z next\n'))
        self.assertEqual((r.timestamped, r.issues), (2, []))

    def test_time_reversal_detected(self):
        r = audit_stream(io.StringIO('2025-01-01T00:00:10Z A\n2025-01-01T00:00:09Z B\n'))
        self.assertEqual([(x.line, x.code) for x in r.issues], [(2, 'time_reversal')])

    def test_equal_timestamp_allowed(self):
        r = audit_stream(io.StringIO('2025-01-01T00:00:00Z A\n2025-01-01T00:00:00Z B\n'))
        self.assertEqual(r.issues, [])

    def test_offsets_compared_as_instants(self):
        r = audit_stream(io.StringIO('2025-01-01T09:00:00+09:00 A\n2024-12-31T23:59:59Z B\n'))
        self.assertEqual([x.code for x in r.issues], ['mixed_timezone', 'time_reversal'])

    def test_malformed_timestamp_candidate(self):
        r = audit_stream(io.StringIO('2025-99-88T00:00:00Z suspicious-content\n'))
        self.assertEqual(r.issues[0].code, 'invalid_timestamp')

    def test_non_timestamp_continuation_lines_ignored(self):
        r = audit_stream(io.StringIO('stack trace text\n2025-01-01T00:00:00Z ok\n'))
        self.assertEqual((r.ignored, r.timestamped, r.issues), (1, 1, []))

    def test_diagnostic_never_contains_log_content(self):
        r = audit_stream(io.StringIO('2025-01-01T00:00:02Z SECRET-LOG\n2025-01-01T00:00:01Z TOKEN-VALUE\n'))
        output = json.dumps(r.__dict__, default=lambda x: x.__dict__)
        self.assertNotIn('SECRET-LOG', output)
        self.assertNotIn('TOKEN-VALUE', output)

    def test_file_is_read_only_and_bom_supported(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'app.log'; data = b'\xef\xbb\xbf2025-01-01T00:00:00Z ok\n'
            p.write_bytes(data); self.assertEqual(audit_file(p).issues, []); self.assertEqual(p.read_bytes(), data)

    def test_cli_exit_codes_and_content_privacy(self):
        with tempfile.TemporaryDirectory() as td:
            good = Path(td) / 'good.log'; bad = Path(td) / 'bad.log'
            good.write_text('2025-01-01T00:00:00Z safe\n', encoding='utf-8')
            bad.write_text('2025-01-01T00:00:01Z PRIVATE\n2025-01-01T00:00:00Z PRIVATE-2\n', encoding='utf-8')
            g = subprocess.run([sys.executable, str(ROOT / 'log_timestamp_order.py'), str(good)], capture_output=True, text=True, errors='replace')
            b = subprocess.run([sys.executable, str(ROOT / 'log_timestamp_order.py'), str(bad)], capture_output=True, text=True, errors='replace')
            self.assertEqual((g.returncode, b.returncode), (0, 1))
            self.assertNotIn('PRIVATE', b.stdout)

if __name__ == '__main__':
    unittest.main()
