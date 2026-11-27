---
title: "Complete factor recovery from one uniform-base order"
description: "A bounded end-to-end contract for one selected order-finding base, exact period verification and complete classical prime-power recovery."
downloads:
  - file: ../../notebooks/shor_complete_recovery.ipynb
    title: "Complete factor-recovery notebook"
---

:::{note} Bounded end-to-end source demonstration
The retained study executes 46 small partial QPE trials across 11 fixed cases, including inconclusive results and a generation refusal. Circuit measurements feed a checked phase-to-period bridge and the full classical prime-power recovery procedure. The scientific modules execute from captured source bytes. The owner-reported source-bound test collection passes 378 tests. This is bounded numerical and integer evidence; actual rotation synthesis, surface-code estimation, hardware confidence, Lean formalization and standard Jupyter-kernel execution remain unperformed.
:::

## Motivation and intuition

A successful order-finding experiment can provide more than one factor split. Ekerå shows that the order of one uniformly selected modular group element can support a classical procedure that recovers every distinct prime factor with high probability {cite:p}`complete_ekera2021`. The procedure builds on Miller's factoring method {cite:p}`complete_miller1976`.

The useful information is the divisibility structure of the order. Multiplying it by a controlled product of small prime powers makes an exponent that is likely to contain the necessary factors of many $p-1$ values. Fresh classical modular powers can then separate prime factors by the points at which repeated squaring reaches one. A quantum order call is not needed after each classical split.

The [bounded factoring driver](factoring-driver.md) follows a different policy: it may select new bases and invoke quantum order finding on recursive components. Here one base is selected for the reduced working modulus, its order information is obtained, and one classical complete-recovery procedure follows. Odd orders and orders whose usual Shor half-power gives $-1$ are not discarded before that procedure.

## Task, inputs and notation

The input is an integer $N\geq2$. The requested output is a verified prime-exponent list

$$
N=\prod_j p_j^{e_j},\qquad e_j\geq1,
$$

or an explicitly incomplete result with unresolved components. Every claimed prime, exponent and final product must be checked. The primary paper defines complete factoring as recovering the distinct prime set; our exponent and product checks are an additional output requirement.

| Symbol here | Meaning | Relation to the primary paper |
|---|---|---|
| $n$ | Bit length of the original input $N$ | Input size used by this handbook |
| $M$ | Odd working modulus after the declared classical preprocessing | The integer to which the core procedure is applied |
| $m$ | Bit length of $M$ | The paper's $m$ for that core problem |
| $\omega$ | Number of distinct prime factors of $M$ | The paper's $n$ |
| $b_\phi$ | Number of measured phase bits in one partial quantum trial | Separate from the classical squaring depth |
| $t$ | Two-adic valuation of the completed exponent | The paper's $t$ in Section 3.2 |
| $c\geq1$, $k\geq1$ | Completion-size parameter and number of classical unit probes | The paper's freely selected parameters |

Classical preprocessing removes powers of two and recognizes exact whole perfect powers, retaining their multiplicities. When it leaves an odd composite core, write the resulting relation as $N=2^aM^w$ with the recorded integers $a,w$. A perfect-power root can itself be composite. Prime or otherwise completed classical exits must report zero quantum trials; unsuccessful preprocessing or exhausted caps must retain their state.

For a nontrivial core, select $g$ uniformly from

$$
\mathbb Z_M^*=\{u:1\leq u<M,\ \gcd(u,M)=1\}.
$$

The identity $1$ remains eligible in both the order-base sampler and the later classical-probe sampler. The unit $-1\bmod M$ is also retained. Rejected out-of-range and noncoprime draws, and every gcd used to reject them, belong in the work record. The literal baseline does not convert a rejected draw's gcd into a convenient factor exit. A seeded pseudorandom implementation supplies reproducible choices, not a proof of ideal independent physical randomness.

## Fundamental complete-recovery procedure

