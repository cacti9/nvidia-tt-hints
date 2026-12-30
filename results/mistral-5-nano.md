# Mistral 5 Nano Preview (95B MoE) Results

**Host:** RTX 5090 (32 GiB) + Ryzen 9 9950X + **96 GB DDR5 (91.7 GiB MemTotal)** + 2× Tenstorrent Blackhole P150a (32 GiB GDDR6 each, USB4).  
**Why offload behaves differently here:** Unlike DeepSeek-V4.1-Flash-1214, the `55.15 GiB` MXFP4 pack **fits completely inside 32 GiB VRAM + 96 GB host RAM** (`46.7–48.3 GiB` direct-child READY PSS, zero SSD spill).

**Setup:** Same Basalt `b9761d8d9` base (`SM120`, FP8 KV, 8K context, suffix lookup off): instrumented stock with unchanged model math vs patched dual. Stock uses automatic 5090 + RAM placement. Dual converts all 28 decoder MoE layers (`512` experts/layer, `768 → 4096 → 768` non-gated `max(0, 16·tanh(x/16))²`) to 16×16 GSQ BFP4 across alternating P150a cards (`14 × 512 = 7,168` slots/card = `23.625 GiB/card`), keeping shared experts and the MTP drafter on CUDA.

---

## 1. Matched Concurrency Matrix (Stock 5090+RAM → 5090 + 2× P150a)

Each row runs one stock→dual burst (`B ∈ {1, 2, 4, 8}` overlapping Python code-continuation streams, 90–91 prompt tokens, 32 generated tokens/slot, greedy; throughput excludes load time, first-head cosine measured on slot 0).

| Spec (MTP) | `B` | Aggregate Decode (`tok/s`) | Wall (`tok/s`) | Host READY PSS (`GiB`) | Load (`s`) | Drafts Accepted / Offered | Greedy Parity | First-Head Cosine |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 1 | `232.60 → 107.64` | `71.94 → 54.03` | `46.70 → 1.94` | `11.4 → 81.2` | `0/0 → 0/0` | 32 / 32 | 0.99781 |
| 0 | 2 | `378.93 → 147.47` | `110.63 → 61.18` | `46.69 → 1.94` | `10.3 → 82.9` | `0/0 → 0/0` | 64 / 64 | 0.99783 |
| 0 | 4 | `669.71 → 228.82` | `170.25 → 72.78` | `46.69 → 1.94` | `10.3 → 83.6` | `0/0 → 0/0` | 128 / 128 | 0.99713 |
| 0 | 8 | `1101.72 → 322.16` | `250.15 → 79.20` | `46.69 → 1.94` | `10.3 → 83.9` | `0/0 → 0/0` | 256 / 256 | 0.99791 |
| 4 | 1 | `411.81 → 139.14` | `81.37 → 59.32` | `48.30 → 1.94` | `10.6 → 84.5` | `23/29 → 23/29` | 32 / 32 | 0.99790 |
| 4 | 2 | `653.47 → 194.91` | `102.94 → 68.56` | `48.29 → 1.94` | `11.2 → 85.5` | `46/55 → 47/57` | 64 / 64 | 0.99806 |
| 4 | 4 | `1137.62 → 231.61` | `186.83 → 71.46` | `48.29 → 1.94` | `10.4 → 85.8` | `87/106 → 88/106` | 128 / 128 | 0.99824 |
| 4 | 8 | `1338.36 → 242.58` | `228.42 → 75.53` | `48.29 → 1.94` | `10.8 → 85.2` | `179/220 → 185/227` | 256 / 256 | 0.99805 |

### What these numbers show
- **Exact greedy parity:** All **960 / 960** generated tokens matched (`max |Δ log p| = 0.057 nats`).
- **Host RAM savings:** Freed **44.75–46.36 GiB** of direct-child READY PSS (`−95.8%` to `−96.0%`). On a smaller-RAM host (e.g., 64 GB) unable to keep the pack RAM-resident, this trade-off changes.
- **No speed crossover on 5090 + 96 GB RAM:** Stock kept hot experts in 5090 GDDR7 (`1,792 GB/s` theoretical) and DDR5 RAM, scaling to `1,338 tok/s` at `B = 8, spec = 4`. Dual lost at every `B` because every routed layer synchronized GPU↔host and wide bursts split into multiple sequential firmware waves.
- **MTP slowdown at `B = 8`:** Dual `spec = 4` accepted **81.5% (`185/227`)** of drafts yet dropped `24.7%` (`322.2 → 242.6 tok/s`), consistent with synchronous transfer overhead and four sequential 8-row waves whenever verify hits `T = 32`.

---

## 2. Isolated Silicon Layer Microbenchmark (`768 → 4096 → 768` `cap-ReLU²`)

Measured on both P150a cards (`120` workers, synchronous host clock covering packetize + DMA + device waves + return, synthetic high-reuse fixture with 13 unique experts per 8-row window, median of 11 runs):

| Batch `T` | Card A (`µs/layer`) | Card B (`µs/layer`) | Per-Token (`µs/tok/layer`) |
|---:|---:|---:|---:|
| 1 | 157.65 | 157.99 | 157.8 |
| 2 | 238.73 | 239.18 | 119.5 |
| 4 | 301.87 | 302.60 | 75.6 |
| 8 | 385.87 | 386.43 | **48.3** |
| 16 | 771.75 | 772.99 | 48.3 *(2 waves)* |
| 32 | 1,544.02 | 1,545.10 | 48.3 *(4 waves)* |

**Silicon accuracy gate (both cards):** `61,440 / 61,440` finite lanes each, worst-row `relL2 = 0.00453` (`<= 0.03` gate), peak/RMS `= 0.0205` (`<= 0.15` gate).  
**Lesson:** Even a 3.27× per-token amortization in an isolated high-reuse fixture (`157.8 → 48.3 µs/tok`, mean of card medians / `T`) does **not** guarantee end-to-end speedup once real route diversity, GPU↔host sync fences, and multi-wave `T > 8` splits enter the critical path.
