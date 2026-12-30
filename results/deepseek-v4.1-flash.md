# DeepSeek-V4.1-Flash-1214 Results

**Host:** RTX 5090 (32 GiB) + Ryzen 9 9950X + **96 GB DDR5 (91.7 GiB MemTotal)** + 2× Tenstorrent Blackhole P150a (32 GiB GDDR6 each, USB4) + 2× Gen4 NVMe (both ×4 after slot move).  
**Why offload wins here:** **96 GB host RAM is not enough** to hold any DeepSeek-V4.1-Flash-1214 pack (`224–476 GiB`). Stock runs spill heavily to NVMe SSD (`59.50 GiB` requested RAM ceiling), so pinning hot experts in P150a GDDR6 replaces slow disk refills.

**Workload:** Basalt (SM120), 1 greedy user, DSpark drafting, 8K context (except the 262K striped comparison), 17 requests per start (512-tok warm-up, two 1,536-tok coding completions, 14 review prompts in forward + reverse order). Warm decode pools 6,144 generated tokens; TTFT and full session wall time (including startup + shutdown) are two-start means.

---

## 1. Same-Cohort Matched Runs (Stock 5090+RAM → 5090 + P150a)

Every row compares stock against P150a run in the **same cohort** with the same base pack and workload (Cohort 7 ran across two approval windows). Rows sharing a cohort number (`3a`/`3b`, `4a`/`4b`) share the exact same stock control.

| Cohort | Pack | P150a Setup | Warm Decode (`tok/s` ↑) | 8K TTFT (`s` ↓) | Full Session (`s` ↓) |
|---|---|---|---:|---:|---:|
| 1 | IQ1_M | 1 card, split prefill | `56.54 → 69.95` | `14.43 → 16.78` | `190.55 → 199.61` |
| 2 | IQ1_M | 1 card, prefill cutoff (>2048 bypass) | `57.24 → 69.27` | `14.28 → 14.47` | `186.80 → 196.29` |
| 3a | IQ1_M | 1 card, 40 layers | `57.32 → 69.05` | `14.46 → 14.50` | `186.59 → 200.40` |
| 3b | IQ1_M | 1 card, 40 layers + duplicate-first RAM | `57.32 → 77.21` | `14.46 → 14.75` | `186.59 → 187.18` |
| 4a | IQ1_M | 1 card, cold bank + duplicate-first | `55.68 → 76.43` | `14.25 → 14.58` | `186.30 → 185.65` |
| 4b | IQ1_M | 1 card, hot bank (official FP4 source) | `55.68 → 81.33` | `14.25 → 14.76` | `186.30 → 181.11` |
| 5 | IQ2 | 1 card, hot bank | `33.17 → 48.17` | `15.40 → 15.46` | `250.50 → 237.62` |
| 6 | MXFP4 | 2 cards, hot bank (ranks 55–129) | `9.09 → 17.24` | `41.67 → 40.12` | `788.15 → 499.89` |
| 7 | STQ 2.250 bpw | 2 cards, hot bank (ranks 55–129) | `17.75 → 39.58` | `30.06 → 30.46` | `485.81 → 291.81` |

*Key insight from Cohort 1 → 4b:* Early 1-card runs boosted warm decode (`+24%`) but lost whole-session time due to `+37.4 s` Ready overhead (`~38 s` bank load). Spreading experts across all 40 layers, adding **duplicate-first RAM eviction**, and moving to an exclusive **hot bank** flipped full-session wall time positive across cohorts. On heavier packs, `2× P150a` cut **STQ** warm engine reads **`509.93 → 160.42 GiB` (`−68.5%`)** and session time **`−39.9%` (`−194.0 s`)**, and cut **MXFP4** warm engine reads **`2,093.72 → 986.06 GiB` (`−52.9%`)** and session time **`−36.6%` (`−288.3 s`)**.

---

## 2. Peer-vs-Peer Scaling (1× → 2× P150a & Dual-NVMe Striping)

These runs compare two P150a configurations directly (no contemporaneous stock arm).

| Comparison | Pack & Config | Baseline (`tok/s`) | Scaled (`tok/s`) | Full Session (`s`) | Takeaways |
|---|---|---:|---:|---:|---|
| 1× → 2× P150a (`speed` → `speed2`) | IQ1_M, 59.5 GiB, 8K | 81.33 | **100.31** *(+23.3%)* | `180.10 / 203.18` | Client time fell `105.4 → 85.3 s`, offset by `+42.9 s` Ready on old loader |
| 1× → 2× P150a (`ram` → `ram2`) | IQ1_M, 53.5 GiB, 8K | 74.41 | **92.03** *(+23.7%)* | `191.46 / 209.84` | Saved `5.85 GiB` final PSS vs `59.5 GiB` dual (`57.71` vs `63.56 GiB`) while beating 1-card `59.5 GiB` |
| 1× → 2× P150a (`iq2` → `iq2-dual`) | IQ2, 59.5 GiB, 8K | 47.72 | **63.25** *(+32.5%)* | `232.07 / 240.23` | Client time fell `168.8 → 132.8 s` |
| Unstriped → Dual-NVMe odd-expert stripe (2× P150a) | STQ 2.250 bpw, 262K cfg | 51.36 | **53.34** *(+3.8%)* | `226.23 / 200.36` | Short/2K/8K TTFT `2.71/22.68/21.19 → 1.87/16.52/17.40 s`; ~50/50 system read split (`244/245` & `251/252 GB`) and both runs cleared `<80 °C` guard¹ |

¹ Compared against an earlier-boot unstriped baseline (`16/34/140` vs `14/33/140` placement); a same-boot unstriped control reached `52.38 tok/s` forward before halting at the NVMe `<80 °C` thermal guard.

---

## 3. Quality Spot-Checks (48 Fixed Tasks: 20 Python, 14 Math, 14 API)

| Pack & Setup | Passed / 48 | Notes |
|---|---:|---|
| IQ1_M stock vs 1× P150a cold vs 1× P150a hot | 20 vs 22 vs **25** | Paired tasks; hot bank converted from official FP4 |
| IQ1_M 1× P150a hot vs 2× P150a (`speed2`) | 25 vs 21 | Task-paired vs earlier 1× run; 5 wins, 9 losses (5 hit output cap), 34 ties (`p = 0.424`) |
| IQ2 stock vs 1× P150a hot | **30** vs 23 | 5 of 9 paired losses hit output cap (no 2× IQ2 score) |

*Note:* Neither MXFP4 nor STQ 2.250 bpw has an accepted 48-task answer score (MXFP4 stock completed 48 streams before the NVMe guard prevented dual/grading; STQ ran no answer eval). The `89/89` exact striped STQ checks were sampled peer→host merge reductions, not logits or answers.
