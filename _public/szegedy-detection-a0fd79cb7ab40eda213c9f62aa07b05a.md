---
title: "Szegedy marked-set decision"
description: "Absorbed transition access, a retained initial marker, literal controlled phase detection, and complete decision costs."
---

## Motivation and intuition

A classical walk eventually encounters a marked vertex when the chain mixes
and the marked set has sufficient stationary weight. A quantum walk exposes
related information in its eigenphases. Changing marked rows into absorbing
rows separates the stationary zero phase of an unmarked chain from the
nonzero phases reached from unmarked vertices. Phase estimation can therefore
answer whether a marked set is present. Szegedy's reflection construction
connects this phase scale to the classical gap and marked weight
{cite:p}`szegedy2004_spectra`.

This endpoint implements that **decision** task. Its input is an explicit list
of equality markers, so the list itself reveals whether it is empty. It is a
teaching implementation of the quantum access and confidence contract, with
every marker gate charged. It provides no application advantage benchmark or
guarantee of returning a marked witness. A useful application would need an
independently specified reversible predicate and its own preparation costs.

:::{note} Evidence and boundaries

The generated small trials have literal absorbed access, controlled walks,
inverse QFT, resets and readouts. Their complete complex amplitudes are
compared with an independent projector-and-Fourier reference. The numerical
checks include no, one and all marked vertices. Larger rows retain an actual
controlled kernel and a count plan; a full trial that exceeds its cap is not
materialized or simulated. The notebook's execution status belongs to the
release evidence, separately from the generator's checks. No hardware or
mechanized implementation proof is claimed.
:::

## Fundamental algorithm and input contract

There are $N=2^n$ vertices in an $n$-bit register. The implemented transition
family flips bits independently:

$$
P_{xy}=\prod_{j=0}^{n-1}
\begin{cases}
p_j,&x_j\ne y_j,\\
1-p_j,&x_j=y_j.
\end{cases}
$$

It has a uniform stationary distribution. The API requires
$0<p_j\le1/2$ and $\prod_j(1-p_j)\ge1/2$, giving a lazy, positive
semidefinite reversible chain. Its spectral gap is $2\min_jp_j$. By default,
$p_j=1/(4n)$, the gap is $\delta=1/(2n)$ and the self-loop probability is
at least $3/4$. The caller may supply a weaker valid gap lower bound and a
nonempty marked-mass lower bound $\epsilon$. For a singleton marker the
default promise is $\epsilon=2^{-n}$. Empty-marker trials are retained to
check the other side of the decision problem.

Let $M$ be the marked set and $f(x)$ its indicator. The absorbed table is

$$P'_{xy}=\begin{cases}\mathbf1_{x=y},&x\in M,\\P_{xy},&x\notin M.\end{cases}$$

