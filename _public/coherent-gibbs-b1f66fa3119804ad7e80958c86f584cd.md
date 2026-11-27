---
title: "Coherent Gibbs preparation: exact-grid marking and Gaussian Fourier access"
description: "Two distinct bounded coherent Gibbs circuits for independent energy projectors, with explicit access, heralding and observable workloads."
---

:::{note} Implementation status: restricted actual circuits

Two original circuit constructions are implemented on a specified independent-
projector family. Eight small cases have full coherent source/primitive and
independent Gibbs-reference checks; two wider cases are source generation
only. The first uses exact-grid phase estimation and Boltzmann rejection from
the Poulin–Wocjan construction. The second implements Chowdhury–Somma's
Gaussian Fourier access to the square-root Hamiltonian for projector factors.
They are distinct from the [classical diagonal loader](gibbs-preparation.md)
and the [Pauli-power Taylor filter](thermal-filter.md).

General-H access, unknown partition-function estimation, the papers' complete
complexity guarantees, certified synthesis and physical resources remain
open. This easy model also permits direct classical Gibbs sampling; no
quantum advantage or generic low-temperature guarantee is claimed.
:::

## Task, access and output

Let $\Pi_j=(I-Z_j)/2$ and use

$$
H=\sum_{j=0}^{n-1}g_j\Pi_j,\qquad
g_j=t_j/2^m>0,\qquad \sum_jt_j<2^m.
$$

The integer grid and strict energy range ensure that $U=e^{2\pi iH}$ has
nonwrapping exactly representable $m$-bit phases. The checked two-spin example
uses $t=(1,2)$, $m=2$ and $\beta=4$, in a unit energy period. It starts from
zero, prepares $n$ Bell pairs between system and reference, and applies the
coherent filter only to the system. Success means every access auxiliary is
measured zero. Tracing/discarding the reference yields the thermal system;
complete measured attempts return all system Z bits regardless of success.
Classical selection keeps only heralded trials and restarts the known input
after failure.

The known independent projectors and their gap coefficients are the input
access contract. The code does not compute an eigenbasis to build a gate.
Every controlled phase, controlled RX, coefficient-loading RY, inverse and
reflection is lowered to visible Clifford/CX/RX/RY/RZ instructions. Dense
matrix exponentials are used only by the separately bounded reference.

## Poulin–Wocjan: mark, reject and uncompute

Poulin and Wocjan prepare a maximally entangled input, mark energy with phase
estimation, apply Boltzmann rejection and use known-input amplitude
amplification {cite:p}`sim_gibbs_poulin_wocjan_2009`. Here controlled powers of
$U$ are explicit gates

$$
CP(2\pi g_j2^k)_{c_k,j}.
$$

An original inverse QFT marks the energy integer. A clock-controlled RY on a
zero flag has angle $2\arccos e^{-\beta E/2}$, so its **zero** amplitude is
$e^{-\beta E/2}$, matching the paper's accepted-bit convention. The exact
inverse QPE clears the energy register. The accepted purification is

$$
\frac1{\sqrt{Z_\beta}}\sum_x e^{-\beta E_x/2}|x\rangle_S|x\rangle_R,
\qquad p=Z_\beta/2^n.
$$

Exact spectral-grid marking removes the paper's approximate-QPE and median
error analysis for this endpoint. It does not implement those procedures or
inherit their general complexity. No unknown partition function is estimated
by this example: the independent reference can evaluate it classically.

```{figure} ../../assets/generated/simulation/coherent-gibbs-final-20261118/qpe-one-spin-source.svg
:name: coherent-gibbs-qpe-source
:alt: Original one-system Bell preparation, phase-estimation clock, clock-controlled Boltzmann flag rotation and inverse phase estimation.

Original drawing of the checked one-spin, unamplified source. Controlled-gate
symbols group the actual primitive decomposition supplied in the QASM; the
figure performs no separate quantum simulation.
```

## Chowdhury–Somma: square-root access and Fourier LCU

Chowdhury and Somma replace phase estimation with Gaussian Fourier LCU of a
square-root Hamiltonian {cite:p}`sim_gibbs_chowdhury_somma_2017`. For one positive
projector term $h_j=g_j\Pi_j$, their enlarged Hamiltonian reduces to

$$
\widetilde H_j=\sqrt{g_j}\Pi_j\otimes X_a,
\qquad
e^{-\beta h_j/2}\otimes|0\rangle_a
=\frac1{\sqrt{2\pi}}\int e^{-y^2/2}
e^{-i\sqrt\beta y\widetilde H_j}|0\rangle_a\,dy.
$$
The generator implements the integrand by an actual system-controlled RX of
angle $2\sqrt{\beta g_j}y$, further controlled by the Fourier label. It loads
positive Gaussian weights with an explicit RY/CX tree, applies every signed
controlled evolution, and unprepares the label register. A symmetric odd
mesh $y_\ell=\ell\Delta y$, $-J\le\ell\le J$, is padded with one zero-weight
label. The raw mass remains explicit:

$$
\gamma_\ell=\Delta y\,e^{-y_\ell^2/2}/\sqrt{2\pi},\qquad
\Gamma=\sum_\ell\gamma_\ell.
$$
Because PREPARE normalizes by $\Gamma$, the all-zero selected block is the
**normalized finite quadrature**, rather than the raw quadrature or exact
Gaussian integral. Its excited amplitude is

