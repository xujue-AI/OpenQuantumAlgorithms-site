---
title: "Pumped and dephasing GKSL collision circuits"
description: "Explicit purified-bath exchange, dephasing, noncommuting chain dynamics and bounded complete-trial synthesis."
---

:::{note} Implementation status: specified channel family implemented
An original primitive generator implements a chain with computational-basis
excitation/relaxation, Z dephasing and noncommuting Hamiltonian dynamics.
Thirty independent tests passed. Nine one/two-system all-matrix-unit
channel checks and three larger circuit exports completed. One fixed
one-system Z trial has an actual Clifford+T realization and complete
preparation/reset/readout accounting. Larger exports are generation only.
Arbitrary jump access, Gibbs preparation of the driven/interacting Hamiltonian,
certified synthesis, physical resource estimates and mechanized proof are
outside this contract.
:::

## Model, input and requested output

The generator implements the standard GKSL convention
{cite:p}`sim_gks_1976,sim_lindblad_1976`

$$
\mathcal L(\rho)=-i[H,\rho]+\sum_j\bigl(\mathcal D[L_{j,\downarrow}]
+\mathcal D[L_{j,\uparrow}]+\mathcal D[L_{j,\phi}]\bigr)(\rho),
\qquad \mathcal D[L](\rho)=L\rho L^\dagger-\tfrac12\{L^\dagger L,\rho\},
$$

$$
H=h_x\sum_jX_j+h_z\sum_jZ_j+J\sum_{j=0}^{n-2}Z_jZ_{j+1},\quad
L_{j,\downarrow}=\sqrt{\gamma_\downarrow}|0\rangle\langle1|_j,
\quad L_{j,\uparrow}=\sqrt{\gamma_\uparrow}|1\rangle\langle0|_j,
\quad L_{j,\phi}=\sqrt{\gamma_\phi}Z_j.
$$

The executed instance fixes $h_x=0.4$, $h_z=0.3$, $J=0.17$,
$\gamma_\downarrow=0.7$, $\gamma_\uparrow=0.2$,
$\gamma_\phi=0.15$ and $t=1$. The bond term is absent at one system spin.
Rates are inverse-time parameters; $\hbar=1$. The input is
$|+i\rangle^{\otimes n}$, prepared by actual reset/H/S instructions.
The output is the reduced system state or one fixed $X_0,Y_0,Z_0$ mean;
other final system bits can be measured without changing this marginal.

This extends the earlier [downward-damping splitting](lindblad.md) to
excitation and dephasing, including an explicit interacting generator.
Computational-basis jump rates do not guarantee a Gibbs stationary state of
the noncommuting $H$ above. The bath population below is a specified circuit
resource, not a microscopic reservoir derivation.

## Exact generalized-amplitude-damping collision

Set $\Gamma=\gamma_\downarrow+\gamma_\uparrow$ and
$b=\gamma_\uparrow/\Gamma$ when $\Gamma>0$. Reset a bath E and purifier P,
apply $RY_E(2\arcsin\sqrt b)$ and $CX_{E,P}$. The bath marginal is
$\operatorname{diag}(1-b,b)$; with a pure system input, the three-wire evolution
remains pure until environment discard {cite:p}`sim_stinespring_1955`.

For a factor duration $s$, choose
$$
\theta=\operatorname{atan2}\!\left(\sqrt{1-e^{-\Gamma s}},e^{-\Gamma s/2}\right),
\qquad U=RXX(\theta)RYY(\theta)
=e^{-i\theta(XX+YY)/2}.
$$
On $|01\rangle,|10\rangle$, U is $\cos\theta\,I-i\sin\theta\,\mathrm{SWAP}$.
Tracing E and P gives exactly, in the ideal-angle model,
$$
\rho'_{11}=e^{-\Gamma s}\rho_{11}+b(1-e^{-\Gamma s}),\qquad
\rho'_{01}=e^{-\Gamma s/2}\rho_{01}.
$$
The jump Kraus phases cancel in the unconditioned channel. This is one exact
combined excitation/relaxation factor; it does not split the two jumps and
introduce an artificial finite stationary bias. $\Gamma=0$ skips the identity
factor without dividing by zero.

Every exchange is expanded into primitive instructions. XX uses
H/H, CX, RZ, CX, H/H. YY uses Sdg/Sdg, H/H, CX, RZ, CX, H/H, S/S.
Both E and P are reset before and after each generalized-damping factor.
No bath or purifier outcome is a success herald.

