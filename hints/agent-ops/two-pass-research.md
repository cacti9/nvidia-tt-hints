# Two-Pass Research Before Writing Code

**Trigger:** Choosing which model, quantization format, or kernel architecture to port onto heterogeneous hardware next.

## Rule
- **Pass 1 — Broad parallel fan-out (`6–8` independent tracks) → STOP for operator selection.**
  - Split orthogonal questions across separate researchers: candidate models, quantization math, engine support, link/USB4 limits, quality benchmarks, and hardware fit.
  - Require every track to cite exact source revisions, label `measured` vs `published` vs `estimated`, and include **at least one disqualifier** per option.
  - Output a ranked menu — **zero code, zero downloads.**
- **Pass 2 — Deep tensor-level blueprint on the single chosen candidate → STOP for Go/No-Go.**
  - Recompute exact byte ledgers from `config.json` and shard indices, check ABI/command ceilings, verify activation math against actual source files, and define a **1-layer falsifier** before committing to a full port.
- **Keep execution milestones lean (`<= 5` tasks per milestone).** Splitting big phases into small single-responsibility worker slices prevents Lead context bloat and compaction loss.

## Proof
- Two-pass research caught two major surprises before writing a single line of C++:
  1. `512` routed experts overflowed the `16 KiB` prefill command header (`64 + 512 × 32 = 16,448 B`), immediately revealing the `500 + 12` split rule (`checks/test_witnesses.py:test_prefill_envelope`).
  2. Auditing `Qwen3.8-Flash-Next` offline showed `5090 + RAM` already hit `~238 tok/s` solo and `TB4.1 = 9.0`, saving weeks on a low-ROI port and redirecting us straight to `Mistral 5 Nano` (`TB4.1 = 40.8`).

**Reopen if:** Target architecture is already identical in activation, dimensions, and engine hook to a verified baseline.
