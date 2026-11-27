---
title: "Portable verification of continuous quantum search"
description: "Replay the original circuit and physical calculations while recording a fresh numerical diagnostic under the original error allowance."
downloads:
  - file: ../../scripts/verify_continuous_search_instrument_portable.py
    title: "Portable continuous-search verifier"
---

# Replay continuous search

The [continuous-search chapter](../../algorithms/quantum-walks/continuous-search.md)
describes the algorithm, circuit and conditional resource model. Get its original
packet from the chapter's download menu and the complete code layout from the
[verification page](../../verification.md).

From that complete layout, run:

```bash
python -I -B scripts/verify_continuous_search_instrument_portable.py \
  --bundle assets/generated/quantum-walks/continuous-search-instrument-replay \
  --manifest-sha256 bf97d1bfdf14242149f02812ba7e874f4e972e81664cfd2f3d193d9803b70c20
```

The helper authenticates the original packet, raw verifier and twenty source
inputs, then calls the unchanged circuit recount in a fresh interpreter. It
retains the source, QASM, event, synthesis-word and numerical checks, and compares
the two physical calculations with their recorded reports exactly. The recorded
packet and raw verifier remain unchanged.

## A fresh diagnostic under the same bound

The raw verifier also compares a freshly calculated error estimate with the
recorded estimate. The checked Linux run changed only
`guarded_replayed_operator_error_upper_estimate`: from
`0.0007482260565866388` to `0.0007482260563651361`. Every other report field
matched, including its types.

The current helper records both values separately. Both must be finite,
nonnegative and no larger than the original compilation report's bound,
`0.000748226056657288`. All other fields remain exact, including floating-point
words. The original per-word and total error checks still execute; the helper
adds no floating-point tolerance and changes no physical price or failure budget.

The output states whether the diagnostic has identical bits and identifies the
source and packet hashes. A pass covers these fixed computations. Its numerical
estimate remains an estimate; it supplies no new hardware calibration, sampling
certificate, formal proof or historical execution identity. Native synthesis,
notebook execution and publication acceptance remain separate.
