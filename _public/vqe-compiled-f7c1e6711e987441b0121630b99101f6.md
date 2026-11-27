---
title: "A fresh compiled VQE optimizer"
description: "Actual Clifford+T training circuits, one shared measured state, independent output confidence, and complete observed-trajectory resource accounting."
---

## Motivation and intuition

VQE chooses a preparation circuit by repeatedly measuring proposed states
and sending their energies to a classical optimizer {cite:p}`opt_vqe2014`.
Compilation belongs inside that workflow: approximate rotations change the
prepared state, and every incumbent remeasurement, rejected proposal and
final validation consumes a fresh preparation. A useful accounting example
therefore compiles and measures the complete trajectory rather than pricing
only its final circuit.

This companion implements a fresh, predeclared two-spin run. All training
sample means come from actual Clifford+T circuits. The two measurement
groups use **one identical compiled preparation**; the X group adds exact H
gates before readout. An independent holdout is taken after the returned
parameters have been frozen. The exposition, implementation and figures are
original; Qiskit and its native synthesis dependency are credited below.

:::{note} Checked scope
The recorded run has 61 training evaluations, 40 measured circuit classes,
20 shared preparation pairs and 37 native Ross–Selinger synthesis calls.
It represents 596,224 ideal-circuit preparations sampled on CPU. Its final
holdout supports the fixed density-gap and readout targets. The physical
report is a separate conditional model for this complete observed trajectory.
General optimizer success, prior provisioning of every possible adaptive
hardware path, physical calibration and formal VQE correctness remain open.
:::

## Task, fundamental algorithm and complexity

Use the open-chain family

$$H_n=-\sum_{j=0}^{n-1} Z_j+\frac12\sum_{j=0}^{n-2}X_jX_{j+1}.$$

Every wire is explicitly reset, receives $R_Y(\theta_j)$, and then the
ascending CX chain applies CX$(j,j+1)$. Both measurement groups repeat that
preparation. The Z group jointly scores $-\sum Z_j$; the X group applies H
to every output and jointly scores $\frac12\sum X_jX_{j+1}$. Scoring whole
bitstrings retains term covariance inside each group.

The default run fixes $n=2$, seed 7 and initial angles $(0.6,0.6)$ before
sampling. Four sweeps each use steps $0.4,0.2,0.1$ and respectively
256, 512 and 1,024 shots per group. Every sweep freshly remeasures the
incumbent and visits each axis in order, negative displacement then positive.
The best sampled proposal is accepted only when its improvement exceeds
twice the combined descriptive standard error. This heuristic margin is
recorded; it is not a convergence theorem or a simultaneous training test.

The prescribed schedule has

$$K(n)=1+12(1+2n),\qquad
N_{\rm train}(n)=2\,[128+28\cdot256(1+2n)].$$

The independent final holdout adds $2\cdot262{,}144$ preparations. Every
source Z trial has $n$ resets, $n$ RY, $n-1$ CX and $n$ readouts; an X trial
adds $n$ H gates. At this fixed schedule and shot allocation, source work is
$O(n^2)$ for training and $O(n)$ for the holdout. Concrete T counts depend
on each requested rotation allowance and the actual generated word.

The requested outputs are density gap $(E-E_0)/n\le0.05$ and normalized
readout radius at most 0.05. The stated 0.95 confidence refers to a
certificate for the selected output, conditional on the training record and
independent ideal readouts. It does not mean the optimizer reaches the target
with probability 0.95 for every input. The earlier one-angle ideal
$10^{-8}$ target and every historical inconclusive VQE result retain their
separate scope on the [main VQE page](vqe.md).

This one-layer Clifford/product-state ansatz also permits a cheap independent
classical expectation formula. The example checks compilation and workflow
accounting and makes no application-advantage claim.

## Actual circuits and phase-aware compilation

```{embed} #vqe-compiled-circuit
```

The source contains actual resets, rotations, CX, basis changes and all
readouts. The unchanged instrument compiler lowers and routes with
`qubits_initially_zero=False`, checks local 2-by-2 synthesis matrices and
retains the generated Clifford+T words and global phase. Reset/readout
boundaries remain explicit. Numerical guarded errors are recorded separately
from formal interval certificates.

The default per-preparation source/compiled operator allowance is
$0.005/596{,}224$. A conditional fixed-script comparison charges the actual
guarded error at every preparation. The final holdout directly measures the
compiled state's energy, so it does not borrow a PSSPC mean-fit scalar as
an output certificate.

Native synthesis is unseeded. Independently synthesizing the Z and X groups
could therefore produce different state prefixes. The implementation
compiles the Z preparation once, reuses that exact prefix for X, and appends
only exact H and the same readout map. Literal word identity and full
phase-sensitive operators are tested. The first independent-prefix run is
preserved privately as preliminary evidence and is excluded from these
results.

The [complete result record](../../assets/generated/optimization/vqe-compiled-20261118/results.json)
contains every source and compiled QASM, operation list, global phase,
probability, count and class multiplicity. The original packet retains legacy QASM that omits the stored whole scalar
phase. Its operation lists and internal results remain correct. Use the
[explicit-phase companion manifest](../../assets/generated/optimization/vqe-compiled-20261118/phase-safe-current/manifest.json)
for corrected standalone downloads. Every companion writes the saved phase
with an explicit OpenQASM3 `gphase`, preserving all literal gates and
reset/readout events. These are complete measured trials. Coherent control
applies to the separately restored unitary body after removing instrument
events; it does not control a reset/measurement trial. Future producers
export the explicit phase directly. No native words or earlier results were
regenerated for this correction.

