---
title: "Double-bracket quantum imaginary-time evolution"
description: "Literal bounded recursive preparation, phase-sensitive checks, interacting access and complete logical workloads."
downloads:
  - file: ../../notebooks/dbqite.ipynb
    title: "DB-QITE notebook"
  - file: ../../assets/generated/dbqite/download.zip
    title: "Circuits, checks and source package"
---

:::{note} Implemented ideal scope
The finite one-spin recursion and a two-spin interacting extension have actual
gate circuits and independent matrix/state checks. Larger circuits are
generated separately from simulation. Device shots, rotation synthesis,
physical estimates, general ground-state accuracy and formal implementation
correctness remain unexecuted. The notebook still requires the coordinator's
standard Jupyter-kernel and publication checks.
:::

## Motivation and intuition

Imaginary-time evolution reduces excited-state amplitudes. Its normalized
state transformation is nonlinear, so it cannot simply be inserted as a
unitary gate. Double-bracket QITE instead builds a unitary update from the
current preparation circuit and real-time Hamiltonian access
{cite:p}`recent_dbqite_2026,dbqite_arxiv_v2`.

For a dimensionless Hamiltonian $\bar H$ and
$\rho=|\psi\rangle\langle\psi|$, the continuous flow obeys

$$\frac{d|\psi\rangle}{d\tau}=[\rho,\bar H]|\psi\rangle,
\qquad\frac{d\langle\bar H\rangle}{d\tau}
=-2\operatorname{Var}_\psi(\bar H).$$

This gives a sign check for a small update. It does not by itself certify a
finite circuit, a hardware sampler or a target ground-state accuracy.

## Fundamental circuit and phase convention

Let $A_k|0^n\rangle=|\psi_k\rangle$ and
$\Pi_0=|0^n\rangle\langle0^n|$. Write $\theta_k=\sqrt{s_k}$.
The full commutator oracle is

$$G_{s_k}=e^{i\theta_k\bar H}e^{i\theta_k\rho_k}
e^{-i\theta_k\bar H}e^{-i\theta_k\rho_k}.$$

The source's prepared-state recursion uses

$$A_{k+1}=e^{i\theta_k\bar H}A_k e^{i\theta_k\Pi_0}
A_k^\dagger e^{-i\theta_k\bar H}A_k.$$

It uses **three** previous preparation/inverse calls, two Hamiltonian
evolutions and one all-zero phase operation. Operators act from right to
left. Chronologically, the constructor applies $A_k$, forward access
$e^{-i\theta_k\bar H}$, $A_k^\dagger$, the zero phase, $A_k$ and inverse
access $e^{i\theta_k\bar H}$.

The exact operator relation is

$$A_{k+1}=G_{s_k}A_k e^{i\theta_k\Pi_0}.$$

Only on $|0^n\rangle$ does the final factor become the scalar
$e^{i\theta_k}$. Replacing the whole operator by
$e^{i\theta_k}G_{s_k}A_k$ is incorrect on other inputs. The separate full
oracle constructor retains both projector phases and four preparation/
inverse calls; executing that oracle after $A_k$ uses five calls. Both
constructors have full complex-operator and controlled-input checks. QASM
retains scalar phases explicitly; no import round trip is claimed.

## Small circuits and independent answers

The default is

$$\bar H=I+\frac35 Z+\frac45 X,\quad A_0=I,\quad
s_k=\frac1{48},\quad k=0,1,2,3.$$

Its two energies are zero and two, with initial ground overlap $1/5$.
Hamiltonian access uses an explicit axis change:
chronological $R_Y(-\alpha),R_Z(2t),R_Y(\alpha)$ with
$\alpha=\operatorname{atan2}(4,3)$, retaining the identity phase $-t$.
No matrix is loaded as a quantum gate. The zero phase is
$X P(\theta)X$; larger systems use explicit all-one controlled phases
surrounded by X gates and ancilla-free primitive lowering.

![Actual one-update circuit with initial reset and Z readout](../../assets/generated/dbqite/small-circuit.svg)

Four updates have **360 preparation primitives**. The checked energy changes
from **1.6 to about 1.48692009**, and ground fidelity from **0.20 to about
0.25653996**. Full operator disagreement with an independently constructed
matrix recursion is below $10^{-13}$. Agreement with that recursion differs
from agreement with normalized imaginary-time evolution: their final state
trace distance is about **0.01089**. This is a modest finite improvement,
not preparation of a 90%-fidelity ground state.

![Finite energy and fidelity improvement under the specified small schedule](../../assets/generated/dbqite/finite-improvement.svg)

