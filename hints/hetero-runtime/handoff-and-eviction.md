# CUDA-to-Blackhole Handoff: Eviction, Identity, and Clean Teardown

**Trigger:** Integrating a Blackhole peer tier into a CUDA MoE engine when RAM usage stays high, card indices swap across reboots, or merges silently drift.

## Rule
- **Use duplicate-first RAM eviction.** Never spend host RAM holding a duplicate copy of an expert already pinned in P150a GDDR6 or GPU primary slots. Evict duplicates first so every tier holds an **exclusive** hot band — this maximizes *unique* resident experts per GiB.
- **Bind cards by hardware serial (`tt_serial`), NEVER by `/dev/tenstorrent/N` or PCI BDF.** USB4 replugs and PCIe rescans freely swap `/dev/tenstorrent/0` and `/dev/tenstorrent/1`; resolve serial → sysfs major:minor → `fstat` on the opened FD before writing a single register.
- **Assign alternating layers to dual cards (`A` even, `B` odd) rather than splitting one layer across USB4.** Keeps per-layer peer traffic contention-free on shared USB4 root ports and avoids cross-card collectives.
- **Poison output buffers before dispatch, apply route weights once, and require an explicit clean park ACK on exit.** Zero-fill empty tiles explicitly and never silently fall back to CPU on a card timeout or non-finite output.

## Proof
- Adding duplicate-first RAM eviction across 40 layers jumped 1-card IQ1_M warm decode **`69.05 → 77.21 tok/s`** and cut logical file refills **`−56.6%`** at the exact same `59.5 GiB` RAM budget.
- After a PCIe rescan flipped Linux nodes (`A → /dev/tenstorrent/1`, `B → /dev/tenstorrent/0`), serial-bound open verified exact A/B parity with zero operator edits.

**Reopen if:** Cards sit on dedicated independent PCIe ×16 links with hardware peer-to-peer DMA.
