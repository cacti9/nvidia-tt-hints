"""Verify internal consistency of published results, links, and supervisor invariants."""
import math
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def certified(out, err, rc, expected):
    """Combined stdout+stderr receipt guard with overlap proof."""
    lines = out.splitlines() + err.splitlines()
    if rc or any('fatal' in s.lower() for s in lines):
        return False
    if sorted(lines) != sorted(['canary A', 'canary B', 'closed A', 'closed B', 'park clean']):
        return False
    spans, peak = expected
    return bool(spans) and len(spans) == peak and max(a for a, _ in spans) < min(b for _, b in spans)


class ResultsAndLinks(unittest.TestCase):
    def test_combined_streams(self):
        out = 'canary A\ncanary B'
        err = 'closed B\nclosed A\npark clean'
        shape = ([(1, 3), (2, 4)], 2)
        self.assertTrue(certified(out, err, 0, shape))
        for stdout, stderr, status in [
            ('', err, 0), (out, err, 1), (out, err.replace('B', 'A'), 0),
            (out, err + '\npark clean', 0), (out, err + '\nfatal', 0),
        ]:
            self.assertFalse(certified(stdout, stderr, status, shape))
        for bad in (([(1, 2), (2, 3)], 2), (shape[0], 1)):
            self.assertFalse(certified(out, err, 0, bad))

    def test_transport_comparison(self):
        def comparable(a, b):
            keys = ('logical', 'physical', 'path', 'work', 'boundary')
            return (a['boundary'] == 'readback' and a['verified'] and b['verified']
                    and all(a[k] == b[k] for k in keys))

        echo = dict(backend='direct', logical=10240, physical=10240, path='DMA echo',
                    work='copy', boundary='readback', verified=True)
        self.assertTrue(comparable(echo, dict(echo, backend='replay')))
        for diff in (
            dict(path='mesh DRAM'), dict(physical=32 * 10240),
            dict(work='resident layer'), dict(boundary='enqueue'), dict(verified=False),
        ):
            self.assertFalse(comparable(echo, dict(echo, **diff)))

    def test_join_order(self):
        def critical(peer, local_start, local):
            return max(peer, local_start + local)

        self.assertEqual(critical(8, 0, 5), 8)
        self.assertEqual(critical(8, 8, 5), 13)
        self.assertEqual(sum(critical(4, 4, d) for d in (2, 3)), 13)

    def test_deepseek_matched_table(self):
        text = (ROOT / 'results' / 'deepseek-v4.1-flash.md').read_text()
        section = text.split('## 2. Peer-vs-Peer')[0]
        rows = [
            [c.strip().strip('`') for c in s.strip('|').split('|')]
            for s in section.splitlines() if s.startswith('| ') and '→' in s
        ]
        self.assertEqual(len(rows), 9)
        controls = {}
        for cohort_label, pack, _setup, warm, ttft, session in rows:
            cohort = re.match(r'^(\d+)', cohort_label).group(1)
            baseline = []
            for col in (warm, ttft, session):
                stock, peer = map(float, col.split('→'))
                self.assertTrue(0 < stock < math.inf and 0 < peer < math.inf)
                baseline.append(stock)
            self.assertEqual(controls.setdefault(cohort, (pack, baseline)), (pack, baseline))
        self.assertEqual(len(controls), 7)

    def test_nano_matched_table(self):
        text = (ROOT / 'results' / 'mistral-5-nano.md').read_text()
        rows = [
            [c.strip().strip('`') for c in s.strip('|').split('|')]
            for s in text.splitlines() if s.startswith('| ') and '→' in s
        ]
        self.assertEqual([(int(r[0]), int(r[1])) for r in rows],
                         [(s, b) for s in (0, 4) for b in (1, 2, 4, 8)])
        self.assertEqual(sum(int(r[1]) * 32 for r in rows), 960)
        total_matched = 0
        for spec, width, decode, wall, pss, load, drafts, parity, cos in rows:
            for col in (decode, wall, pss, load):
                stock, dual = map(float, col.split('→'))
                self.assertTrue(math.isfinite(stock) and math.isfinite(dual) and min(stock, dual) > 0)
                if col == load:
                    self.assertGreater(dual, stock)
                else:
                    self.assertLess(dual, stock)
            for part in drafts.split('→'):
                accepted, offered = map(int, part.split('/'))
                self.assertTrue(0 <= accepted <= offered)
                self.assertEqual(offered > 0, int(spec) == 4)
            got, total = map(int, parity.split('/'))
            self.assertEqual(got, total)
            self.assertEqual(total, int(width) * 32)
            total_matched += got
            self.assertGreater(float(cos), 0.997)
        self.assertEqual(total_matched, 960)

    def test_all_markdown_links_and_card_size(self):
        for md in sorted(ROOT.rglob('*.md')):
            txt = md.read_text()
            for target in re.findall(r'\[[^\]]+\]\(([^)#]+)\)', txt):
                if target.startswith(('http://', 'https://')):
                    continue
                resolved = (md.parent / target).resolve()
                self.assertTrue(resolved.exists(), f'Broken link {target} in {md}')
        cards = sorted((ROOT / 'hints').rglob('*.md'))
        self.assertEqual(len(cards), 15)
        for card in cards:
            words = len(card.read_text().split())
            self.assertLessEqual(words, 260, f'{card.name} too dense: {words} words')


if __name__ == '__main__':
    unittest.main()