The interacting extension uses
$\bar H=2.2I+0.6(Z_0+Z_1)+0.8(X_0+X_1)+0.2Z_0Z_1$,
three steps $s=.03$, and 16 symmetric-product-formula slices per access.
Its **9,269 preparation primitives** match an independent dense product/
recursion reference below $10^{-11}$. Energy falls from 3.6 to about
3.35912814. The final operator differs from the exact-Hamiltonian DB-QITE
recursion by about $1.1\times10^{-6}$; that error is recorded separately.
The shift 2.2 is a simple declared input bound, not an exact zero-ground
promise, so the exact-access convergence theorem is not transferred.

The separate explicit Pauli-list API accepts up to 32 bounded nonidentity
terms, a declared identity coefficient and Strang slices. Its additional
two-spin fixture includes a YX term and actual Y readout rotations. Word
strings put qubit zero on the right. All terms, including every reset,
readout basis change and active-bit decoder product, are constructed and
counted; no general gap or initialization promise is inferred from the list.
An independently supplied literal initial circuit can also enter the update
API. Its preparation and every recursive inverse are charged. A numerical
check for such a supplied program requires a separately derived reference
matrix; a dense reference is never inserted as a quantum gate.
The inverse-compatible front end expands a supplied SX gate exactly to
H–S–H and charges the resulting primitive program; scalar phases and qubit
indices are preserved. Unsupported composite or Euler forms must first be
lowered with an appropriate explicit bound.
For a general Pauli list, the numerical low-energy cluster uses an explicit
$10^{-10}$ eigenvalue threshold. Its weight is a cluster diagnostic, not an
exact ground-state fidelity; a small gap can put excited states in that
cluster. Ground fidelity is reported separately only for the known gapped
local toy family.

The small checks cover dirty-input reset semantics, all occupied columns,
control-zero/control-one sectors, phase relations and the small-step energy
derivative. Classical exponentials/eigensystems are used only as independent
references. These Hamiltonians are easy classical teaching families; no
quantum advantage is claimed.

## Accuracy, convergence and variants

The inspected primary Theorem 17 assumes a unique zero-energy ground state,
$\|\bar H\|\ge1$, gap $\Delta>0$, initial fidelity $F_0>0$ and exact
Hamiltonian evolution. It uses

$$s=\frac{\Delta}{12\|\bar H\|^3},\qquad
q=1-sF_0\Delta,\qquad F_k\ge1-q^k.$$

Our local $n$-spin family has ideal norm $2n$, gap two and $F_0=5^{-n}$.
Its prescribed step is $1/(48n^3)$. The packet evaluates that ideal formula
with exact rational arithmetic, while explicitly withholding a theorem for
binary64 circuit realization, approximate access or physical faults. The
bound does not prove a high-fidelity target within the eight-update
materialization cap; no larger target schedule is called executed.

For the Strang extension, a conservative ideal-real access formula is
$\eta_H\le R e^x x^3/3$, with $x=\alpha|t|/R$ and coefficient norm
$\alpha$. It follows by matching degree-two Taylor terms and bounding both
third-order tails. The preparation-replacement recurrence is
$\delta_{k+1}\le3\delta_k+2\eta_{H,k}$. This includes access replacement
only. It does not cover DB-QITE commutator discretization, floating
realization, rotation synthesis, sampling or faults. Positive bounds that
underflow the supported numeric range are refused rather than reported as
exact zero.

Empirically selected steps, higher-order commutators and a nontrivial
variational $A_0$ need their own correctness and cost contracts. A recent
probabilistic DB-QITE preprint is an **abstract-level lead**, with a depth/
postselection tradeoff; its protocol and code remain unimplemented here
{cite:p}`dbqite_probabilistic_lead_2026`. No full-text or peer-reviewed
successor review is claimed for that lead.

## End-to-end resource analysis

Let $C_k$ be the actual preparation primitive count, $E_k$ one literal
Hamiltonian access and $P_k$ the lowered zero phase. Without cancellations,

$$C_{k+1}=3C_k+2E_k+P_k.$$

For constant steps and costs,
$C_L=3^L C_0+(2E+P)(3^L-1)/2$. Reusing a Python circuit description does
not remove physical instruction copies. The [generated scaling record](../../assets/generated/dbqite/scaling.json)
varies $n=1,2,3,4,6,8$ and $L=1,2,4$ at the declared ideal-theorem step.
Every accepted row includes an actual primitive QASM. Larger rows have no
simulator or physical-estimate claim; the $n=8,L=8$ cap outcome is retained.
The varied initial fidelity and step mean this is a source-size study, not
a matched reached-accuracy comparison.