## Recorded performance and independent output confidence

```{embed} #vqe-compiled-trajectory
```

The fresh default run accepted 3 proposals and rejected 45. It returned
angles approximately $(-0.2,0.2)$ after all 12 sweeps. All 71,936 training
and 524,288 holdout preparations are charged. The final normalized sample
energy is approximately $-1.02028465$.

For $n=2$, an independent exact block calculation encloses
$E_0=-\sqrt{17}/2$. The reference also builds the source state by product
amplitudes and an integer CX permutation, independently of the circuit
constructor. Bounded larger references verify a rational
positive-definiteness lower bound and a Rayleigh upper bound.

With per-group failure $\delta=1/2100$, the preserved 84-group family costs
at most 0.04. The two fresh output groups use at most $1/1050$. For equal
group sizes $N$, the normalized Hoeffding radius is

$$r=\left(2+\frac{n-1}{n}\right)
\sqrt{\frac{\log(2/\delta)}{2N}}+\epsilon_{\rm num}.$$

The recorded radius is approximately 0.00997268, and the upper density-gap
endpoint is approximately 0.02046444. Both fixed targets are supported.
The count arithmetic is exact where possible; the remaining logarithm and
square-root evaluation has an explicit numerical allowance. These are
conditional statistical bounds, not mechanized proofs or hardware data.

## End-to-end resources and system-size scaling

The complete observed trajectory has 1,192,448 source resets and the same
number of source qubit readouts. Its actual compiled weighted counts include
106,703,360 T, 110,844,160 H, 58,184,192 S and 596,224 CX operations.
Class deduplication saves classical compilation; it does not omit repeated
quantum preparations. Every failed proposal, incumbent and holdout remains
in the workload.

The [conditional physical report](../../assets/generated/optimization/vqe-compiled-20261118/physical/physical-workload.json)
rechecks the actual compiled streams and chooses one common
distance/factory/retry configuration for all 40 classes. It uses the unchanged
serialized instrument equations and hash-pinned retained QDK factory
calibrations. No new native physical query is issued. The model charges
reset/readout, reserved patch exposure, T transport/injection, factory retries,
classical dispatch and the declared score/counter/polling slots.

```{embed} #vqe-compiled-physical
```

These model rows price a complete observed CPU-sampled trajectory; they do
not prove prior provisioning for every hardware-dependent adaptive path.
The catalog is a retained subset, rather than a new exhaustive factory
search. Source and synthesis preprocessing, exact references and final
presentation wall times are separately recorded/excluded. Physical layout,
decoder throughput and interface assumptions remain conditional. The frozen
Grover/PSSPC baseline is unchanged; any future co-design comparison must match
problem, output, accuracy, success and physical assumptions.

The source generator materializes full initial-point trials at
$n=2,4,8,16,32$ with the exact preparation/readout schedule. These rows show
source size and prescribed workload scaling; they are not optimized states,
large quantum simulations or time-to-quality estimates. The sampling and
independent dense-reference domain stops at six qubits. Prospective full
adaptive physical scaling remains an implementation gap.

## Classical simulation, verification and formalization

The original MIT implementation uses Qiskit 2.6.2 and NumPy 2.5.4
{cite:p}`opt_qiskit262,opt_numpy254`. The unchanged compiler credits
`qiskit-community/rsgridsynth` 0.2.2 at its exact upstream/Cargo identity and
MIT license in each synthesis report. Its installed native-crate identity is
not promoted into a formal certificate.

Fresh tests compare actual circuits, dirty-input resets, output permutations,
full complex operators and the shared preparation law. The saved verifier
reconstructs every compiled word, replays seeded counts and classical
decisions, recomputes the independent confidence band and checks all weighted
costs. It performs no native synthesis or physical search.

No formal VQE theorem has been reproduced. The existing classical C4 Lean
reference remains separate from this circuit, optimizer and physical model.

```bash
python scripts/generate_optimization_vqe_compiled.py --output-dir NEW_EMPTY_DIRECTORY
python scripts/generate_optimization_vqe_phase_safe_exports.py --bundle NEW_EMPTY_DIRECTORY
python scripts/verify_optimization_vqe_compiled.py --bundle NEW_EMPTY_DIRECTORY
python scripts/estimate_optimization_vqe_compiled.py \
  --record NEW_EMPTY_DIRECTORY/results.json --output-dir NEW_EMPTY_PHYSICAL_DIRECTORY
python -m pytest tests/test_optimization_vqe_compiled.py \
  tests/test_optimization_vqe_compiled_reference.py \
  tests/test_optimization_vqe_compiled_evidence.py \
  tests/test_optimization_vqe_compiled_export.py
```

The [notebook](../../notebooks/optimization_vqe_compiled.ipynb) loads the
recorded circuits, counts, confidence and physical frontier. Its static cells
do not restart optimization or native synthesis. Every reproduction uses an
empty output directory so earlier evidence is retained.

## References

```{bibliography}
```
