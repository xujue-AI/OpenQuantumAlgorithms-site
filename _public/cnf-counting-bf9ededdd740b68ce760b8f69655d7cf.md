---
title: "Quantum counting with a reversible CNF predicate"
description: "Actual SAT-oracle access, controlled Grover phases, independent finite counting checks and complete logical workloads."
downloads:
  - file: ../../notebooks/cnf_counting.ipynb
    title: "Executable counting notebook"
  - file: ../../assets/generated/openquantum-code.zip
    title: "Python examples and tests"
---

## Motivation and intuition

Search asks for one satisfying assignment. Counting asks how many there are. Quantum counting encodes the satisfying fraction into the two eigenphases of a Grover iterate, then reads those phases with QPE {cite:p}`cnf_counting_1998,prim_amplitude_2002`. The oracle is an actual reversible CNF circuit here: supplying a formula does not supply its satisfying count. Exhaustive enumeration is used only to check small examples independently.

:::{note} Implemented scope

The source constructs the clauses, full uncomputation, uniform preparation, both reflections, every controlled power, inverse QFT and phase readout. Bounded ideal circuits are checked against independently enumerated literal predicates and explicit finite Fourier sums. The generator also lowers a specified CNF family at several sizes, separately from simulation.

The complete measured trial explicitly resets every wire initially. Its coherent zero-entry body and reusable controlled operator remain separate. Small reset-channel checks cover all-zero, all-one and maximally mixed inputs; the default ten-wire Fourier-law check evaluates the zero-entry body. Physical source-model pricing is separate; the optional legacy QDK supplement omits initial resets and is not the complete baseline. Continuous rotations remain unsynthesized; no hardware counting-confidence or formal proof is supplied. The easy small formulas demonstrate correctness and accounting, with no quantum-advantage claim.
:::

## Task, input representation and fundamental algorithm

Let a CNF over $n$ bits contain $c$ clauses and $L$ literal occurrences. Signed literal $i$ denotes $x_{i-1}$; literal $-i$ denotes its negation. Assignment bit $x_0$ is least significant. The desired count is $K=|\{x:F(x)=1\}|$ among $N=2^n$ assignments, with satisfying fraction $a=K/N$.

The [reversible SAT oracle](../grover/sat-search.md) computes each clause into its own zero-initialized bit, phases the all-true clause register, and reverses every clause computation. Conjunction work is restored. Empty and tautological clauses are explicitly handled. The count is not consulted by these steps.

Prepare $|s\rangle=H^{\otimes n}|0^n\rangle$ on assignment bits, with all oracle workspace initially zero. Define

$$O_F|x\rangle=(-1)^{F(x)}|x\rangle,\qquad Q=(2|s\rangle\langle s|-I)O_F.$$

This implementation builds $Q$ separately from a prepared search circuit. Chronologically, it applies the actual oracle, then data-register $H$, the all-zero phase reflection, data-register $H$ again, and a global phase $\pi$. Since $H S_0H=I-2|s\rangle\langle s|$, that minus sign gives the required reflection. **It must survive coherent control.** Losing it swaps the zero-count and all-satisfying endpoint phases. The complete controlled-operator tests compare both control sectors without a global-phase fit.

The actual controlled construction computes clauses without the phase control, applies a phase controlled by that control and all clause bits, and uncomputes the clauses. It similarly surrounds the controlled zero reflection with unconditional data basis changes, then applies Z to the phase control. In the control-zero sector the middle phases are identity and these compute/inverse pairs cancel. This avoids controlling every clause-computation gate while retaining the complete controlled operator, including its sign.

Write $a=\sin^2\theta$. In the good/bad two-dimensional subspace, $Q$ has eigenphases $\pm\theta/\pi$ in units of one full turn. With $b$ phase bits, $M=2^b$, one QPE execution has $M-1$ literal controlled $Q$ calls. It measures phase word $y$ and decodes

