# Offline-First Stop Gates Before Touching Silicon

**Trigger:** Building new Blackhole firmware, weight packers, or CUDA↔BH runtime hooks with coding agents.

## Rule
- **Keep the hardware gate CLOSED until every offline check passes.** Coding agents iterate 10× faster (and cannot wedge a card or disturb live services) when firmware compilation, address bounds, precision gates, and host merge logic are proved completely offline first.
- **Require 4 concrete offline gates before requesting a hardware window:**
  1. **Firmware & ABI unit tests:** L1 interval bounds, stack watermarks, `uint64` channel offsets, malformed packets, and scalar SFPU instruction verification.
  2. **Layer-0 precision gate before full packing:** Test `>= 64` vectors on Layer 0 (`median relL2 <= 10%`, `cosine >= 0.99`) *before* spending 10 minutes and 50 GiB packing all layers.
  3. **Full post-write bank readback + SHA-256 manifest** (never trust write-only completion).
  4. **CPU mock-merge + ASan/UBSan tests** covering every batch width (`B = 1..8`) and failure path.
- **Run independent code-audit subagents** on firmware join barriers and compute paths before live bring-up.

## Proof
- On `Mistral 5 Nano`, running all four offline gates + independent join/compute audits caught stale boot-only stack checks *before* touching silicon — resulting in a **first-try live silicon KAT pass** (`61,440 / 61,440` finite lanes, `relL2 = 0.00453`) and **`960 / 960` exact greedy parity** on the very first dual-card run.

**Reopen if:** Debugging a strictly hardware-only physical link or thermal fault that cannot be modeled offline.
