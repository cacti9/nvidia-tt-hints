# When Blackhole Offload Pays Back

**Trigger:** Deciding whether adding Blackhole P150a cards to an NVIDIA Blackwell rig improves speed or only saves host RAM.

## Rule
- **Check host RAM sufficiency first:** compare total model pack size against `GPU VRAM + usable host RAM`.
- **Exceeds host RAM (NVMe-spilling):** Blackhole wins on speed. Pinning hot experts in P150a GDDR6 (`512 GB/s/card` theoretical) replaces SSD refills (`13.54 GB/s` `O_DIRECT` dual-NVMe) and cuts decode and session time once load amortizes.
- **Fits in VRAM + host RAM:** Blackhole is a **RAM-relief trade**, not a speedup. Blackwell (`1,792 GB/s` theoretical) + DDR5 beats sync USB4/PCIe handoffs across 28+ MoE layers.
- **Track warm decode AND full session time.** Dual Ready overhead vs stock was `+13.8 s` (STQ), `~+22.9 s` (MXFP4), and `81–86 s` vs `10–12 s` (Nano).

## Proof
- **Exceeds 96 GB RAM (`DeepSeek-V4.1-Flash-1214`, `311.1 GiB` STQ):** Matched 8K `2× P150a` lifted decode **`17.75 → 39.58 tok/s` (`2.23×`)**, cut session **`485.8 → 291.8 s`**; separate 262K-cfg stripe hit **`53.34 tok/s`** ([results](../../results/deepseek-v4.1-flash.md)).
- **Fits in 96 GB RAM (`Mistral 5 Nano` 95B, `55.15 GiB`):** Cut READY PSS **`48.3 → 1.94 GiB` (`−96%`)** with `960/960` greedy parity, but lost speed across `B ∈ {1,2,4,8}` (`1,338 → 243 tok/s` @ B=8, spec=4) ([results](../../results/mistral-5-nano.md)).

**Reopen if:** Host RAM is smaller (e.g., 64 GB), GPU VRAM is smaller (e.g., 16 GB), or long-context KV forces experts out of RAM.
