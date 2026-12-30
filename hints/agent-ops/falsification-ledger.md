# Falsification Ledger: Kill Dead Ends Cleanly

**Trigger:** An optimization fails in testing and you want future agents neither to repeat it nor to treat it as permanent dogma.

## Rule
- **Retire failed ideas visibly** — never leave dead modes in production launchers or headline tables.
- **Record every rejection in 3 fields:** exact matched measurement, root mechanism, and the `Reopen if` condition that flips it.

## Proof — Four Killed Dead Ends
| Idea | Result | Mechanism | Reopen If |
|---|---|---|---|
| **Single-prompt Hessian-GSQ** | `+22.0%` total SSE (`−34.6%` early, `+52.1%` late) | Late-layer degradation (suspected row-starved overfit) | Multi-domain traces beat baseline on held-out summed SSE |
| **Sync `<= 2,048` peer prefill tiling** | 34K TTFT `16.25 → 38.73 s` (`+138%`) | `bh->finish()` serialized before local FFN | True async peer + local FFN overlap |
| **3-way mixed quant (`MXFP4/BFP4/IQ1_M`)** | `100.3 → 69.3 tok/s`, refills `3,955 → 9,305` (historical 8K) | More refills; no isolated cause or matched quality eval | Matched quality & speed eval beats uniform pack |
| **All-layer P150a on RAM-fit 95B MoE** | `1,338 → 243 tok/s` @ B=8, spec=4 (`−46 GiB` PSS) | Fit in 96 GB RAM; sync transfers + multi-wave verify | Host RAM cannot hold pack (e.g., 64 GB) or wide async waves |

**Reopen if:** Any condition in the rightmost column becomes true on your target rig.
