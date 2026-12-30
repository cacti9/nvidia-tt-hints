# Hardware Safety Gate for Autonomous Agents

**Trigger:** Any task that opens `/dev/tenstorrent/*`, allocates GPU memory, or modifies live serving binaries.

## Rule
- **Require explicit operator authorization for every live hardware window** — and re-arm the gate immediately on release so agents never probe devices uninvited.
- **Isolate secondary GPUs and deployed serving by construction:**
  - Pin the target GPU by **CUDA UUID** so auxiliary GPUs running background services (e.g., ASR or desktop) stay invisible.
  - Build and test R&D binaries inside isolated scratch directories; never mutate production serving trees.
- **Enforce strict preflight/postflight invariants under exclusive file locks:**
  - Disk reserve `>= 60 GiB` free per volume, host RAM floor `>= 12 GiB` (`MemorySwapMax=0`), thermal ceiling `< 80 °C`, and zero kernel faults (AER, Xid, IOMMU/DMAR faults, OOM, Thunderbolt disconnects; ignore benign hotplug info).
  - Run `<1 s` active KAT before loading weights; require normal `QUIT` + explicit park ACK.
- **Fail closed — never auto-reset PCIe or `SIGKILL` an active DMA worker.** Any non-finite output, unconfirmed park, or fault is a terminal stop.

## Proof
- Across 20+ live R&D milestones on a shared workstation (`RTX 5090 + 2× P150a + secondary RTX 4060 Ti running live ASR`), these gates yielded **zero service disruptions**, **zero corrupted banks**, and **zero unrecovered hangs**.

**Reopen if:** Running on an isolated headless CI node with out-of-band BMC power cycling.
