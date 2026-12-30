# Bare-Metal KMD vs. TT-Metalium: Benchmark Fairly

**Trigger:** Choosing between bare-metal Linux KMD + volatile L1 firmware and `tt-metal` (`ttnn.generic_op` + trace replay), or comparing transport timings.

## Rule
- **Match the exact completion boundary before comparing stacks.** Never compare async `enqueue` against synchronous `readback`, or a 10 KiB echo against a padded 32-row transfer or full MoE kernel.
- **Use changing payloads + poisoned receive buffers** and verify outputs outside the timed loop.
- **Practical stack trade-off:**
  - **Bare-metal KMD + volatile L1 (`brisc`):** Low fixed dispatch (`5.16 µs` @ 64 B, `11.53 µs` @ 10 KiB echo), zero Docker/hugepages/daemon, full control over 16×16 GSQ BFP4 and `<1 s` KAT — higher firmware effort per new activation.
  - **`tt-metal` (`ttnn.generic_op` + trace):** Faster prototyping for new models/activations; we did not run a matched `generic_op`/trace timing benchmark against bare-metal KMD.

## Proof
- Separate P150a microbenchmarks (10 warmups + 200 samples/size; **different paths**):
  - Solo KMD/MMIO echo (no compute): **`5.16 µs`** p50 at `64 B` each way, **`11.53 µs`** at `10 KiB`.
  - TT-Metalium blocking mesh interleaved-DRAM write+read (no kernel): **`32.73 µs`** at `10 KiB`, **`238.47 µs`** at `320 KiB` (32 rows).
- Fairness checklist encoded in `checks/test_results.py` (`test_transport_comparison`).

**Reopen if:** `tt-metal` lowers trace-replay round-trip overhead or exposes a lightweight C++ non-Docker runtime.
