---
title: "Original-procedure and allocated pooled IQAE"
description: "Explicit threshold circuits, minimum-growth and same-power pooling, honest capped inference, and separate adaptive confidence contracts."
downloads:
  - file: ../../notebooks/original_iqae.ipynb
    title: "IQAE notebook"
  - file: ../../assets/generated/original-iqae/download.zip
    title: "Circuits, trajectories and source package"
---

## Motivation and intuition

Iterative quantum amplitude estimation replaces a coherent phase register with a classical sequence of amplified flag measurements. A larger Grover power makes the measured probability more sensitive to the amplitude, while introducing more possible inverse branches. The controller chooses a power for which its entire current angle interval has an unambiguous inverse {cite:p}`iqae_original_2021`.

The [fresh-batch adaptive companion](iterative.md) already implements one useful capped variant. This page adds the intended original schedule, including its minimum growth rule, same-power pooling and no-overshooting policy. It also implements a **separately named allocated pooled variant**. Their confidence statements differ, so their recorded costs do not establish an equal-confidence performance improvement.

:::{note} Scope and confidence labels

Both procedures construct actual threshold circuits, retain every sampled batch and return an explicit inconclusive status when a cap prevents completion. Their counts are classical samples from checked small ideal circuit laws, rather than executed device shots. Larger source circuits are generated and lowered separately from adaptive simulation.

The original-procedure reproduction uses **unadjusted adaptive confidence checks**. It does not inherit a run-wide coverage or convergence theorem. The allocated pooled variant provides a conditional ideal bound on the event “conclusive and wrong,” using all permitted group/prefix checks. Neither implementation supplies a formal sampler/compiler proof or prospective adaptive hardware-confidence certificate.
:::

## Fundamental algorithm and important variants

Supply a preparation $A$ whose flag-one probability is $a$. Set

$$t=\frac{\arcsin\sqrt a}{\pi}\in[0,1/2],\qquad a=\sin^2(\pi t).$$

An actual amplified trial prepares $A|0\rangle$, applies $Q^k$ and measures the flag, with

$$Q=-A S_0A^\dagger S_{\rm good},\qquad p_k=\sin^2(\pi(2k+1)t).$$

The implementation retains the coherent minus sign, even though a single uncontrolled flag measurement cannot observe an overall scalar. Exported primitive circuits emit nonzero scalar phases as explicit OpenQASM `gphase`; zero is the language's implicit phase. Coherent reuse therefore does not silently lose that phase.

The paper uses $K=4k+2$. The controller starts at $k=0$, finds the largest permitted $K\equiv2\pmod4$ with $K\ge2K_{\rm old}$ and $K\le\lfloor1/(t_u-t_l)\rfloor$, and accepts it only when the entire **unwrapped** scaled interval lies in one invertible half-circle. If no such increase exists, it retains the previous power and pools the new successes and shots with the consecutive same-power group. Exact rational lobe checks avoid accepting endpoints that merely agree after reduction modulo a period.

The paper's query analysis gives $O(\epsilon^{-1}\log((2/\alpha)\log(1/\epsilon)))$ Grover calls under its hypotheses {cite:p}`iqae_original_2021`. Query cost excludes the implementation of each preparation, predicate and reflection. This site's capped reproductions retain their own explicit schedules and do not transfer that convergence or query-constant claim.

After computing a pooled Clopper–Pearson interval {cite:p}`iqae_clopper_pearson_1934`, it inverts the previously known lobe and replaces the angle interval. This follows the original replacement rule; the earlier companion's intersection with the preceding interval is a different procedure. Clipping the outward inverse to its full known lobe codomain removes numerical enlargement outside that inverse's range, rather than intersecting successive confidence intervals.

### Original no-overshooting policy

For the base batch size $B$, the code evaluates the finite maximum over possible integer success counts in the paper's CP $L_{\max}$ construction. If $u_{\rm low},u_{\rm high}$ enclose $\arcsin\sqrt p/\pi$ for the resulting probability endpoints,

