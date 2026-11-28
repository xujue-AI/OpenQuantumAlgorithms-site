---
title: "Fixed-point amplification of a thermal preparation"
description: "Explicit phase-matched thermal circuits with analytic ideal success/filter bounds and complete measured-trial workloads."
---

:::{note} Implementation status: bounded method implemented

The actual Bell-plus-Taylor-LCU preparation is wrapped in phase-matched
fixed-point amplification. Three one/two-system cases have independent
matrix-Taylor, Gibbs and two-dimensional phase checks; a three-system example
is generated without simulation. Full reset/herald/reference-discard/readout
circuits and conservative observable/retry populations are supplied.
The analytic promises concern exact intended Taylor coefficients and ideal
coefficient loading/phases. Emitted floating gates have numerical checks,
not interval certificates. Arbitrary-angle synthesis, hardware confidence and unrestricted scalable Gibbs preparation remain planned. The separate study below evaluates conditional physical candidates and preserves their refusals.
:::

## Task and actual input access

Use an explicit Hermitian Pauli sum $H=\sum_j h_jP_j$, inverse temperature
$\beta\ge0$, and a known all-zero input. The original
[thermal filter](thermal-filter.md) prepares Bell pairs and implements

$$
T_D(H)=\sum_{k=0}^D\frac{(-\beta H/2)^k}{k!}=\sum_a c_aP_a,
\qquad s=\sum_a|c_a|.
$$

There are $n$ system wires, $n$ reference wires and
$m=\lceil\log_2J\rceil$ labels for J aggregate Pauli terms. The actual
preparation A contains H/CX Bell preparation and coefficient PREPARE,
signed Pauli SELECT and inverse PREPARE. Every controlled operation is
expanded before the fixed-point wrapper. Neither eigenvectors nor a dense
exponential defines a circuit gate. Classical Pauli aggregation can grow
exponentially and has a separate admission limit.

The accepted purification is proportional to
$(T_D\otimes I)|\Phi_{2^n}\rangle$, and its system output is
$\rho_D=T_DT_D^\dagger/\operatorname{Tr}(T_D^\dagger T_D)$.
The desired Gibbs state is $\rho_\beta=e^{-\beta H}/\operatorname{Tr}(e^{-\beta H})$.
Improving acceptance preserves $\rho_D$; it does not eliminate its polynomial
Gibbs bias.

## Analytic promise without tuning to simulated success

The supplied binary64 input values define exact rational intended coefficients
for this contract. Set $h=\sum_j|h_j|$, $b=\beta h/2$ and

$$
q=\sum_{k=0}^D b^k/k!,\qquad \mu=2-q>0.
$$

The triangle inequality gives $\sigma_{\min}(T_D)\ge\mu$ and $s\le q$.
Therefore the intended Bell-LCU success obeys
$p\ge p_{\rm low}=(\mu/q)^2$. The implementation computes this bound with
exact fractions and rounds it downward for the schedule. It never chooses
phases from measured or simulated exact p. Cases failing the positive bound,
source cap or maximum schedule length are refused.

For $b<1$, the geometric Taylor tail bound and an odd alternating exponential
partial are

$$
r=\frac{b^{D+1}}{(D+1)!\,[1-b/(D+2)]},\qquad
\ell=\sum_{k=0}^{19}(-b)^k/k!\le e^{-b}.
$$

The filter-vector difference is at most r, while the exact thermal
purification vector has norm at least $\ell$. Normalization and reference
discard give a unit-Pauli mean-bias bound $\min(2,4r/\ell)$.
For an observable $O=\sum_a w_aP_a$, multiply by the sum of absolute
nonconstant weights. This is an ideal-model analytic accuracy contract;
floating coefficient arithmetic, gate-angle realization, synthesis and
physical faults remain separate from it.

## Full-input phase-matched circuit

Yoder, Low and Chuang supply the fixed-point phase sequence and Chebyshev
success law {cite:p}`amp_ylc_2014`. The success phase acts on all-zero labels.
The source phase acts on **all system, reference and label input wires**.
Each chronological round is

$$
S_{\rm good}(\beta_j),\quad A^\dagger,\quad
S_0(-\alpha_j),\quad A,\quad \text{global }\pi.
$$

The implementation includes the complete inverse and global phase. A
labels-only source reflection would change the thermal eigenweights.
For $L=2r+1$ and failure amplitude $\delta$, the matched sequence has

$$
P_L(p)=1-\delta^2T_L\!\left(\sqrt{1-p}/\gamma\right)^2,
\quad \gamma=\operatorname{sech}\!\left(\operatorname{arcosh}(1/\delta)/L\right).
$$

The selected odd L has $1-\gamma^2\le p_{\rm low}$, so the exact-phase model
has success at least $1-\delta^2$. Its accepted vector differs from the
unamplified accepted vector by one scalar; the conditional thermal state is
unchanged. This is known-input amplification, not a reflection about an
unknown state. An empty label register is treated explicitly as all-success,
with one preparation and no artificial projector.

```{figure} ../../assets/generated/simulation/thermal-fixed-point-20261118/source-pinned-v2/circuit.svg
:name: thermal-fixed-point-circuit
:alt: Original actual-register macro showing all-wire reset, Bell and LCU access, full-input phase-matched rounds, label herald, unconditioned reference reset and Pauli readout.

Original macro of the defined emitted circuit. The QASM expands every access,
inverse and phase box; the figure is not a symbolic replacement for an oracle.
```

## Bounded independent checks