Every level also expands the forward and inverse evolution times. For a
constant step $s$, the final program invokes the initial preparation or
inverse $3^L$ times, uses $(3^L-1)/2$ forward evolutions and the same number
of inverse evolutions, and has absolute evolution-parameter sum
$\sqrt{s}(3^L-1)$. This is a parameter-work count, not physical elapsed time.

![Actual source cost of the uncancelled recursive preparation](../../assets/generated/dbqite/recursive-source-cost.svg)

A retained-state output starts with $n$ literal resets and retains its $n$
target wires. An energy-of-prepared-state output uses fresh complete copies
in X and Z groups. For $N$ shots per group, the packet charges $2N$
preparations, $2nN$ resets, $2nN$ readouts, every basis change, and actual
weighted decoding/edge-product work. These shots are **proposed**, not
executed device or PRNG samples. Under ideal IID group readout, the summed
Hoeffding radius is

$$\left(1.4n+|J|(n-1)\right)
\sqrt{\frac{2\log(4/\delta_S)}{N}}.$$

For an arbitrary Pauli list, the current implementation uses one fresh
measurement group per term. With $m$ groups and common shot count $N$, its
radius is $\sum_j|c_j|\sqrt{2\log(2m/\delta_S)/N}$. More efficient commuting
grouping would need a distinct implemented readout and resource contract.

This estimates the finite prepared state's energy, not the ground energy.
Its sampling radius excludes preparation bias, synthesis and faults.
Classical step selection, coefficient handling, compilation and estimator
latency remain separate unmeasured costs.

The finite-count decoder accepts bounded integer-word histograms with the
actual qubit-to-classical-bit readout map. It returns an exact rational
weighted energy and a conditional ideal-IID radius. Supplied classical
counts do not certify their quantum origin, IID premise or upstream histogram
aggregation; no synthetic count fixture is called device evidence.

Actual Clifford+T words and certified synthesis allowances remain **unavailable**. The original packet supplies no complete surface-code estimate; the separate study below evaluates conditional costs for the energy of the specified finite prepared state. Continuous rotations cannot be
silently priced as validated T gates. Schematically, protected data space
depends on $nd^2$ plus factories; time depends on compiled demand, factory
rates, reset/readout, routing and classical control, multiplied by all
preparations. No new factory search or synthesis runs, and the book's frozen
surface-code baseline is unchanged. Any co-design comparison must hold
Hamiltonian, prepared input, output, accuracy and failure fixed.

```{include} ../../fragments/resources/20261125/dbqite-original-procedure-fidelity.md
```

```{include} ../../fragments/resources/20261125/double-bracket-qite-surface.md
```

## Reproduction, limits and formalization
```bash
python scripts/generate_dbqite.py --output-dir artifacts/dbqite-fresh
python -m pytest -q tests/test_dbqite.py
python scripts/generate_dbqite.py --n 6 --updates 2 \
  --no-sim --no-figures --no-scaling --output-dir artifacts/dbqite-n6
python scripts/generate_dbqite.py --pauli-json input.json --step .03 \
  --updates 2 --no-figures --no-scaling --output-dir artifacts/dbqite-pauli
```

The optional JSON input has exactly `n`, `identity`, `slices`, and `terms`;
each term has a finite `coefficient` and an `IXYZ` `word` of length `n`.
The source generator requires an explicit empirical step for that approximate
access. A general Pauli input is not substituted into the local exact-access
convergence theorem.

The independent caps are eight system wires, 32 terms, eight updates and
100,000 materialized primitives; dense validation stops at four system
wires, four updates and 20,000 primitives. The producer requires a new empty
output directory, captures sources before imports and rechecks them at the
end. Its [manifest](../../assets/generated/dbqite/manifest.json), literal
QASM, logical workloads, references and code snapshots accompany the
download. No source commit certificate is claimed for this staging packet;
exact file hashes bind its implementation.
The producer checks its 64-MiB payload budget incrementally before writing
each file. The manifest, archive and total packet have separate explicit
allowances; exceeding a limit retains prior files as failed output and never
overwrites earlier evidence.

The notebook provides bounded optional kernel controls, separate from
static rendering. Circuit construction and exact lowering use Qiskit core
2.6.2 (Apache-2.0); arrays/references use NumPy 2.5.4 and SciPy 1.18.1;
original figures use Matplotlib 3.11.2. The implementation is original MIT
work with the locked Python 3.12 environment. Qrisp results in the paper
have not been reproduced or adopted as this implementation. No Lean
formalization, sampler proof or source-to-theorem correspondence has been
reproduced.

## References

```{bibliography}
```