$$\widehat K(y)=N\sin^2(\pi y/M).$$

The workspace is retained coherently and restored by every oracle call. Final phase bits are the requested output; data and workspace are discarded. Each full trial begins with explicit reset operations on all phase, assignment and workspace wires. The alternative `initialize=False` body assumes fresh logical-zero registers; it is used for coherent verification and a separately identified reset-excluded legacy estimate. The complete source allows initial reset time/faults to be priced by an appropriate full-instrument model, while an ideal reset gate itself supplies no hardware reliability certificate.

## Small circuit and independent answer

The default formula is

$$F=(x_0\lor x_1)\land(\neg x_0\lor x_2)\land(x_1\lor\neg x_2),$$

with three data bits, three clause bits and four phase bits. Its ten-wire program contains the whole predicate and phase-estimation construction. The generator never receives $K$; its separate raw-literal checker evaluates all eight assignments.

```{embed} #cnf-counting-oracle
```

```{embed} #cnf-counting-program
```

The program drawing groups controlled $Q$ blocks for readability. Every block is the implemented iterate above, not a supplied dense matrix or unit-cost oracle. The [full primitive QASM](../../assets/generated/cnf-counting-phase-safe/complete-trial.qasm) expands the actual gates. The source and dependencies are recorded in the [logical report](../../assets/generated/cnf-counting/logical-resources.json).

For a separately enumerated count, the independent law computes the explicit sums

$$P(y)=\frac12\sum_{\sigma=\pm1}\left|\frac1M\sum_{j=0}^{M-1}e^{ij(\sigma2\theta-2\pi y/M)}\right|^2.$$

This reference does not import the oracle, its controlled iterate or the QFT constructor. Endpoint fixtures include contradictory CNFs ($K=0$), an empty conjunction and tautologies ($K=N$), multiple satisfying assignments, and clean conjunction-work restoration. These distinguish oracle errors from merely fitting an output curve.

The default independent enumeration gives **$K=3$ among eight assignments**. Its ideal statevector law agrees with the finite-Fourier reference to a largest probability error about $2.71\times10^{-14}$. The workspace-zero probability differs from one by about $7.72\times10^{-14}$. The ideal probability inside the stated one-run count-error interval is about **0.902824**. These are deterministic circuit/reference probabilities; no shots or hardware measurements were sampled.

```{embed} #cnf-counting-distribution
```

## Accuracy, repetitions and important variants

The amplitude-estimation bound gives probability at least $8/\pi^2$ of

$$|\widehat K-K|\le\frac{2\pi\sqrt{K(N-K)}}M+\frac{\pi^2N}{M^2}$$

for one ideal run {cite:p}`prim_amplitude_2002`. Without receiving $K$, the implementation uses the uniform radius

$$E_{N,M}=N\min\!\left(1,\frac{22}{7M}+\frac{484}{49M^2}\right).$$

The rational upper bound $\pi<22/7$ makes this radius conservative. It also gives $8/\pi^2>98/121$. For requested ideal failure $\delta$, choose the smallest odd $R\le255$ whose exact integer/rational majority tail

$$\frac{\sum_{j=(R+1)/2}^{R}{R\choose j}23^j98^{R-j}}{121^R}\le\delta$$

meets the exact value of the supplied IEEE float. No floating tail comparison selects $R$. Displayed radii and tails round upward; the displayed success lower bound rounds downward. Execute the **complete circuit** independently $R$ times and take the median of decoded counts.

The decoder uses $t=\min(y/M,1-y/M)$ and the shared rational enclosure of $\sin^2(\pi t)$. That unchanged helper uses Machin bounds for $\pi$ and outward-rounded 192-bit fixed-point cosine intervals. Taking the median of the lower endpoints and of the upper endpoints encloses the exact median, even if endpoint orderings differ. The displayed midpoint's exact IEEE value is compared with this enclosure, and its arithmetic error must fit a separate **$\eta=1/10000$ count-unit allowance**. The reported count radius is therefore $E_{N,M}+\eta$. Nearest-integer recovery has the stated ideal guarantee only when that combined radius is strictly below $1/2$. This executed arithmetic certificate does not certify gate angles, synthesis, device independence or a mechanized quantum-algorithm proof.