The generator checks actual statevectors against an independent matrix-Taylor
recurrence, eigenvalue Gibbs target and two-dimensional source/good phase
recurrence. Tests additionally compare a full complex operator and its
primitive lowering, including Y phases, rather than accepting equality only
up to global phase. Complete-trial reset checks start from an external
all-ones density input; reference discard and classical herald/parity decode
have independent checks.

| Case | Parameters | L | Actual before/after success | Amplified Gibbs trace distance |
|---|---|---:|---:|---:|
| One-system default | $H=.6Z+.4X$, $\beta=1.25$, D=6, $\delta=.1$ | 43 | .468590 / .996073 | $3.934\times10^{-7}$ |
| One-system complex | $H=.3Y+.2Z$, $\beta=1$, D=4, $\delta=.1$ | 5 | .663193 / .996352 | $1.413\times10^{-6}$ |
| Two-system noncommuting | $H=.2ZZ+.15XI+.15IX+.1ZI+.1IZ$, $\beta=.75$, D=4, $\delta=.1$ | 5 | .636678 / .994509 | $5.485\times10^{-7}$ |

The reduced-state error against the independent polynomial target is at most
$1.31\times10^{-15}$ in this grid. Amplification does not reduce the recorded
Gibbs bias. Twenty-six bounded tests passed with locked Python 3.12; these are
numerical implementation checks, not floating-backend or formal certificates.

## Scaling, repetitions and complete costs

The generator accepts n up to four, degree up to eight, at most 32 input Pauli
terms, 256 aggregate labels, twelve total source wires and L at most 63.
Generic reflector/source preflight and a 50,000-primitive cap apply as well.
These limits are intersected; their maxima cannot all be selected together.
The independent simulator stops at two systems and ten total wires. The
executed n=3 source-only case emits 2,776 primitives on nine wires; it has no
state-simulation or Gibbs-accuracy claim.

For each attempted preparation the actual source uses $(L+1)/2$ forward A
calls, $(L-1)/2$ inverse calls and that many good/full-input phases. Every
measured attempt resets all N wires, runs the whole coherent sequence,
measures all m labels, unconditionally resets n reference wires, and changes
the requested basis before n system readouts. A classical decoder rejects
nonzero label words and returns the correct supported Pauli parity. Failed
attempts run this same complete schedule; exhaustion returns failure, not a
fabricated observable value.
The bounded recorded-word postprocessor implements that stopped-at-cap rule
for at most 100,000 supplied complete-trial words per group. It submits no
quantum job and returns no mean when records end or a herald cap is exhausted.

Observable terms use independent mean groups, with conservative exact
Hoeffding/retry accounting. For G groups, choose integer k with
$2^k\ge2G/\eta_s$ and $N_s=\lceil2k/\epsilon_{\rm mean}^2\rceil$.
Since $\ln2<1$, the union sampling bound is at most $2G/2^k$.
Choose R by exact rational comparison $GN_s\delta^{2R}\le\eta_h$.
The worst-case work includes $GN_sR$ complete preparations, all failures,
resets, basis changes and measurements. This is an evaluated workload, not
an executed sampling population.

The default energy task allocates .03 sampling error, .004 sampling failure,
.001 capped-herald failure and reserves .01 synthesis bias within the .05
mean target. Its analytic ideal filter allowance is checked first. It needs
22,223 accepted samples per X/Z group and at most four complete attempts per
slot: 177,784 attempted circuits. The actual Z/X trials contain 4,232/4,233
primitive instances, each with five resets and three measurements, giving
752,470,780 primitive instances in the capped projected population.

:::{warning} Physical and synthesis boundary

Continuous rotations are unsynthesized. Existing T/T-dagger gates from
multi-control decompositions do not certify the remaining angles. The .01
synthesis reserve is an unverified premise, not a certificate. The original packet supplies no physical estimator, factory/routing schedule or reset/readout/controller/idle model. The separate study below evaluates conditional candidates; it supplies no hardware-confidence result. Classical Pauli aggregation,
compilation and averaging latency remain outside physical runtime. The
surface-code baseline is unchanged; no physical improvement is claimed.
:::

```{include} ../../fragments/resources/20261125/thermal-fixed-point-surface.md
```

## Sources, notebook and reproduction
[Implementation](../../assets/generated/simulation/thermal-fixed-point-20261118/source-pinned-v2/sources/src/openquantum/simulation/thermal_fixed_point.py) ·
[Generator](../../assets/generated/simulation/thermal-fixed-point-20261118/source-pinned-v2/sources/scripts/generate_thermal_fixed_point.py) ·
[Companion notebook](../../notebooks/history/simulation_thermal_fixed_point.ipynb) ·
[Results](../../assets/generated/simulation/thermal-fixed-point-20261118/source-pinned-v2/results.json) ·
[Manifest](../../assets/generated/simulation/thermal-fixed-point-20261118/source-pinned-v2/manifest.json).

The circuit, bounds, references, decoder, accounting and figure are original
MIT project sources. Locked Qiskit 2.6.2 and SciPy 1.18.1 identities and
licenses remain recorded {cite:p}`sim_qiskit_262,sim_scipy_1181`; the selected
bundle supplies NumPy 2.5.4 and component notices as well. The existing shared
fixed-point and thermal-LCU modules are reused without modification.

Repository reproduction runs `scripts/generate_thermal_fixed_point.py` with
an absent `--output-dir`, fixed grid and `--max-seconds` at most 180.
The source snapshots are inspectable; standalone scientific packet replay
is not claimed. Full-site/package/notebook release gates remain separate.
General probability learning, unrestricted scalable thermal access,
certified synthesis and mechanized proof remain planned.