```{figure} ../../assets/generated/simulation/gksl-collision-20261118-checked/collision.svg
:name: gksl-collision-purified-bath
:alt: Original three-wire purified-bath collision, with bath preparation, explicit XX and YY primitive streams and bath/purifier resets.

Original component decomposition. System initialization and final readout
are outside this view and remain present in the separately exported
[complete fixture](../../assets/generated/simulation/gksl-collision-20261118-checked/fixture.qasm).
```

## Dephasing and positive-time composition

For $L_\phi=\sqrt{\gamma_\phi}Z$, set
$q=(1-e^{-2\gamma_\phi s})/2$. Reset E, apply $RY_E(2\arcsin\sqrt q)$,
CZ between the system and E, then discard/reset E. The primitive CZ is
H(E), CX(system,E), H(E). This implements
$(1-q)\rho+qZ\rho Z$, with coherence multiplier $e^{-2\gamma_\phi s}$.
The convention has no extra doubled-dissipator factor.

Hamiltonian fields use an analytic RY–RZ–RY construction for each
$h_xX+h_zZ$; bonds use CX–RZ–CX. Let A denote all fields, B all ZZ bonds,
C all exact generalized-damping factors and D all dephasing factors. One Lie
step is A(s), B(s), C(s), D(s). A symmetric step is
A(s/2), B(s/2), C(s/2), D(s), C(s/2), B(s/2), A(s/2).
All durations are positive. Within each layer the local factors commute;
there is no inverse dissipative evolution. Each factor is CPTP by its actual
unitary/environment-discard construction. Splitting the noncommuting layers
still approximates $e^{t\mathcal L}$
{cite:p}`sim_trotter_1959,sim_strang_1968,sim_liouvillian_trotter_2011,sim_liouvillian_trotter_erratum_2012`.
The published Liouvillian convention must be reconciled with the standard
dissipator above before transferring any bound; no external theorem is replayed.

## Independent answers and executed scope

The dense reference enumerates basis bits to construct H and every jump,
then assembles the column-vectorized GKSL matrix independently of all circuit
angles and gate helpers. SciPy evaluates its small exponential
{cite:p}`sim_scipy_1181,sim_expm_2009`. Qiskit evaluates the actual reset/gate
body on every matrix unit, including off-diagonal coherences. Environment
trace is unconditioned. Matrix units are a classical linear-channel checker,
not an arbitrary quantum state-loading circuit.

The grid uses steps 4/8/16 for Lie and Strang at one system spin, and Strang
at two spins. Independent tests also check closed pumping/dephasing answers,
the direct master-equation action, reset semantics, named preparation,
readout basis, channel CPTP diagnostics, refinement and admission failures.

| Fixed 16-step Strang case | Selected trace distance | Channel $2\to2$ error | $Z_0$ bias |
|---|---:|---:|---:|
| One system | $2.8767\times10^{-5}$ | $6.8385\times10^{-5}$ | $8.7665\times10^{-6}$ |
| Two systems | $7.0260\times10^{-5}$ | $1.4739\times10^{-4}$ | $8.5543\times10^{-6}$ |

The channel error is induced Hilbert–Schmidt norm, not diamond norm or a
uniform observable-confidence certificate. The maximum saved trace-preserving
residual is $1.074\times10^{-13}$; the minimum small Choi eigenvalue is about
0.0179. Floating-point positivity/refinement checks supplement the explicit
factor construction; they certify neither SDK arithmetic nor physical faults.
Raw complex channels and densities remain in the
[results](../../assets/generated/simulation/gksl-collision-20261118-checked/results.json).

## Complete trials, actual synthesis and exclusions

The one-system 16-step Z trial contains 966 primitives: 163 resets, 176 CX,
208 continuous rotations, 289 H, 65 S, 64 Sdg and one system measurement.
The two-system Z trial has 2,026 primitives, 324 resets and two measurements.
The reusable bath and purifier are counted even though their results are
discarded. No accepted-only denominator, postselection or algorithm retry
exists. `initialize=False` accepts a caller-supplied system without erasing
it; named prepared inputs require the explicit initialization path.

One fixed Z mean with statistical error 0.03 and failure 0.01 requires
11,775 independent complete preparations by Hoeffding. The resource ledger
multiplies every preparation/reset/readout operation by this count. No shots
were drawn. X/Y/Z or multiple-model simultaneous confidence needs a separate
allocation, not the same one-mean guarantee copied across all groups.

