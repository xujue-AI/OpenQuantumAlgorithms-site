---
title: "Finite output contract for a tuned full-XX bath"
description: "An exact constant-pulse replacement channel, finite-bit thermal input and bounded Clifford circuit checks."
---

:::{note} Implementation status: a distinct bounded finite model

This new tuned **constant-pulse**, noninteracting-spin model has an explicit
Clifford circuit, exact channel and finite bath-law error argument, independent
one-spin Hamiltonian checks and complete tiny reset/readout checks. It does
not replace or validate the historical Gaussian/GL17 bath or the interacting
local-spin pulse. The reusable-bath paper supplies the forward-interaction
context {cite:p}`frontier_thermal_bath_2026`; its general mixing theorem and
weak-coupling assumptions are not reproduced by this specialized construction.
Physical calibration and hardware confidence remain uncomputed; the separate study below evaluates conditional fault-tolerant resources. The existing [bath](reusable-bath.md) and
[local-spin](reusable-bath-local-spin.md) results retain their original scope.
:::

## A full-XX pulse with an exact finite answer

Use one system S and one reusable bath E, with $\hbar=1$:

$$
H=\tfrac12Z_S-\tfrac12Z_E+\tfrac1{\sqrt3}X_SX_E,
\qquad t=\frac{\pi\sqrt3}{2}.
$$

The Hamiltonian retains **both** XX transitions. In the even basis
$\{|00\rangle,|11\rangle\}$ it is $X/\sqrt3$, so its evolution is $-iX$.
In the odd basis $\{|01\rangle,|10\rangle\}$ it is $Z+X/\sqrt3$, whose
eigenvalues are $\pm2/\sqrt3$; this sector therefore evolves to $-I$.
The counter-rotating transition is canceled by a revival, not removed from
the Hamiltonian. There is no Trotter discretization or Gaussian frequency law.

Thus the full evolution is
$U=-X_S\,\mathrm{iSWAP}_{S,E}\,X_S$. The source expands
$\mathrm{iSWAP}=\mathrm{SWAP}(S\otimes S)CZ$: CZ is H–CX–H and SWAP is three
CX gates. It conjugates by system X and implements the global minus using
the exact X–Z–X–Z word. All **14 primitive Clifford gates**, including the
phase word, remain in the exported QASM. No dense unitary is appended.

```python
from openquantum.simulation.bath_finite_contract import collision_circuit
collision_circuit().draw("text", fold=100)
```

[Actual collision QASM](../../assets/generated/simulation/bath-finite-contract-20261118-checked/collision.qasm)
and [the circuit drawing](../../assets/generated/simulation/bath-finite-contract-20261118-checked/collision.txt)
show this exact word; the
[executable notebook](../../notebooks/history/simulation_bath_finite_contract.ipynb)
contains a tiny independent Hamiltonian comparison.

```{figure} ../../assets/generated/simulation/bath-finite-contract-20261118-checked/collision.svg
:name: bath-tuned-full-xx-collision
:alt: Fourteen explicit X, Z, H, S and CX operations implementing the full tuned XX collision, including the final phase word.

Original drawing of the actual two-wire unitary word. Initialization, bath
choice, discard/reset and readout are present in the full trial exports and
resource ledger rather than this unitary-only excerpt.
```

## Channel, input law and output error

For bath state $\operatorname{diag}(1-q,q)$, the four Kraus operators are

$$
-\sqrt{1-q}|1\rangle\langle1|,\quad
-i\sqrt{1-q}|1\rangle\langle0|,\quad
-i\sqrt q|0\rangle\langle1|,\quad
-\sqrt q|0\rangle\langle0|.
$$
They satisfy $\sum K^\dagger K=I$ and give
$\Phi_q(\rho)=\operatorname{Tr}(\rho)\operatorname{diag}(q,1-q)$, including
off-diagonal inputs. The finite channel has zero contraction after one
collision. For $q=p_\beta=(1+e^\beta)^{-1}$ this is exactly the Gibbs state
of $H_S=Z/2$; with pure bath zero it is exactly the ground projector.
This proves the finite model's input independence and stationarity, rather
than inferring them from a small numerical residual.

Conditional on fresh independent uniform b-bit draws, the digital protocol uses one draw per thermal
site and sets its bath bit to one only below an explicit integer threshold.
It then prepares that bit with reset and, when required, X. For exact rational
$0\le\beta\le8$, positive Taylor terms and the geometric tail

$$
S_N\le e^\beta\le S_N+
\frac{\beta^{N+1}/(N+1)!}{1-\beta/(N+2)}
$$
enclose $p_\beta$ by exact rational arithmetic. Here $N=64$. The threshold
is $\lfloor2^b p_{\rm lower}\rfloor$, so $q$ is the implemented dyadic
probability. The target Z-mean bias is bounded by
$2\max(|q-p_{\rm lower}|,|q-p_{\rm upper}|)$.
No rounding interval or numerical matrix comparison is called a proof.

