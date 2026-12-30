# Agent Symptom Router

Pick **one** card matching your current task. Keep everything else closed.

### Blackhole Firmware (`hints/bh-firmware/`)
- L1 buffer corruption, missing workers, or stack overflow → [l1-memory-and-grid.md](hints/bh-firmware/l1-memory-and-grid.md)
- Large bank offset bugs, `>500` prefill entries, or `Q=4` splitting → [addressing-and-caps.md](hints/bh-firmware/addressing-and-caps.md)
- SwiGLU clamp drift or non-gated `cap-ReLU²` SFPU errors → [sfpu-activations.md](hints/bh-firmware/sfpu-activations.md)
- BFP4 precision drop or calibration overfitting late layers → [quant-and-calibration.md](hints/bh-firmware/quant-and-calibration.md)
- Heartbeat/AER look healthy but outputs are `NaN`/`Inf` or hung → [silent-wedges-and-kat.md](hints/bh-firmware/silent-wedges-and-kat.md)

### Heterogeneous Runtime (`hints/hetero-runtime/`)
- Deciding whether Blackhole offload will actually speed up a model → [when-bh-wins.md](hints/hetero-runtime/when-bh-wins.md)
- Batched decode or MTP speculative verify running slower on BH → [batching-and-mtp-trap.md](hints/hetero-runtime/batching-and-mtp-trap.md)
- Slow long-prompt TTFT, USB4 contention, or NVMe read bottlenecks → [overlap-and-io.md](hints/hetero-runtime/overlap-and-io.md)
- Comparing bare-metal KMD against TT-Metalium / TTNN dispatch → [kmd-vs-ttnn.md](hints/hetero-runtime/kmd-vs-ttnn.md)
- Host RAM bloat, wrong weighted sums, or swapped card nodes → [handoff-and-eviction.md](hints/hetero-runtime/handoff-and-eviction.md)

### Multi-Agent Hardware R&D (`hints/agent-ops/`)
- Evaluating new models/architectures before writing code → [two-pass-research.md](hints/agent-ops/two-pass-research.md)
- Catching firmware and merge bugs before requesting hardware → [offline-first-gates.md](hints/agent-ops/offline-first-gates.md)
- Verifier passing buggy code or missing dropped/duplicated slots → [adversarial-judges.md](hints/agent-ops/adversarial-judges.md)
- Preparing to touch live GPUs or Blackhole cards safely → [hardware-safety-gate.md](hints/agent-ops/hardware-safety-gate.md)
- Recording dead ends so agents don't repeat or over-generalize them → [falsification-ledger.md](hints/agent-ops/falsification-ledger.md)

### Evidence & Oracles
- Full benchmark tables → [DeepSeek-V4.1-Flash](results/deepseek-v4.1-flash.md) · [Mistral 5 Nano](results/mistral-5-nano.md)
- Run offline checks → `python3 -B -m unittest discover -s checks -v`
