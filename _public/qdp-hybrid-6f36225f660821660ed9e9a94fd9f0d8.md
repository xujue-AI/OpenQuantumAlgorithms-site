---
title: "Unfolded prefixes and hybrid QDP"
description: "Exact covariant preparation prefixes followed by consumed-instruction recursion, with every prefix and inverse counted."
---

## Motivation and intuition

An exact pure preparation may fit on a device for the first few recursive
steps, even when expanding every later step would make a long circuit.
Hybrid QDP executes a literal unfolded prefix, then prepares that prefix afresh
for every input of a consumed-instruction suffix. The switch distributes work
between serial preparation depth and simultaneous copies
{cite:p}`qdp_broader_son2025,qdp_broader_son_v2`.

:::{note} Bounded executed implementation
The generator constructs the pure prefix, its inverses, actual projector
predicates and every finite-copy suffix instruction. One- and two-spin
outputs agree with independent covariance and collision references. This does
not establish a universal optimal switch, physical advantage or the general
fast-convergence theorem. Notebook kernels and physical mapping remain separate.
:::

## Fundamental construction and variants

Let $A_k|0^n\rangle=|\psi_k\rangle$ be the literal pure preparation after $k$
levels. The covariance identity gives

$$e^{-it|\psi_k\rangle\langle\psi_k|}
=A_k e^{-it|0^n\rangle\langle0^n|}A_k^\dagger.$$

Chronologically, the memory block applies $A_k^\dagger$, the explicit
all-zero predicate phase, and $A_k$. The compiler restores its clean predicate
scratch. It retains scalar phases; a global phase of a pure preparation is
not silently discarded when checking its full operator.

With $a$ memory calls per level, the prefix gate count obeys
$G_{k+1}=(1+2a)G_k+a(G_{\rm known}+G_{\rm predicate})$ for the constructed
family. The implementation emits exact Toffoli/Fredkin decompositions and
RZ gates directly, without a synthesis or transpilation backend.

The examples include a known-rotation recursion and the simple equal-negative
$\pi/3$ search member. The latter is checked against the exact ideal failure
law $q_{k+1}=q_k^3$ {cite:p}`qdp_broader_grover2005`. It does not implement
the distinct optimal Yoder–Low–Chuang phase family.

## Small circuit and empirical comparison

Choose total depth $L$, switch depth $s$ and $M$ fresh copies per memory call.
Every suffix leaf executes $A_s$ independently. For a matched one-spin rotation
task with $L=2$ and $M=8$, the retained results are:

| Switch $s$ | Source wires | Complete primitive events | State distance from ideal |
|---|---:|---:|---:|
| 0 | 4 | 3,821 | 0.00104417 |
| 1 | 3 | 553 | 0.000522825 |
| 2 | 1 | 80 | about $2.6\times10^{-15}$ |

The exact pure prefix is cheap at this tiny size. The finite comparison does
not imply that a hybrid always improves an application. A two-spin search case
retains its larger state error and unmet conservative bound. All 4,096 CPU
full-bitstring draws and failed/refused cases remain recorded.

Use the [notebook](../../notebooks/qdp_hybrid.ipynb) and
[complete source/data packet](../../assets/generated/qdp-broader/packet.zip).
Literal QASM and hexadecimal-angle words include the actual preparation,
inverse, known gates, scratch, collisions, resets and readouts.

## End-to-end resource analysis

The suffix has $N=L-s$ levels. With $h=aM$, it prepares $(1+h)^N$ copies of
the prefix and consumes $(1+h)^N-1$ instruction registers. Prefix construction
cost is paid at **every** leaf; it is not a one-time classical input.
Observable sampling multiplies the complete source by the number of fresh
trials. The source includes explicit marked-string construction where used.

Sequential workspace reuse and parallel child preparation are separately
generated schedules, with different actual widths and gate-DAG depths.
Their logical schedules omit physical routing and idle storage. At fixed
$L,s,M,a$, angles and output, generated work grows with system size $n$;
predicate scratch and decomposition counts are materialized through 32 system qubits
(95 source wires in the wider hybrid row).
The wider rows are source generation, not dense simulation.

The finite-copy error report includes inherited instruction error. Prefix
angle rounding, synthesis, measurement statistics and physical faults are
separate terms; an ideal-gate suffix bound does not certify them. The notebook
and records expose the target task and parameters rather than only a query count.

### Frozen surface-code baseline

T/T-dagger gates in exact predicate decompositions are counted. Continuous RZ
gates require phase-preserving synthesis with a complete weighted error budget.
Factory supply, code distance, all register lifetimes, resets, classical
feedforward and output sampling must then be priced at the same frozen physical
assumptions. The original logical ledger supplies no numerical physical frontier; the separate study below evaluates conditional candidates. No co-design gain is claimed.
External input transport and calibrated classical/controller latencies are
unmeasured.

```{include} ../../fragments/resources/20261125/qdp-hybrid-original-procedure-fidelity.md
```

```{include} ../../fragments/resources/20261125/qdp-hybrid-surface.md
```

## Verification and reproducibility
Full basis columns check covariance, controlled phases and clean scratch.
Independent matrix recursions check the pure and finite-copy outputs without
using the source generator. Source generation and density simulation have
separate wire/work caps and retain refusals. Numerical tests and saved
consistency checks are distinct from a Lean/Rocq proof or a hardware guarantee.

```bash
PYTHONPATH=src python scripts/generate_qdp_hybrid.py --output /tmp/qdp-hybrid-fresh
PYTHONPATH=src python scripts/generate_qdp_hybrid.py --source-only --n 32 --output /tmp/qdp-hybrid-large
pytest tests/test_qdp_hybrid.py
```

The implementation is original MIT work, using Qiskit 2.6.2 and NumPy 2.5.4
under their respective Apache-2.0 and BSD-3-Clause licenses
{cite:p}`qdp_broader_qiskit,qdp_broader_numpy`. No upstream QDP source is adopted.

```{bibliography}
```
