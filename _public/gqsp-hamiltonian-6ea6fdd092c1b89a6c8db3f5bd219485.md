---
title: "Hamiltonian simulation with inverse-compiled GQSP"
description: "Explicit Pauli access, compiled complex polynomial, matched inverse-signal variant and accepted-output resource budgets."
---

:::{note} Checked bounded application
This endpoint constructs the requested Hamiltonian polynomial and its Euler
rotations, rather than accepting a phase table. Four small real-Pauli tasks
compare actual primitive circuits with independent matrix exponentials. Two
matched implementations preserve the full unitary and every success/failure
branch. Larger normalized-chain circuits through 32 system wires were
generated without dense simulation. Both small strategies also have actual
Clifford+T compilation and a conditional surface-code comparison at matched
accepted-output accuracy and success. Wider compilation and factory limits
are retained explicitly. Bessel/phase arithmetic and lowering checks are
numerical; a hardware guarantee or mechanized proof is not claimed.
:::

(gqsp-hamiltonian-motivation)=
## Motivation and intuition

A Pauli Hamiltonian can be accessed without appending its matrix exponential
as a quantum gate. Coefficient preparation and controlled Pauli selection
encode its normalized spectrum. Qubitization turns a normalized energy into
an eigenphase of a walk; GQSP then applies a complex polynomial of that walk
{cite:p}`sim_qubitization_2019,ham_gqsp_2024`.

This construction includes an [inverse polynomial compiler](gqsp-phase-generation.md),
the actual controlled access, a known input, all readouts, and a budget for
accepted observable samples. The examples are small correctness checks with
cheap classical answers. They provide no application-advantage claim.

(gqsp-hamiltonian-fundamental)=
## Fundamental algorithm and output contract

Supply an explicit real Pauli table

$$
H=\sum_j h_jP_j,\qquad \alpha=\sum_j|h_j|>0.
$$

The original tree of controlled RY rotations prepares amplitudes
$\sqrt{|h_j|/\alpha}$. Indexed Pauli gates and coefficient signs implement
SELECT; unused binary labels apply identity. Its complete uncomputation gives

$$
B=\mathrm{PREPARE}^{\dagger}\mathrm{SELECT}\mathrm{PREPARE},
\quad B^2=I,\quad \Pi B\Pi=H/\alpha,
\quad W=(2\Pi-I)B.
$$

Here $\Pi$ selects zero access-label bits. With
$C=(W+W^{\dagger})/2$, the off-diagonal label blocks cancel, so
$C$ preserves $\Pi$ and equals $H/\alpha$ there. An even function of
the walk eigenphase therefore becomes the requested function of the energy
{cite:p}`sim_qubitization_2019`.

Set $\tau=\alpha t$. The symmetric finite Jacobi–Anger series is

$$
F_L(z)=\sum_{k=-L}^{L}(-i)^{|k|}J_{|k|}(\tau)z^k.
$$

The [inverse compiler](gqsp-phase-generation.md) accepts positive-power
polynomials with coefficient l1 norm at most one half. We provide

$$
P(z)=s z^L F_L(z),\qquad
s=\frac{1-10^{-12}}{2\sum_{k=-L}^{L}|J_{|k|}(\tau)|}.
$$

The small explicit margin keeps the floating input strictly within that
compiler domain. Its complementary polynomial and chronological SU(2)
rotations are constructed numerically. After GQSP, the original variant
applies an actual unconditional $W^{-L}$, yielding
$sF_L(H/\alpha)$ on the zero-label/zero-flag branch. All offset work is
paid even when the GQSP flag ultimately fails.

This is an original bounded construction in the GQSP Hamiltonian-simulation
framework. Berry and colleagues study more efficient implementations
{cite:p}`ham_gqsp_hamiltonian_2024`; their published performance numbers are
not resource estimates for these circuits.

(gqsp-hamiltonian-mixed)=
## Important variant: mixed forward and inverse signals

Let $D_0(W)=\operatorname{diag}(W,I)$. The identity

