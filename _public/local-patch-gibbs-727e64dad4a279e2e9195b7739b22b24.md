---
title: "Local-patch Gibbs channels"
description: "Gaussian filtered jumps, coherent correction and compiled single-ancilla channels on bounded graph patches."
---

:::{note} Implementation status: bounded local-circuit route

An original implementation constructs graph patches, their Gaussian filtered
jumps and coherent corrections, then compiles the paper's single-ancilla
short-time gadget into explicit rotations and CX gates. Independent checks
cover one and two system qubits, all ancilla outcomes and actual two-round
reset circuits. Larger sources have separate materialization limits.

The local compiler stops at two system qubits per patch. General growing-radius
truncation, high-temperature mixing, certified synthesis and physical-resource
comparisons remain **open**. A small full patch or a radius-zero source does
not establish the paper's general Gibbs-preparation guarantee.
:::

:::{note} Retained snapshot and current lowering policy

The downloadable packet's figure, QASM and numerical records, and the
companion notebook's recorded outputs, retain the original snapshot committed
as `27575a3cb13fd0161b18196fa706ff430f12b9b5`. The packet records producer
revision `f83d7188139ad5a879a89fdd1cbdd417497785cc`. That snapshot called the
Qiskit compiler without explicitly setting `qubits_initially_zero=False`.

Current library revision `6c409c2e28c7b07b36bc18f48f09326e00fe6211` sets that
argument to `False`. Ten separate tiny regressions compare complete complex
operators with raw targets, including occupied/coherent environments,
back-to-back reuse and controlled-plus phase fixtures. They retain global
and control-relative phases without phase alignment, on at most four qubits.
Those regressions do not replay this packet or renew its larger source
examples. The retained outputs have not been resynthesized or relabeled as
results of the current compiler policy.
:::

## Task and intuition

Hahn, Sweke, Deshpande and Shtanko's local-circuit method restricts a quasilocal
Gibbs generator to spatial patches, samples short-time local channels and
compiles their dilations {cite:p}`frontier_thermal_local_circuits_2026`.
The environment is discarded after each interaction. It is not a success
herald: both environmental outcomes contribute to the system channel.

Here the input is an explicit real, at-most-two-local Pauli Hamiltonian on a
finite graph, inverse temperature $\beta$, graph-ball radius $r$, step $\tau$
and number of fresh randomized rounds $K$. The known system input is reset
zero or plus. The output is the finite randomized channel's system state and
one $Z_0$ mean; complete source trials also retain all final Z bits.
Pauli-label character $i$ acts on $q_i$, with $q_0$ the least significant
basis bit; final measurements map $q_i$ to $c_i$.
This is distinct from replacing a spin with a classical heat-bath sample.

The worked two-spin Hamiltonian is noncommuting:

$$
H=0.6Z_0+0.35X_0+0.4Z_1+0.2X_1+0.25Z_0Z_1.
$$

We use $\beta=1$, $\tau=0.1$ and $K=256$ for its finite output comparison.
Radius one includes the whole two-spin graph. A separate radius-zero example
uses $H_{\rm chain}=0.6(Z_0+Z_1)+0.25(X_0+X_1)+0.25Z_0Z_1$; its truncated
generator omits the bond and is compared with the full generator for that
same chain instance. These are separate worked instances rather than a
matched radius sweep. Source-only examples include twelve spins in
disconnected dimers and a radius-zero chain; neither is a large-state
simulation or a uniform accuracy claim.

## Patch access and filtered generator

For center $a$, compute the **actual graph ball** $B_a(r)$ and retain only
Hamiltonian terms whose whole support is contained in it:

$$
H_{a,r}=\sum_{\operatorname{supp}(h_X)\subseteq B_a(r)}h_X.
$$

For each local $A_{a,\alpha}=X_a,Y_a,Z_a$, resolve it into Bohr-frequency
components $A_\nu$ of that patch Hamiltonian. The chosen filter and correction
are

$$
L=\sum_\nu e^{-(\beta\nu)^2/8-\beta\nu/4} A_\nu,
\qquad
G=-\frac{i}{2}\sum_\nu\tanh(-\beta\nu/4)(L^\dagger L)_\nu.
$$

