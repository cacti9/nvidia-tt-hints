# Offline-First Stop Gates Before Touching Silicon

**Trigger:** Building new Blackhole firmware, weight packers, or CUDA↔BH runtime hooks with coding agents.

## Rule
- **Keep the hardware gate CLOSED until every offline check passes.** Coding agents iterate much faster — and cannot wedge a card or disturb live services — when firmware compilation, address bounds, precision gates, and host merge logic are proved completely offline first.
- **Require 4 concrete offline gates before requesting a hardware window:**
  1. **Firmware & ABI unit tests:** L1 interval bounds, stack guard checks, `uint64` channel offsets, malformed packets, and scalar SFPU instruction verification.
  2. **First-routed-layer precision gate before full packing:** Test `64` synthetic vectors on the first routed layer (`median relL2 <= 10%`, `cosine >= 0.99`) *before* packing `47.25 GiB` of Nano banks.
  3. **Full post-write bank readback + SHA-256 manifest** (never trust write-only completion).
  4. **CPU mock-merge (`T = 1..32`) + ASan/UBSan bridge tests** covering `B ∈ {1, 2, 4, 8}` and failure paths.
- **Run independent code-audit subagents** on firmware join barriers and compute paths before live bring-up.

## Proof
- On `Mistral 5 Nano`, running all four offline gates + independent join/compute audits caught stale boot-only stack checks *before* touching silicon — yielding a **first-try live silicon KAT pass** (`61,440 / 61,440` finite lanes/card, `relL2 = 0.00453`) and, after fixing a stdout-parsing abort in the setup pilot, **`960 / 960` exact greedy parity** across all 8 matched pairs.

**Reopen if:** Debugging a strictly hardware-only physical link or thermal fault that cannot be modeled offline.