$$L_{\max}=\pi\max_{x=0,\ldots,B}(u_{\rm high}(x)-u_{\rm low}(x)).$$

The computed outward quantity bounds half the width of the corresponding $K\theta$ interval. It uses outward inverse and $\pi$ enclosures; it does not substitute the supplement's numerical constant calibrated at $N_{\max}$ for a different batch size. For $K>\lceil L_{\max}/\epsilon\rceil$, the next batch has

$$B_K=\left\lceil\frac{B L_{\max}}{10\epsilon K}\right\rceil;$$

otherwise it has $B$ shots. This is the source no-overshooting policy. Its presence alone does not prove convergence of a capped implementation or transfer the published query constants.

The rendered paper/supplement reverses the conventional lower/upper CP endpoint labels in its displayed beta-quantile formulas. Our numerical implementation uses the intended ordered endpoints. SciPy's lower beta quantile is only a seed; exact rational binomial-tail inequalities verify the outward endpoint. The upper endpoint is computed by reflecting the certified lower endpoint for the failure count. This avoids loss of precision from evaluating a quantile probability very close to one, while retaining the same two CP tail allowances.

### Two confidence contracts

| Procedure | Confidence checks | Supported statement |
|---|---|---|
| `original` | Paper-style $\alpha/T$ allocation with adaptive same-power pooling and early exits. | Bounded intended-procedure reproduction; adaptive run-wide coverage remains unadjusted. |
| `certified_pooled` | Failure allocated across all $G$ permitted groups and every integer pooled prefix $1,\ldots,M$. | Conditional ideal $P(\text{conclusive and wrong})\le\delta$. Caps can remain inconclusive. |
| Existing fresh-batch companion | Predetermined fresh batches, per-round allocation, no pooling and interval intersection. | Its separate capped ideal conclusive-error contract. |

The inspected supplementary proof unions fixed-$N_{\max}$ events over power groups. It also discusses smaller pooled batches, but the displayed event does not supply simultaneous coverage over their intermediate adaptive prefixes. This is an audited proof-transfer gap, **not a demonstrated counterexample to IQAE**. The original-procedure implementation therefore does not advertise the theorem as a certificate for its adaptive exits.

The allocated pooled variant reserves $\delta/(GM)$ for each integer prefix, rounded downward before its exact CP-tail checks. Conditional on the history at a group start, the chosen power is fixed and future shots form a Bernoulli stream under the declared exact-law IID premise. A finite union covers all $M$ prefix intervals, including adaptively selected pooled sample counts. A second union covers the $G$ group starts. On that joint event, monotone inversion preserves the true angle.

Stopping requires the outward radian-width bound $\pi_{\rm upper}(t_u-t_l)\le2\epsilon$ **and** the certified radius about the actually reported floating amplitude midpoint to be at most $\epsilon$. Consequently the supported event bound concerns a wrong conclusive result. It does not assert $P(\text{correct}\mid\text{conclusive})\ge1-\delta$, guarantee termination at the caps, or prove that the PRNG/numerical sampler realizes an exact physical IID law.

## Small circuit and independent simulation

The default has two data bits and the predicate $F(x)=[x<1]$. An explicit reversible prefix comparator writes the flag; data Hadamards prepare a uniform input. Independent raw integer enumeration gives $a=1/4$. This teaching input also has an immediate classical answer, so it demonstrates implementation and accounting rather than application advantage.

![One complete IQAE trial with initial resets, actual threshold preparation, one Grover iterate and flag readout](../../assets/generated/original-iqae/circuit.svg)

Every full trial resets all $n+1$ wires. Each literal iterate includes the flag reflection, inverse preparation, all-zero reflection and preparation again. The bounded validator checks its statevector flag probability against an independently enumerated count and the two-dimensional amplified law. Dirty-input reset and full phase-sensitive operator checks are part of the focused test suite. A separate zero-entry body is used only for coherent checks, rather than treating a zero-input assumption as an implemented reset.

