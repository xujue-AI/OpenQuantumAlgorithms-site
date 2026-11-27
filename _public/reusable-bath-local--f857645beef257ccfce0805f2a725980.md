---
title: "A reusable bath for local spin chains"
description: "Same-H full-XX evolution, full-state checks at one and two spins, real source loops through 64 spins and conditional resource budgets."
---

:::{note} Completed bounded procedure, 23 November 2026

Fresh circuits implement forward system–bath evolution for the earlier
diagonal chain Hamiltonian. The selected pulse/frequency law gives averaged
thermal-state distances **0.003758** at one spin and **0.003055** at two spins.
Directed ideal state bounds are below **0.005** in both cases. Full reduced
states, ground-state results and fixed-schedule outputs are retained.
Fourteen genuine primitive-loop programs extend through 64 spins; accuracy
checks stop at two spins.

The earlier four-round study (archived in Git history)
retains its large biases. The [original one-spin pulse](reusable-bath.md)
has separate parameters and results.
:::

## The same-H chain procedure

Use one reusable bath E and the open-chain Hamiltonian

$$
H_n=\frac12\sum_{j=0}^{n-1}\left(1+\frac{j\bmod3}{8}\right)Z_j
+\frac18\sum_{j=0}^{n-2}Z_jZ_{j+1}.
$$

This is the earlier study's Hamiltonian. Each round chooses a site $a$
uniformly and evolves

$$
H_{n,a,\omega}(t)=H_n-\omega Z_E/2+0.08f(t)X_aX_E,
\quad f(t)=e^{-(t-12)^2/18},\quad 0\le t\le24.
$$

The new pulse has $\sigma=3$, duration 24 and $L=384$ midpoint Strang steps,
with $\Delta t=1/16$. The frequency rule is **GL17 on each of $[0,1]$ and
$[1,2]$**, yielding 34 nodes for the uniform law on $[0,2]$. It is not one
GL34 rule. Ground mode uses bath $|0\rangle$; thermal mode at $\beta=1$
samples a bit with $p_1(\omega)=1/(1+e^\omega)$. Exact 53-bit CDF and
bath-cell probabilities are retained in the finite-source analysis.

Initialize every wire to zero. Each round uses fresh site/frequency/bath
choices and ends with bath discard/reset. The desired state is
$\Phi_n^K(|0\cdots0\rangle\langle0\cdots0|)$, with no accepted branch.
A recorded fixed schedule gives a conditional state. Ding and colleagues'
reusable-bath analysis supplies external algorithmic context
{cite:p}`frontier_thermal_bath_2026`; its general conditions do not certify
every finite pulse and round count below.

## Genuine gates and independent reductions

Both free Strang halves contain all system Z fields, all nearest-neighbor
ZZ terms and the bath Z field. Each ZZ uses CX–RZ–CX. The central full XX
interaction uses H–CX–RZ–CX–H on the selected system/bath pair. Every step has

$$N_{RZ}=4n+1,\quad N_{CX}=4n-2,\quad N_H=4,\quad I_{\rm step}=8n+3.$$

Unselected system bits are conserved during a round. An independent parity
reference uses neighbor-dependent gaps. Diagonal initial/bath states remain
system-diagonal after discard, so full-state trace distance is total variation.
This reduction is specific to this Hamiltonian/input class; it does not
replace the source by a state loader.

The fresh checker constructed **102 compact QASM2 SDK Operators**, visiting
**639,744 primitives**, and compared **2,448 matrix-unit branch pairs**.
It applied **640 cached round/reset pairs** to check complete reduced outputs
and fixed schedules. Caching is classical backend work; every source gate is
still charged. No full 1.8-million-gate trajectory or large density state was
allocated. Five directed gap jobs and the selector used **3,998,818 interval
operations** to bound the finite choice law and repeated transition map.

Independent full-Hamiltonian/density checks retain pulse chronology, bath
mixtures and resets. The combined bath suite passed **78 fresh tests**, and
the bounded producer exited 0. SDK order is explicitly converted to the
mathematical **q0-first/MSB** basis used by the state arrays below.

