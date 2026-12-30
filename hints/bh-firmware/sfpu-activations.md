# SFPU Activations: Asymmetric SwiGLU Clamp and Non-Gated cap-ReLU²

**Trigger:** Implementing or debugging Blackhole SFPU activations when numerical parity drifts from PyTorch/CUDA reference outputs.

## Rule
- **SwiGLU clamp is asymmetric — test all four one-sided saturation probes.** Clamping `gate` from above only (`min(g, 10)`) while clamping `up` symmetrically (`clamp(u, -10, 10)`) behaves very differently on negative gates than symmetric clamping. Probe `(-16, 1)`, `(16, 1)`, `(1, 16)`, `(1, -16)` explicitly.
- **Non-gated `cap-ReLU²` (`max(0, 16·tanh(x/16))²`) is NOT a hard clip.** Compute it smoothly via exponential identity:
  ```text
  u = max(0, W1 @ x)
  e = exp(-u / 8)
  h = (16 * (1 - e) / (1 + e))²
  ```
  At `u = 16`, true `cap-ReLU²` is `256·tanh²(1) ≈ 148.5` (`< 0.6 × 256`), whereas a hard clip `min(u, 16)²` wrongly returns `256`.
- **Pad narrow SFPU tails to 64 elements before running SFPU, then ship only valid lanes.** For `32`- or `48`-element local tails across `1..8` rows, round up to a multiple of `64` for vector SFPU execution and strip padding before `W2` exchange.
- **Apply routing weights once after `W2` into FP32** (never multiply on both sides of the bridge).

## Proof
- Offline FP32 SFPU interpreter (ideal reciprocal seed) hit **`0.00031` max absolute error** pre-BF16; on P150a silicon, the compiled firmware achieved **`0.00453` worst-row KAT `relL2`** and **`960 / 960` greedy token parity** on Mistral 5 Nano (`first-head cosine 0.9971–0.9982`).
- Runnable math checks: `checks/test_hardware.py` (`test_asymmetric_swiglu_clamp`, `test_nano_cap_relu_squared`).

**Reopen if:** Target model uses a different activation (e.g., GELU, plain ReLU²) or removes score clamping.