At the default $b=4$, the combined radius is **1.880202 count units** and target ideal failure 0.01 selects **$R=11$**. Its quantum component is $737/392$; the decoder's actual midpoint error bound is about $1.82\times10^{-16}$, below the allocated allowance. The tested three-variable, three-clause $b=6$ fixture has twelve total wires and a combined radius below $1/2$; that fixed ideal case permits nearest-integer counting under the median contract. It supplies no general hardware or asymptotic exact-count guarantee.

The [retained readout transcript](../../assets/generated/cnf-counting/readout-transcript.json) uses seed 20261118 to draw $R$ phase words from the independently checked ideal circuit law, then runs a decoder that receives only those words, $b$ and $n$. The count is consulted only afterward by a separate diagnostic. All modeled complete runs, including every preparation, oracle/inverse, reflection and readout, are charged in the ledger. This is **classical ideal-model sampling**, not $R$ reexecuted gate streams, QPU shots, or a confidence proof from one seed.

At fixed fraction precision $\epsilon$ and confidence, the amplification work is $O(\epsilon^{-1}\log(1/\delta))$, multiplied by actual oracle/reflection costs. Absolute count precision $\Delta K$ instead requires $\epsilon=\Delta K/N$. A fraction-precision example must not be advertised as an efficient exact-counting algorithm for arbitrary $n$.

The related [unknown-count SAT search](../grover/sat-search.md) seeks a witness and verifies it classically; it does not estimate $K$. [Fresh branch-adaptive amplitude estimation](iterative.md) uses amplified-flag trials and has its own interval/cap contract. This counting page implements the conventional QPE route; it does not inherit another variant's query constants or adaptive hardware confidence.

## End-to-end logical scaling and fault-tolerant analysis

The oracle requires $n+c+w$ target wires, where its clean conjunction pool is

$$w=\max\!\left(0,\max_{j\text{ non-tautological}}(|C_j|-2)\right),$$

with zero work when the set of such clauses is empty. This compact counting allocation omits the SAT-search builder's unused diffuser/marking pool: these two phases use an ancilla-free construction here. Dropping a wire is permitted only when no clause-computation gate acts on it; the projection checks that condition explicitly. Reduced width does not by itself prove lower compiled physical cost, because multi-controlled phase synthesis can become more expensive.

The phase register adds $b$ wires. Let $C_O(n,c,L)$ be the actual lowered CNF computation, marking and uncomputation cost, and $C_D(n)$ the actual data-reflection cost. A full repeated workload is

$$G_{\rm total}=R\left[C_{\rm reset}(W)+n+b+(2^b-1)(C_O+C_D)+C_{\rm IQFT}(b)+C_{\rm readout}(b)\right],\qquad W=n+c+w+b.$$

Both terms include the controlled implementation and its coherent sign. Oracle construction, literal masks, clause computation/uncomputation and workspace belong to $C_O$; no oracle-call unit gate cost is assumed. The compiler uses ancilla-free multi-controlled phases for the data reflection, so primitive scaling must be measured rather than inferred from the count of source MCX instructions. The [five-row scaling report](../../assets/generated/cnf-counting/scaling.json) compiles the explicit implication-chain family $\bigwedge_{i=0}^{n-2}(\neg x_i\lor x_{i+1})$ at fixed $b$ and $\delta$. Those rows are generation/lowering evidence, with no additional statevector claim.

```{embed} #cnf-counting-ledger
```