The fixed one-system Z trial was also compiled into actual Clifford+T
sequences using the pinned Ross–Selinger wrapper
{cite:p}`resource_ross_selinger_2014,resource_qiskit_262,resource_rsgridsynth_022`.
Six distinct RZ word artifacts cover all 208 RY/RZ occurrences; RY is
converted with explicit Clifford conjugations. Overall phases, words,
occurrences and reset/readout boundaries are retained. The full trial has
33,158 instructions and 12,576 T gates; it preserves 163 resets and the final
measurement. Its numerical error-guard sum is $2.0931\times10^{-4}$ and the
complete joint-density entry discrepancy is $1.345\times10^{-5}$.

For a prospective absolute Z-mean error 0.05, one may reserve 0.018 for the
finite algorithm, 0.002 for synthesis and 0.030 for sampling. The fixed
reference bias is below the first allowance; twice the requested whole-gate
error sum is the proposed synthesis-bias conversion. This is conditional on
the numerical approximation guards enclosing the actual errors. Per-angle
certified enclosures and a hardware-confidence statement are not supplied.
The native synthesis seed is not exposed; exact captured words identify this
realization, rather than a claimed deterministic native rerun.
The measured QASM and its unconditional output law do not supply a generic
phase-preserving controlled oracle; the in-memory words and their phase
records have the separate scope described above.

Physical reset/readout faults and durations, routed connectivity, idle and
controller noise/timing, factories, code distance and physical qubits/runtime
remain excluded. Classical coefficient construction, compilation and sample
averaging wall time are separately unpriced. No QDK query or frozen
surface-code comparison was performed. See the separate
[synthesis](../../assets/generated/simulation/gksl-collision-20261118-checked/synthesis.json)
and [logical ledgers](../../assets/generated/simulation/gksl-collision-20261118-checked/logical-resources.json).

```{include} ../../fragments/resources/20261125/gksl-collision-original-fidelity.md
```

```{include} ../../fragments/resources/20261125/gksl-collision-surface.md
```

## Generation, reproduction and attribution
The [executed companion notebook](../../notebooks/history/simulation_gksl_collision.ipynb)
authenticates the saved 20-file payload, displays its checks and constructs
one fixed three-wire fixture. Its four code cells completed in the locked
Python environment; it performs no matrix or native-synthesis replay and
draws no shots.

Generation supports at most 12 system spins, 256 steps and 100,000 primitive
operations under an upfront upper bound; the maxima cannot all be chosen
together. Dense state/channel checks stop at two systems, 64 steps and
reference exposure 100. Actual synthesis separately stops at four total wires,
5,000 source instructions, 1,000 rotations and 100,000 resulting operations.
The 4/8/12-system, four-step sources contain 1,050/2,122/3,194 operations on
6/10/14 wires. They were emitted without state or channel simulation.

From the complete checkout and locked Python 3.12 environment, use a new
output directory:

```sh
python -B scripts/generate_gksl_collision.py --output new-gksl-records \
  --grid 4 8 16 --generation-sizes 4 8 12 --synthesize-tiny
```

The generator refuses an existing output directory and bounds cases, wall
work and output bytes. The retained run used Python 3.12.14, Qiskit 2.6.2,
NumPy 2.5.4 and SciPy 1.18.1 on CPU. The retained producer uses exact committed source bytes introduced at
`3c6833b4be6b84eba6645c74fba57b9fa325f171`. Its captured source revision is
`e187c9d90be66442e43e4a19a3cc68fc6bddd8ca`, with
`selected_sources_match_commit=true` and the three selected Git blobs
authenticated against their copied source hashes.
The [manifest](../../assets/generated/simulation/gksl-collision-20261118-checked/manifest.json)
binds 20 payload files totaling 874,991 bytes. Sources are original MIT code;
the [lock](../../assets/generated/simulation/gksl-collision-20261118-checked/requirements-lock.txt)
and [package credits](../../assets/generated/simulation/gksl-collision-20261118-checked/UPSTREAM-LICENSES.md)
retain exact dependencies. Qiskit 2.6.2 source
`0c26a5a158c4d62b2b303a8c2f3c6eb2b14653b4` is Apache-2.0; SciPy 1.18.1
source `e4e854eaa8f18d807cd3496028e257e36caa93cc` is BSD-3-Clause
{cite:p}`sim_qiskit_262,sim_scipy_1181`.
