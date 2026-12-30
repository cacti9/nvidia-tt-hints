# BFP4 Quantization and the Late-Layer Calibration Trap

**Trigger:** Converting MoE experts (FP4/MXFP4/BF16) into Blackhole native BFP4 banks and tuning quantization calibration.

## Rule
- **Prefer 16×16 GSQ-calibrated native BFP4 over naive 32×32 `BFP4_B`.** Smaller 16-element shared-exponent blocks cut expert rounding error nearly in half (`~7.6–8.3%` median `relL2` vs `10–14%` on standard 32×32 `BFP4_B`).
- **Decode source formats numerically before requantizing — never byte-shuffle.** When converting release MXFP4 (`E2M1` + per-32 `UE8M0` scales) into native per-16 BFP4 strips, decode to float first, then run GSQ per 16-element block.
- **Always validate calibration on held-out prompts across BOTH early and late layers using summed SSE — never a mean of per-layer percentages.** Single-prompt Hessian feedback can look great on early layers while catastrophically overfitting row-starved late experts.
- **Gate full bank packing behind a fast Layer-0 precision check** (`median relL2 <= 10%`, `cosine >= 0.99`) before spending time/disk packing 47–60 GiB.

## Proof
- **Calibration failure caught offline:** Full-row single-prompt Hessian-GSQ cut SSE **`−34.6%`** on early layers (`0, 10, 19`) but blew up late layers (`20, 30, 39`) by **`+52.1%`** — net **`+22.0%` worse** total SSE! Rejected cleanly before touching silicon (`checks/test_witnesses.py:test_holdout_veto`).
- **Direct MXFP4 → 16×16 GSQ BFP4 pass:** Mistral 5 Nano Layer-0 passed `64/64` synthetic vectors at **`8.31%` median `relL2`** and **`0.9973` cosine**.

**Reopen if:** Multi-domain calibration traces cover late-layer tail experts densely enough to beat baseline GSQ on held-out summed SSE.
