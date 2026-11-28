---
title: "Inverse GQSP: from a complex polynomial to circuit angles"
description: "An original bounded inverse compiler, explicit circuits, normalized-output accounting and conditional physical estimates."
downloads:
  - file: ../../notebooks/simulation_gqsp_phase_generation.ipynb
    title: "Executable inverse-GQSP notebook"
  - file: ../../assets/generated/simulation/gqsp-phase-generation/gqsp_phase_generation.py
    title: "Original inverse compiler"
  - file: ../../assets/generated/simulation/gqsp-phase-generation/requirements-lock.txt
    title: "Locked environment"
  - file: ../../assets/generated/simulation/gqsp-phase-generation-physical/physical-resources.json
    title: "Actual compilation and conditional physical ledger"
  - file: ../../assets/generated/simulation/gqsp-phase-generation-physical-verified/accepted-compiled.qasm
    title: "Compiled complete accepted-output trial"
  - file: ../../assets/generated/simulation/gqsp-phase-generation-physical-verified/verification.json
    title: "Saved compilation and cost verification"
---

:::{note} Implementation scope
The original compiler has **36 executed bounded tests**, twelve separate
physical-producer output/prefix tests, five executed
ideal circuit/instrument cases and materialized size exports through 64 data
wires. Numerical inverse compilation accepts degree at most 16 and target
coefficient one-norm at most 1/2. Complementary roots, all Laurent
normalization coefficients and the final complex polynomial are checked.
These checks supply floating-point evidence. A separate executed producer
now compiles all continuous rotations and prices the capped normalized-output
workload using a restricted retained surface-code/factory catalog. Its
conditional physical estimates are separate from the polynomial fit;
interval/canonical-angle and hardware certificates remain absent.
:::

## Motivation and intuition

[Supplied-angle GQSP](gqsp.md) describes the circuit once its angles are known.
An application usually starts with a function or polynomial instead. The
inverse task takes a complex polynomial P and constructs the ancilla rotations
that realize its accepted block. GQSP supports mixed even/odd powers and
complex coefficients {cite:p}`ham_gqsp_2024`.

The circuit must also supply the failure block Q. On the unit circle,
unitarity requires |P(z)|²+|Q(z)|²=1. We first construct Q, then work backward
through the GQSP recurrence. Failure outcomes are retained in the small
examples and in resource accounting.

## Fundamental inverse algorithm and complexity

Write ascending-power polynomials

$$P(z)=\sum_{j=0}^{d}p_jz^j,\qquad Q(z)=\sum_{j=0}^{d}q_jz^j.$$

The target-only interface admits $d\le16$ and $\sum_j|p_j|\le1/2$.
Consequently $1-|P(z)|^2\ge3/4$ for $|z|=1$ in the ideal coefficient model.
This conservative domain avoids a zero residual on the unit circle; it does
not cover every polynomial characterized by the GQSP theorem.

The finite Laurent residual has coefficients

$$f_k=\mathbf1_{k=0}-\sum_j p_{j+k}\overline{p_j}.$$

Multiplying the Laurent polynomial by $z^d$ gives an ordinary polynomial
whose roots come in reciprocal-conjugate pairs. The original implementation
selects the inside-circle roots for Q, fixes its constant phase, and sets its
normalization from $f_0$. It refuses an ambiguous root split or failed
coefficient identity. Every nonnegative lag is checked:

$$\sum_j\left(p_{j+k}\overline{p_j}+q_{j+k}\overline{q_j}\right)
=\mathbf1_{k=0}.$$

This check examines the entire finite Laurent coefficient vector. Its
arithmetic is binary64, so the computed residual is not an interval proof.

The existing circuit convention is
$E_j=R_Z(\phi_j)R_Y(2\theta_j)R_Z(\lambda_j)$ and
$V=E_dD(W)\cdots E_1D(W)E_0$, with $D(W)=\mathrm{diag}(W,I)$.
For the last degree, normalize the leading vector
$(p_d,q_d)^T$ to $(a,c)^T$ and form

$$E_d=\begin{pmatrix}a&-\overline c\\c&\overline a\end{pmatrix}.$$

Multiplying the polynomial vector by $E_d^\dagger$ cancels the constant
coefficient of its first component and the highest coefficient of its second.
Divide the first component by z and repeat. The endpoints, final
normalization and forward complex reconstruction are checked at every solve.
No global phase is fitted away. Euler angles follow from
$\theta=\operatorname{atan2}(|c|,|a|)$,
$\phi=\arg(c)-\arg(a)$ and $\lambda=-\arg(c)-\arg(a)$, with explicit zero
cases. The pair interface can directly compile an already-normalized P,Q.

