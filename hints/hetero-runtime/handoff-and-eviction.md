# CUDA-to-Blackhole Handoff: Eviction, Identity, and Clean Teardown

**Trigger:** Integrating a Blackhole peer tier into a CUDA MoE engine when RAM usage stays high, card indices swap across reboots, or merges silently drift.

## Rule
- **Use duplicate-first RAM eviction.** On full miss, prefer evicting RAM copies already pinned in P150a or GPU slots (keeping vacancy priority/fallback), and exclude hot peer IDs from RAM seeding to maximize *unique* resident experts per GiB.
- **Bind cards by `tt_serial`, NEVER `/dev/tenstorrent/N` or PCI BDF.** Replugs/rescans swap node numbers; resolve serial → sysfs major:minor → `fstat` on the opened FD first.
- **Alternate layers across dual cards (`A` even, `B` odd)** instead of splitting one layer across USB4 — avoids same-layer cross-card collectives.
- **Poison output buffers before dispatch, apply route weights once, and verify clean park/idle state on exit.** Zero empty tiles and never silently fall back to CPU on timeouts or non-finite output.

## Proof
- At fixed 40-layer placement (`59.5 GiB` ceiling), duplicate-first eviction lifted 1-card IQ1_M decode **`69.05 → 77.21 tok/s` (`+11.8%`)** and cut refills **`13,903 → 9,881` (`−28.9%`)** — combined **`+34.7%`** decode and **`−56.6%`** refills vs stock (`57.32` / `22,746`).
- After a rescan swapped nodes (`A → /dev/tenstorrent/1`, `B → /dev/tenstorrent/0`), serial binding passed two `61,440 B` input checks and `91` exact sampled reductions.

**Reopen if:** Cards sit on dedicated independent PCIe ×16 links with hardware peer-to-peer DMA.