### Verify the input period

Let $r=\operatorname{ord}_M(g)$. The classical procedure can consume either the exact order or an explicitly verified positive multiple $R$:

$$
R>0,\qquad g^R\equiv1\pmod M\quad\Longrightarrow\quad r\mid R.
$$

This modular equation does not prove minimality. The record must say **verified order multiple** unless a separately charged exact-order certificate succeeds. Section 3.2.2 explains why additional factors in the order information can help the factoring stage; the theorem's original order-finding premise must still be distinguished from a finite phase-recovery experiment {cite:p}`complete_ekera2021`.

### Complete the exponent with small prime powers

Set $B=\lfloor cm\rfloor$. Construct

$$
S(B)=\prod_{q\leq B\atop q\ \mathrm{prime}}q^{\eta(q,B)},\qquad
\eta(q,B)=\max\{e\geq1:q^e\leq B\}.
$$

Equivalently, $S(B)=\operatorname{lcm}(1,\ldots,B)$. Each largest permitted **prime power** is included. A product containing each small prime only once would be a different completion rule.

The literal completed exponent is

$$
R'=R\,S(B)=2^t o,\qquad o\text{ odd}.
$$

The product is not simplified to $\operatorname{lcm}(R,S(B))$. The baseline retains the specified multiplication, including its exponent-length and arithmetic cost. Prime generation, integer power comparisons, products and the extraction of $2^t$ are explicit classical work.

The proof tracks $\lambda'(M)=\operatorname{lcm}(p_1-1,\ldots,p_\omega-1)$. For a modulus with repeated prime factors, this is distinct from its full Carmichael function. The prime factors in this expression are analysis objects; the implementation does not need them to construct $S(B)$. If $R$ is a multiple of $r$, then $R S(B)$ is a multiple of $rS(B)$, so it cannot remove a prime-divisibility condition already supplied by the true-order completion. Its extra exponent work remains charged.

### Keep every classical probe and squaring level

Draw $k$ fresh independent classical units $x_j$ from the same full group $\mathbb Z_M^*$. For each $j=1,\ldots,k$, evaluate every level

$$
d_{i,j}=\gcd\!\left(x_j^{2^i o}-1,M\right),
\qquad i=0,\ldots,t.
$$

Only $1<d_{i,j}<M$ proposes a nontrivial split. The values $1$ and $M$ remain recorded outcomes. The modulus remains $M$ throughout this literal loop, and every configured $j$ and $i$ is retained even when a previous probe already found the factors or the residue became one.

A charged arithmetic cache may compute $u_{0,j}=x_j^o\bmod M$ once and then $u_{i,j}=u_{i-1,j}^2\bmod M$. It gives the same full chain of residues while replacing repeated exponentiations with modular squares. This changes the counted implementation work; it does not remove a gcd probe or authorize an early stop.

### Refine overlapping factors and recover exponents

Reported divisors can overlap in prime support. Replacing a component by $d$ and $M/d$ does not by itself give a pairwise-coprime basis. The procedure must repeatedly refine overlaps with gcds, merge identical components and recognize exact perfect powers.

Taking a root $z=q^e\mapsto q$ preserves prime support but loses multiplicity in an unweighted set. The implementation therefore needs a weighted ledger or a separate exact reconstruction layer. During an incomplete run, known prime powers and unresolved weighted components must still reconstruct the original $N$.

A complete result requires all leaf bases to pass the declared primality policy, all multiplicities to be recovered by exact division, and

$$
\prod_jp_j^{e_j}=N
$$

with final residual one. A probable-prime label is not an exact primality certificate. A bounded deterministic certificate may support a complete small result; its additional cost and domain must remain visible. Larger uncertified candidates stay explicitly unresolved or probable under their named policy.

## Complexity and success conditions

For an odd core with at least two distinct prime factors, Theorem 1 bounds the classical factoring failure probability by