Backward peeling takes quadratic coefficient work in d. The bounded
complementary solve uses a dense companion-root calculation with cubic
work and quadratic storage in d. This implementation prioritizes an
inspectable finite algorithm; it makes no optimal phase-compilation claim.
Exact trailing-zero padding is reported separately from active degree.
Resource helpers refuse underflowed success/accuracy parameters and projected
sample or attempt counts above $10^{18}$ rather than returning an unbounded
workload.

## Small circuit and independent classical answer

Choose the mixed-parity complex target

$$P(z)=\left(\tfrac14+\tfrac i8\right)
+\left(\tfrac18-\tfrac i{16}\right)z
+\left(\tfrac1{32}+\tfrac i{64}\right)z^2.$$

The actual signal is $W=e^{i\pi/7}R_Z(2\pi/5)$ and the input is
$(|0\rangle+i|1\rangle)/\sqrt2$, constructed with H and S after reset.
Its two eigenvalues are $e^{i(\pi/7-\pi/5)}$ and
$e^{i(\pi/7+\pi/5)}$. Substituting them into P and Q supplies independent
complex output amplitudes. Ancilla q0 is the least-significant wire; data
wire 0 occupies q1.

```python
from openquantum.simulation.gqsp_phase_generation import compile_polynomial
from openquantum.simulation import gqsp
import math

solution = compile_polynomial((.25+.125j, .125-.0625j, .03125+.015625j))
signal = gqsp.signal_spec(1, (0,), (math.pi/5,), math.pi/7)
trial = gqsp.build_measured_trial(signal, solution.rotations, "plus_i")
```

![Original executed inverse-GQSP circuit, with actual initialization and terminal readout.](../../assets/generated/simulation/gqsp-phase-generation/circuit.png)

This complete trial has **37 source primitives**, including two resets,
H/S preparation, two fully constructed controlled signals, all three Euler
rotations, and both readouts. The controlled signal's global phase becomes
an actual P gate on the control; it is retained in the independent comparison.

In `(data,ancilla)` order, the unconditional joint probabilities are
approximately `(0.0796424360783, 0.420357563922,
0.0806319911760, 0.419368008824)`. Acceptance is about 0.160274427254.
The conditional data-Z mean is approximately -0.006174129677; the
unconditional score “data Z on ancilla-zero, zero on failure” is approximately
-0.000989555098. Those two quantities have different sampling costs.
No shots were sampled.

## Recorded performance and verification

The [complete study](../../assets/generated/simulation/gqsp-phase-generation/study.json)
preserves actual/reference blocks, full joint densities, all unconditional
probabilities, angles, coefficients, source hashes and environment versions.
The five cases cover complex constant, mixed-parity, coupled/noncommuting
two-data-wire, degree-eight and degree-sixteen targets. The largest recorded
entry/trace/unitarity residual is below $4.0\times10^{-15}$; target-coefficient
one-norm reconstruction errors are below $3.7\times10^{-16}$.

Independent references construct the one/two-data-wire signal from bit
matrices and evaluate the requested polynomial directly. Actual reset-bearing
Qiskit density programs begin from maximally mixed joint states. Checks retain
the failure blocks, mixed phases and all outcomes, without probability
clipping, normalization or global-phase alignment. Literal polynomial-pair
tests and a missing-signal-phase negative check expose wrong conventions.

Dense validation stops at two data wires. The code generator can build a
larger signal without invoking any dense simulator. The tested compiler
ceiling, numerical conditioning refusals and materialization limits remain
part of the callable interface.

## End-to-end resources and size scaling

The separate size family holds this P and its compiled angles fixed, uses
actual per-data-wire angles y=0.125, z=-0.25 and signal phase 0.3, and grows
the explicit nearest-neighbor CZ chain. It has a different signal from the
diagonal one-wire numerical example. All seven size rows were materialized
and counted; they are **generation-only**, with no large state simulation.

One complete source trial costs

$$C(n,d)=d(25n-14)+3(d+1)+C_{\rm prep}+2(n+1).$$

The last term charges every reset and readout. Controlled rotations,
signed phases, the CZ-chain controls, coefficient preparation through ancilla
angles, and uncomputation within each controlled access are included.
At fixed d this gate count is linear in n, with n+1 live quantum wires.

| Data wires n | Complete primitives | Literal T/Tdg | Unsynthesized RY/RZ/P |
|---|---:|---:|---:|
| 1 | 37 | 0 | 19 |
| 2 | 89 | 14 | 27 |
| 4 | 193 | 42 | 43 |
| 8 | 401 | 98 | 75 |
| 16 | 817 | 210 | 139 |
| 32 | 1649 | 434 | 267 |
| 64 | 3313 | 882 | 523 |

