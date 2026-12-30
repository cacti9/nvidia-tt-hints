# The Batching and Speculative Verify Wave Trap

**Trigger:** Expecting high concurrency (`B = 4..8`) or speculative drafting (MTP `spec = 4`) to automatically flip off-card Blackhole MoE into a speed win.

## Rule
- **Never extrapolate high-reuse microbenchmarks to end-to-end speed.** A synthetic fixture reusing 13 experts per 8-row window amortizes well (`158 → 48 µs/tok`), but real batches hit far more unique experts and pay synchronous GPU↔host fences every MoE layer.
- **Check how `B × spec` maps onto firmware wave width (`W_max`).** When `W_max = 8` rows and cards alternate by layer (one card active per layer), a `T = 32` verify burst (`B = 8`, 1 anchor + up to 3 drafts) splits into **four sequential 8-row waves** per layer (`4 × 386 µs ≈ 1.54 ms/layer`).
- **High draft acceptance (`> 80%`) does not guarantee speedup.** When synchronous transfers plus multi-wave off-card verify cost more than the extra accepted tokens save, enabling MTP makes aggregate throughput *worse*.

## Proof
- Isolated `Mistral 5 Nano` P150a layer probe: `T = 1` `158 µs`, `T = 8` `386 µs` (`48.3 µs/tok`), `T = 32` `1,544–1,545 µs` (4 waves).
- End-to-end at **`B = 8`**: Dual `spec = 0` hit **`322.2 tok/s`**, while Dual `spec = 4` accepted **`185 / 227` (`81.5%`)** drafts yet **dropped `24.7%` to `242.6 tok/s`**.

**Reopen if:** Peer execution supports async multi-layer overlap, single-wave `W_max >= 32`, or hot experts stay on CUDA so only cold misses cross the link.