The default full measured circuit has **2,506 lowered operations** and dependency depth **1,591**. Eleven complete runs charge 165 controlled iterates, 330 clause-computation/inverse passes, eleven uniform preparations, **110 initial resets**, 44 phase measurements and **27,566 primitive operations**. The dependency-depth sum is 17,501; it is not a routed physical duration. The five compiled family rows retain their full gate dictionaries and exact input formulas:

| Variables $n$ | Clauses | Live wires | Operations/run | Dependency depth/run |
|---:|---:|---:|---:|---:|
| 2 | 1 | 7 | 792 | 511 |
| 3 | 2 | 9 | 1,755 | 1,156 |
| 4 | 3 | 11 | 3,408 | 2,245 |
| 5 | 4 | 13 | 6,351 | 4,382 |
| 6 | 5 | 15 | 10,224 | 5,972 |

These rows hold the four-bit quantum fraction-accuracy and eleven-run confidence contract fixed, with the same separate decoder allowance. Their formulas are an easy implication chain and differ from the default three-clause formula. They were compiled and counted, not simulated or physically estimated. Their absolute count radius grows with $2^n$.

The [matched additive-count grid](../../assets/generated/cnf-counting/matched-count-scaling.json) instead fixes the combined count target at **$54/125=0.432$**, failure at 0.01 and $R=11$, and selects $b=n+3$. Every row includes the same decoder allowance. This exposes the higher evolution work required to maintain absolute count accuracy:

| Variables $n$ | Phase bits $b$ | Live wires | Operations/run | Combined count radius | Executed evidence |
|---:|---:|---:|---:|---:|---|
| 2 | 5 | 8 | 1,600 | 0.431542 | Lowering, small ideal law and modeled readout transcript |
| 3 | 6 | 11 | 7,235 | 0.412250 | Lowering, small ideal law and modeled readout transcript |
| 4 | 7 | 14 | 28,474 | 0.402604 | Generation/lowering only |
| 5 | 8 | 17 | 107,043 | 0.397781 | Generation/lowering only |
| 6 | 9 | 20 | Refused: 346,192 requested | Target specified; export refused | Actual emitted operation count exceeds 200,000 |

The two small modeled transcripts recover nearest integers 3 and 4, respectively, without receiving these counts. The counts enter only afterward as independent diagnostics. These transcripts sample a checked ideal law; they do not reexecute eleven gate streams. Four rows have generated circuits; the fifth records an explicit refusal and makes no simulated/exported/physical-result claim. All five share the requested target, rather than changing it to accommodate the cap.

The full [primitive trial QASM](../../assets/generated/cnf-counting-phase-safe/complete-trial.qasm) includes initialization and readout for a full-instrument resource model. The optional legacy QDK supplement instead uses the separately exported [zero-entry body](../../assets/generated/cnf-counting-phase-safe/zero-entry-body.qasm), because that adapter rejects resets. Its illustrative profile is unchanged: physical error $10^{-4}$, 100 ns gates and 500 ns measurements. It weights the body runtime by $R$ and divides the whole-workload physical-fault allowance 0.005 over all executions. A whole-median synthesis-model allowance $10^{-4}$ is likewise divided over $R$ outputs. This supplement excludes initial reset and cannot serve as a complete source baseline. The audited PSSPC scalar is a mean-fit model, not a certificate of count-distribution error.

