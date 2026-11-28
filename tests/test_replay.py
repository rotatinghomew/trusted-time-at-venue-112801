"""核对值班回放的游标与来源记录。"""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from replay import load_feed


class FeedTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def page(self, after, limit):
        result = subprocess.run(
            [sys.executable, str(self.root / 'replay.py'), '--after', str(after), '--limit', str(limit)],
            check=True, text=True, capture_output=True,
        )
        return json.loads(result.stdout)

    def test_pages_preserve_arrival_order(self):
        records = load_feed()
        after = 0
        restored = []
        while after < len(records):
            page = self.page(after, 6)
            self.assertGreater(page['after'], after)
            self.assertEqual(page['remaining'], len(records) - page['after'])
            self.assertEqual([r.pop('cursor') for r in page['records']], list(range(after + 1, page['after'] + 1)))
            restored.extend(page['records'])
            after = page['after']
        self.assertEqual(restored, records)
        self.assertEqual(self.page(after, 6)['records'], [])

    def test_keeps_captured_facts(self):
        events = {event['ref']: event['data'] for event in self.page(0, 100)['records']}
        facts = [('server-b', 'upstreams', ['reference-1']), ('local-clock', 'based_on', ['ta', 'tc']), ('revoke-1', 'bad_interval', [120, 150]), ('late-score', 'observed', [169, 171])]
        for ref, field, value in facts:
            with self.subTest(ref=ref):
                self.assertEqual(events[ref][field], value)

    def test_rejects_invalid_cursor(self):
        result = subprocess.run(
            [sys.executable, str(self.root / 'replay.py'), '--after', '-1'],
            text=True, capture_output=True,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn('游标超出记录范围', result.stderr)