$$
D_1(W^{\dagger})=\operatorname{diag}(I,W^{\dagger})
=(I_{\rm flag}\otimes W^{\dagger})D_0(W)
$$

absorbs one inverse walk into a signal call. The uniform factor commutes
with every flag Euler rotation and every other walk signal. Replacing
exactly L calls therefore produces the **same full unitary**, including the
failed branches, as the original circuit plus its $W^{-L}$ offset.

The implementation uses the actual inverse of the zero-controlled walk and
two X wrappers on the flag. For a nonzero degree-2L target, the original
variant pays 2L controlled plus L unconditional walk calls; the mixed variant
pays L controlled forward and L controlled inverse calls. Extra X wrappers
and all access/uncomputation remain in its primitive ledger. The measured
source reduction is not by itself a physical-resource improvement.

(gqsp-hamiltonian-demo)=
## Small circuit and independent checks

The compact illustration uses $H=.6Z+.4X$, $t=.1$, $L=2$, and
the actual H/S-prepared input $(|0\rangle+i|1\rangle)/\sqrt2$. It estimates
data-Z conditional on zero label and zero GQSP flag. Every trial resets all
three wires and measures all three at the end.

![Original mixed-signal circuit macro; all boxes expand to the recorded primitive program.](../../assets/generated/simulation/gqsp-hamiltonian/circuit-macro.svg)

The [full primitive circuit PNG](../../assets/generated/simulation/gqsp-hamiltonian/circuit.png)
and [complete mixed source](../../assets/generated/simulation/gqsp-hamiltonian/small-circuit-mixed.qasm)
show the literal gates. The diagram groups operations for readability; it is
not the implementation of an opaque matrix gate.

```python
from openquantum.simulation.gqsp_hamiltonian import (
    plan_hamiltonian, build_measured_trial,
)

plan = plan_hamiltonian(((.6, "Z"), (.4, "X")), .1, cutoff=2)
trial = build_measured_trial(plan, input_mode="plus_i", strategy="mixed")
trial.draw("mpl", fold=45)
```

The [full study](../../assets/generated/simulation/gqsp-hamiltonian/study.json)
also includes $t=1$, a signed Y/Z Hamiltonian with an identity shift, and a
noncommuting two-spin Hamiltonian. Independent Kronecker Pauli matrices,
SciPy matrix exponentials and a separate matrix-Chebyshev recurrence check
the projected complex operator. No phase alignment is used. Complete
reset-bearing density circuits check raw probabilities, including every
failed label/flag outcome. The matched mixed and offset circuits agree as
full unitaries, not merely on one observable.

| Hamiltonian and time | System wires | Ideal acceptance | Circuit accepted Z | Independent exact Z |
|---|---:|---:|---:|---:|
| .6Z + .4X, t=1 | 1 | .06790869 | .55016332 | .55012143 |
| −.5Y + .25Z + .25I, t=.75 | 1 | .08495403 | −.73484688 | −.73484807 |
| .4ZI + .3IX + .3ZZ, t=.5 | 2 | .11265949 | .04433611 | .04432904 |
| .6Z + .4X, t=.1 illustration | 1 | .20665810 | .07969267 | .07972295 |

These are full-circuit numerical probabilities. The largest projected
polynomial entry discrepancy is $8.1\times10^{-15}$; the largest
mixed/offset full-unitary discrepancy is $1.2\times10^{-14}$.

Primitive lowering uses `qubits_initially_zero=False`. A controlled walk
accepts arbitrary data, so the transpiler may not assume untouched data
wires are clean scratch qubits. The two-spin full-unitary test caught this
premise in the first development run; the retained failed log was preserved
and the new lowering was corrected before publication.

(gqsp-hamiltonian-resources)=
## End-to-end accepted-output resources and fault tolerance

The output contract is $.05$ error in the **accepted, normalized** data-Z
mean at total failure probability $.05$. It allocates source bias .020,
synthesis bias .005 and sampling error .025. Statistical sampling and
insufficient-acceptance failure receive .0225 each; physical faults reserve
.005. The projected sampling workload was not executed.

