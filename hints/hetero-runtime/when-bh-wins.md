# When Blackhole Offload Pays Back

**Trigger:** Deciding whether adding Blackhole P150a cards to an NVIDIA Blackwell rig improves speed or only saves host RAM.

## Rule
- **Check host RAM sufficiency first:** compare total model pack size against `GPU VRAM + usable host RAM`.
- **Exceeds host RAM (NVMe-spilling):** Blackhole wins big on speed. Pinning hot off-GPU experts in P150a GDDR6 (`512 GB/s/card`) replaces slow SSD refills (`~13.5 GB/s` dual-NVMe) and cuts both decode and full session time.
- **Fits in VRAM + host RAM (fast host):** Blackhole is a **host-RAM relief trade**, not a speedup. A Blackwell GPU (`1,792 GB/s`) + fast DDR5 CPU keeps CUDA graphs intact and beats USB4/PCIe sync across 28+ MoE layers.
- **Track warm decode AND full session time separately.** Dual-card loading adds `35–85 s`; short sessions can lose wall time even when warm decode jumps.

## Proof
- **Exceeds 96 GB RAM (`DeepSeek-V4.1-Flash` 748B, `311 GiB` STQ):** `2× P150a` lifted decode **`17.75 → 39.58 tok/s` (`2.23×`)**, cut session **`485.8 → 291.8 s`**, and reached **`53.34 tok/s`** with dual-NVMe striping ([results](../../results/deepseek-v4.1-flash.md)).
- **Fits in 96 GB RAM (`Mistral 5 Nano` 95B, `55.2 GiB`):** `2× P150a` cut host PSS **`48.3 → 1.94 GiB` (`−96%`)** with `960/960` greedy parity, but lost speed across `B = 1..8` (`1,338 → 243 tok/s` @ B=8) ([results](../../results/mistral-5-nano.md)).

**Reopen if:** Host RAM is smaller (e.g., 64 GB), GPU VRAM is smaller (e.g., 16 GB), or long-context KV forces experts out of RAM.
