---
title: "A full 31-wire path-majority DQI output law"
description: "A literal fixed degree-two DQI pass, its complete signed output law, and a separate 227-draw ideal optimum-success plan."
downloads:
  - file: ../../notebooks/current/dqi_q31_full_output.ipynb
    title: "Executed Q31 DQI companion notebook"
  - file: ../../notebooks/optimization/dqi-q31-full-output.ipynb
    title: "Retained original Q31 notebook"
---

(dqi-path-majority-q31)=
## Motivation and fixed task

Decoded quantum interferometry (DQI) prepares signed low-weight clause-error
words, computes their incidence syndromes, coherently removes the clause
register and Fourier-transforms the syndrome register {cite:p}`frontier_dqi2025`.
This original example exposes every primitive and the resulting interference
on **all 31 wires**. It extends the separate [22-wire pass](dqi-path-majority-k2.md)
to three paths. Here **`k=3` counts paths; the polynomial degree is still two**.

Three internally vertex-disjoint five-edge paths join root zero to terminal one:

$$
(0,2,3,4,5,1),\quad(0,6,7,8,9,1),\quad(0,10,11,12,13,1).
$$

The fixed input has signs `(1,1,1,1,0)` on the first path and five ones on each
remaining path. Their parities are `(0,1,1)`. Fixing $x_0=0$ leaves $n=13$
assignment bits, $m=15$ clauses and $N=14$ vertices. Integer bit $j$ is
$x_{j+1}$; assignment bit zero is the terminal coordinate. For ordered edge
$(u_i,w_i)$, let

$$
f(x)=\sum_i\mathbf 1[x_{u_i}\oplus x_{w_i}=v_i],\qquad
S(x)=\sum_i(-1)^{v_i+x_{u_i}+x_{w_i}}=2f(x)-15.
$$

Terminal one satisfies the two odd paths and forces one violation on the even
path. Moving that violation gives five optimum assignments, each with score
14. A terminal-zero assignment needs two violations. Propagating signs along
each path constructs an optimum in $O(m)$ classical work. **This family is an
implementation example with an easy classical optimum; no optimization
advantage is claimed.**

:::{important} Executed scope and preserved history

A bounded Python 3.12 simulation on **20 November 2026** applied all **3,114
unitary primitives** in the unchanged original 31-wire stream. It retained
full basis indices and all nonzero amplitudes, with no gate fusion,
nonzero-amplitude pruning, postselection or normalization repair. Initial
resets were admitted only on the explicitly known-zero state. Readout means
the complete unconditional Born marginal, rather than sampled measurements.

The original module, input and source ledger keep their historical
generation-only flags. This successor records a separate full-output result;
it does not rewrite those earlier bytes. The pass retains **57 unsynthesized
RY occurrences**. Hardware reset noise, actual QPU shots, fault-tolerant
prices and a reproduced proof-assistant theorem remain separate requirements.
The current notebook's five-cell kernel run authenticates the saved packet,
checks a three-wire CCX motif and generates a larger source-only workload.
The archived full 31-wire pass retains its own execution scope.
:::

## Fundamental algorithm and literal circuit

Clause wires 0–14 hold the error word $e$. Assignment wires 15–27 hold its
reduced incidence syndrome. Scratch wires 28–30 first hold a weight counter
and flag, are erased, and are then reused by the decoder. The prepared state is

$$
\frac{1}{\sqrt{4020}}\sum_{|e|\le2}a_{|e|}|e\rangle,
\qquad(a_0,a_1,a_2)=(15,15,2),
$$

because $15^2+15\cdot15^2+\binom{15}{2}2^2=4020$. This covers all 121
zero/singleton/pair words. Four internal syndrome bits of each path determine
four prefix parities. Their five-bit majority recovers the path error whenever
its weight is at most two. Global weight at most two supplies that local
promise on every path. The decoder preserves terminal syndrome and reverses
its scratch computation. Its off-promise action supplies no every-neighbor
recovery guarantee.

![Original full 31-wire stage diagram with all register coordinates and exact source counts. Each long block groups the unchanged literal primitive stream.](../../assets/generated/optimization/dqi-q31-full-output/figures/circuit.svg)

| Stage | Applied unitary primitives |
|---|---:|
| Degree-two preparation and counter erasure | 1,485 |
| Input sign Z gates | 14 |
| Explicit incidence CX gates | 27 |
| Three clean majority decoders | 1,575 |
| Hadamards on all assignment wires | 13 |
| Complete unitary pass | **3,114** |

Each decoder has 34 full phase-exact CCX words and 15 additional CX gates,
or 525 primitives. All 186 preparation/decoder CCX words in the complete
program use their explicit 15-gate H/CX/T/T-dagger decompositions. All 28
controlled-RY pairs use their four primitive gates. The simulator applies
those individual primitives; recognizing the words in a source review does
not fuse them during execution.

