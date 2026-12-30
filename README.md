# NVIDIA + Tenstorrent Blackhole MoE Inference

Measured results, bare-metal Blackhole firmware hints, and multi-agent R&D playbooks for pairing an **NVIDIA Blackwell GPU** with **Tenstorrent Blackhole P150a** cards on a single workstation.

**Test rig:** RTX 5090 (32 GiB) + Ryzen 9 9950X + **96 GB DDR5 (91.7 GiB MemTotal)** + 2× Tenstorrent Blackhole P150a (32 GiB GDDR6 each / 64 GiB total, USB4) + 2× Gen4×4 NVMe.  
**Stack:** Bare-metal Linux KMD + volatile L1 RISC-V firmware (zero `tt-metal`, zero Docker) integrated into Basalt (SM120).  
**P150a weight format (16×16 GSQ-BFP4):** Regardless of the host pack (`IQ1_M`, `STQ 2.25`, `MXFP4`), all experts pinned on P150a run in **native Blackhole 16×16 BFP4** (`4.5 bpw` with shared exponents), GSQ-calibrated (early cold bank decoded `IQ1_M`; later hot and Nano banks used official FP4/MXFP4). Why BFP4: Blackhole's Tensix matrix engine unpacks packed BFP4 in hardware without a separate software expansion pass, GSQ calibration on the 16×16 strip layout cut DeepSeek L0 six-route median `relL2` from `10.96% → 7.65%` (`−30.2%`, `0.9980` cosine; Nano Layer-0 measured `8.31%`, `0.9973` cosine), and it fits `75` hot DeepSeek experts/layer (`55.6 GiB`) or **all 28 Mistral 5 Nano MoE layers** (`47.25 GiB`) cleanly inside dual P150a GDDR6.

> **For coding agents:** Do not load the whole repo. Start at [INDEX.md](INDEX.md) and open only the single card that matches your task.

---

## The Core Finding: Two Regimes

Whether adding Blackhole cards speeds up inference depends on **whether your host RAM can hold the model**:

| Regime | Model (Pack Size) | Fits in 32 GiB VRAM + 96 GB RAM? | What adding 2× P150a actually buys |
|---|---|---|---|
| **NVMe-spilling** | **DeepSeek-V4.1-Flash-1214** (`224–476 GiB`) | **No** — 96 GB RAM is not enough; stock spills to SSD | **Up to 2.23× matched decode** (`17.8 → 39.6 tok/s` 8K STQ; `53.3 tok/s` 262K stripe; `100.3 tok/s` IQ1_M peer cohort) |
| **RAM-resident** | **Mistral 5 Nano** 95B (`55.15 GiB`) | **Yes** — fits completely in VRAM + RAM (`46.7–48.3 GiB` READY PSS) | **−96% host READY PSS** (`48.3 → 1.94 GiB`, `960/960` greedy match), **not** higher speed (`1,338 → 243 tok/s` @ B=8, spec=4) |

---

## Headline Results

### 1. DeepSeek-V4.1-Flash-1214 (MoE) — Host RAM Is Not Enough (SSD-Spilling)

Warm decode throughput (`tok/s`, 17-request coding workload, greedy, DSpark drafting, `59.5 GiB` RAM ceiling):

| Quant Pack | Pack Size | Stock 5090 + 96 GB RAM | + 1× P150a | + 2× P150a | + 2× P150a + Dual-NVMe Stripe |
|---|---:|---:|---:|---:|---:|
| **IQ1_M** | 224.5 GiB | 55.68 | 81.33 *(1.46×)* | **100.31** *(+23.3% vs 1×)*¹ | — |
| **IQ2 (`UD-IQ2_XXS-IQ4NL`)** | 265.86 GiB | 33.17 | 48.17 *(1.45×)* | **63.25** *(+32.5% vs 47.72)*¹ | — |
| **STQ 2.250 bpw** | 311.1 GiB | 17.75 | — | **39.58** *(2.23×, 8K)* | **53.34** *(262K cfg)*² |
| **MXFP4** | 475.7 GiB | 9.09 | — | **17.24** *(1.90×, 8K)* | — |

*Notes:* Full details, TTFT, session wall times, and quality panels are in [results/deepseek-v4.1-flash.md](results/deepseek-v4.1-flash.md).  
¹ Interleaved `1× → 2× P150a` peer-vs-peer runs (`81.33 → 100.31` and `47.72 → 63.25`); not paired with a same-cohort stock run.  
² Dual-NVMe odd-expert striping at 262K configured context vs earlier-boot unstriped `2× P150a` (`51.36 → 53.34 tok/s`, session `226.2 → 200.4 s`, 2K/8K TTFT `−27% / −18%`; placement differed `16/34/140` vs `14/33/140`).

### 2. Mistral 5 Nano Preview (95B MoE) — Fits in 96 GB Host RAM