## Full-state results

Targets are $e^{-H_n}/\operatorname{Tr}(e^{-H_n})$ or the independently
computed ground projector. Selected counts are $K=64$ for $n=1$ and
$K=256$ for $n=2$.

| Case | Averaged raw half trace difference | Directed ideal state upper bound | Fixed-schedule raw half trace difference |
|---|---:|---:|---:|
| $n=1$, ground | 0.0018217481 | 0.0018217598 | 0.0007462144 |
| $n=1$, thermal | 0.0037576369 | 0.0042502675 | 0.1303617938 |
| $n=2$, ground | 0.0007118601 | 0.0007118664 | 0.0001002818 |
| $n=2$, thermal | 0.0030548611 | 0.0030687039 | 0.1752648121 |

```{figure} ../../assets/generated/simulation/completion-figures-20261123/bath-full-state-comparisons.svg
:name: simulation-bath-full-state-comparisons
:alt: Full-state bath errors showing fresh-choice averages and separately labeled fixed-schedule outputs for the original pulse and same-H chain.

Original figure from fresh full-state records. The original one-spin and
same-H pulse settings are separate. Thermal fixed schedules retain large
errors; fresh-choice averages are the mixed-state algorithm outputs.
```

The [summary](../../assets/generated/simulation/reusable-bath-same-h-resumed-20261123/summary.json)
contains every full $\rho$, target $\rho$, raw trace and exact rational upper
bound. The [validation](../../assets/generated/simulation/reusable-bath-same-h-resumed-20261123/validation.json)
records actual matrix checks; the
[certificate](../../assets/generated/simulation/reusable-bath-same-h-resumed-20261123/certificate.json)
records the ideal diagonal-state argument. Raw states/probabilities are not
renormalized. Repeating a fixed thermal schedule would not implement the
fresh-choice average or its later sampling contract.

Ideal source bounds, binary64/SDK diagnostics and physical implementation
errors have separate scopes. Native synthesis, physical faults and a uniform
continuum/mixing theorem need additional premises. No accuracy at $n=64$ is
inferred from these small checks.

## Scalable source generation and complete costs

The [source](../../src/openquantum/simulation/reusable_bath_same_h_source.py)
admits the fixed protocol, checks schedules and emits actual primitive OpenQASM3
loops over coefficient/site/frequency/bath arrays. Fourteen programs cover
$n=1,2,4,8,16,32,64$ in both modes. A compact loop stores repeated work;
the ledger expands every iteration.

Source guards include $n\le64$, $K\le65{,}536$, at most 20 billion expanded
instructions and an 8 MiB file cap. Flat emission has its own 600,000-instruction
cap. These constraints intersect. Reference computations stop at small n.

For $x$ bath-one choices, a complete preparation has

$$I=(8n+3)LK+2n+K+1+x.$$

It includes $(4n+1)LK$ RZ, $(4n-2)LK$ CX, $4LK$ H, $x$ X,
$n+K+1$ resets and $n$ final measurements. Space is $n+1$ quantum wires,
$n$ output bits and classical coefficient/schedule storage. Draws,
coefficient generation and controller time are not quantum primitives.

| Preparation | Rounds | Ground instructions | Thermal maximum |
|---|---:|---:|---:|
| $n=1$ | 64 | 270,403 | 270,467 |
| $n=2$ | 256 | 1,868,037 | 1,868,293 |
| $n=64$, generation only | 256 | 50,626,945 | 50,627,201 |

The [export ledger](../../assets/generated/simulation/reusable-bath-same-h-resumed-20261123/exports.json)
and [64-spin thermal source](../../assets/generated/simulation/reusable-bath-same-h-resumed-20261123/sources/n64-thermal-source-only.qasm3)
show actual emission. Larger outputs are source generation, not state
simulation or a mixing result. Ideal evolution duration is $24K$ and does
not determine physical wall time.

For simultaneous site-Z means across both modes at one size, reserve
sampling radius 0.02, synthesis mean bias 0.01, sampling failure 0.04 and
whole-population hardware-event failure 0.01. Algorithm bias comes from the
directed ideal bound. Conditional error is below **0.038501** at $n=1$ and
**0.036138** at $n=2$, with failure at most 0.05.