The totals are H 385, CX 1,272, T 744, T-dagger 558, X 84, Z 14 and RY 57.
Adding 31 known-zero resets and 13 readout mappings gives **3,158 operational
events** per complete draw; seven barriers give 3,165 source records.
The [NDJSON](../../assets/generated/optimization/dqi-q31-full-output/source/assets/generated/optimization/dqi-path-majority/generated/program.ndjson),
[QASM](../../assets/generated/optimization/dqi-q31-full-output/source/assets/generated/optimization/dqi-path-majority/generated/program.qasm)
and [unchanged ledger](../../assets/generated/optimization/dqi-q31-full-output/source/assets/generated/optimization/dqi-path-majority/generated/program-ledger.json)
contain the complete literal source. Input preparation, sign access, incidence
access, decoder construction and readout are included; no decoder oracle is free.

## Full signed output law and empirical comparison

The graph's shortest cycle has ten edges. Two distinct weight-at-most-two
words cannot share a syndrome, since their difference has weight at most four.
After clean decoding and all 13 Hadamards, the independent ideal coefficient
reference therefore gives

$$
\psi(x)=\frac{\sum_{|e|\le2}a_{|e|}(-1)^{v\cdot e+x\cdot s(e)}}
{\sqrt{8192\cdot4020}}
=\frac{S(x)^2+15S(x)}{\sqrt{8192\cdot4020}}.
$$

The last equality uses $\sum_{i<j}z_i z_j=(S^2-15)/2$. Amplitudes are
negative for scores 1–7 and positive for scores 8–14. Comparison retains
these signs without a fitted global phase. The probability is

$$q(x)=\frac{f(x)^2(2f(x)-15)^2}{8\,232\,960}.$$

The implementation compared all 8,192 assignment probabilities with this
reference. It calculated each raw marginal as
$\sum_{e,g}|\psi_{\rm raw}(e,x,g)|^2$ over **every auxiliary value**. Exactly
zero cyclotomic entries are implicit; nonzero entries are retained even when
small. The observed nonzero auxiliary mass is entirely at auxiliary zero.

| Saved full-pass result | Value |
|---|---:|
| Raw norm squared, retained without repair | `0.9999999999999996` |
| Maximum unconditional probability discrepancy | `1.8870627314322445e-18` |
| Maximum signed amplitude discrepancy | `1.3877787807814457e-17` |
| Ideal coefficient-reference optimum probability | $8281/411648\approx0.020116701648$ |
| Raw optimum probability | `0.02011670164800994` |
| Ideal coefficient-reference expected score | $2655/268\approx9.90671641791$ |
| Raw expected score | `9.906716417910443` |
| Actual sparse primitive state visits | 499,496 |
| Peak retained full-index entries | 8,192 |

![Full Q31 score probability histogram for the independent ideal coefficient reference. Every assignment was compared with the executed raw marginal.](../../assets/generated/optimization/dqi-q31-full-output/figures/score-law.svg)

The native H/CX/T/T-dagger/X/Z arithmetic is exact in
$\mathbb Q(\zeta_8)$ with dyadic coefficients. Each RY uses the recorded
binary64 sine/cosine values as exact dyadics. An independent 33-term rational
Taylor enclosure bounds their error around the actual stored binary angle;
an independent square-root enclosure bounds preparation discrepancy. The
conservative state bound is `3.244201501337957e-15`, rounded upward. It bounds
the distance and total variation between the **two normalized endpoints**:
the ideal emitted-angle source and the ideal coefficient reference. It does
not turn the raw slightly unnormalized dyadic mass into a normalized law.
The raw norm and probabilities remain separate in the saved result.

## End-to-end repetitions and fault-tolerant accounting

The earlier 13-draw physical workload remains a 13-draw workload. For Q31 its
ideal optimum miss probability is

$$\left(1-\frac{8281}{411648}\right)^{13}\approx0.768.$$

It does **not** certify high-probability optimum output. For a separate ideal
one-percent-miss plan, the predeclared source probability floor was
$p_-=8281/411648-10^{-10}$. The executed exact arithmetic checks

$$ (1-p_-)^{227}\le0.01<(1-p_-)^{226}.$$

Thus **227 independent ideal source draws** suffice under the stated floor.
The saved reference-software witness list contains 227 seeded draws from the
independent exact analytic law. Those are software reference draws, with no
QPU sampling, PRNG theorem or raw-distribution normalization claim.

![Ideal optimum-miss curve, marking the retained 13-draw workload and the separately verified 227-draw plan.](../../assets/generated/optimization/dqi-q31-full-output/figures/repetition.svg)

| Complete 227-draw source workload | Occurrences |
|---|---:|
| Operational events excluding barriers | 716,866 |
| Applied unitary primitives | 706,878 |
| Native T and T-dagger gates | 295,554 |
| Unsynthesized RY rotations | 12,939 |

The original Q31 packet did not contain physical prices. A matched surface-code estimate must
synthesize these rotations with an explicit algorithm/synthesis/physical
error allocation, account for all repeated preparations, input accesses,
resets and readouts, and use the frozen baseline assumptions. Multiplying or
reusing the old 13-draw physical prices would not establish that estimate.
The separate matched conditional 227-draw study below adds a surface-code
price to these source counts and ideal success arithmetic. Improved co-design
remains future work.
The occurrence table excludes classical source assembly, probability-plan
arithmetic and candidate verification. Source/input preprocessing takes
bounded-word $O(m)$ work for this family; verifying every proposed assignment
adds $O(Rm)$ classical work for $R$ draws. These classical costs have no
measured end-to-end timing or physical price here.