The [scaling ledger](../../assets/generated/simulation/gqsp-phase-generation/resource-scaling.json)
contains full gate counts and three explicitly different output budgets.
For conditional Z, this target has the ideal lower bound
$p_{\min}=(|p_0|-|p_1|-|p_2|)^2=45/4096$.
At ideal mean error .05 and failure .05, the conservative proposal requires
3506 accepted samples and 638248 complete attempts. It includes every failed
attempt and does not reserve physical failure probability. This is a
projected iid budget conditional on exact polynomial/access and future
rounding certificates, not an executed sampling result.

For the unconditional bounded score, every trial contributes a value in
[-1,1], including zero on failure. The separate .05 error allocation is
.020 source/canonical-angle bias, .005 synthesis bias and .025 sampling.
Its .05 failure allocation reserves .005 physical failure and .045 sampling
failure. The needed complete-trial count is

$$N=\left\lceil\frac{2\ln(2/.045)}{(.025)^2}\right\rceil=12142.$$

Operator synthesis error must be at most .0025 to support the .005 score
bias. A conditional-Z guarantee would require additional amplification by
the success denominator; the .0025 allowance must not be transferred to it.
Classical branch decoding, source compilation/controller latency and all
readout bits are identified in the ledger.

### Normalized accepted-output budget

The separate normalized-output report keeps conditional Z as its output.
If an ideal full unitary has success at least $p_0$ and its implementation
differs in operator norm by at most $\eta$, accepted subnormalized states
differ in trace norm by at most $2\eta$. Success is then at least
$p_0-2\eta$, and normalization gives the Pauli-mean bound

$$\Delta\mu_{\rm cond}\le\frac{4\eta}{p_0-2\eta}.$$

The denominator must be positive. These premises are required; a numerical
phase fit alone does not supply the whole-unitary certificate.
For the same total mean allowance .05, retain .020 source bias,
.005 synthesis bias and .025 sampling. First set
$\eta_{\rm src}=.020p_0/(4+2(.020))$ and
$p_{\rm src}=p_0-2\eta_{\rm src}$. Then set
$\eta_{\rm syn}=.005p_{\rm src}/(4+2(.005))$ and
$p_{\rm compiled}=p_{\rm src}-2\eta_{\rm syn}$.
This synthesis operator allowance is approximately $1.36\times10^{-5}$,
substantially smaller than the unconditional-score allowance.

Physical failure receives .005. The remaining .045 is split equally between
accepted-sample confidence and exhausting the complete-attempt cap. If
$N_{\rm acc}=\lceil2\ln(2/.0225)/(.025)^2\rceil$, the conservative cap is

$$M=\max\left\{\left\lceil\frac{2N_{\rm acc}}{p_{\rm compiled}}\right\rceil,
\left\lceil\frac{8\ln(1/.0225)}{p_{\rm compiled}}\right\rceil\right\}.$$

Every one of those M complete preparations/access/readout trials is charged.
The ledger records both conditional bias bounds, all failure allocations,
accepted samples, failed attempts and classical readout bits. Source and
rounding certificates remain explicit prerequisites. If no positive success
bound or feasible physical model exists, that normalized contract fails;
the unconditional score remains a different report rather than its replacement.

### Actual compilation and conditional surface-code accounting

The [physical ledger](../../assets/generated/simulation/gqsp-phase-generation-physical/physical-resources.json)
records actual ancilla-free Ross–Selinger Clifford+T words for every
continuous rotation {cite:p}`resource_ross_selinger_2014,resource_qiskit_262,resource_rsgridsynth_022`.
All global phases, reset/readout boundaries and deterministic logical-line
routing are retained. Each synthesized one-wire matrix has a guarded
numerical Frobenius check; the total guard estimate is below the allocated
whole-unitary synthesis allowance. This is numerical evidence, with no
formal interval certificate.

The [corrected compiled downloads](../../assets/generated/simulation/gqsp-phase-generation-physical-verified/README.md)
include the complete OpenQASM `gphase` annotation. The
[saved verification](../../assets/generated/simulation/gqsp-phase-generation-physical-verified/verification.json)
authenticates the original packet, reconstructs its recorded words and routing,
checks full phases and all nine physical rows, and reruns the same count-only
model without a new synthesis or factory search. An
[independent review](../../assets/generated/simulation/gqsp-phase-generation-physical-verified/independent-review.json)
also multiplies the accepted circuit's literal gates. Original raw exports
remain frozen historical evidence; the corrected companion supplies the
complete operator for download.