| Population at one size | Preparations per mode | Total preparations | Conservative instructions | Total site readouts |
|---|---:|---:|---:|---:|
| $n=1$, both modes | 23,026 | 46,052 | 12,455,546,284 | 46,052 |
| $n=2$, both modes | 26,492 | 52,984 | 98,989,636,312 | 105,968 |

The ledger conservatively charges worst fresh thermal $x=K$ to every
preparation, including ground mode. It does not multiply one schedule's X
count over new random trials. This confidence contract covers both modes/all
sites at **one size**, not all sizes jointly. No projected shots were sampled.

The [resource contracts](../../assets/generated/simulation/reusable-bath-same-h-resumed-20261123/resource_contracts.json)
require per-rotation operator allowances $1/24{,}576{,}000$ at $n=1$ and
$1/176{,}947{,}200$ at $n=2$, with per-preparation hardware-event probabilities
$1/4{,}605{,}200$ and $1/5{,}298{,}400$. Actual synthesis witnesses and hardware
must satisfy those premises. Routing, idle/reset/readout duration, controller
latency, code distance, factories, physical qubits and runtime remain unpriced.

```{include} ../../fragments/resources/same-h-bath.md
```

## Execute and inspect

The [current five-cell notebook](../../notebooks/current/simulation_reusable_bath_same_h.ipynb)
authenticates pins, executes a tiny bath/reset circuit, compares an independent
reduced density state and reads the full-state endpoints. It constructs a
growing-size source within guards. It reads the exact recorded binary64
protocol words and finite53 scheduling cells, so the selected source law is
portable across platform math libraries. All five current cells passed in a
fresh Python 3.12 kernel, which exited after the bounded checks.
Reconstructing the words with `make_protocol()` uses platform `cos`/`exp` and
can fail the exact word pin on another machine.

{download}`Download the current recorded-word notebook <../../notebooks/current/simulation_reusable_bath_same_h.ipynb>`

The notebook's authenticated ideal-only certificate displays 29,958 samples
per mode at $n=1$ and 33,424 at $n=2$, with joint sampling failure 0.01 per
size. Those premises differ from the newer 23,026/26,492-per-mode contracts
above, which use sampling failure 0.04 plus hardware-event failure 0.01 and
reserve synthesis bias. None of these populations was sampled.

Use an absent output directory from the repository:

```bash
PYTHONDONTWRITEBYTECODE=1 python -B scripts/generate_reusable_bath_procedures_portable.py \
  --protocol assets/generated/simulation/reusable-bath-same-h-resumed-20261123/protocol.json \
  --output .cache/my-bath-portable-check --max-seconds 240
```

The [portable caller](../../scripts/generate_reusable_bath_procedures_portable.py)
authenticates the exact original controller, source module and protocol before
supplying the recorded words to the controller. It preserves the original
controller and requires the same absent output directory and finite deadline.
Use `--describe-protocol` to authenticate these inputs without a fresh run.
The [original producer](../../scripts/generate_reusable_bath_procedures.py),
[manifest](../../assets/generated/simulation/reusable-bath-same-h-resumed-20261123/manifest.json),
[selected source pins](../../assets/generated/simulation/reusable-bath-same-h-resumed-20261123/SOURCE_PINS.json)
and [execution summary](../../assets/generated/simulation/reusable-bath-same-h-resumed-20261123/EXECUTION_EVIDENCE.json)
identify the new computation. The separate
[imported-source closure](../../assets/generated/simulation/simulation-source-closure-20261123/README.md)
adds a static dependency audit. Exact restored source and new numerical bytes
have distinct provenance. The environment uses Python 3.12.14, NumPy 2.5.4,
SciPy 1.18.1 and Qiskit 2.6.2 {cite:p}`sim_qiskit_262,sim_scipy_1181`.
Original explanation/circuits accompany the external mathematical literature;
general mechanized proofs and physical prices retain separate status.

## References

```{bibliography}
```