## Scalable generator and system-size cost

The portable [generator](../../assets/generated/optimization/dqi-q31-full-output/code/generate.py)
calls the unchanged original `make_plan`, `iter_operations` and `iter_ndjson`
APIs. It accepts $3\le k\le12$, at most 20,000 operations and 8 MiB per
export, and allocates no quantum state. For the same sign-family extension
(one even path and all other paths odd),

$$
n=4k+1,\quad m=5k,\quad Q=9k+4,
$$

$$
G_{\rm unitary}=1073k-105,\quad
G_{\rm operational}=1086k-100,\quad
G_{T/T^\dagger}=448k-42,\quad G_{RY}=20k-3.
$$

These formulas were compared with actual emitted source for bounded sizes.
The fixed degree/path length gives linear source gate counts and $O(m+n)$
wires. Source preprocessing uses bounded-word $O(m)$ work but retains
$O(mn)$ incidence-mask bits; gate counts are not a producer bit-complexity
claim. The classical optimum remains linear. Only **fixed Q31** has the
full-output execution described above; larger rows are source emission and
ideal reference mathematics.

The ideal optimum probability for this extension is

$$
p_k=\frac{5[(m-2)(2m-2)]^2}
{2^{4k+1}(m^3+3m^2-2m)}.
$$

The factor $2^{4k+1}$ makes $p_k$ decay exponentially despite linear gate
counts. At fixed target miss $\delta$, complete repetition work scales as
$\Theta((m+n)\log(1/\delta)/p_k)$ in the small-$p_k$ regime. The bounded
scaling tool encloses $(1-p_k)^r$ with 128-bit dyadic recurrence for at most
10,000 draws; it reports refusal when this cap supplies no one-percent plan.
Those ideal coefficient-reference plans do not inherit Q31's emitted-angle
certificate or fault-tolerant price. See the
[size table](../../assets/generated/optimization/dqi-q31-full-output/scaling.json).

```{include} ../../fragments/resources/q31-dqi.md
```

## Reproduction, classical simulation and formalization

The [packet ZIP](https://github.com/xujue-AI/OpenQuantumAlgorithms/blob/main/assets/generated/optimization/dqi-q31-full-output/packet.zip)
contains the unchanged generator module/source input, literal simulator,
tests, all five complete sparse checkpoint vectors, all 8,192 raw and ideal
output rows, literal primitive trace, the reference witness list, figures and
an authored notebook. Gzip compression is lossless and the manifest binds
both compressed and decoded bytes. The
[saved checker](../../assets/generated/optimization/dqi-q31-full-output/code/verify_q31_packet.py)
requires an externally trusted manifest hash and rejects changed, missing or
extra members. Authentication is separate from numerical replay.

The [executed notebook](../../notebooks/current/dqi_q31_full_output.ipynb)
authenticates the compact saved summary, demonstrates all eight columns of
the explicit three-wire CCX motif, and emits a k4 source-only gate count.
Its five Python 3.12.14 code cells are recorded in the
[execution profile](../../reproducibility/release-notebook-profiles.json).
The [original notebook](../../notebooks/optimization/dqi-q31-full-output.ipynb)
is retained unchanged. The [replay command](../../assets/generated/optimization/dqi-q31-full-output/code/reproduce.py)
is a separate opt-in fixed 31-wire simulation with finite CPU, file and
in-source state bounds. A dense complex128 vector would require 32 GiB;
this full-index sparse pass exploits the fixed example's support while
preserving all nonzero amplitudes. It supplies no scalability promise for
arbitrary DQI instances. The saved run used no GPU.

The simulator and article are original MIT-licensed project work, using the
Python standard library; pytest verifies primitive/sign/integrity behavior.
There is **no reproduced Lean or other proof-assistant formalization** of
this full circuit in the packet. The independent review is a mathematical
and static-code review, with its execution boundary disclosed. General DQI,
other polynomial choices and decoders remain separate algorithm variants.

## References and exact implementation credits

The DQI algorithm reference is the Nature paper with DOI
`10.1038/s41586-025-09527-5` {cite:p}`frontier_dqi2025`. This page's
path-family derivation, diagrams and code are original rather than copied
paper or survey content. The
[source snapshot](../../assets/generated/optimization/dqi-q31-full-output/source/src/openquantum/optimization_dqi_path_majority.py)
is bound to SHA-256
`ba3015dbdf35fe3ccec6a79503f2e911b735c2ea716969f690eb5fbc5e3c61bf`;
the [literal simulator](../../assets/generated/optimization/dqi-q31-full-output/code/q31_sparse.py)
is bound to
`df0b0e29f44452a2610a4bbb5dbce8d291fc995819bcdf5cd9d2d457cc5baee7`.
