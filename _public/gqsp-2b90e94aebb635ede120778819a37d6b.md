---
title: "Generalized QSP with supplied angles"
description: "Checked supplied-angle polynomial circuits with explicit access, original notebook outputs and bounded logical scaling."
---

:::{note} Status: checked bounded component
The supplied-angle construction has 37 completed dedicated tests, six small
circuit/reference cases, two generation-only exports and five genuinely
executed notebook cells. Explicit signal access, complete reset/preparation/
readout and the complex polynomial convention are included. An inverse angle
compiler, complete Hamiltonian-simulation task, certified rotation synthesis,
application-target physical resources and formal proof remain planned. The separate diagnostic below evaluates one exact supplied-angle instrument without inventing an application accuracy or confidence contract.
:::

## Motivation and intuition

Generalized quantum signal processing (GQSP) interleaves general single-qubit
rotations with a unitary signal controlled by one ancilla. Interference creates
a complex polynomial of the signal, including both even and odd powers.
Motlagh and Wiebe establish the polynomial-pair characterization for this
mechanism {cite:p}`ham_gqsp_2024`. Our first circuit supplies the angles and
constructs the resulting polynomial; it does not solve the inverse problem
of finding angles for a requested function.

## Fundamental algorithm and declared convention

The explicit signal is

$$W_n=e^{i\chi}\left(\prod_{j=0}^{n-2}\mathrm{CZ}_{j,j+1}\right)
\left(\bigotimes_{j=0}^{n-1}R_Z(2z_j)R_Y(2y_j)\right).$$

Every data wire has actual rotations. The entangling layer has actual gates;
no dense matrix or symbolic oracle is appended. This family is a unitary
signal example, with its own size parameter. It is not an implementation of
the evolution of an arbitrary specified Hamiltonian.

Ancilla q0 is the least-significant wire, and data wire j occupies q(j+1).
The signal operation is

$$D(W)=|0\rangle\langle0|\otimes W+|1\rangle\langle1|\otimes I.$$

The implementation uses the determinant-one Euler convention

$$E_j=R_Z(\phi_j)R_Y(2\theta_j)R_Z(\lambda_j).$$

Chronological gates are $E_0,D,E_1,\ldots,D,E_d$, hence
$V=E_dD\cdots E_1DE_0$. For
$E_j=\begin{pmatrix}a_j&b_j\\c_j&d_j\end{pmatrix}$, ascending-power
coefficient vectors obey

$$P_0=a_0,\quad Q_0=c_0,\qquad
P_j(z)=a_jzP_{j-1}(z)+b_jQ_{j-1}(z),\quad
Q_j(z)=c_jzP_{j-1}(z)+d_jQ_{j-1}(z).$$

The source therefore constructs first-column blocks $P(W),Q(W)$ of degree
at most d. Unitarity gives the ideal real-parameter identity
$|P(z)|^2+|Q(z)|^2=1$ on $|z|=1$. The numerical checks evaluate selected
points and do not constitute a uniform floating-point certificate.

The paper's arXiv v2 Equation 6 uses a different phase/sign gauge. If that
matrix is denoted $R_p$, direct entry comparison gives

$$E(\theta,\phi,\lambda)
=e^{i((\phi+\lambda)/2+\pi)}
R_p(\theta,-\phi,-\lambda-\pi).$$

This explicit factor matters to complex amplitudes. The implementation retains
its own Euler convention and forward recurrence throughout; it does not
silently substitute the paper's angle arrays.

## Small circuit and independent checks

Choose $W=e^{i\pi/4}R_Z(\pi/2)$, whose eigenvalues are 1 and i, and

$$E_0=(\theta,\phi,\lambda)=(\pi/4,0,0),\qquad
E_1=(\pi/4,0,\pi/2).$$

Direct two-by-two algebra gives

$$P(z)=\tfrac12(e^{-i\pi/4}z-e^{i\pi/4}),\qquad
Q(z)=\tfrac12(e^{-i\pi/4}z+e^{i\pi/4}).$$

