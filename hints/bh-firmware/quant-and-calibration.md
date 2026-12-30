# BFP4 Quantization and the Late-Layer Calibration Trap

**Trigger:** Converting MoE experts (FP4/MXFP4/BF16) into Blackhole native BFP4 banks and tuning quantization calibration.

## Rule
- **Use GSQ-calibrated 16×16 native BFP4 over uncalibrated BFP4.** On the same 16×16 strip layout (16-element shared-exponent groups), turning GSQ on cut DeepSeek official-FP4 Layer-0 six-route median `relL2` from **`10.96% → 7.65%` (`−30.2%`)** and lifted cosine `0.9959 → 0.9980`.
- **Decode source formats numerically before requantizing — never byte-shuffle.** When converting release MXFP4 (`E2M1` + per-32 `UE8M0` scales) into native per-16 BFP4 strips, decode to float first, then run GSQ per 16-element block.
- **Always validate calibration on held-out prompts across BOTH early and late layers using summed SSE — never a mean of per-layer percentages.** Single-prompt Hessian feedback can improve early layers while severely hurting late experts.
- **Gate full bank packing behind a fast Layer-0 precision check** (`median relL2 <= 10%`, `cosine >= 0.99`) before spending time/disk packing 47–60 GiB.

## Proof
- **Calibration failure caught before bank build/swap:** After live activation capture on the existing bank, CPU evaluation showed full-row single-prompt Hessian-GSQ cut SSE **`−34.6%`** on early layers (`0, 10, 19`) but blew up late layers (`20, 30, 39`) by **`+52.1%`** — net **`+22.0%` worse** total SSE; rejected before building or swapping a candidate bank (`checks/test_witnesses.py:test_holdout_veto`).
- **Direct MXFP4 → 16×16 GSQ BFP4 pass:** Mistral 5 Nano first routed layer passed `64/64` synthetic vectors at **`8.31%` median `relL2`** and **`0.9973` cosine**.

**Reopen if:** Multi-domain calibration traces cover late-layer tail experts densely enough to beat baseline GSQ on held-out summed SSE.
