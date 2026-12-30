"""Offline 8-channel Blackhole active KAT protocol model (no hardware access).
Run: python3 -IB checks/kat_canary.py
"""
import math
import struct

K, H = 5120, 576
MASK = (1 << 32) - 1


def bf16(x):
    bits, = struct.unpack('>I', struct.pack('>f', x))
    rounded = (bits + 32767 + ((bits >> 16) & 1)) & 0xffff0000
    return struct.unpack('>f', struct.pack('>I', rounded))[0]


def golden():
    """Analytic sparse SwiGLU golden reference for KAT verification."""
    def coefficient(i):
        z = (0x9e3779b9 * (i + 1)) & MASK
        z ^= z >> 16
        return (-1 if z & 1 else 1) * (0.5 if z & 2 else 1.0)

    def project(x, rows):
        return [coefficient(i) * x[(193 * i + 17) % len(x)] for i in range(rows)]

    gu = project([coefficient(i + 8731) for i in range(K)], 2 * H)
    hidden = [bf16(g / (1 + math.exp(-g)) * u) for g, u in zip(gu[:H], gu[H:])]
    return project(hidden, K)


def compare(y, ref):
    if len(y) != K or len(ref) != K:
        raise ValueError('width')
    error = norm = 0.0
    for i, (v, r) in enumerate(zip(y, ref)):
        if not (math.isfinite(v) and math.isfinite(r) and abs(r) > 0.01
                and abs(v - r) <= 0.04 * abs(r)):
            raise ValueError(f'lane {i}')
        error += (v - r) ** 2
        norm += r * r
    relative = math.sqrt(error / norm)
    if not relative < 0.02:
        raise ValueError('relative L2')
    return relative


class Mock:
    """In-memory mock peer supplying scripted DMA responses for offline testing."""
    def __init__(self, response):
        self.response = response
        self.memory = {}
        self.parks = self.calls = 0

    def workers(self):
        return 120

    def write(self, channel, words):
        self.memory[channel] = tuple(words)

    def drain(self):
        pass

    def read(self, path, channel):
        return self.memory[channel]

    def dma(self):
        self.calls += 1
        return self.response

    def park(self):
        self.parks += 1
        return True


def exercise(peer):
    """Run full 8-channel write-all-then-readback + 5,120-lane DMA KAT + clean park."""
    ref = golden()
    try:
        if peer.workers() != 120:
            raise ValueError('grid')
        for mask in (0, MASK):
            expected = {}
            for c in range(8):
                expected[c] = tuple(
                    mask ^ 0xd43769a1 ^ ((0x9e3779b9 * (1 + 16 * c + i)) & MASK)
                    for i in range(16)
                )
                peer.write(c, expected[c])
            # Write ALL channels before reading back: per-channel loopback misses aliasing.
            peer.drain()
            for c in range(8):
                for path in ('mapped', 'noc'):
                    if peer.read(path, c) != expected[c]:
                        raise ValueError(f'{path} channel {c}')
        y = peer.dma()
        if peer.workers() != 120:
            raise ValueError('post-workers')
        result = compare(y, ref)
    finally:
        if peer.park() is not True:
            raise ValueError('park not certified')
    return result


if __name__ == '__main__':
    print('Offline mock KAT passed; relative L2:', exercise(Mock(golden())))