$$
f_j=\sum_\ell(\gamma_\ell/\Gamma)
\cos(\sqrt{\beta g_j}y_\ell),\qquad f_j(0)=1.
$$
Symmetry cancels the auxiliary sine component in the ideal selected block.
The accepted probability is $2^{-n}\prod_j(1+f_j^2)$ and the system Gibbs
weights are approximated by products of $f_j^2$. The independent factors
commute, so filtering them separately is a valid specialization; it does not
construct the general noncommuting global square-root oracle. Parameters with
nonpositive finite excited amplitude are refused rather than changing the
purification's relative signs or clipping its coefficients. The finite mesh
Gibbs bias is retained and can exhaust the requested observable allowance.

```{figure} ../../assets/generated/simulation/coherent-gibbs-final-20261118/gaussian-one-spin-source.svg
:name: coherent-gibbs-gaussian-source
:alt: Original single-projector Gaussian coefficient preparation, signed controlled RX access to the enlarged Hamiltonian and coefficient unpreparation.

Original source drawing of the one-spin, two-bit coarse Gaussian mesh.
All signed controlled evolutions and coefficient unpreparation are present.
This coarse source illustrates access and does not claim exact Gibbs weights.
```

## Amplification, reset and complete observable work

Both circuits support zero through three fixed known-input amplification
rounds. Each round includes the all-zero auxiliary reflection, the complete
preparation inverse, a reflection about the original full zero input and the
preparation again. The phase is retained. With initial success $p$,

$$
p_r=\sin^2((2r+1)\arcsin\sqrt p).
$$

The accepted direction is preserved up to a sign; overrotation can lower
success. Every full attempt initializes all wires, applies all $2r+1$
preparation/inverse bodies and reflections, measures every access auxiliary,
resets/discards each reference wire, and measures the system. Failure pays
that same complete workload. The code does not try to restore an unknown
input after failure.

All system Z means can be estimated together from the same accepted
computational-basis samples. For finite-filter numerical target bias $b$ and
requested mean error $\epsilon$, the conditional ideal-Born workload uses

$$
N=\left\lceil\frac{2\log(2n/\delta_s)}{(\epsilon-b)^2}\right\rceil,
\qquad
R=\left\lceil\frac{\log(\delta_h/N)}{\log(1-p_r)}\right\rceil,
$$

with $R=1$ when $p_r=1$. The first union bound covers all Z means; the second
covers exhausted retry slots. At most $NR$ **complete** attempts are charged.
No sampling population was executed. The floating finite-filter bias and
success calculations are conditional numerical model quantities, not
certified error intervals or hardware confidence statements. A new synthesis
or physical-fault allowance cannot be hidden in this sampling budget.

## Bounded checks and scaling

The retained grid contains eight actual small coherent checks, on one or two
system spins and at most 14 total wires. It checks the full known-input
prepared source state against its primitive realization, actual selected density
against an independent finite-filter answer, and the Gibbs target against a
normalized matrix exponential. Separate tests check every exact-grid energy,
both single-spin full-operator phases, zero-padding/normalization, amplification, source
refusals and initialization/reference discard/readout chronology. No dense
matrix is appended as a quantum operation.

Two larger cases emit four-system QPE and three-system Gaussian-LCU sources
without state or channel simulation. Materialization admits at most four
systems, six energy bits, five Gaussian-label bits, 18 total wires and
250,000 lowered primitives; the intersection of these guards applies.
Amplified reflections stop at 12 wires. Dense Gibbs references stop at two
systems, statevector checks at 14 wires, and projected attempts at $10^9$.
The aggregate eight-MiB artifact-payload check happens after writes, with a
separate three-MiB check per QASM. It is not a continuous hard output or
peak-memory certificate.

For QPE, Hamiltonian access uses $nm$ controlled phases per direction plus
the QFT. Boltzmann loading explicitly enumerates all $2^m$ energy labels; it
is not reversible efficient arithmetic. For Gaussian LCU, each independent
factor uses $O(2^\ell)$ loading and signed SELECT operations. Actual lowered
counts and complete repetitions are recorded per case, separately from these
scaling descriptions. No paper-level asymptotic speedup is adopted.

**Actual Clifford+T words and synthesis certificates remain absent. Routing, reset/readout, controller/idle, factory and physical costs were unpriced in the original packet; the separate study below evaluates conditional complete-source candidates.** The [static estimator](../../appendices/fault-tolerance.md)
rejects these reset/measurement instruments. A suitable complete instrument
model is required before a physical projection, and the frozen surface-code
baseline remains unchanged. Classical loading, compilation and selection
costs must also be disclosed in such a projection.

```{include} ../../fragments/resources/20261125/coherent-gibbs-surface.md
```

## Sources and replay
- [Original generator](../../assets/generated/simulation/coherent-gibbs-final-20261118/generate_coherent_gibbs.py), [module](../../assets/generated/simulation/coherent-gibbs-final-20261118/coherent_gibbs.py), [results](../../assets/generated/simulation/coherent-gibbs-final-20261118/results.json) and [manifest](../../assets/generated/simulation/coherent-gibbs-final-20261118/manifest.json).
- [Locked environment](../../assets/generated/simulation/coherent-gibbs-final-20261118/requirements-lock.txt) and [MIT license](../../assets/generated/simulation/coherent-gibbs-final-20261118/LICENSE.txt).
- [Saved-evidence notebook](../../notebooks/history/simulation_coherent_gibbs.ipynb).

Place the two Python files, lock and license together for standalone replay,
or use the repository's generator. Each new run requires an absent output
directory and its own bounded execution. The recorded environment is Python
3.12.14, Qiskit 2.6.2, NumPy 2.5.4 and SciPy 1.18.1; exact Qiskit/SciPy
source and licenses are cited {cite:p}`sim_qiskit_262,sim_scipy_1181`.
The circuits and source figure are original; no paper figure or benchmark
code was copied. Source hashes identify the actual run even when edits were
uncommitted; that fact is retained rather than inventing a matching commit.