Both powers have complex coefficients. The implemented input is
$(|0\rangle+i|1\rangle)/\sqrt2$, prepared with H and S. In `(data,ancilla)`
order the analytic joint probabilities are $(1/4,1/4,0,1/2)$ for
$(0,0),(0,1),(1,0),(1,1)$. At eigenvalue i, swapping the control changes acceptance from 0
to 1; reversing the rotations changes it to 1/2. Omitting $\chi$ changes
the signal and its polynomial response.

![Original executed two-wire GQSP circuit with complete initialization and readout.](../../assets/generated/simulation/gqsp/circuit.png)

This image is the original PNG display from the [executed notebook](../../assets/generated/simulation/gqsp/simulation_gqsp.ipynb).
The actual ideal-circuit joint probabilities are approximately
$(0.25,0.25,1.23\times10^{-32},0.50)$, with acceptance about 0.25.
Accepted-block discrepancies against the independent polynomial are about
$1.24\times10^{-16}$. These are floating-point circuit comparisons, not
hardware outcomes or finite-shot observations.

The [original eight-case suite](../../assets/generated/simulation/gqsp/study.json)
also has degree-zero, noncommuting one-wire, coupled two/three-wire and
identity-signal cases. Six cases compare independent bit-index matrices,
scalar products, complex amplitudes and actual reset-bearing density programs.
The largest stored unitarity residual is below $4.9\times10^{-15}$.
Full complex comparison retains
phase. Because q0 is the ancilla, block extraction uses `[0::2,0::2]` and
`[1::2,0::2]`, rather than contiguous matrix corners.

## End-to-end resources and fault-tolerant analysis

A zero-controlled signal is built from two X wrappers, controlled rotations,
compiled three-wire CCZ phases and a P($\chi$) on the control inside the
wrapper. The signal's global phase becomes a conditional phase. Ordinary
signal exports use a literal phase-identity gate sequence, so the source
and exported complete trials have zero omitted overall phase.

In this unoptimized source construction, one controlled signal has
$25n-14$ named primitive instructions: four operations for each controlled
Y/Z rotation, 17 for each CCZ, two X wrappers and one conditional P.
The d-signal body therefore has

$$G_{\rm body}=d(25n-14)+3(d+1),\qquad Q=n+1.$$

Input preparation adds 0, 1, 2 or 3 gates for the supported basis or
H/S/X inputs. A complete measured trial also resets and measures all n+1
wires. The saved complete circuits match these source expressions. They do not
count physical cycles or synthesized T sequences for
the parameterized rotations. The literal CCZ constructions separately use
seven T/Tdag instructions per edge and signal call.

The original suite has these complete trial sizes. Every row includes the
implemented input preparation, all n+1 resets, the entire coherent schedule
and all n+1 final measurements.

| Case | Data wires | Degree | Total wires | Complete instructions | Evidence |
|---|---:|---:|---:|---:|---|
| Constant polynomial | 1 | 0 | 2 | 7 | Small numerical checks |
| Complex degree one | 1 | 1 | 2 | 23 | Small numerical checks |
| Noncommuting signal | 1 | 2 | 2 | 36 | Small numerical checks |
| Coupled two-wire signal | 2 | 3 | 3 | 129 | Small numerical checks |
| Coupled three-wire signal | 3 | 2 | 4 | 142 | Small numerical checks |
| Identity signal | 1 | 2 | 2 | 37 | Small numerical checks |
| Larger signal | 8 | 6 | 9 | 1,158 | Generation only |
| Larger signal | 64 | 6 | 65 | 9,670 | Generation only |

The [CSV](../../assets/generated/simulation/gqsp/scaling.csv) retains dependency
depth and small-case acceptance/error values. The separate notebook size
slice fixes degree six while changing W with n:

| Data wires n | Total wires | Complete instructions | Scope |
|---:|---:|---:|---|
| 1 | 2 | 93 | Generation/counts only |
| 2 | 3 | 246 | Generation/counts only |
| 3 | 4 | 398 | Generation/counts only |
| 8 | 9 | 1,158 | Generation/counts only |
| 64 | 65 | 9,670 | Generation/counts only |