For the diagonal small example, the normalized-output circuit has **4,832
compiled operations and 1,857 T gates per complete trial**. Its independently
compared full-unitary error is $7.9151\times10^{-7}$, without phase alignment.
The complete-attempt cap is **2,646,901**, aiming for 14,360 accepted samples;
the source and synthesis success margins are already included. Up to three
Boolean predicates per attempted record are charged for the first-required-
accepted-samples estimator, including every failed and trailing record.

The conditional model reserves .0025 physical failure and .0025 factory
availability failure, within the previously reserved .005. It uses the
hash-pinned retained QDK factory calibration {cite:p}`resource_qdk_134`, a
fixed $10^{-4}$ physical-error scenario, 1 μs code cycles and 10 μs controller
decisions. Explicit lattice-surgery macros, workspace initialization,
injection transport, every readout, full factory retries and serial scheduling
are counted {cite:p}`resource_horsman_2012,resource_litinski_2019`.
It does not run a new native factory search or change the frozen
Grover/PSSPC baseline.

The three retained distance-15 Pareto candidates use 155,803–239,766 physical
qubits and approximately 220–244 days for the **entire conservative attempt
cap**. Their modeled physical failure is below .0025. These large values are
conditional model results for this toy output contract, not measured runtime
or evidence of an application advantage. The inverse-solve wall time is
recorded separately for the five tiny targets. Physical compiler/host
orchestration, arithmetic and storage latency remain unmeasured and outside
the mapped-machine time.

The coupled signal's seven-size family is also actually compiled with the
same normalized-output accuracy, success and physical assumptions. It is a
different signal from the diagonal example, so its one-wire counts differ.

| Data wires n | Compiled operations | Actual T gates | Retained physical model |
|---|---:|---:|---|
| 1 | 5,600 | 2,177 | Three feasible distance-15 candidates |
| 2 | 7,939 | 3,058 | No feasible candidate in the retained catalog |
| 4 | 13,082 | 4,863 | No feasible candidate in the retained catalog |
| 8 | 26,512 | 9,038 | No feasible candidate in the retained catalog |
| 16 | 57,122 | 16,661 | No feasible candidate in the retained catalog |
| 32 | 145,177 | 33,054 | No feasible candidate in the retained catalog |
| 64 | 409,380 | 66,238 | No feasible candidate in the retained catalog |

The larger rows are compilation/counting evidence, with dense unitary checks
limited to one/two data wires. Fixed-line routing adds transport to the
linear source count, and continuous-rotation synthesis adds the listed T
work. The catalog supplies only distance-11/15 calibrations; its failure
for n≥2 is a restricted-domain result. Extending the physical scaling requires
a separately validated calibration at suitable distances. No missing row is
replaced by a cheaper output or relaxed accuracy.

The separate unconditional-score circuit has 3,456 compiled operations and
1,318 T gates per trial, operator error $1.7703\times10^{-4}$, and 12,142
complete trials. Its ledger and physical results remain a distinct output
contract; they do not certify normalized accepted Z.

:::{warning} Conditional resource boundary
The source table's literal T counts exclude continuous-rotation synthesis;
the new compiled table includes it. Coefficient/canonical-angle certificates,
host arithmetic/storage latency and hardware validation remain requirements.
The [Hamiltonian endpoint](gqsp-hamiltonian.md) has a separate actual
PREPARE/SELECT access, approximation and acceptance budget.
:::

## Reproducibility, packages and formalization

The [notebook](../../notebooks/simulation_gqsp_phase_generation.ipynb) is an
executable companion. The [fresh packet](../../assets/generated/simulation/gqsp-phase-generation/README.md)
includes original MIT compiler/producer sources, all complete QASMs, the
locked environment, full records and payload hashes. It supports detached
reproduction in a new output directory. The separate
[physical packet](../../assets/generated/simulation/gqsp-phase-generation-physical/README.md)
has its own manifest and source snapshots; physical reproduction requires
the full source package and exact retained calibration files. Python 3.12.14, NumPy 2.5.4
(BSD-3-Clause), Qiskit 2.6.2 (Apache-2.0) and Matplotlib 3.11.2 (PSF-compatible
license) were recorded for the study. No upstream phase table or inverse
compiler was copied. GQSP's primary characterization and conventions are
credited to Motlagh and Wiebe {cite:p}`ham_gqsp_2024`.
Exact software versions are locked; their upstream repositories are
[NumPy](https://github.com/numpy/numpy),
[Qiskit 2.6.2](https://github.com/Qiskit/qiskit/tree/2.6.2)
{cite:p}`sim_qiskit_262` and
[Matplotlib](https://github.com/matplotlib/matplotlib).

The finite algebra is explained above; no Lean or Rocq proof of this inverse
compiler or implementation correspondence has been reproduced. Numerical
and classical-reference checks remain distinct from such a theorem.