The prescribed run uses $\epsilon=0.03$, nominal $\delta=0.05$, base batches of 64, at most 12 groups, 64 reached looks, 512 pooled shots per group, 6,144 total shots and power 64. Both selected demonstrations use seed 314159. A separate allocated-pooled diagnostic uses seed 314160 and retains its explicit cap outcome and complete workload. All batches, including repeated powers and smaller late batches, remain in the trajectories.

```{include} ../../assets/generated/original-iqae/summary.md
```

![Recorded amplitude intervals at every reached confidence look](../../assets/generated/original-iqae/trajectory.svg)

These finite examples do not certify an empirical coverage probability. The full [study](../../assets/generated/original-iqae/study.json), per-procedure trajectories, per-power phase-preserving QASM and notebook retain the actual evidence and distinguish confidence contracts.

## End-to-end resource analysis and size scaling

At power $k$, each complete shot uses one initial $A$, $k$ further $A$ calls, $k$ $A^\dagger$ calls, both reflections $k$ times, $n+1$ resets and one flag readout. The threshold predicate or its inverse is therefore invoked **$2k+1$ times per shot**. With $s_i$ shots at each reached look,

$$Q_{\rm total}=\sum_i s_i k_i,\quad C_{A,A^\dagger}=\sum_i s_i(2k_i+1),\quad
C_{\rm reset}=(n+1)\sum_i s_i,\quad C_{\rm readout}=\sum_i s_i.$$

All counts price the actual reversible predicate, masks, preparation, uncomputation and reflections. An abstract query is not assigned unit physical cost. The logical ledgers multiply real lowered circuit dictionaries and dependency depths by every reached batch's multiplicity.

The [source scaling report](../../assets/generated/original-iqae/scaling.json) keeps $a=1/4$, error, nominal failure and each reference schedule fixed while increasing data width. Its predicate is $x<2^{n-2}$, an easy prefix family. Each row constructs and lowers actual circuits, including width-dependent all-zero reflection and preparation work. It is a **fixed-reference-schedule source projection**, rather than an executed wider adaptive trajectory or a bound on a fault-dependent hardware path. Arbitrary application data preparation and predicates need their own implementations.

| Data bits $n$ | Source qubits | Original reference schedule: all-shot primitives | Allocated-pooled reference schedule: all-shot primitives |
|---:|---:|---:|---:|
| 2 | 3 | 18,300 | 46,736 |
| 3 | 4 | 22,708 | 57,776 |
| 4 | 5 | 38,716 | 97,584 |
| 5 | 6 | 61,124 | 153,264 |
| 6 | 7 | 87,932 | 219,856 |
| 8 | 9 | 185,948 | 463,152 |

The configured caps also bound fresh shots by the total-shot ceiling and coherent work by that ceiling times the maximum power. Such deterministic upper bounds are separate from a guarantee of reaching the requested interval before a cap.

The physical companion admits only exact bounded Clifford+T lowering and refuses every numerical synthesis call. It uses a hash-authenticated retained factory catalog from Microsoft QDK 1.34.0 in the separate serialized instrument scenario {cite:p}`resource_qdk_134`. Complete reset/readout streams and source transport are priced on one common machine for all classes of each recorded procedure. The existing Grover/PSSPC baseline remains frozen; no new QDK search is performed.

The default complete quantum paths give the following two retained configurations, both at data-code distance 11. Times are serialized scenario reservations with the declared finite factory-retry cap and nominal controller slots:

| Peak physical qubits | Original-procedure quantum path | Allocated-pooled quantum path |
|---:|---:|---:|
| 7,471 | 17.45029 s | 44.4624096 s |
| 10,122 | 16.955026 s | 43.2008416 s |

The procedures have different confidence contracts. These rows illustrate their recorded workloads and do not establish an equal-confidence improvement. Full source-class dictionaries, factory assumptions and retry/physical-fault allocations are retained in the per-procedure physical reports.