For $a=|\tau|/2$, an absolute Bessel-series argument gives

$$
\epsilon_L\leq
\frac{2a^{L+1}e^{a^2/(L+2)}}{(L+1)!\,[1-a/(L+2)]},
\qquad a/(L+2)<1.
$$

The projected accepted-map error is bounded by the scaled tail plus the
numerical phase-coefficient reconstruction error. These calculations assume
the stated coefficient/access arithmetic; they are not an interval certificate.
For target success $p_0=s^2$, an accepted-map or whole-unitary norm error
$\eta$ gives the conservative conditioning allowance

$$
|\Delta\langle Z\rangle_{\rm accepted}|
\leq \frac{4\eta}{p_0-2\eta}.
$$

The ledger first reduces the success lower bound for source error, then
reserves a separate synthesis norm allowance and reduces it again. It does
not price an unconditional zero-on-failure score as the requested output.

For sampling allowance e and sampling failure $\delta_s$, the projected
accepted count is $N=\lceil2\ln(2/\delta_s)/e^2\rceil$. With the
compiled success lower bound p, a fixed complete-attempt cap

$$
M=\max\{\lceil2N/p\rceil,
\lceil8\ln(1/\delta_a)/p\rceil\}
$$

bounds the insufficient-acceptance tail by $\delta_a$. Every one of M
attempts charges reset, known-input preparation, every controlled signal,
all PREPARE/SELECT/unprepare work, any inverse offset, and all readouts.
Classical coefficient and phase construction is recorded separately.

The readout consumer is also implemented. A fixed-width Boolean network
checks every label/flag bit, increments accepted and negative-outcome
counters, verifies the required accepted count, and returns the exact
integer numerator/denominator of the accepted Z mean. The
`classical_readout_budget` records all input latches, Boolean/ripple-adder
and output slots across M trials; no floating division is required for the
reported rational estimate. These are explicit controller-scenario slots,
with physical controller timing/fault assumptions supplied separately.

The [size ledger](../../assets/generated/simulation/gqsp-hamiltonian/resource-scaling.json)
contains actual generated sources at n=1,2,4,8,16,32. It holds $\alpha=1$,
$t=1$, $L=4$, requested output/error/failure allocations and the same
methods fixed by scaling X couplings as .6/n and ZZ couplings as .4/(n−1).
This is a normalized-strength family. At fixed local couplings and fixed
time, $\alpha t$ instead grows with n and requires retargeted degree;
the current phase compiler does not silently validate that larger regime.

The bounded readout consumer and sampling projection stop at $10^{12}$
complete attempts. Underflowed or larger numerical budgets are refused
before constructing a nominal workload.

(gqsp-hamiltonian-physical)=
### Actual compilation and conditional surface-code comparison

The [physical report](../../assets/generated/simulation/gqsp-hamiltonian-physical/physical-resources.json)
compiles both t=1 source implementations to actual ancilla-free Clifford+T
words. Qiskit 2.6.2 calls its pinned `rsgridsynth` Ross–Selinger implementation
{cite:p}`resource_qiskit_262,resource_rsgridsynth_022,resource_ross_selinger_2014`.
Each nonadjacent CNOT uses a logical-line transport whose mapping is restored
before the next source operation. Numerical local synthesis errors are summed
against the same $8.37935\times10^{-5}$ whole-unitary allowance.
The complete three-wire source and compiled unitaries agree within
$1.86\times10^{-6}$ for offset and $1.47\times10^{-6}$ for mixed signals,
without global-phase alignment. The source reset and final readout are checked
on every wire, and the compiled circuits retain those boundaries.

Both methods price 428,435 complete attempts and 36,417,364 whole-workload
Boolean/latch/output slots. The .005 physical-failure reserve splits into
.0025 for quantum/controller faults and .0025 for factory availability;
factory output faults are charged once. The same protected-operation,
reset/readout, controller, transport and factory assumptions apply to both
methods {cite:p}`resource_litinski_2019,resource_horsman_2012,resource_qdk_134`.
The hash-pinned native calibration catalog covers a restricted physical
error scenario $10^{-4}$ with distance-11/15 candidates. It supplies
three feasible distance-15 Pareto points for each main source; it is not a
new exhaustive native factory search.

