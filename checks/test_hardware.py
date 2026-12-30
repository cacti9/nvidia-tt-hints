"""Offline firmware arithmetic and geometry invariants for Blackhole hint cards."""
import math
import unittest
from collections import Counter


def checked_address(base, delta, size, end):
    if not (0 <= delta < 2**32 and 0 <= base and size > 0
            and base + delta + size <= end <= 2**32):
        raise ValueError('outside channel')
    return base + delta


def tile_audit(peer_masks, calls):
    expected = Counter(i for i, mask in enumerate(peer_masks) if any(mask))
    return expected == Counter(calls)


def accepted(values, reference, parked):
    if not parked or len(values) != 5120 or len(reference) != 5120:
        return False
    if not all(math.isfinite(x) and math.isfinite(r) and abs(r) > 0.01
               and abs(x - r) <= 0.04 * abs(r)
               for x, r in zip(values, reference)):
        return False
    return math.dist(values, reference) < 0.02 * math.hypot(*reference)


class HardwareInvariants(unittest.TestCase):
    def test_addressing_and_command_cap(self):
        self.assertLessEqual(64 + 32 * 500, 16384)
        self.assertGreater(64 + 32 * 512, 16384)
        stride = 19906560 // 8
        base = 320 << 20
        delta = 1499 * stride
        self.assertGreater(delta, 2**31)
        self.assertEqual(checked_address(base, delta, stride, 4080 << 20), base + delta)
        for bad in (delta - 2**32, (4080 << 20) - base - stride + 1):
            with self.assertRaises(ValueError):
                checked_address(base, bad, stride, 4080 << 20)

    def test_nano_grid_and_ping_pong(self):
        grid = range(120)
        self.assertEqual(sum(t >= 48 for t in grid), 72)
        for ch in range(8):
            workers = grid[ch::8]
            w1 = sum(2 + (t < 16) for t in workers)
            w2 = sum(t < 48 for t in workers)
            self.assertEqual((w1, w2), (32, 6))
            stride = w1 * 6912 + w2 * 36864
            self.assertEqual(stride, 442368)
            last = checked_address(512 << 20, 7167 * stride, stride, 4080 << 20)
            self.assertEqual(last + stride, 3536 << 20)
        self.assertEqual(8 * 4096 * 2, 65536)
        # Dual 64 KiB ping-pong prevents producer i+1 from overwriting consumer i.
        for i in range(79):
            address = lambda j: 0x120000 + (j % 2) * 65536
            self.assertEqual(abs(address(i + 1) - address(i)), 65536)
            self.assertEqual(address(i + 2), address(i))

    def test_nano_cap_relu_squared(self):
        for x in (-1000, -1, 0, 0.1, 1, 8, 16, 32, 1000):
            expected = max(0, 16 * math.tanh(x / 16)) ** 2
            e = math.exp(-max(0, x) / 8)
            self.assertAlmostEqual((16 * (1 - e) / (1 + e)) ** 2, expected)
            if x == 16:
                self.assertLess(expected, 0.6 * 16**2)
        for width in (32, 48):
            for rows in range(1, 9):
                padded = (width * rows + 63) // 64 * 64
                self.assertLessEqual(padded, 384)
                self.assertIn(padded - width * rows, range(64))

    def test_asymmetric_swiglu_clamp(self):
        def swiglu(g, u):
            g = min(g, 10)
            return g * max(-10, min(u, 10)) / (1 + math.exp(-g))
        self.assertLess(abs(swiglu(-16, 1)), 2e-6)
        self.assertGreater(abs(swiglu(-10, 1)), 4e-4)
        self.assertAlmostEqual(swiglu(16, 1), swiglu(10, 1))
        self.assertAlmostEqual(swiglu(1, 16), swiglu(1, 10))
        self.assertAlmostEqual(swiglu(1, -16), swiglu(1, -10))
        self.assertEqual(swiglu(1, -16), -swiglu(1, 16))

    def test_tile_audit(self):
        masks = [[True, False], [False, False], [False, True]]
        self.assertTrue(tile_audit(masks, [0, 2]))
        for calls in ([0], [0, 0], [0, 1, 2]):
            self.assertFalse(tile_audit(masks, calls))

    def test_kat_acceptance(self):
        ref = [1.0] * 5120
        self.assertTrue(accepted(ref, ref, True))
        self.assertFalse(accepted(ref, ref, False))
        for x in (math.nan, math.inf, 1.05):
            self.assertFalse(accepted([x] + ref[1:], ref, True))
        self.assertFalse(accepted([1.0], [1.0], True))
        self.assertFalse(accepted([0.0] * 5120, [0.0] * 5120, True))
        self.assertFalse(accepted([1.03] * 5120, ref, True))


if __name__ == '__main__':
    unittest.main()