This [count-only slice](../../assets/generated/simulation/gqsp/generation-scaling.csv)
shows the O(nd) source cost for the chosen explicit signal and supplied
degree. It holds neither a Hamiltonian-simulation accuracy objective nor an
application-success promise fixed. Dependency depth is a circuit graph
quantity, not a routed surface-code clock.

Ancilla outcome zero accepts. An accepted sample has its state-dependent
probability $\|P(W)|\psi\rangle\|^2$; every failed attempt still runs the
complete reset, preparation, signal, rotation and readout schedule. General
sampling confidence and a certified acceptance lower bound are unimplemented.
The suite compares ideal probabilities, without executing a finite-shot
population. Rotation synthesis, physical faults, factory/routing/controller
costs and final classical-statistical latency remain uncomputed. A future
surface-code comparison needs a matched output, error and success contract.

```{include} ../../fragments/resources/20261125/hamiltonian-original-gqsp-alias-20261126.md
```

```{include} ../../fragments/resources/20261125/hamiltonian-gqsp-source-law-surface.md
```

## Classical simulation, formalization and bounds

The source generator caps data wires at 64, degree at 64, angles at magnitude
32π and complete source size at 120,000 instructions. Dense checks are
separately limited to four total wires and 5,000 body instructions. The
suite's n=8 and n=64, d=6 exports are generation-only. A generated
large circuit would not establish its numerical or physical correctness.

Forward coefficient construction is bounded classical preprocessing. It
is neither an inverse phase compiler nor a proof kernel. The optional
companion notebook has five executed genuine code cells, including a
circuit drawing and independent small comparison. No Lean or Rocq proof
is reproduced. Qiskit 2.6.2 supplies gate and simulator infrastructure
under Apache-2.0 {cite:p}`sim_qiskit_262`; this prototype's construction and references are original
MIT source. The existing lock remains unchanged.

The [37 original test outcomes](../../assets/generated/simulation/gqsp/test-case-outcomes.json)
and [public evidence summary](../../assets/generated/simulation/gqsp/checks-summary.json)
retain the validation scope. Tests and the suite passed in an earlier full
run that then failed during notebook readiness/process observation. A
separate unchanged-source notebook-only continuation completed the five
cells. These events remain distinct; the original failed run is not relabeled
as a successful full workflow.

## Reproduce and download
Download the [flat original-code package](../../assets/generated/simulation/gqsp-reproduce.zip),
or keep the [original generator](../../assets/generated/simulation/gqsp/generate_simulation_gqsp.py),
[module](../../assets/generated/simulation/gqsp/gqsp.py),
[environment lock](../../assets/generated/simulation/gqsp/requirements-lock.txt) and
[MIT license](../../assets/generated/simulation/gqsp/LICENSE.txt) beside the
[original executed notebook](../../assets/generated/simulation/gqsp/simulation_gqsp.ipynb).
Start Jupyter in that folder. The generator selects its explicit sibling
module and needs no private repository or planning files in this layout.

```bash
python -m pip install -r requirements-lock.txt
python -B generate_simulation_gqsp.py --suite --output-dir ../gqsp-recomputed
python -B generate_simulation_gqsp.py --n 64 --degree 6 --no-sim \
  --output-dir ../gqsp-n64-recomputed
```

Choose fresh output directories outside the downloaded folder. Wider
requests require `--no-sim`; supplied angles, construction and simulation
caps remain explicit. The [saved-file checker](../../assets/generated/simulation/gqsp/verify_saved.py)
reads hashes and stored evidence without rerunning circuits. This public
folder's detached-mode portability check is separate from the completed
scientific checks and has not yet executed.

The archived notebook retains its original pre-execution "planned/prototype"
introduction to preserve exact source and output bytes. Its stored execution
counts 1–5 and original outputs are the actual completed evidence. The
[frozen source notebook](../../assets/generated/simulation/gqsp/source-notebook.ipynb),
[original suite manifest](../../assets/generated/simulation/gqsp/manifest.json) and
[public manifest](../../assets/generated/simulation/gqsp/public-manifest.json)
make the source/data relationship inspectable.

## References

```{bibliography}
```