The table selects the smallest-qubit point from that same catalog for each
method. All elapsed times include rejected attempts and classical readout
slots; the exact records retain the other Pareto points.

| t=1 main implementation | Source primitives | Compiled primitives | Physical qubits | Modeled complete workload time |
|---|---:|---:|---:|---:|
| Forward signals plus inverse offset | 479 | 7,117 | 157,599 | 4,912,521 s |
| Matched forward/inverse signals | 427 | 5,417 | 157,599 | 3,781,779 s |

This measured source reduction also lowers elapsed time and spacetime volume
in this **conditional serialized model** at equal problem, output, accuracy,
success and physical configuration. It gives no advantage over the cheap
classical solution of this one-spin task. The original Grover/PSSPC baseline
is unchanged; this separate complete-instrument model does not transfer its
frozen assumptions to a different architecture.

| Normalized chain n | Mixed source primitives, including plus-i input | Compiled primitives | Physical result in retained domain |
|---:|---:|---:|---|
| 1 | 427 | 5,417 | Three feasible distance-15 Pareto points |
| 2 | 1,423 | 209,058 | Compiled; no feasible retained machine |
| 4 | 7,701 | 222,324 | Compiled; no feasible retained machine |
| 8 | 30,959 | 1,238,996 | Compiled; no feasible retained machine |
| 16 | 72,737 | — | Refused at logical-routing operation bound |
| 32 | 178,371 | — | Refused at source-operation bound |

These rows retain the accepted normalized output and all error/failure
allocations. The plus-i preparation is fixed across this physical family;
it adds two primitives to the zero-input logical family above. A catalog
refusal does not establish universal fault-tolerant impossibility. A compiler
refusal does not establish a physical estimate. Neither changes the requested
output to an unconditional zero-on-failure score.

For m Pauli terms, the logical source reserves
$w=n+\lceil\log_2m\rceil+1$ quantum wires. Here m=2n−1 for n≥2;
the n=1 table has two terms. If an actual compiled row has event counts
$C_g(n)$, the recorded serialized model uses

$$
Q_{\rm quantum}(n,d,F)=(4w-1)(2d^2-1)+Q_F,
\qquad
T(n)=M\sum_g C_g(n)t_g(d,F)+S_{\rm ctrl}(n,M)t_{\rm ctrl}.
$$

The event macro durations include their reset/readout, scratch, transport,
injection and capped factory-retry work; the last term charges the final
accepted-output consumer separately. With counter width
$b=\lfloor\log_2M\rfloor+1$, its implemented slot count is

$$
S_{\rm ctrl}=2b+M\,[w+2+2(\lceil\log_2m\rceil+1)+4b]+17b+28.
$$

At fixed accepted-output precision and normalized strength, this readout
work grows with w while the actual generated/compiled access counts provide
the quantum-work scaling above. These equations define the stated model;
they do not certify a machine for a refused or infeasible row. Controller
workspace is bounded separately, and its physical area is excluded from
$Q_{\rm quantum}$.

The [complete physical sources and replay instructions](../../assets/generated/simulation/gqsp-hamiltonian-physical/README.md)
retain each native rotation word, global phase, source/compiled structural
digest and event ledger. Classical coefficient/phase/compilation host latency
and the physical area/storage implementation of the controller are outside
this scenario. Numerical phase and synthesis guards are not interval or
formal certificates; protected-macro geometry, decoder throughput and
hardware calibration are not validated. Comparisons with rotation-oriented
or transversal architectures remain planned and must retain this same
accepted-output contract.

(gqsp-hamiltonian-phase-safe)=
### Phase-safe downloads and saved-only verification

