# Prefill Overlap, USB4 Lane Cuts, and Dual-NVMe Striping

**Trigger:** Long-prompt TTFT regresses after enabling peer prefill, or cold-expert SSD reads bottleneck on one drive.

## Rule
- **Never serialize local GPU/CPU FFN behind a synchronous peer prefill join.** Calling `bh->finish()` before local FFN stalls the whole layer even when outputs are 100% exact. Keep a chunk bypass cutoff (e.g., `> 2,048` rows) until peer and local FFN overlap asynchronously.
- **Keep NVMe drives off shared USB4/PCIe switch lanes.** Sharing lanes with USB4 drops an M.2 drive from `Gen4×4` to `Gen4×2` and makes striping slower than a single drive.
- **Stripe cold odd/even experts across two symmetric `Gen4×4` NVMe drives.** Split at logical expert boundaries *before* 4 KiB direct-I/O alignment, and watch drive temps (`< 80 °C`) — striping halves per-drive thermal load and cuts TTFT.

## Proof
- **Sync prefill tiling regression:** Routing `> 2,048`-row chunks through synchronous peer tiles passed `104/104` exact merges yet worsened `8K` TTFT `17.40 → 20.57 s` and `34K` TTFT **`16.25 → 38.73 s` (`+138%`)**.
- **Striping:** Asymmetric `Gen4×4 + Gen4×2` slowed MXFP4 decode (`18.97 → 14.96 tok/s`). Symmetric `Gen4×4 + Gen4×4` (`13.54 GB/s`) odd-expert striping on STQ 2.25 bpw cut 2K/8K TTFT **`−27% / −18%`**, session `226.2 → 200.4 s`, and eliminated thermal trips.

**Reopen if:** Host engine overlaps peer and local prefill asynchronously, or uses PCIe Gen5×4 NVMe + native PCIe×16 Blackhole links.