Both use the truncated Hamiltonian. The filter prefactor is explicitly one;
we do not inherit a different temperature-dependent rate normalization from
a published resource estimate. This Gaussian/KMS construction and its
coherent correction follow the referenced generator convention
{cite:p}`frontier_thermal_local_circuits_2026,frontier_thermal_chen_2025`.

The patch data are supplied classically as Pauli coefficients. Our bounded
local compiler forms matrices of dimension at most four, computes the
filtered jump and correction, and synthesizes a local unitary of dimension
at most eight into RX/RY/RZ/CX primitives. This constant-size preprocessing
is part of the algorithm ledger. It is not free access to a global dense
Hamiltonian or an opaque channel gate. A growing patch would make this dense
preprocessing exponential; this compiler refuses it.

## Actual single-ancilla circuit

With the environment ordered after the local system bits, the gadget is

$$
U_\tau=\exp\left[-i\left(
\sqrt{\tau}\begin{pmatrix}0&L^\dagger\\L&0\end{pmatrix}
+\tau\begin{pmatrix}G&0\\0&G\end{pmatrix}\right)\right].
$$

The two square-root factors in the paper's equivalent $O_\tau$ expression
must be retained. Replacing the outer $\sqrt\tau$ by $\tau$ would simulate a
different generator. The environment starts in zero, the complete compiled
unitary acts, and an unobserved reset discards its outcome. For $e=0,1$,
$K_e=\langle e|U_\tau|0\rangle$ contributes to the channel.

```{figure} ../../assets/generated/simulation/local-patch-gibbs-20261118/local-patch-gadget.svg
:name: local-patch-gibbs-gadget
:alt: Original two-wire single-site Gaussian-jump gadget with explicit ancilla reset, RX, RY, RZ and CX operations and final ancilla reset.

Actual single-site Z-jump source for $H=0.6Z+0.25X$, $\beta=1$, $\tau=0.1$.
All local primitive gates and the two environment resets are shown. The
drawer rounds displayed angles; full stored parameters and the overall
phase remain in the source record. This is our circuit, not a paper figure.
```

Every round independently samples a uniform site and a uniform X/Y/Z axis.
Our time convention targets the **average** generator
$\overline{\mathcal L}=(3n)^{-1}\sum_{a,\alpha}\mathcal L_{a,\alpha}$.
Thus $K$ rounds correspond to finite digital time $K\tau$ in that convention.
The factor $3n$ is not silently omitted. A frozen seeded schedule is one
conditional circuit; fresh independent schedules give the averaged channel
power $\Phi^K$.

The [saved-evidence companion](../../notebooks/simulation_local_patch_gibbs_saved.ipynb)
uses the fixed verifier for `--packet local-patch-gibbs` and displays retained
scope without importing the scientific implementation or replaying a circuit.
The [source download](../../assets/generated/openquantum-code.zip) retains
`notebooks/history/simulation_local_patch_gibbs.ipynb` as a historical download with
four executed cells: actual tiny preparation, independent channel checks and
the projected observable budget. Rerunning that original notebook against
the current library is a new scientific execution with separate provenance.
The source and generator are in the
[code download](../../assets/generated/openquantum-code.zip); the retained
packet also contains its exact original implementation snapshot.

## Independent finite checks

The reference uses a separate 64-node Gaussian time quadrature for the
filtered jump, rather than the producer's spectral weighting. It constructs
the coherent correction, all Kraus outcomes and the Liouvillian separately.
An independent matrix-series gadget checks the primitive channel. The actual
two-round SDK density path includes all initialization and environment resets,
starting from an external all-ones state to exercise preparation.

The retained snapshot's three checked cases distinguish a full patch from a
truncated one:

| Case | Complete source primitives | Finite Gibbs $Z_0$ bias | Gibbs trace distance |
|---|---:|---:|---:|
| One-spin full patch | 4,013 | 0.00927075 | 0.00560802 |
| Two-spin full patch, radius one | 23,543 | 0.00707782 | 0.00634225 |
| Separate symmetric two-spin chain, radius zero | 4,013 | 0.08755777 | 0.11170849 |