$$
\epsilon_{\rm factor}\leq
\binom{\omega}{2}\,2^{-k}
+\frac{1}{2c^2[\log_2(cm)]^2}.
$$

The logarithm is base two. The bound concerns the stated uniform-unit order and independent classical probes. It excludes a failed quantum order/recovery step, primality errors, sampler or arithmetic failures, cap exhaustion and hardware faults. A full pipeline must allocate those separately. Unknown $\omega$ cannot be supplied by factoring the production input in advance; any reported conservative substitution must be justified from the input size.

For fixed $c$ and a true order $r<M$, the completed exponent has $O(m)$ bits. Allowing $c$ to grow changes that dependence to $O(c(m)m)$ in the paper's analysis. Consuming an arbitrarily large verified multiple instead also increases the exponent length; its actual bit length must be charged rather than inheriting the true-order bound automatically.

Let $\ell'=\operatorname{bitlength}(R')$. The full cached probe loop performs $k$ initial modular powers, $kt$ modular squares and $k(t+1)$ gcds, in addition to sampling and refinement. With multiplication cost $\mathsf M(m)$, a binary modular-power model contributes $O(k\ell'\mathsf M(m))$, plus the squares and gcd work. Prime generation, perfect-power roots, primality, basis refinement and output verification are additional terms. These are analytical cost dependencies. The retained records count the bounded implementation's actual admitted operations and completed/error events; their admission score is not a general bit-complexity or wall-time theorem.

## Quantum circuit and the phase-to-period bridge

The circuit reuses the actual reversible Fourier modular-add/multiply construction from the [main Shor chapter](../shor.md) and the recycled-control inverse QFT from the [driver](factoring-driver.md). Each partial trial starts from freshly initialized wires, prepares the modular register at one, applies controlled multiplication constants for the selected $g,M$, and retains every control measurement, reset, conditional phase and uncomputation.

The pipeline selects $g$ once. Its default uses one bounded actual partial trial; an optional predeclared cap may permit several partial trials of the **same** $g$. Section 2.2 allows one complete order-finding algorithm to combine several partial quantum runs {cite:p}`complete_ekera2021,complete_seifert2001`. The complete-order invocation count and the actual partial-trial count must therefore be reported separately. This is not permission to select a new $g$ after an unhelpful measurement or after a factor split.

Each measured integer $j$ is retained with the actual $b_\phi$ bits and its circuit provenance. Continued fractions of $j/2^{b_\phi}$ provide candidates; a denominator can be a proper divisor of $r$. A charged LCM may combine denominators from same-base trials, and only exact modular verification admits a positive period. Zero outcomes, failed candidates, incomplete source emulation and exhausted precision/work caps remain visible. Identity-base information must be labeled separately from phase-informed recovery.

The bridge does not use the [existing recovery page's smooth-only pretest](order-recovery.md) to bypass the actual phase input. That earlier route and the stronger 2024 order-recovery analysis have different methods and hypotheses {cite:p}`complete_ekera2024`. A bounded CF/LCM bridge cannot borrow their general success guarantees. Optional minimality verification factors the candidate period, not $M$, and charges all reductions and modular witnesses.

### Executed small demonstrations

All production cases use classical seed 7, including full-range unit rejection sampling. The quantum seed is 2 except the two named N15 failure diagnostics. A predeclared partial count is always completed unless a work/time cap interrupts it; useful earlier words do not silently stop the remaining work.

| Original input / work modulus | Sampled base | Phase bits / partials | Retained phase words | Result | Primitive upper operations / logical wires |
|---|---:|---:|---|---|---:|
| 15 / 15 | 7 | 4 / 1 | 4 | Complete: $3\cdot5$ | 9,143 / 11 |
| 15 / 15; quantum seed 0 | 7 | 4 / 1 | 0 | Inconclusive | 9,143 / 11 |
| 15 / 15; quantum seed 1 | 7 | 4 / 1 | 8 | Inconclusive proper-order denominator | 9,143 / 11 |
| 15 / 15 | 7 | 8 / 32 | All 32 retained; eight zeros | Complete: $3\cdot5$ | 293,792 / 11 |
| 21 / 21 | 11 | 4 / 1 | 0 | Inconclusive | 30,439 / 13 |
| 33 / 33 | 31 | 4 / 1 | 0 | Inconclusive | 48,265 / 15 |
| 33 / 33 | 31 | 4 / 4 | 0, 3, 6, 10 | Complete: $3\cdot11$; exact odd order 5 | 193,060 / 15 |
| 45 / 45 | 26 | 4 / 1 | 0 | Inconclusive | 12,289 / 15 |
| 45 / 45 | 26 | 4 / 3 | 0, 0, 0 | Inconclusive | 36,867 / 15 |
| 225 / 15 | 7 | 4 / 1 | 4 | Complete: $3^2\cdot5^2$ | 9,143 / 11 |
| 259 / 259 | 166 | 4 / 1 requested | No trial admitted | Modulus generation cap | 0 / 0 |

The four-bit cases are deliberately coarse demonstrations; they have no general phase-recovery confidence theorem. The N33 one-trial failure remains beside its separately predeclared four-trial experiment. Earlier fixed-base N33/$g=2$ feasibility and cap diagnostics are separate private evidence, not replacements for the sampled $g=31$ study.

The small circuit below is the actual N15/$g=7$/four-bit source. Its arithmetic blocks are displayed compactly; the [ordinary primitive OpenQASM 3 export](../../assets/generated/shor/single-order-factoring/N15-source/trial.qasm) expands them and preserves scalar and conditional phases. This figure joins the one-partial case, rather than the eight-bit quality case.

![Actual N15 uniform-base order-finding source with every reset and readout](../../assets/generated/shor/single-order-factoring/N15-source/source.svg)

[Open the full circuit SVG](../../assets/generated/shor/single-order-factoring/N15-source/source.svg). The [primitive circuit index](../../assets/generated/shor/single-order-factoring/circuit-index.json) joins 20 exported programs to the retained dynamic envelopes, observed phase words and admitted scale rows. For example, the [N33/$g=31$/four-bit primitive source](../../assets/generated/shor/single-order-factoring/circuits/M33-g31-t4-dynamic.qasm) retains every conditional phase, reset and readout. Independent literal counts match the reported primitive and predicate totals; no QASM import, source-to-lowered operator-equivalence proof or SDK/hardware certificate is implied.

The [study record](../../assets/generated/shor/single-order-factoring/study.json) links the full phase, PRNG-grid, CF/LCM, classical-probe and output records. Measured host clocks are omitted from reproducible science fields; their private receipts are not quantum-runtime estimates.

### Conservative ideal success budget

For $b_\phi\geq2m$, a nearest ideal QPE grid frequency estimates each reduced eigenphase accurately enough for its denominator to appear among the continued-fraction convergents. Its probability is at least $4/\pi^2$ for every eigenphase. For each prime dividing the order, a uniform eigenphase numerator avoids that prime with probability at least $1/2$. Each fresh trial therefore covers its full prime-power denominator with probability at least $2/\pi^2>1/5$. Independence is conditional on the fixed base; different prime-coverage events within one trial need not be independent.

Retaining **all** eligible convergents in the LCM and applying a union bound over at most $m$ order primes gives the derived reference

$$
\epsilon_{\rm order}^{\rm ideal}\leq\min\{1,m(4/5)^S\}.
$$

This fixed-unit bound is a conservative derivation for the uncapped ideal QPE/CF protocol. The finite bridge can discard useful hypotheses when a cap is reached. It does not certify a floating-point SDK, a seeded PRNG or quantum hardware.

For N15, $m=4$, $b_\phi=8$, $S=32$, $c=2$ and $k=10$, substitute $\omega\leq m$ and $\lfloor\log_2 B\rfloor=3$ in the classical reference:

$$
\epsilon_{\rm total}^{\rm ideal}
\leq4(4/5)^{32}+\frac{91}{4608}<0.023<0.05.
$$

The actual 32-trial source experiment completed at these parameters. The bound remains conditional: capped arithmetic, primality certification, finite-grid sampling, binary64/SDK realization, synthesis, controller/readout and physical faults require separate budgets. `local_total_failure_certificate` is `None` in every saved local run.

```python
from dataclasses import replace
from openquantum.single_order_pipeline import PipelineConfig, run_single_order_factorization

config = replace(PipelineConfig(), phase_bits=8, partial_trials=32,
                 classical=replace(PipelineConfig().classical, c="2", k=10))
result = run_single_order_factorization(15, config)
assert result["output_verified"]
assert result["factorization"] == {"3": 1, "5": 1}
```

## End-to-end space-time accounting

For $m$ working bits and $b_\phi$ phase bits, the recycled-control arithmetic uses $2m+3$ logical qubits and $b_\phi$ classical output bits. Each full-register alternative has its own width and readout schedule. The Fourier arithmetic's source-work dependence is $O(b_\phi m^3+b_\phi^2)$ per partial trial; it retains continuous rotations and is not a fault-tolerant time estimate. All $S$ attempted same-base trials, including failures, must be charged. A generated dependency depth or simulated modular-evolution time is not physical elapsed time.

The complete cost has the form

$$
T_{\rm total}=T_{\rm preprocessing}+T_{g\rm\ selection}
+\sum_{s=1}^{S}T_{\rm quantum\ trial,s}
+T_{\rm phase\ bridge}+T_{\rm completion/refinement}
+T_{\rm primality}+T_{\rm output\ verification},
$$

with communication, feedback and measured controller costs included in their relevant stages or explicitly excluded. Cache reuse can reduce classical circuit construction, while input preparation, quantum arithmetic, control resets and readout are repeated on every trial. Selecting $c,k,b_\phi,S$ requires separate order-recovery and factoring-success budgets.

The generator and simulator have separate bit, wire, operation, time and memory caps. Generation-only larger rows retain their status. Refused rows can include partial classical circuit construction; they claim no complete constructor or circuit-cost ledger. Outer host receipts are diagnostic timings. A classical cap can interrupt sampling, exponent completion, refinement or certification; the trace must preserve completed and failed work and the unresolved product.

Actual rotation synthesis remains **unexecuted**. The original packet contains no reset/feedback-aware surface-code estimate; the separate complete-policy study below evaluates conditional resources. They require a full attempted-trial policy, allocated synthesis error, physical initialization/reset/readout and classical-controller assumptions, factories, code distance, layout, active/idle storage and every trial. The main chapter's fixed-base physical reports and the recursive driver's logical counts have different tasks and cannot supply this pipeline's physical result. A later co-design comparison must freeze the same input/output accuracy, success and physical assumptions before changing arithmetic or recovery policy.

### Generator limits and size study

Use `build_order_trial(M, g, phase_bits)` or the generation-only command below. The base supplied to this command is an explicit generator parameter; it is not an additional uniform-base factoring experiment.

```bash
python -B scripts/generate_single_order_factoring.py --source 21 11 10 --output /tmp/new-order-source
```

The current source caps are $m\leq8$, $b_\phi\leq16$, width $\leq19$, 100,000 recursive source/lowered events and the copied arithmetic's 500,000 preflight score. The sampler separately admits width $\leq15$, $b_\phi\leq10$, at most $2^{31}$ estimated leaf-amplitude work and a 45-second between-segment soft check. The study adds a 150-second outer CPU-process bound. The pipeline permits 1–64 same-base partial trials, with a separate 120-second default between-trial wall check. None of these caps yields a physical-runtime bound.

At standard precision $b_\phi=2m$, the size study independently samples a base for each fixed input using seed 7. It generates N15/$g=7$ (11 wires, 9,181 upper operations), N21/$g=11$ (13 wires, 76,108) and N45/$g=26$ (15 wires, 12,381). N33/$g=31$ is refused at the recursive-event cap; N77, N143 and N221 are refused by arithmetic preflight. These are generation-only rows. Their different modular powers explain the nonmonotonic finite counts; three admitted rows do not establish an asymptotic fit or general correctness theorem.

![Standard-precision source counts and retained generation refusals](../../assets/generated/shor/single-order-factoring/logical-scaling.svg)

For $S$ trials the source scaling is $O(S[b_\phi m^3+b_\phi^2])$ work and $2m+3$ peak wires, plus classical phase storage and arithmetic. With $b_\phi=2m$ and the conservative ideal choice $S=O(\log(m/\epsilon_{\rm order}))$, this is $O(m^4\log(m/\epsilon_{\rm order}))$ source work. The denominator LCM, exponent-completion length, $c,k$, input/work preprocessing and primality policy still affect the end-to-end cost. In particular deterministic trial-division certification is bounded to $2^{24}$ here; the general polynomial primality requirement remains open.

## Classical simulation and formalization

The bounded quantum check executes the actual controlled arithmetic, measurements, reset and conditional-feedback operations. An independent small Fourier/order-distribution or exact arithmetic calculation belongs on the verification side, after the production circuit and sampled outcomes are fixed. It must not supply $r$, factors of $M$, a favorable outcome or a stopping rule to the production pipeline.

The paper's Appendix A benchmarks construct inputs with known factorizations and use classical exact or heuristic order simulation. Those are useful external performance experiments; they are not measurements of this circuit or a substitute for the phase bridge {cite:p}`complete_ekera2021`.

No Lean or Coq correspondence proof has been reproduced for these Python functions, adaptive instruments or final prime-exponent output. The [main chapter's external formalization references](../shor.md#available-external-formalization) retain their different theorem models and exact revision requirements. Numerical checks, modular witnesses and source hashes have separate scopes from a mechanized full-algorithm proof.

## Software and source credit
The handbook circuit, integer implementation, explanation and figures are original project work under MIT. Circuit construction uses **Qiskit 2.6.2**, under **Apache-2.0**, in the existing locked Python 3.12 environment {cite:p}`complete_qiskit262`.

Quaspy **1.0.0a1** at revision **8040affdf08814ef7d451d9797d28f7645856151** is a **MIT-licensed algorithm reference** {cite:p}`complete_quaspy_reference`. Its factoring and order-recovery routines are credited; the package and its `gmpy2` or randomness dependencies are not adopted by this implementation. No new package installation is required for this page.

The primary paper is Martin Ekerå, *On completely factoring any integer efficiently in a single run of an order-finding algorithm*, **Quantum Information Processing 20:205**, published online **June 9, 2021**, DOI **10.1007/s11128-021-03069-1** {cite:p}`complete_ekera2021`. Its full text supplies the protocol and theorem; its text, figures and benchmarks are not copied into this demonstration.

The [companion notebook](../../notebooks/shor_complete_recovery.ipynb) contains bounded runnable API examples and saved-record inspection. The [source and evidence archive](../../assets/generated/shor/single-order-factoring/packet.zip) includes exact original sources, tests, environment lock, references and records; its [manifest](../../assets/generated/shor/single-order-factoring/manifest.json) identifies the immutable bytes. Standard Jupyter, complete book/site gates and verified publication remain coordinator responsibilities.

```{include} ../../fragments/resources/20261125/shor-complete-factor-recovery-surface.md
```

```{include} ../../fragments/resources/20261125/shor-original-one-partial-procedure-fidelity.md
```

```{include} ../../fragments/resources/20261125/shor-original-generation-procedure-fidelity.md
```

## References

```{bibliography}
```
