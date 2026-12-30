# Prefill Overlap, USB4 Lane Cuts, and Dual-NVMe Striping

**Trigger:** Long-prompt TTFT regresses after enabling peer prefill, or cold-expert SSD reads bottleneck on one drive.

## Rule
- **Never serialize local FFN behind a sync peer prefill join.** Calling `bh->finish()` before local FFN stalls the layer even with exact outputs; keep a bypass cutoff (e.g., `> 2,048` rows) until peer and local FFN overlap asynchronously.
- **Keep NVMe drives at symmetric `Gen4×4`.** Mixing `Gen4×4` with a `Gen4×2` slot slowed warm decode below one `Gen4×4` drive.
- **Stripe cold odd/even experts across two `Gen4×4` drives.** Split at logical expert boundaries before 4 KiB direct-I/O alignment and guard temps (`< 80 °C`).

## Proof
- **Sync prefill tiling:** Routing `> 2,048` rows through sync peer tiles passed `104/104` sampled reductions yet slowed `8K` TTFT `17.40 → 20.57 s` (historical) and same-boot `34K` TTFT **`16.25 → 38.73 s` (`+138%`)**.
- **Striping:** Asymmetric `×4 + ×2` slowed historical MXFP4 decode (`18.97 → 14.96 tok/s`, better TTFT). Symmetric `×4 + ×4` (`13.54 GB/s` `O_DIRECT`) on STQ 2.25 split read bytes `~50/50` (`244/245`, `251/252 GB`), cleared `< 80 °C` (same-boot unstriped tripped it), and vs an earlier-boot baseline (`16/34/140` vs `14/33/140`) cut 2K/8K TTFT **`−27% / −18%`** and session `226.2 → 200.4 s`.

**Reopen if:** Host engine overlaps peer and local prefill asynchronously, or uses PCIe Gen5×4 NVMe + native PCIe×16 Blackhole links.
