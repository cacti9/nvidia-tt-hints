# Bare-Metal KMD vs. TT-Metalium: Benchmark Fairly

**Trigger:** Choosing between bare-metal Linux KMD + volatile L1 firmware and `tt-metal` (`ttnn.generic_op` + trace replay), or comparing transport timings.

## Rule
- **Match the exact completion boundary before comparing two stacks.** Never compare an async `enqueue` against a synchronous `readback`, or a compact 10 KiB transport echo against a padded 32-row tensor transfer or a full MoE kernel.
- **Use changing payloads + poisoned receive buffers** and verify every output byte outside the timed loop so cached/zeroed buffers cannot fake fast round trips.
- **Know the real trade-off between the two Blackhole stacks:**
  - **Bare-metal KMD + volatile L1 (`brisc`):** Minimal fixed dispatch (`~5–11 µs` KMD echo), runs directly without Docker, hugepages, or a polling daemon, and gives full control over 16×16 GSQ BFP4 and `<1 s` KAT — higher upfront firmware effort per new activation.
  - **`tt-metal` (`ttnn.generic_op` + trace replay):** Fast prototyping across new models/activations (small C++ kernel + Python trace wrapper), but pays higher fixed runtime/IPC latency and requires Docker + `tt-metal` image pinning.

## Proof
- On P150a (10 warmups + 200 samples, `10 KiB` each way = one 5,120-wide BF16 row):
  - Direct KMD/MMIO echo (copy + doorbell + DMA completion, no expert compute): **`5.16–11.53 µs`**.
  - TT-Metalium blocking mesh write + read of interleaved DRAM (locked host buffers, no expert kernel): **`32.73 µs`** median compact, **`238.47 µs`** when padded to 32 rows.
- Fairness checklist encoded in `checks/test_results.py` (`test_transport_comparison`).

**Reopen if:** `tt-metal` lowers trace-replay round-trip overhead or exposes a lightweight C++ non-Docker runtime.