The preparation $T'$ maps $|x,0\rangle$ to
$\sum_y\sqrt{P'_{xy}}|x,y\rangle$. It computes $f(x)$ into a row flag,
prepares the flip bits only when the flag is zero, XORs $x$ into the second
register, and fully uncomputes the flag and conjunction work. The equality
predicates use literal X, CX and clean CCX chains. Controlled RY rotations
have explicit RY/CX decompositions; neither a transition matrix nor a dense
walk operator is appended as a gate.

With $R_0=I_x\otimes(2|0\rangle\langle0|_y-I_y)$, define

$$R_A'=T'R_0T'^\dagger,\qquad W'=S R_A' S R_A',$$

where $S$ swaps the two position registers. Chronologically the source
applies $R_A'$, swaps, applies $R_A'$, and swaps back. Both reflected
subspaces use the same absorbed rows. The absorbed table generally has zero
stationary weights on unmarked vertices, so it is not passed through the
positive-stationary time-reverse API of the [unmarked walk](szegedy.md).

### Initial state and phase decision

The initial state uses the **original** chain:

$$|\psi_P\rangle=N^{-1/2}\sum_x|x\rangle\sum_y\sqrt{P_{xy}}|y\rangle.$$

The circuit saves $f(x)$ in a separate initial-marker wire. This wire is not
the temporary row flag and is retained through the phase experiment. It
applies H to every phase wire, controlled powers
$W'^{1},W'^{2},\ldots,W'^{2^{m-1}}$ when the initial marker is zero, then an
unconditional inverse QFT. Each power is a repeated actual controlled
kernel. Its two controls are initial-marker $=0$ and the corresponding phase
bit $=1$.

One trial returns YES if the initial marker is one **or** the measured
phase word is nonzero. An initial marked component therefore returns YES
even though its phase word is zero. All position and workspace readouts are
retained and summed; there is no postselected output distribution. The whole
method returns the classical OR of $R$ independently initialized trials.

### Complexity and confidence

For this symmetric chain the absorbed overlap discriminant is
$D'_{xy}=\sqrt{P'_{xy}P'_{yx}}$. On unmarked vertices it is the principal
submatrix $P_{UU}$; marked vertices form a separate identity block.
For a normalized vector $v$ supported on $U$, the gap inequality gives

$$
\langle v,Pv\rangle\le1-\delta+
\delta|\langle N^{-1/2}\mathbf1,v\rangle|^2
\le1-\delta\epsilon.
$$

Positive semidefiniteness excludes eigenvalues near minus one. Thus every
unmarked discriminant eigenvalue $\lambda$ obeys
$0\le\lambda\le1-\delta\epsilon$. Its two-reflection eigenphases satisfy
$\theta=\pm2\arccos\lambda$, so

$$\sin^2(\theta/2)=1-\lambda^2\ge\delta\epsilon.$$

For $L=2^m$, the inverse-QFT zero-word probability on an eigenphase is

$$
\left|L^{-1}\sum_{t=0}^{L-1}e^{it\theta}\right|^2
\le\frac{1}{L^2\sin^2(\theta/2)}.
$$

The initial unmarked component lies in the unmarked absorbed $A'$ subspace,
so its support is on those principal-angle sectors, and its squared norm
is at most $1-\epsilon$.
Consequently the ideal per-trial false-negative bound is

$$q=\frac{1-\epsilon}{L^2\delta\epsilon},\qquad
\Pr(\text{false negative after }R\text{ trials})\le q^R.$$

When $M$ is empty, $|\psi_P\rangle$ is a zero-phase state and the ideal
false-positive probability is zero. The planner requires $q<1$ and checks
the selected $m,R$ and failure allocation with exact rational arithmetic.
The default total failure target is 0.05: 0.04 for ideal
decision error, 0.005 for coherent approximation over the method, and 0.005
for physical faults and factory availability. These are allocated bounds,
not observed hardware error rates. The per-trial coherent operator
allowance is $0.005/R$; a hybrid bound over all trials gives the method's
0.005 contribution when the compilation premise is met.

Increasing $m$ reduces the bound by four for each added phase bit but roughly
doubles controlled-walk work. Increasing $R$ shortens each coherent trial
and pays for fresh preparation, readout and classical decisions. With one
trial and ideal target $\eta$, the access complexity is
$O(1/\sqrt{\eta\delta\epsilon})$. This is an access-model relation; the
implemented gate costs below include construction of that access.

## Small circuit and independent results

The default uses $n=1$, one equality marker, $m=3$ and $R=1$. It has seven
wires and $q=1/32$. The second bounded example uses $n=2$, $m=2$, a singleton
marker and $R=12$: the per-trial bound is $3/4$, while $(3/4)^{12}$ meets the
ideal target. Neither example estimates a marked vertex from the final
position register.

![Decision schedule derived from the implemented preparation, controlled kernel and inverse QFT](../../assets/generated/quantum-walks/szegedy-detection/circuit.svg)

The figure is a readable circuit schedule derived from the actual component
definitions. The complete primitive stream, including every control
decomposition, is available as QASM. The exporter explicitly records the
whole-circuit scalar with OpenQASM3 `gphase` {cite:p}`szegedy_openqasm3_gphase`, which the locked SDK's ordinary
export otherwise omits. The optional SDK importer is absent from the lock,
so this export has no importer round-trip validation claim. The stacked output plot separates the
initial-marker sectors: zero phase in the marked sector is a valid YES.

![Joint initial-marker and phase-word probabilities, including marked zero-phase acceptance](../../assets/generated/quantum-walks/szegedy-detection/distribution.svg)

```{include} ../../assets/generated/quantum-walks/szegedy-detection/results.md
```

The independent reference constructs the absorbed isometries directly from
probability entries, builds both reflection projectors, and computes the
Fourier sum of successive walk powers. It compares the full complex joint
state, without fitting a global phase. Tests also exercise every occupied
input column of the small controlled kernels, dirty-input initialization,
clean workspace, every terminal readout and a deliberately wrong walk
phase. Losing a controlled global phase can turn a no-mark instance into
YES; an uncontrolled probability check would miss that defect.

These are bounded floating-point checks of the source circuit. Quantum
shots are not sampled in the saved ideal study. They do not by themselves
certify the rotation synthesis or a physical fault model.

## End-to-end resources and scaling

The actual controlled kernel lowers local instructions of at most three
wires into two-controlled templates on at most five wires. Lowering declares
the input wires occupied. Every template's global phase and the overall
walk phase are retained. Wide walk data is not borrowed as zero workspace.

For $s=|M|$ explicit equality markers, marker and absorbed-preparation work
are $O(sn)$ and $O((s+1)n)$. The source width is

$$w=2n+\max(1,n-1)+1+m.$$

The primitive count plan is an exact sum of the literal initial preparation,
$(L-1)$ copies of an actually materialized controlled kernel, the literal
inverse QFT, $w$ resets and $w$ readouts. Hence gate work is

$$O\!\left(R\left[(s+1)nL+m^2\right]\right),$$

before approximate rotation synthesis and routed physical scheduling.
Classical processing reads the saved marker and $m$ phase bits for each
trial, updates the method OR, and charges the specified controller envelope.
The large structured family does not build an $N\times N$ table. At the
default singleton promise, $\delta=1/(2n)$ and $\epsilon=2^{-n}$, keeping
one-trial confidence fixed requires $L=O(\sqrt{n2^n})$. This scaling includes
a changing gap; it is not simply a square-root claim with all other
parameters suppressed.

```{include} ../../assets/generated/quantum-walks/szegedy-detection/scaling.md
```

The generator accepts at most 32 position bits, 32 phase bits, 256 markers,
10,000 repetitions and 128 source wires. Both an actual controlled kernel
and a full primitive trial are capped at one million instructions. When
the complete QPE trial is too large, the exporter retains the actual kernel
and full gate/repetition count plan, explicitly marking the trial
unmaterialized. The independent reference is limited to three position
bits, and circuit simulation to eight total wires. A large row is never
passed to a statevector merely because its circuit generation succeeded.

### Conditional surface-code instrument model

The optional `--estimate` study compiles a materialized complete trial with
actual guarded Clifford+T words and the method's unchanged coherent
allocation. The compilation uses Qiskit's Ross–Selinger implementation and
its pinned native synthesis source
{cite:p}`resource_ross_selinger_2014,resource_qiskit_262,resource_rsgridsynth_022`.
The local matrix guards are numerical estimates, not formal interval
certificates. Larger compiled rows are not inferred to have passed a full
density-matrix comparison.
For the two bounded compiled examples, the generator additionally compares
the actual initialized reset-bearing pure input with the source output and
records its trace distance. This input check does not replace an operator
certificate or a dirty-input compiled density test.

The physical adapter uses the existing serialized instrument model and two
exact retained factory reports. It performs no new native QDK query. Its
default profile has physical error $10^{-4}$, 100 ns gates, 500 ns readout,
100 ns reset, 1,000 ns code cycles and 10,000 ns reaction time. It charges
initialization, readout, active and idle exposure, reversible line routing,
T injection, factory retries, controller dispatch and
$R(m+2)+1$ postprocessing decisions. Physical-fault and
factory-availability budgets are each 0.0025 for the entire method.

```{include} ../../assets/generated/quantum-walks/szegedy-detection/physical-summary.md
```

Only the supplied factory catalog is searched. Infeasibility remains
infeasibility; the requested confidence and calibration are not relaxed.
The scalable compiler separately limits source work to 100,000 operations,
lowered work to one million and compiled work to two million. A generation
row outside those limits has no physical estimate. Offline circuit and
angle construction, classical reference computation, remote application
input acquisition and final presentation time remain outside the priced
instrument. This scenario is not a change to the frozen Grover surface-code
baseline or evidence that another fault-tolerant architecture is better.

## Reproduction, simulation and formalization

Use the locked Python 3.12 environment:

```bash
python scripts/generate_szegedy_detection.py
pytest tests/test_szegedy_detection.py
python scripts/generate_szegedy_detection.py --estimate
```

The [bounded notebook](../../notebooks/szegedy_detection.ipynb) exposes the
same planner, preparation, primitive counts and independent answer. Optional
local controls stay within the declared simulation bound. Static diagrams,
code and downloads work on the public site without a Python server; live
Python interaction needs a local or Binder kernel.

- [Complete measured trial](../../assets/generated/quantum-walks/szegedy-detection/measured-trial.qasm)
- [Actual controlled kernel](../../assets/generated/quantum-walks/szegedy-detection/controlled-walk-kernel.qasm)
- [Full joint checks](../../assets/generated/quantum-walks/szegedy-detection/validation.json)
- [Exact logical and confidence ledger](../../assets/generated/quantum-walks/szegedy-detection/logical-resources.json)
- [Generation provenance](../../assets/generated/quantum-walks/szegedy-detection/provenance.json)
- [Reproducible source packet and commands](../../assets/generated/quantum-walks/szegedy-detection/README.md)
- [File hashes and sizes](../../assets/generated/quantum-walks/szegedy-detection/manifest.json)

The module, prose and figures are original MIT work. Qiskit **2.6.2** supplies
circuit representation, decomposition and bounded Statevector/Operator
checks ([source](https://github.com/Qiskit/qiskit/tree/2.6.2),
[Apache-2.0 license](https://github.com/Qiskit/qiskit/blob/2.6.2/LICENSE.txt));
NumPy **2.5.4** supplies independent matrices and Fourier sums, and Matplotlib
**3.11.2** supplies the figures. Exact source hashes and environment versions
belong to the generated provenance. The classical matrices are answers for
the small verifier, never gates in the quantum program.

No local Lean, Rocq/Coq or other mechanized proof connecting this source,
its lowering and its confidence contract is reproduced. Witness finding,
general application predicates, hitting-time outputs and other walk
families require separate implementations and budgets. Their correctness
is not inherited from the present decision checks.

## References

```{bibliography}
```
