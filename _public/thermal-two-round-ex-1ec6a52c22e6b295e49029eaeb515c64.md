---
title: "Executing two finite filtered-jump rounds"
description: "Complete bounded conditional-trial execution with all heralds, resets and Z readout, independent all-outcome references and complete repetition accounting."
---

:::{note} Implementation status: fixed finite instrument executed

The complete six-wire conditional program is executed by an original bounded
primitive-density interpreter. All 64 visible terminal outcomes, abort resets,
accepted continuation and Z measurements are checked against an independent
reference that reconstructs all eight weak and all 32 correction Kraus blocks.
Thirty-four focused tests and a fresh generator run passed on November 18,
2026. The repetition budget is evaluated; its large sampling/retry population
is **not executed**. General-H Gibbs preparation, mixing, source-angle and
synthesis certification, formal proof remains planned; the separate complete-source study below evaluates conditional physical resources.
The [original two-round evidence](detailed-balance-gibbs.md#gibbs-correction-step)
and every historical status flag remain unchanged.
:::

## Motivation and computational task

A correction block can agree with its finite target while the surrounding
program still mishandles failure, auxiliary reset or a reused classical bit.
Here the output contract includes those operations: one complete attempt
either produces an accepted Z value or reports failure and resets the system.
A failed intermediate state is never recovered or copied into a retry.

The fixed input is one system spin with
$H=0.6Z+0.8X$, a single proposal $Z$, inverse temperature $\beta=1$,
two clock bits, one product-formula step, $\delta=\tau=1/8$ and two rounds.
System reset and H prepare the known state $\rho_0=|+\rangle\langle+|$.
The requested finite observable is

$$
\mu_Z=\operatorname{Tr}[Z\Psi^2(\rho_0)],\qquad
\Psi=\operatorname{Ad}(e^{-i\delta C})\circ\mathcal E_\delta.
$$

$\mathcal E_\delta$ is the **same finite weak channel** as the emitted source.
$C$ is the correction from Eq. 19 of *Efficient quantum thermal simulation*,
evaluated for its finite weighted decay {cite:p}`frontier_thermal_chen_2025`.
The target is not the Gibbs state and does not inherit a continuum or mixing
guarantee. The actual correction LCU succeeds with block
$T=(I-i\delta C)/(1+\delta a)$, giving the ideal normalized accepted map
$\operatorname{Ad}(T/\sqrt{p_C})\circ\mathcal E_\delta$.

## Complete circuit and classical continuation

```{figure} ../../assets/generated/simulation/thermal-two-round-execution-20261118-source-pinned/circuit.svg
:name: thermal-two-round-execution-circuit
:alt: Original six-wire program macro showing auxiliary reset, four-wire weak dilation, weak-environment discard, six-wire correction, five herald measurements and reset, then classical abort or accepted second-round continuation and Z readout.

Original macro view of the executed primitive source. Boxes group the actual
gates; no opaque weak-channel or correction gate is inserted into the QASM.
The system remains live while auxiliary environments are discarded/reset.
```

Each reached round resets q1..q5, applies the actual weak access and the
frequency-controlled weak rotation, and applies the full access inverse on
flag zero. All four nonjump and four jump environment outcomes contribute.
Reset q1..q3 discards them **without success conditioning**. q3 is reused as a
correction weight wire only after that reset; its later herald is a different
operation from the earlier weak flag.

The complete correction LCU acts on six wires. Measure q1..q5 into the
round's five-bit herald, then reset those auxiliaries. A nonzero first herald
causes system reset and early abort. A zero first herald carries the accepted,
potentially mixed system into round two. A nonzero second herald causes late
abort; two zero heralds permit the final Z measurement on q0.

The interpreter tracks whether each classical bit was written. Unreached
second-herald bits and failure-path output bits are invalid, even if their
default stored value is zero. The repeated-source generator allocates a
separate eleven-bit classical record to every complete attempt, preserving
earlier heralds and readouts rather than overwriting them.

## Fresh bounded execution and independent answer

The executor reads four authenticated primitive QASMs and validates their
literal reset, control and readout chronology. It imports no historical
producer, driver, supervisor, interval evaluator or observer. Each primitive
unitary evolves a complex128 density matrix. Reset sums both local Kraus
outcomes; measurement branches stay subnormalized. The starting external
state is all six qubits one, so initialization must work. A separate test
starts from a correlated six-wire input.

There are 31 early-abort records, 31 late-abort records and two accepted Z
records. Unobserved weak labels are summed by the channel; no microscopic
2,296-path list is allocated or silently truncated. The largest density
matrix is $64\times64$, and at most 64 visible branches are retained.

The reference reconstructs the full Gaussian preparation completion, signed
Pauli products, negative DFT, weak survival and jump operators. It also
reconstructs the **complete** correction-LCU completion, including all 31
failure blocks. It does not borrow the earlier saved correction failures.
In particular, the correction selector retains $RZ(\pi)$, whose global phase
becomes relative under the later coherent control; replacing it by $P(\pi)$
would change the intended interference. Two weak and two correction SDK
column evolutions check the actual primitive streams independently
{cite:p}`sim_qiskit_262`.

| New finite check | Recorded value |
|---|---:|
| Early-abort probability | 0.02762874086640755 |
| Late-abort probability | 0.02686539354454251 |
| Accepted probability | 0.9455058655889138 |
| Accepted Z mean | 0.0009587680525043885 |
| Finite target Z mean | 0.0009588370864591633 |
| Z discrepancy from finite correction target | $6.9034\times10^{-8}$ |
| Maximum terminal probability/state reference error | $6.86\times10^{-14}$ |
| Raw total-probability error | $1.36\times10^{-13}$ |
| Maximum SDK weak/correction Kraus entry error | $3.45\times10^{-14}$ |

All checks passed the fixed $10^{-10}$ numerical guard. Raw matrices, traces
and probabilities are retained without clipping or global normalization.
Division by acceptance is only the physical conditioning rule for the
successful state. These are finite numerical checks, not certified arithmetic,
synthesis or hardware-error bounds. The independent Gibbs matrix is retained
as a separate reference; this finite composition remains far from a Gibbs
preparation claim.

## Complete work and evaluated repetition proposal

The counts below come from the actual conditional source and reached paths.
An unobserved environment is still prepared and reset; a failed herald still
incurs its complete reached work.

| Path | Visible records | Quantum primitives | Resets | Measurements | Classical decisions |
|---|---:|---:|---:|---:|---:|
| Early abort | 31 | 3,026 | 15 | 5 | 1 |
| Late abort | 31 | 6,049 | 28 | 10 | 2 |
| Accepted Z | 2 | 6,049 | 27 | 11 | 2 |

The literal source has 6,051 instances across its alternative terminal
branches. Six quantum wires and eleven classical bits are reserved for one
attempt. A source generator emits 1--32 complete attempts with separate
classical records, at most 200,000 quantum primitives and 4 MiB per QASM.
The two-attempt export has 12,102 literal instances, six reused quantum wires
and 22 classical record bits. It was generated, not jointly simulated.
This parameter varies complete attempts; it is not a large-system or
general-H sampler generator. Simulation remains the one fixed two-round case.

For the **ideal finite** Z task, reserve the correction-only bias
$4b$, $b=(\delta a)^3/3$, before statistical error. With total absolute error
0.1, sampling-failure allocation 0.04 and herald-exhaustion allocation 0.01,
the evaluated proposal is

$$
N=\left\lceil\frac{2\ln(2/0.04)}{(0.1-4b)^2}\right\rceil=783,
\quad p_{\rm trajectory,low}=(1+\delta a)^{-4},
\quad R=\left\lceil\frac{\ln(0.01/N)}{\ln(1-p_{\rm trajectory,low})}\right\rceil=4.
$$
The maximum is 3,132 **whole known-input attempts**, 18,945,468 quantum
primitive instances and 6,264 classical decisions. Exhaustion is failure and
produces no fabricated Z sample. The projected Hoeffding and slot-exhaustion
bounds are 0.0398928 and 0.00692294. No samples or retry population were run.
These values are derived for two-round acceptance; they do not reuse the
earlier single-step budget merely because the resulting retry cap also is four.

The budget assumes the exact finite model and independent ideal readouts.
Weak-step, splitting, mesh/Trotter, Gibbs/continuum error and a certified
source-angle realization do not inherit the correction-only allowance.
Arbitrary rotations remain unsynthesized. Physical gate/reset/readout faults,
idle/hold/controller timing, routing, factories, classical processing and
fault-tolerant resources were unpriced in the original packet; the separate study below evaluates conditional complete-program costs. The frozen surface-code baseline is
unchanged; no physical improvement or output-confidence certificate is claimed.

```{include} ../../fragments/resources/20261125/thermal-two-round-execution-surface.md
```

## Reproduce and inspect the source
The [new evidence packet](../../assets/generated/simulation/thermal-two-round-execution-20261118-source-pinned/README.md)
contains exact primitive inputs, the fresh executor/generator snapshots,
raw results and a closed manifest. The recorded execution used Python 3.12.14,
NumPy 2.5.4, Qiskit 2.6.2 and SciPy 1.18.1, CPU only with thread settings one
{cite:p}`sim_qiskit_262,sim_scipy_1181`. The reference uses closed Pauli
exponentials rather than calling SciPy's matrix exponential. The lock and
MIT license are included. The final source-pinned execution records checkout
`e187c9d90be66442e43e4a19a3cc68fc6bddd8ca`; its module, generator and test
blobs match stabilized source commit
`7fbfc8f702f0eadc4ec98aa2389eb2af959b3c6a` exactly. Exported source snapshots
and SHA256 pins match the executed bytes. The earlier uncommitted-source
packets are retained privately; this fresh result does not relabel them.

The [executed notebook](../../notebooks/history/simulation_thermal_two_round_execution.ipynb)
authenticates and displays this saved packet in five code cells. It performs
no producer, interval, synthesis or shot replay and creates no additional
scientific result.

```sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 BLIS_NUM_THREADS=1 \
RAYON_NUM_THREADS=1 python -B scripts/generate_thermal_two_round_execution.py \
  --output-dir new-two-round-execution --emit-attempts 2 --max-seconds 60
```

Output directories must be new. A separate adjacent replay of the same source
bytes passed before the final source pin, with its own fresh output and no
inherited checkout revision. The source-pinned downloaded packet has not been
replayed as a package. The original
five-wire correction, two-round sources, earlier failures and accepted
evidence are untouched. There is no install, GPU job, pass2 invocation or
publication in this recipe.