Use the corrected [offset compiled QASM](../../assets/generated/simulation/gqsp-hamiltonian-physical-verified/offset-compiled-phase-safe.qasm)
or [mixed compiled QASM](../../assets/generated/simulation/gqsp-hamiltonian-physical-verified/mixed-compiled-phase-safe.qasm)
for coherent reuse. Each retains the recorded whole scalar with the built-in
zero-wire `gphase`: 6.283185307179569 radians for offset and
0.3926990816987175 radians for mixed signals. Relative control phases remain
literal gates. The historical physical packet keeps its original bytes;
its raw compiled QASM exporter omitted those whole scalars. The original
Hamiltonian source exports have zero whole scalar and need no correction.

The [saved-only verification packet](../../assets/generated/simulation/gqsp-hamiltonian-physical-verified/README.md)
and [receipt](../../assets/generated/simulation/gqsp-hamiltonian-physical-verified/verification.json)
bind the original logical and physical manifests, their studies/reports and
the exact old source snapshots independently from the new verifier/exporter
sources. It reconstructs each Hamiltonian source from the saved polynomial
and Euler values, replays every retained rotation word with its scalar,
checks source/routed/compiled identities and counts, and reproduces the
same accepted-output workload, controller slots, physical points and
unavailable-domain outcomes. No inverse phase solver, resynthesis or native
QDK search runs during this verification.

Complete one- and two-system-wire unitaries are checked with explicit local
matrices and CNOT permutations, without phase alignment. The two corrected
QASM programs are independently parsed as literal flat streams and compared
with the retained compiled unitaries. The two main cases also reproduce
their recorded raw probabilities, acceptance and normalized Z means. Larger
rows replay words and counts without constructing a global state. These are
finite numerical and conditional-model checks, with the same formal and
hardware limitations stated above.

From the locked complete source package, use these independently retained
release hashes:

```sh
python scripts/verify_simulation_gqsp_hamiltonian_physical_saved.py \
  --logical-dir assets/generated/simulation/gqsp-hamiltonian \
  --physical-dir assets/generated/simulation/gqsp-hamiltonian-physical \
  --logical-manifest-sha256 e04db2ceea93cb9b1b80c4e505c837f522ce820952801c72ac6f0b37a3ec506c \
  --logical-study-sha256 cbc8259bd35a6bdbf3e35a4fb96c72177c7ac856341e53fd951f8f686a8598b3 \
  --physical-manifest-sha256 963b50b5e9c564197c9460338af2e816e8cfe75f8d96d04be0556c7210b38722 \
  --physical-report-sha256 e1779387599a5cb121fedbb52caf1271bf15d31359cc05f85b3c28454c3bd93f \
  --companion-dir assets/generated/simulation/gqsp-hamiltonian-physical-verified \
  --companion-manifest-sha256 94bdc24033e8070b4a4ae85d6786a701fd22050b33becdc3f620893f45ec61d6 \
  --companion-summary-sha256 826ee2e30f7b6ae4ce2d6dd1b13c38e1603b34c03585a49ab156af94cb08bf2c \
  --max-seconds 90
```

(gqsp-hamiltonian-reproducibility)=
## Reproduction, classical simulation and formalization

The [source packet](../../assets/generated/simulation/gqsp-hamiltonian/README.md)
ships the complete producer, inverse compiler, original Pauli/GQSP helpers,
full QASM sources, reference arrays, lock, licenses and file hashes. The
flat source packet was independently replayed without importing the private
repository; its small reference results and literal QASM sources agree.
The [notebook](../../notebooks/simulation_gqsp_hamiltonian.ipynb) is an executable
companion. Notebook execution is a separate publication gate; Python circuit
checks do not claim that its cells were already executed locally.

Circuit materialization stops at 32 system wires, 64 terms, cutoff eight,
and finite primitive/predicate caps. Numerical validation stops at two
system wires, five total wires and 20,000 primitives. The large records are
generation-only. Source and reference comparisons use Qiskit 2.6.2,
NumPy 2.5.4 and SciPy 1.18.1; package licenses are credited in the packet.

The recurrence, accepted-output bounds and finite circuit comparisons are
mathematical/numerical evidence. No Lean or Rocq proof of this implementation,
full phase solver or lowering was reproduced.