At schematic level, surface-code data space scales as $O(d^2W)$ plus the selected magic-state factories. Physical time also depends on synthesized T demand, factory rates, initial resets, distance, layout and scheduling. These formulas identify dependencies; they are **not executed physical estimates**. The original packet contains no reset-inclusive physical projection; the separate conditional study below evaluates the complete reset/readout trial. `--estimate` alone records only the separately labeled reset-excluded body supplement. The [frozen Grover baseline](../grover.md#end-to-end-resource-analysis) remains unchanged.

The legacy supplement excludes physical initialization/reset. Routing, decoder/controller latency, concrete rotation synthesis and its runtime tails, and classical parsing/compilation/median processing remain beyond the legacy body model; the separate complete-source study below states its conditional implementation allowances. A future hardware confidence claim must account for these and justify every error composition. Fewer oracle calls alone supply no matched physical advantage.

```{include} ../../fragments/resources/20261125/cnf-counting-resources.md
```

## Reproduction, limits and formalization
The [phase-preserving supplement](../../assets/generated/cnf-counting-phase-safe/manifest.json) expands the complete and zero-entry exports with explicit `gphase`. Its [correction record](../../assets/generated/cnf-counting-phase-safe/correction.json) binds the original bytes and all nested controlled-iterate phases. Source replay checks the retained primitive sequence; no QASM importer round trip is claimed. Original logical and native evidence remains unchanged, and the corrected body export supplies no complete physical estimate.

```bash
python scripts/generate_cnf_counting.py --output-dir artifacts/cnf-counting-fresh
python -m pytest -q tests/test_cnf_counting.py
```

Supply another formula as JSON containing `n_variables` and `clauses`:

```bash
python scripts/generate_cnf_counting.py --cnf-file formula.json \
  --phase-bits 3 --no-sim --no-scaling --output-dir artifacts/counting-export
```

Generation caps are **12 variables, twelve phase bits, 32 total wires and 200,000 emitted primitives**. Only this CNF implementation's phase ceiling has changed; other algorithms retain their existing caps. Simulation is separately capped at twelve total wires; exhaustive reference counting at eight variables. Not every combination within the individual caps passes the combined guard. Larger exports carry no simulation or physical-cost claim.

The preflight first lowers one actual controlled iterate and one IQFT. It multiplies the controlled-iterate primitive count exactly by $2^b-1$, then adds $n+b$ preparation Hadamards, $W$ initial resets and $b$ measurements. The full circuit groups those **flat primitive definitions** for drawing and expands them without another optimizing transpilation. This preserves the exact preflight count and all component global phases. Tests compare the emitted count in measured/reset and coherent-body modes and check global-phase retention explicitly. The count is an emitted-program bound, not a compiler memory/time certificate.

Reusable oracle/control and singleton IQFT lowering explicitly sets `qubits_initially_zero=False`. The MCX high-level synthesis method is pinned to the ancilla-free `noaux_v24` implementation in [Qiskit's exact-version source](https://github.com/Qiskit/qiskit/blob/2.6.2/qiskit/synthesis/multi_controlled/mcx_synthesis.py). Its quadratic CX construction avoids exponential Gray-code expansion and spectator borrowing. The singleton width guard bounds its controls at 31; the report records the actual maximum. Full small controlled operators are checked on both control sectors, dirty clause patterns and occupied spectator/conjunction inputs. The optional unchanged resource adapter receives an already-flat primitive circuit from that lowering; it cannot borrow occupied wires through high-level gate synthesis.

The [notebook](../../notebooks/cnf_counting.ipynb) reuses the module, draws both circuits, runs the independent checks and records the complete logical ledger. Its bounded parameters can be edited and reexecuted in a local/Binder kernel. The public static page needs no server and does not execute Python.

Circuit construction/export/ideal simulation use Qiskit core **2.6.2**, Apache-2.0 {cite:p}`prim_qiskit_2_6_2`; arrays and original plots use NumPy **2.5.4** and Matplotlib **3.11.2**. The shared decoder helper and its exact source hash are included with the dependency snapshots. Optional physical modeling uses the separately audited QDK **1.34.0** adapter. The implementation and generated figures are original MIT work. Source hashes, input formula, locked environment and device are retained in the output packet; use the complete downloadable package rather than treating flat source snapshots as an installable distribution.

No Lean or other mechanized proof has been reproduced for this CNF counting implementation. The controlled-sign, full small-operator and workspace checks are numerical implementation evidence. External amplitude-amplification proof projects discussed in [Grover verification](../grover.md#verification-and-formalization) do not prove this Python generator or its physical compilation.