Custom bare-metal Blackhole `cap-ReLU²` (`max(0, 16·tanh(x/16))²`) volatile L1 firmware hosting all 28 decoder MoE layers across `2× P150a` (`23.625 GiB/card`), matched against instrumented stock (same `b9761d8d9` base, unchanged model math; `5090 + 96 GB RAM`) across overlapping concurrent bursts (`B ∈ {1, 2, 4, 8}`, `spec = 0` and `spec = 4` MTP; `B = 2` rows omitted here, full 8-pair table in [results/mistral-5-nano.md](results/mistral-5-nano.md)):

| Spec (MTP) | Concurrent `B` | Stock 5090+RAM (`tok/s`) | 1× 5090 + 2× P150a (`tok/s`) | Host READY PSS (`GiB`) | Greedy Parity |
|---:|---:|---:|---:|---:|---:|
| Off (`0`) | 1 | 232.60 | 107.64 | `46.70 → 1.94` *(−44.8 GiB)* | 32 / 32 |
| Off (`0`) | 4 | 669.71 | 228.82 | `46.69 → 1.94` *(−44.8 GiB)* | 128 / 128 |
| Off (`0`) | 8 | 1,101.72 | **322.16** | `46.69 → 1.94` *(−44.8 GiB)* | 256 / 256 |
| On (`4`) | 1 | 411.81 | 139.14 | `48.30 → 1.94` *(−46.4 GiB)* | 32 / 32 |
| On (`4`) | 4 | 1,137.62 | 231.61 | `48.29 → 1.94` *(−46.4 GiB)* | 128 / 128 |
| On (`4`) | 8 | **1,338.36** | 242.58 | `48.29 → 1.94` *(−46.4 GiB)* | 256 / 256 |

Two key takeaways from [results/mistral-5-nano.md](results/mistral-5-nano.md):
- **All 960/960 greedy tokens matched** across all 8 pairs (`first-head cosine 0.9971–0.9982`), confirming the custom non-SwiGLU bare-metal Blackhole kernel matches greedy output on this workload.
- **High draft acceptance can still slow you down:** At `B = 8`, dual `spec = 4` accepted **81.5% (`185/227`)** of MTP drafts yet ran *24.7% slower* than dual `spec = 0` (`242.6` vs `322.2 tok/s`), consistent with synchronous transfer overhead and four sequential 8-row off-card waves when verify bursts hit `T = 32`.

---

## Repository Map

- **[INDEX.md](INDEX.md)** — Fast symptom-to-card router for coding agents (one concept per card).
- **`hints/bh-firmware/`** — Bare-metal Blackhole L1 memory, grid joins, `>2 GiB` addressing, SFPU activations, GSQ BFP4 quantization, and `<1 s` active KAT canaries.
- **`hints/hetero-runtime/`** — When offload pays back, batching/MTP wave traps, prefill overlap & dual-NVMe striping, KMD vs TT-Metalium timing, and CUDA↔BH handoff.
- **`hints/agent-ops/`** — What worked directing multi-agent hardware R&D (two-pass research, offline-first gates, adversarial judges, hardware safety gates, falsification ledgers).
- **`results/`** — Full self-contained benchmark tables for [DeepSeek-V4.1-Flash](results/deepseek-v4.1-flash.md) and [Mistral 5 Nano](results/mistral-5-nano.md).
- **`checks/`** — Zero-dependency Python verification oracles (`python3 -B -m unittest discover -s checks -v`).
- **Full lab archive:** Firmware patches, build scripts, phase-by-phase logs, and raw experiments live in **[cacti9/004-hetero-moe](https://github.com/cacti9/004-hetero-moe)**.

---

## Credits

- **[yunsooJ / DeepSeek-V4.1-Flash-1214-GSQ-RCO-QB2](https://huggingface.co/yunsooJ/DeepSeek-V4.1-Flash-1214-GSQ-RCO-QB2)** (`bh-gsq-tp4`) & **Tenstorrent** (`tt-lab`, Apache-2.0) — Foundation for the bare-metal Blackhole Linux KMD + volatile L1 RISC-V firmware and 16×16 BFP4 quantization path.
- **[jesdga95/basalt](https://github.com/jesdga95/basalt)** (Jesús Gulfo, MIT) — Host CUDA SM120 inference engine and model packs (`Mistral-5-Nano-Basalt`, DeepSeek-V4.1-Flash) used for all RTX 5090 baselines and peer hooks.
- **[SunandBean/heterogeneous-inference](https://github.com/SunandBean/heterogeneous-inference)** (MIT) — Independent NVIDIA + Blackhole MoE work consulted for architectural comparison (`ttnn.generic_op` + trace replay, multi-token batching, and Mistral 5 Nano activation reference).
- **AI research & coding agents** (Antigravity, Pi / Gemini, Codex) — Used under operator direction (`cacti9`) to draft, audit, and verify firmware patches, benchmark harnesses, and documentation.
- **Upstream models & toolchains** — DeepSeek (`DeepSeek-V4.1-Flash`), Mistral AI & NVIDIA (`NemoChonk-Nano-95B-A7B-Preview`), ISTA-DASLab (`GSQ-RCO`), and Tenstorrent KMD/SFPI.

## License

Licensed under the **[Apache License 2.0](LICENSE)** (`Copyright 2026 cacti9`, see [NOTICE](NOTICE) for required attribution and upstream notices). External software and model weights retain their own licenses.

