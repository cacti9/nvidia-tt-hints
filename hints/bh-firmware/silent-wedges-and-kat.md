# Silent Tensix Wedges and the <1 s Active KAT Canary

**Trigger:** Blackhole emits `NaN`/`±Inf` or hangs mid-run while `tt_heartbeat`, `tt_aiclk`, and PCIe AER counters look completely healthy.

## Rule
- **Never trust passive sysfs (`tt_heartbeat`, `tt_aiclk`, `0` AER) to certify a Blackhole card.** Card B passed passive checks yet returned `714` nonfinite BF16 words (first 8 logged `±Inf`) on a 5-token prompt.
- **Run a `<1 s` active 8-channel Known-Answer Test (KAT) before loading weights:**
  1. Confirm all `120` workers boot.
  2. Write distinct words to **all 8 GDDR channels before reading any back** (catches channel aliasing), then verify via **both** mapped BAR4 and NoC readback (two complementary passes).
  3. Execute one real DMA MoE call (`5,120` lanes) against an analytic golden vector: require `100%` finite outputs, per-lane error `<= 4%`, `relL2 < 0.02`, clean post-DMA error/guard scan, host park marker, and idle/heartbeat checks.
- **Do not auto-reset PCIe.** Stop all openers and require explicit operator authorization plus current serial/bridge verification before any PCI remove/rescan.

## Proof
- On Card B, a 5-token `"hi"` prompt returned `714` nonfinite BF16 words while passive checks showed advancing heartbeat and zero AER (a separate long run timed out); later active A+B KAT certified recovery (`relL2 = 0.00531`).
- Automatic STQ dual startup KAT takes **`0.63–0.64 s`** (`0.66 s` standalone A+B wall; `1.17 s` `--check` wall / `0.59 s` internal); offline logic oracle in `checks/kat_canary.py`.

**Reopen if:** Driver/firmware provides an atomic reset with built-in Tensix DMA self-check.