These are numerical finite-output diagnostics, not interval certificates or
uniform preparation bounds. The radius-zero local-versus-full generator
Frobenius discrepancy is about 0.32919. Good circuit/reference agreement does
not remove that truncation error. Long outputs use small averaged-channel
powers; the complete K-round gate stream was emitted but not evolved.

The [results](../../assets/generated/simulation/local-patch-gibbs-20261118/results.json)
retain raw jumps, corrections, both Kraus blocks, endpoint matrices and all
reference metrics. Raw roundoff is preserved. The
[manifest](../../assets/generated/simulation/local-patch-gibbs-20261118/manifest.json)
binds sources, QASM, figure, lock and license.

The retained files use stock `qasm2.dumps`, with overall source phases stored
separately in the records. Stock QASM omits global-phase information; this
packet claims neither phase preservation under coherent control nor equality
to the original IEEE parameter values. The current phase helper also
refuses U-family aliases; it has not produced or validated a revised phase
companion for this packet. These unchanged words retain their stated
unconditioned channel/reset/readout scope.

## Scaling, full repetitions and exclusions

The generator supports $1\le n\le64$, $1\le K\le1024$, $\beta\in[0,4]$,
$\tau\in[10^{-6},0.25]$ and $r\in\{0,1,2\}$. It accepts at most 192
two-local Pauli terms, with individual coefficients in $[-4,4]$ and local
coefficient sum $\sum|c|\le8$. Each graph patch must have at most two system
qubits. Complete sources are capped at 250,000 primitives and 16 MiB per QASM
file; all bounds must hold together. The dense checker stops at two system
qubits and requires $\beta\sum_{\rm global}|c|\le8$ for its time-quadrature
exposure. On a radius-one chain, an
interior ball contains three sites and is therefore refused; an adjacent
bond is not substituted for the required ball. Disconnected dimers permit
radius-one sources at larger n within the same local cap.

A full preparation has $n+1$ initial resets, $K$ end-of-round environment
resets, optional n H gates for plus input, every local primitive and n final
readouts. Source accounting is joined to the actual emitted circuit.
Different sampled blocks have different gate counts, so fresh repetitions
use the recorded minimum/maximum complete-trial range rather than copying
one schedule's count. Local preprocessing records the distinct matrix
dimensions, eigendecomposition/exponential/compiler calls and measured cache
creation work; repeated rounds reuse those local entries.

For one finite-circuit Z mean, error 0.05 and sampling failure 0.05 require
2,952 independent complete preparations by Hoeffding. This is a projected
population, not an executed shot experiment. Each trial has fresh site/axis
choices, initialization, all environment resets and readout; the ledger
counts every operation and logical random call. This budget covers the finite
output mean, not the separate Gibbs-target bias.

Arbitrary-angle Clifford+T synthesis and its error certificates, code/factory
models, routing, controller/idle/reset/readout noise and timing, classical
draw latency and final averaging time were **uncomputed or excluded in the original packet**. The separate study below evaluates conditional finite-output costs and preserves unachieved Gibbs targets.
The existing surface-code baseline is unchanged. No physical-resource
ranking or quantum advantage is claimed. The
[fault-tolerance appendix](../../appendices/fault-tolerance.md) explains the
instrument and synthesis contracts needed for later physical accounting.

The paper's growing-radius and high-temperature guarantees require its
locality, Lieb–Robinson, gap and mixing assumptions. Full-state and local-
observable truncation contracts differ. Those general guarantees are not
reproduced by this two-site compiler or by its small tests; the general
method remains open beyond the supported finite route.

```{include} ../../fragments/resources/20261125/local-patch-gibbs-surface.md
```

## Sources and reproduction
Circuit construction and explanations are original, under the project MIT
license. The recorded environment is Python 3.12.14, Qiskit 2.6.2, NumPy 2.5.4
and SciPy 1.18.1 with one-thread numerical settings. Exact upstream Qiskit and
SciPy sources/licenses remain cited in the existing bibliography
{cite:p}`sim_qiskit_262,sim_scipy_1181`. No author code or paper circuit figure
was copied. New experiments require fresh output directories and do not
replace this evidence or establish formal/physical certificates.
