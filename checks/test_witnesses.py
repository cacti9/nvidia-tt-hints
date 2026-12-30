"""Offline adversarial witnesses for routes, KAT canaries, and calibration gates."""
import unittest
from collections import Counter
from unittest.mock import Mock as Stub

if __package__:
    from .kat_canary import K, Mock, exercise, golden
else:
    if __name__ == '__main__':
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).resolve().parent))
    from kat_canary import K, Mock, exercise, golden


def judge(routes, calls, slots, output):
    """Independent oracle deriving expected work directly from input route masks."""
    jobs = [t for t, row in enumerate(routes) if any(w is not None for w in row)]
    expected = {(t, s): w for t, row in enumerate(routes)
                for s, w in enumerate(row) if w is not None}
    if Counter(calls) != Counter(jobs) or Counter(slots) != Counter(expected.keys()):
        raise ValueError('work mismatch')
    ref = [sum(w * (s + 1) for s, w in enumerate(row) if w is not None) for row in routes]
    if output != ref:
        raise ValueError('weighted output')


class RouteWitnesses(unittest.TestCase):
    routes = [[0.25, 0.5], [None, None], [None, 0.25]]
    calls = [0, 2]
    slots = [(0, 0), (0, 1), (2, 1)]
    fresh = [1.25, 0, 0.5]

    def test_empty_and_reordered(self):
        judge(self.routes, [2, 0], self.slots[::-1], self.fresh)
        judge([[None]], [], [], [0])

    def test_bad_calls(self):
        for calls in ([0], [0, 0], [0, 1, 2], [0, 1]):
            with self.subTest(calls=calls), self.assertRaisesRegex(ValueError, 'work'):
                judge(self.routes, calls, self.slots, self.fresh)

    def test_dropped_or_doubled_slot(self):
        for slots in (self.slots[1:], self.slots * 2, self.slots[:2] + [(0, 1)]):
            with self.subTest(slots=slots), self.assertRaisesRegex(ValueError, 'work'):
                judge(self.routes, self.calls, slots, self.fresh)

    def test_dirty_empty_tile_and_double_weight(self):
        for output in ([1.25, 99, 0.5], [1.25, 0, 0.5 * 0.25]):
            with self.subTest(output=output), self.assertRaisesRegex(ValueError, 'weighted'):
                judge(self.routes, self.calls, self.slots, output)


class CanaryWitnesses(unittest.TestCase):
    def setUp(self):
        self.peer = Mock(golden())
        self.addCleanup(self.assert_parked)

    def assert_parked(self):
        self.assertEqual(self.peer.parks, 1)

    def test_good(self):
        self.peer.read = Stub(wraps=self.peer.read)
        self.assertEqual(exercise(self.peer), 0)
        self.assertEqual(self.peer.calls, 1)
        self.assertEqual(self.peer.read.call_count, 2 * 8 * 2)
        self.assertEqual(len(self.peer.response), K)

    def test_channel_alias(self):
        write = self.peer.write
        self.peer.write = lambda c, words: write(c % 7, words)
        with self.assertRaisesRegex(ValueError, 'mapped channel 0'):
            exercise(self.peer)
        self.assertEqual(self.peer.calls, 0)

    def test_second_pass_noc_only(self):
        read = self.peer.read
        def corrupt(path, c):
            words = read(path, c)
            if path == 'noc' and c == 7 and self.peer.read.call_count == 32:
                return words[:-1] + (words[-1] ^ 1,)
            return words
        self.peer.read = Stub(side_effect=corrupt)
        with self.assertRaisesRegex(ValueError, 'noc channel 7'):
            exercise(self.peer)

    def test_single_lane_drift(self):
        self.peer.response[752] *= 1.05
        with self.assertRaisesRegex(ValueError, 'lane 752'):
            exercise(self.peer)

    def test_nan_lane(self):
        self.peer.response[-1] = float('nan')
        with self.assertRaisesRegex(ValueError, 'lane 5119'):
            exercise(self.peer)

    def test_diffuse_error(self):
        self.peer.response = [v * 1.03 for v in self.peer.response]
        with self.assertRaisesRegex(ValueError, 'L2'):
            exercise(self.peer)

    def test_dma_timeout(self):
        self.peer.dma = Stub(side_effect=TimeoutError)
        with self.assertRaises(TimeoutError):
            exercise(self.peer)

    def test_post_worker_loss(self):
        self.peer.workers = Stub(side_effect=[120, 119])
        with self.assertRaisesRegex(ValueError, 'post-workers'):
            exercise(self.peer)

    def test_missing_park_ack(self):
        park = self.peer.park
        self.peer.park = lambda: park() and None
        with self.assertRaisesRegex(ValueError, 'park'):
            exercise(self.peer)


class CalibrationAndEnvelopeWitnesses(unittest.TestCase):
    def test_prefill_envelope(self):
        self.assertGreater(64 + 512 * 32, 16 * 1024)
        for n, chunks in ((499, [499]), (500, [500]), (501, [500, 1]), (512, [500, 12])):
            actual = [min(500, n - i) for i in range(0, n, 500)]
            self.assertEqual(actual, chunks)
            self.assertTrue(all(64 + count * 32 <= 16 * 1024 for count in actual))

    def test_holdout_veto(self):
        # Summed SSE across early + late strata must improve, not just early-layer mean %.
        base, candidate = (17340.83, 32647.60), (11340.55, 49659.61)
        self.assertLess(candidate[0], 0.90 * base[0])
        self.assertAlmostEqual(100 * (sum(candidate) / sum(base) - 1), 22.03, places=2)
        self.assertGreater(sum(candidate), 0.90 * sum(base))


if __name__ == '__main__':
    unittest.main()