For the recorded $\beta=1$, b=20 case, the threshold is 282,005 out of
1,048,576. The retained exact upper bound on finite-law Z bias is less than
$10^{-6}$. The ideal pulse/compilation/splitting error of this
Clifford realization is zero; analog calibration and physical faults have
their own excluded contracts. A fixed individual-site Z mean with sampling
error 0.03 and sampling failure 0.05 uses **8,198 independent complete
preparations**. Exact Taylor bounds also verify its Hoeffding inequality.
The total ideal mean error is below 0.030002, within 0.05.
These are evaluated ideal-iid sampling bounds, **not an executed sampling
population**. A seeded schedule does not certify physical randomness or iid
readout. Simultaneous means require a different confidence allocation.

## Complete source and resource accounting

The generator supports n independent copies of $Z/2$ with one reused bath.
With fresh independent bath draws, applying the replacement once to each site produces the tensor-product
dyadic Gibbs state even from correlated inputs. There is no interacting
chain or general many-body mixing claim. This diagonal product target also
permits direct classical sampling; no computational advantage is claimed.

For n systems and x recorded bath-one choices, the full measured preparation
contains 14n collision gates, x bath X gates, 2n+1 resets and n readouts:
**17n+1+x** instructions on n+1 wires. Thermal populations have fresh choices,
so P trials have a range between P(17n+1) and P(18n+1), rather than copying
one schedule's x. The source includes every input reset, bath preparation,
coupling and phase word, bath discard/reset and terminal measurement. There
is no herald, rejected branch or retry. The chosen logical source uses no
arbitrary rotations or T states; it therefore requires no non-Clifford
rotation synthesis. Routing, protected-patch/reset/readout/controller/idle
costs, physical qubits and runtime were uncomputed in the original packet; the separate finite-bath study below evaluates conditional resource costs. No comparison
or improvement against the frozen surface-code baseline is supplied.

Source construction is bounded at n=64 and 4,096 instructions. The independent
dense checker is separately limited to n=3, four joint wires. The actual
n=1,2,3 exported streams have joint-density checks; the executed
source cases n=4,16,64 are **generation only**.

```{include} ../../fragments/resources/20261125/bath-finite-contract-surface.md
```

```{include} ../../fragments/resources/20261125/bath-finite-contract-replay-closure.md
```

## Retained checks and sources
On November 18, 2026, 17 focused tests passed. An independent SciPy exponential
of the complete four-by-four Hamiltonian differs from the actual Clifford
word by at most $2.54\times10^{-16}$. All matrix units and all four Kraus
outcomes were checked at five temperatures. Nine complete n=1,2,3 preparation
fixtures start from external all-ones input and retain every reset; their
largest final joint-state discrepancy is $1.00\times10^{-15}$.
These are numerical diagnostics beside the analytic channel and exact
rational inequalities, not SDK or hardware error certificates.

[Results](../../assets/generated/simulation/bath-finite-contract-20261118-checked/results.json),
[manifest](../../assets/generated/simulation/bath-finite-contract-20261118-checked/manifest.json),
[source](../../assets/generated/simulation/bath-finite-contract-20261118-checked/sources/bath_finite_contract.py),
[producer](../../assets/generated/simulation/bath-finite-contract-20261118-checked/sources/generate_bath_finite_contract.py)
and [tests](../../assets/generated/simulation/bath-finite-contract-20261118-checked/sources/test_bath_finite_contract.py)
retain the executed source hashes. The final fresh producer binds all three
selected source files byte for byte to execution HEAD
`59d28e288cb18a80f3fb9cc29d8dace77f2abd0d`; their first source commit is
`f111aa39e449aeea4b86d1d7505f9be6004de5be`. Earlier uncommitted producer
records remain private and are not attributed to a later source commit. The generated module
snapshot can be imported directly from its sources folder; the producer's
repository-mode replay requires the full selected source tree and a fresh
output directory.

The checks used Python 3.12.14, Qiskit 2.6.2, NumPy 2.5.4 and SciPy 1.18.1
{cite:p}`sim_qiskit_262,sim_scipy_1181`, with the
[locked environment](../../assets/generated/simulation/bath-finite-contract-20261118-checked/requirements-lock.txt)
and the project's [MIT license](../../assets/generated/simulation/bath-finite-contract-20261118-checked/LICENSE.txt).
The circuit, derivation and explanations are original. No paper figure,
benchmark, general paper theorem or physical advantage is adopted.