Physical reports explicitly reserve a nominal controller decision per reached inference look. They do **not** measure the classical CP/inversion/power-selection processor's latency or failure rate. The producer's host wall time is recorded separately; it is not a quantum hardware runtime. Physical/synthesis faults can change subsequent intervals, powers and stopping, so recorded-path pricing supplies neither prospective adaptive-runtime coverage nor a hardware phase/amplitude-confidence theorem. Reports also disclose application-loading and formal/sampler exclusions.

At fixed accuracy and confidence, the reading cost is the weighted actual preparation/oracle schedule above, with logical space $n+1$. Surface-code space also depends on distance, protected scratch space and factories; physical time depends on routed Clifford/T work, reset/readout, factory rates and the complete repetition path. The paper's asymptotic IQAE query theorem remains a primary reference, with **no transfer of its constants or termination claim** to these capped or differently allocated procedures.

## Reproduction, limits and formalization

```bash
python scripts/generate_original_iqae.py --output-dir artifacts/iqae-fresh
python -m pytest -q tests/test_original_iqae.py
```

The canonical saved packet has a separate verification command. It checks externally recorded manifest/archive identities, every reached count and cap decision, seed transcripts, phase-preserving QASM and the reconstructed complete quantum cost models:

```bash
python scripts/verify_original_iqae_saved.py \
  --manifest-sha256 de49f2b1b406786605fa4dccf58e4a3ed5116892e867c45351dc522b52610d61 \
  --archive-sha256 e862d92aadac66289c326470de616a3d4782067f4784cf923777730f95dc9e51
```

The verifier checks the trusted source beside its executed script before importing it. Its `--bundle` argument selects saved data and never selects code to execute. It reconstructs exact Clifford+T/routing and the retained-catalog cost calculations without numerical synthesis or a QDK query. Small-law metadata has a declared $3\times10^{-11}$ cross-platform numerical tolerance; recorded sampling probabilities and seed streams are replayed as stored. Primitive words, phases, counts, schedules and physical clock/space calculations retain exact identity checks. This verifies retained evidence, rather than proving a physical sampler or adaptive hardware-confidence theorem.

For another bounded threshold task, use `--n-data`, `--threshold` and `--no-scaling`. `--no-physical` omits the optional recorded-path model. The generator uses the locked Python 3.12 environment, checks source identities before/after the invocation and exports only its own bounded packet. It preserves unknown files rather than removing them.

Source generation is capped at 20 data wires, power 4,096 and 200,000 actual primitives per materialized trial. Simulation separately stops at eight data wires, power 128 and 20,000 admitted primitive operations. The no-native physical companion stops at three data wires before compilation; wider tasks record its unavailability. Base-shot $L_{\max}$ enumeration stops at 256 shots; pooled CP arithmetic stops at 4,096. Configuration also caps groups, reached looks and total shots. A refused next request is retained explicitly and yields an inconclusive status. Lowering sets `qubits_initially_zero=False` and uses the specified ancilla-free construction; a materialized source does not establish a general efficient simulator.

Qiskit core **2.6.2** (Apache-2.0), NumPy **2.5.4**, SciPy **1.18.1** and Matplotlib **3.11.2** supply the locked circuit, array, quantile-seed and plotting tools {cite:p}`prim_qiskit_2_6_2,prim_scipy_1_18_1`. The code and figures are original MIT work. Qiskit Algorithms **0.4.0** was inspected as an Apache-2.0 methodological reference, rather than copied or used as this site's implementation {cite:p}`iqae_qiskit_algorithms_040`. It differs from the published no-overshooting and confidence details; package presence does not settle the audited proof event.

The [notebook](../../notebooks/original_iqae.ipynb) runs the small checks and both sampled procedures. Its optional bounded kernel controls are disabled in static builds; the public page requires no backend. No Lean formalization or Python-to-proof correspondence has been reproduced. Rational arithmetic certificates, numerical circuit checks and conditional source models remain distinct from a mechanized whole-algorithm or physical correctness proof.

## References

```{bibliography}
```
