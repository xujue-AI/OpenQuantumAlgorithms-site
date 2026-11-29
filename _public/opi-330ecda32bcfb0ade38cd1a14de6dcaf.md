---
title: "Optimal polynomial intersection: full memory and streaming"
description: "Complete bounded OPI circuits with product masks, NTT and coherent decoding, one-pass ordinary and Hermite streams, independent checks and conditional end-to-end resources."
---

## Motivation and task

Optimal polynomial intersection asks for a polynomial whose evaluations fall
in as many allowed sets as possible. Decoded quantum interferometry (DQI)
turns this score into an interference pattern: prepare a superposition of
errors, coherently compress the decodable errors into their syndromes, and
Fourier transform those syndromes into polynomial coefficients. The code
structure makes compression possible; interference can give high scores more
probability than uniform coefficient sampling
{cite:p}`frontier_dqi2025,frontier_dqi_rosmanis_2026`.

This chapter supplies three complete bounded implementations: OPI with
stored input and independent product masks, ordinary OPI with one pass over a
membership stream, and Hermite OPI with a whole Hasse jet as each streamed
symbol. The [executable companion](../../notebooks/optimization_opi_complete.ipynb)
generates and replays their actual logical primitives. The
[download bundle](https://github.com/xujue-AI/OpenQuantumAlgorithms/blob/main/assets/generated/optimization/opi-complete-20261123/opi-complete-download.zip),
[result record](../../assets/generated/optimization/opi-complete-20261123/RESULT.json)
and [manifest](../../assets/generated/optimization/opi-complete-20261123/manifest.json)
bind source, raw states, full output laws, classical references and resources.
The circuits include initialization and joint flag/coefficient readout. Their
small CPU demonstrations do not establish a quantum runtime advantage.

Write

$$
Q_u(X)=\sum_{r=0}^{K-1}u_rX^r,\qquad
f(u)=\sum_{i=1}^{m}\mathbf1[Q_u(a_i)\in S_i]
$$

for ordinary OPI over a prime field $\mathbb F_q$. Nodes are distinct and
allowed sets have equal nontrivial cardinality. Hermite OPI replaces the
value $Q_u(a_i)$ by a tuple of $s$ Hasse derivatives. Thus $K$ is the number
of unknown coefficients, $m$ the number of rows, $s$ the jet length, and $d$
the largest error **block** weight to decode. Ordinary OPI has $s=1$.
Each field element uses $b=\lceil\log_2q\rceil$ little-endian binary wires.
Labels $q,\ldots,2^b-1$ are padding with explicit guards and reversible
extensions in the source.

## How interference produces an answer

Let $\Sigma=\mathbb F_q^s$, $\rho=|S_i|/|\Sigma|$, and define

$$
g_i(z)=\frac{\mathbf1[z\in S_i]-\rho}{\sqrt{\rho(1-\rho)}},\qquad
|h_i\rangle=|\Sigma|^{-1/2}\sum_{z\in\Sigma}g_i(z)|z\rangle.
$$

The centered state is unit norm and orthogonal to uniform. Its field Fourier
transform $|\widehat h_i\rangle$ has no zero-symbol amplitude. With mixing
parameter $\theta$, prepare

$$
|\Psi\rangle=\bigotimes_{i=1}^{m}
\left(\sqrt{1-\theta}|0\rangle+
\sqrt\theta|\widehat h_i\rangle\right).
$$

Its block weight is $\operatorname{Bin}(m,\theta)$. Restricting to weight at
most $d$ has probability

$$
A=\sum_{k=0}^{d}\binom mk\theta^k(1-\theta)^{m-k}.
$$

For the parameters below, the syndrome map is injective on this sector. The
decoder erases the error while preserving its syndrome. Coefficient Fourier
readout then has unnormalized accepted amplitude

$$
a_d(u)=q^{-K/2}\sum_{k=0}^{d}
\theta^{k/2}(1-\theta)^{(m-k)/2}
e_k\!\left(g_1(J_1(u)),\ldots,g_m(J_m(u))\right),
$$

where $e_k$ is the elementary symmetric polynomial and $J_i(u)$ is the value
or whole jet at node $i$. Joint probability of “accepted and output $u$” is
$|a_d(u)|^2$; conditional probability is $|a_d(u)|^2/A$. Every reported useful
probability includes the acceptance flag.

The full state is retained, including rejection and floating cancellation
residues. Full memory computes its flag from clean auxiliary registers after
correction. Streaming computes a weight/validity herald first and controls
every later syndrome, decoder and coefficient-Fourier operation on it.
Deferred measurement therefore leaves failed branches with their error
information; in the streaming circuit their coefficient register stays zero.
Full-memory rejection undergoes the unconditional coefficient Fourier
transform, so its failed flag can accompany any coefficient output. A failed
streaming zero polynomial is tagged as failure even when it scores well.

## Full memory: preparation, NTT and correction

The stored-input implementation follows Rosmanis's independent product masks
and exact centered-list preparation, especially Claim 3.1 and Sections
3.2--3.5 of `arXiv:2601.15171v1`
{cite:p}`frontier_dqi_rosmanis_2026`. Each mask is prepared with
$R_Y(2\arcsin\sqrt\theta)$; its nonzero Fourier error is prepared conditioned
on that mask. No exhaustive score search chooses the masks or activation.

Let $|u_q\rangle=q^{-1/2}\sum_z|z\rangle$ and

$$
D(\phi)=|u_q\rangle\langle u_q|+
e^{i\phi}(I-|u_q\rangle\langle u_q|),\qquad
\Xi_i(\psi)|z\rangle=e^{i\psi\mathbf1[z\in S_i]}|z\rangle.
$$

For $\rho\leq1/2$, set $\gamma=\arcsin\sqrt\rho$,
$\tau=\lfloor\pi/(4\gamma)\rfloor$, $\beta=\pi/2-2\tau\gamma$,
$\phi=\arccos(-\tan\beta/\tan2\gamma)$ and
$\psi=\arccos(\sin\beta/\sin2\gamma)$. The exact preparation word is

$$
G_i=e^{i(\pi-\psi)}\Xi_i(\pi+2\psi)D(\phi)
\bigl(\Xi_i(\pi)D(\pi)\bigr)^\tau.
$$

Dense lists use their complement and a compensating phase. Every factor,
including the mask-controlled scalar, stays in the circuit. With
$F_q|a\rangle=q^{-1/2}\sum_z e^{2\pi iaz/q}|z\rangle$, the controlled
word $F_qG_iF_q^{-1}$ prepares an active row from error zero; inactive rows
stay zero. The relation between mask one and a nonzero error allows reversible
mask erasure. The high-weight product tail is retained.

The syndrome moments are $s_r=\sum_i e_i a_i^r\pmod q$ for $0\leq r<K$.
When nodes are all nonzero field elements and $q-1$ is a power of two, the
generator emits an actual radix-two NTT, copies the moments and inverts the
NTT to restore errors. Other supported node sets use explicit
multiply/add/inverse-multiply cells. No Fourier, field-add or decoder callback
survives in the logical executor.

For radius one, the algebraic decoder computes $s_0^{-1}$ and candidate
node $a=s_1s_0^{-1}$. It requires $s_0\ne0$, checks the node and every
remaining moment $s_r=s_0a^r$, subtracts $s_0$ from that node's error, then
reverses the predicate, checks, ratio and inverse. Zero, invalid and
off-promise syndromes cause no correction. Targets are translated reversibly;
padding is fixed. It uses $Kb+1$ clean work bits. This avoids a complete
$q^K$ syndrome table, while its field microcircuits still expand polynomially
in $q$.

The bounded radius-two path compiles the vacuum and all errors of weight at
most two, with separate classical extended-Euclidean RS checks. That
classical decoder is executable; a general fast coherent Euclidean decoder
is not supplied. Rosmanis's nearly linear bound also assumes
quantum-addressable memory and faster field arithmetic than this finite-table
compiler. The bounded full workflow does not inherit that runtime bound.

```{mermaid}
flowchart LR
  A[Product masks] --> B[Controlled centered-list and Fourier preparation]
  B --> C[Erase masks]
  C --> D[NTT, moment copy, inverse NTT]
  D --> E[Inverse, ratio, verify, subtract, uncompute]
  E --> F[Coefficient inverse Fourier]
  F --> G[Clean-auxiliary flag and joint readout]
```

The canonical instance has $q=5$, $m=4$, $K=3$, $d=1$, $\theta=1/10$,
nodes $(1,2,3,4)$ and lists
$\{0,1\},\{2,4\},\{1,3\},\{0,2\}$. The useful score is at least three.
There are 125 polynomials and 17 decodable vacuum/singleton errors.
Its 36 logical wires comprise four masks, twelve error bits, nine
coefficient/syndrome bits, ten decoder work bits and one output flag.

| Full-memory stage | Unitary primitive records |
|---|---:|
| Product masks | 4 |
| Four controlled error preparations | 1,612 |
| Mask erasure | 16 |
| NTT, moment copy and inverse NTT | 824 |
| Algebraic correction and full uncompute | 1,416 |
| Three coefficient inverse Fourier transforms | 195 |
| Clean-auxiliary flag | 1 |
| Total | 4,068 |

```{figure} ../../assets/generated/optimization/opi-complete-20261123/full-memory/stage-counts.svg
:alt: Actual full-memory source stages and their emitted logical primitive counts.

Source-derived full-memory stage counts. Every primitive is included; these
are logical records before elementary control and rotation decomposition.
```

An attempt also initializes all 36 wires and reads nine coefficient bits plus
the flag, for 4,114 source events. The eight supplied values occupy 24 payload
bits, four nodes occupy twelve bits, and a derived membership table occupies
twenty bits. Its forty comparisons are one-time classical input work. This is
compiled stored input access, with no free QRAM assumption.

## One-pass ordinary and Hermite OPI

Streaming uses the arriving-entry construction of Wu and Yang, Section 4.2,
Lemma 4.3 of `arXiv:2610.01902v2`
{cite:p}`frontier_dqi_streaming_2026`. An entry is a row index, an entire
symbol $z\in\Sigma$, and its membership bit. The promise is that every
$(i,z)$ appears exactly once and each row has the common declared cardinality.
Before the pass, row $i$ is initialized to

$$
\left(\sqrt{1-\lambda}|0\rangle+\sqrt\lambda|1\rangle\right)
|u_\Sigma\rangle.
$$

An arriving nonmember $(i,z,0)$ immediately negates the amplitude of
$|1\rangle|z\rangle$ in that row. Members cause no unitary update. After the
pass the row state is

$$
\sqrt{1-\lambda}|0\rangle|u_\Sigma\rangle+
\sqrt\lambda|1\rangle\left((2\rho-1)|u_\Sigma\rangle+
2\sqrt{\rho(1-\rho)}|h_i\rangle\right).
$$

Apply the field Fourier transform. A rotation conditioned on symbol zero
maps $\sqrt{1-\lambda}|0\rangle+\sqrt\lambda(2\rho-1)|1\rangle$
to $\sqrt{1-\theta}|1\rangle$, where
$\theta=4\lambda\rho(1-\rho)$. The nonzero sector already has control one,
so clearing controls leaves the desired product error state. The source emits
the conditional rotation and final flip; it does not reset an entangled bit.
The streaming source uses $F_q^{-1}$ for this row transform and $F_q$ at
coefficient readout. Reversing both signs leaves the real accepted law above
unchanged.

```{mermaid}
flowchart LR
  A[Controls and uniform whole-symbol addresses] --> B[One arriving-entry pass of controlled signs]
  B --> C[Field Fourier and zero-symbol control rotation]
  C --> D[Block-weight and validity herald]
  D --> E[Herald-controlled syndrome and verified decoder]
  E --> F[Herald-controlled coefficient Fourier and joint readout]
```

Online counters check row/cardinality totals and a 256-bit hash binds stream
order. Duplicate-free framing is a promise; the independent demo validator
checks it using stored input outside the algorithm. Immediate-backend mode
`retain_transcript=False` discards gates after applying them, retaining
counters, aggregate costs and fixed reversible compiler templates. Transcript
mode retains gates for audit. Neither mode fetches a membership table or
takes a second input pass.

### Whole Hasse jets and their decoder

Hasse derivatives satisfy

$$
Q_u(a+T)=\sum_{j\geq0}Q_u^{[j]}(a)T^j,\qquad
Q_u^{[j]}(a)=\sum_{r\geq j}\binom rj u_r a^{r-j}.
$$

They require no factorial division in finite characteristic. For example,
$X^3$ over $\mathbb F_3$ has jet $(1,0,0,1)$ at one. The tuple
$J_i(u)=(Q_u^{[0]}(a_i),\ldots,Q_u^{[s-1]}(a_i))$ is one symbol and
one error block. Its generator is

$$
(G_H)_{r,(i,j)}=\begin{cases}
\binom rj a_i^{r-j}\pmod q,&j\leq r,\\
0,&j>r.
\end{cases}
$$

The explicit zero case also handles node zero without a negative power.

For each candidate error node the decoder applies a triangular Taylor-shift
left inverse to the first $s$ moments, predicts all remaining moments and
tests the complete syndrome. Only a verified candidate is subtracted from
that row's entire error tuple. Prediction, comparison and candidate work are
uncomputed. Distinct-node confluent Vandermonde rank makes vacuum/singleton
block syndromes injective when $K\geq2s$. Modeling derivative coordinates as
independent scalar errors would change the promise and algorithm.

The ordinary default has $q=5$, the four nodes/lists above, $s=1$, $K=2$,
$d=1$ and $\lambda=1/8$. Its twenty entries cause twelve sign updates.
The Hermite default has $q=3$, nodes $(0,1,2)$, $s=2$, $K=4$, $d=1$ and
$\lambda=1/8$. Each row allows four of nine whole jets; their exact cyclic
sets are retained. Its 27 entries cause fifteen signs. It has six jet
coordinates in three whole-jet list constraints against four unknown coefficients, 81
polynomials and 25 injective vacuum/singleton block syndromes.

```{figure} ../../assets/generated/optimization/opi-complete-20261123/ordinary/stage-counts.svg
:alt: Actual ordinary one-pass OPI preparation, stream, herald and decoding stage counts.

Ordinary one-pass source. Stream-dependent signs are emitted at entry arrival;
the subsequent syndrome, correction and Fourier operations retain the herald.
```

```{figure} ../../assets/generated/optimization/opi-complete-20261123/hermite/stage-counts.svg
:alt: Actual whole-jet Hermite source stages and emitted logical primitive counts.

Hermite one-pass source with full jet blocks, verified confluent syndrome
correction and uncompute. Counts are derived from the retained source.
```

These finite choices validate the construction and decoder. Wu and Yang's
threshold approaches $\alpha_\star=(2+\sqrt3)/4\approx0.933$ in their
large-field parameter family, with a stronger decoding margin and coherent
efficient decoder {cite:p}`frontier_dqi_streaming_2026`. The default Hermite
instance has $K=4<3s=6$: three whole blocks require six independent rows.
It does not inherit the three-block moment argument for the RS Jacobi bound
or the paper's large-$q$ approximation guarantee. Its exact finite law is the
quality claim here.

## Complete outputs and classical comparison

The sparse engines apply every actual primitive to raw complex amplitudes,
keeping both flags and every nonzero residue without quantum normalization
or fitted global phase. The full-memory reference independently sums all
errors, including the high-weight tail. Streaming's independent reference
evaluates Hasse jets and the elementary-symmetric character formula.
Exhaustive scoring is used only by validators and classical baselines.

| Canonical case | Polynomials | Accept probability | Joint useful probability | Uniform useful probability | Max complex error |
|---|---:|---:|---:|---:|---:|
| Full memory, score $\geq3$ | 125 | 0.947700 | 0.509392 | $23/125=0.184$ | $2.39\times10^{-16}$ |
| Ordinary stream, score $\geq3$ | 25 | 0.926802 | 0.493274 | $4/25=0.16$ | $2.38\times10^{-16}$ |
| Hermite stream, score $=3$ | 81 | 0.958039 | 0.169684 | $4/81\approx0.04938$ | $2.13\times10^{-16}$ |

The ideal acceptance values are $9477/10000$, $0.92680192$, and
$509141/531441$.
Raw supports are 138,000, 10,008 and 5,888; the norms differ from one by
less than $2\times10^{-15}$. Accepted padding mass is zero and decoder work
returns to zero. Probability comparisons include rejection. Small numerical
errors support these finite sources, rather than a uniform arbitrary-precision
certificate.

Full-memory complex comparison covers the complete basis state. Streaming
compares accepted-sector complex amplitudes and the complete joint
flag/coefficient law, including rejection mass. Its failed raw state is
retained but has no independent full-basis complex reconstruction.

Full memory chooses its repetition plan before inspecting scores or the Born
table. Let $v_k^2=\binom mk\theta^k(1-\theta)^{m-k}$ for $k\leq d$.
The finite Jacobi expectation of accepted, unnormalized score is

$$
E=\sum_kv_k^2\bigl(m\rho+k(1-2\rho)\bigr)
+2\sqrt{\rho(1-\rho)}\sum_{k=0}^{d-1}
v_kv_{k+1}\sqrt{(k+1)(m-k)}.
$$

For integer threshold $1\leq t\leq m$, it implies
$p_{\rm useful}\geq\max(0,(E-(t-1)A)/(m-t+1))$. The canonical RS matrix
has the required three-coordinate independence. Exact-rational radical
enclosure gives a lower probability about 0.26818 and chooses $R=15$ for
an ideal independent-source miss target of one percent. Acceptance is
included. Any implementation variation must be subtracted explicitly;
numerical replay does not formally certify that allowance.

The seeded CPU model retains all fifteen full-memory joint draws, including
two rejections. Selection against stored input returns $(0,4,1)$ with score
four. Uniform classical sampling requires 23 draws for the one-percent target;
exhaustive enumeration finds an optimum among 125 vectors in about
$0.00019$ seconds in the public packet's baseline. The complete sparse source replay
takes seconds. As a classical computation it is slower.

| Canonical case | Complete validation run, seconds | Raw sparse support | Observed process peak RSS, bytes |
|---|---:|---:|---:|
| Full memory | 7.997 | 138,000 | 177,651,712 |
| Ordinary stream | 7.430 | 10,008 | 38,682,624 |
| Hermite stream | 1.695 | 5,888 | 38,682,624 |

These are retained November 23, 2026 CPU observations, not quantum runtime.
Full memory's primitive replay alone took 7.093 seconds. RSS is a process
lifetime peak; shared-process streaming values are not isolated per-case
memory measurements or hard memory-limit certificates.

Streaming produces exactly one draw from one pass. The seeded ordinary draw
is $(1,4)$ with score four; the Hermite draw is $(1,2,0,2)$ with score two,
missing its target of three. Both outcomes are retained. These scores are
external checks, not online selection. Repetition needs either another pass
for each copy or $R$ concurrent quantum copies. Input-provider cost, update
work and multiplied workspace must be charged; a favorable sample cannot be
selected by rescanning an input the algorithm did not retain.

Additional frustrated fixtures use $\mathbb F_3$ and nodes $(0,1,2)$.
Allowed scalar values $\{0\},\{0\},\{1\}$ have no affine solution meeting
all three rows. Whole-jet lists $\{(0,0)\},\{(0,0)\},\{(1,1)\}$ have no
cubic meeting all three. Both optima are two. Their mixing choices are
$\lambda=9/80$ with $\rho=1/3$, and $\lambda=81/320$ with $\rho=1/9$,
respectively, giving $\theta=1/10$ and $A=243/250$ in each case.
The latter $\lambda>1/4$ is a finite extension of the control-erasure
algebra, which holds for $0<\lambda<1$; it is outside Lemma 4.3's theorem
parameters. The singleton lists and selected dimensions also differ from the
paper's prescribed half-alphabet family. The fixtures check constraint
conflict and prevent a rejected zero polynomial being counted as useful
success, with no large-field approximation guarantee asserted.

| Frustrated fixture | Optimum | Uniform optimum probability | Ideal conditional optimum probability | Ideal joint optimum probability |
|---|---:|---:|---:|---:|
| Three scalar lists | 2 | $1/3$ | $3/8+\sqrt2/4\approx0.728553$ | 0.708154 |
| Three whole-jet lists | 2 | $1/27$ | $11/96+5\sqrt2/72\approx0.212793$ | 0.206834 |

The joint column multiplies the conditional law by $A=243/250$, excluding
every rejected draw. Complete fixture results compare these independent
reference laws with their logical-source replay.

## End-to-end resources

Every preparation, membership phase, padded field cell, syndrome access,
decoder correction, uncompute, flag and readout enters the source inventory.
Logical primitives are X, RY, RZ, P and GPHASE, with all controls explicit.
The full-memory source's 4,068 primitives contain 20,187 control predicates,
with at most 26 controls on one primitive: 24,255 primitive/predicate fields
before angle, target and tag encoding. The storage analysis below applies to
all three variants.

| Canonical attempt | Logical wires | Unitary records | Initializations | Joint output bits | Complete source events |
|---|---:|---:|---:|---:|---:|
| Full memory | 36 | 4,068 | 36 | 10 | 4,114 |
| Ordinary stream | 41 | 1,668 | 41 | 7 | 1,716 |
| Hermite stream | 43 | 678 | 43 | 9 | 730 |

Fifteen fresh full-memory attempts require 61,020 unitary records, 540 resets
and 150 measured bits: 61,710 events. The CPU demonstration replays the
source once and samples its complete joint law fifteen times; the repeated
resource workload describes fifteen fresh source executions. Streaming
defaults have $R=1$. Classical ingestion reads members too, even when they
emit no gate.

### Elementary lowering and conditional fault-tolerant cost

The shared lowering emits an actual all-to-all H, T, T-dagger, CX, X, RY,
RZ and P circuit. A Toffoli uses seven T/T-dagger, six CX and two H gates.
A $k$-controlled X with $k\geq2$ uses $2k-3$ Toffolis and $k-2$ clean
scratch bits. Controlled rotations use a computed AND, half rotations and
inverse AND; open controls keep their X wrappers. Controlled scalar phases
stay relative phases. Only an uncontrolled scalar moves to global phase.

The bundle contains the materialized elementary source and reset/readout
circuit. Local coherent-column and superposition checks cover lowering and
clean scratch. Whole algorithms are sparse-replayed at the logical level;
there is no claim of dense statevector replay for full elementary circuits
with more than forty wires. Remaining continuous rotations are unsynthesized.

| Case | Width with clean scratch | Elementary unitaries | Exact T/T-dagger | CX | Arbitrary rotations |
|---|---:|---:|---:|---:|---:|
| Full memory | 60 | 472,080 | 206,269 | 178,440 | 2,081 |
| Ordinary stream | 50 | 156,576 | 68,390 | 59,244 | 774 |
| Hermite stream | 52 | 30,253 | 12,852 | 11,376 | 408 |
| Frustrated scalar stream | 33 | 11,642 | 4,872 | 4,362 | 207 |
| Frustrated whole-jet stream | 52 | 31,388 | 13,356 | 11,808 | 417 |

QPY export/import preserves width, gate counts and global phase for all five
circuits. Full-memory elementary depth is 278,933 under the stated all-to-all
dependency model; ordinary and Hermite depths are 93,004 and 17,459. Adding
all-wire resets and output measurement gives 472,150, 156,633 and 30,314
events per canonical attempt. Fifteen fresh full-memory attempts would require
7,082,250 elementary/reset/readout events. This includes its 24 lowering
scratch wires; source-only counts above have a different scope.

Let $T_0$ be exact T/T-dagger count per attempt, $N_{\rm rot}$ the remaining
rotations, $W$ width including scratch, and $B=Kb+1$ output bits. Allocating
total rotation operator-error budget $\epsilon_{\rm rot}$ over $R$ attempts
gives $\delta=\epsilon_{\rm rot}/(RN_{\rm rot})$ per rotation. For a specified
synthesis cost $T_{\rm synth}(\delta)$,

$$
T_{\rm total}=R\left(T_0+N_{\rm rot}T_{\rm synth}(\delta)\right).
$$

Given gate/reset/measurement durations, a serial end-to-end model is

$$
t_{\rm end}=t_{\rm input}+t_{\rm compiler}+t_{\rm controller}
+R\left(\sum_gN_gt_g+Wt_{\rm reset}+Bt_{\rm measure}
+t_{\rm classical\ output}\right).
$$

Parallel reset replaces $Wt_{\rm reset}$ by one layer. Scheduled time uses
the actual dependency graph and durations, adding routing and magic-state
supply. Physical size/time additionally require code distance, physical
errors, connectivity, factory throughput and measurement assumptions. They
cannot be inferred from logical T count alone.
For a synthesized rotation, its $t_g(\delta)$ must include all Clifford/T
gates in the selected synthesis. Any synthesis work wires add to $W$ and its
initializations; factories and code blocks add to physical space. These costs
cannot be represented by a free continuous-rotation primitive.

For an explicit per-attempt output total-variation allowance $\eta$ covering
source-angle, synthesis, preparation, readout and physical errors, replace
ideal useful probability $q_{\rm useful}$ by
$\max(0,q_{\rm useful}-\eta)$. Independent fresh attempts then have miss
probability at most $(1-\max(0,q_{\rm useful}-\eta))^R$. The small observed
numerical discrepancies do not certify a device allowance $\eta$.

### Generator, input and simulator scaling

For radius-one full memory, principal width is $m+(m+2K)b+2$, plus the
emitted clean-AND scratch. Stored input needs $mrb$ payload bits, $mb$ node
bits and $mq$ derived membership bits. Scoring $R$ readouts takes
$O(Rm(K+r))$ field/label work and $O(Kb)$ selected-answer space. The compiler
constructs field-sized permutations and Fourier matrices: work is polynomial
in $q,m,K$ and source length. Radius two also stores
$E=\sum_{k\leq2}\binom mk(q-1)^k$ promised errors. Eligible NTT syndrome
structure uses $O(m\log m)$ butterflies, with polynomial-$q$ field-cell
expansion still charged.

Streaming has $N=mq^s$ entries and quantum space
$O((ms+K)b+K+m)$ plus lowering scratch. A nonmember applies one scalar with
$1+sb$ controls. Explicit Fourier record upper work is
$O((ms+K)q^2\log q)$; the singleton decoder's left inverses, full
verification, correction and uncompute have conservative source work
$O(mKs\,q^2\log^2q)$. Counters use $O(m\log N)$ classical bits plus the
hash. Fixed compiler caches and temporary reversible templates are separately
reported. If $G$ is the primitive count and
$C=\sum_o|\mathrm{controls}(o)|$, a transcript stores $O(G+C)$ fields,
not one constant-size word per primitive. Wire labels require
$\lceil\log_2W\rceil$ bits, predicates require one bit, and actual source
angles use binary64 values stored losslessly as hex. Tags and JSON framing
also contribute to measured source bytes. Immediate-backend mode avoids
retaining stream-dependent gates; it keeps $O(W\log G)$ depth/cost counters,
row counters, the hash and reported fixed compiler/temporary-template cache.
A provider or offline validator storing input adds
$O(N(\log m+sb+1))$ packed payload bits outside the streaming algorithm;
the actual NDJSON framing is measured separately. Reading all entries and
updating counters/hash also requires $O(N(\log m+sb))$ classical bit work.
The exact source width before lowering is

$$
W_{\rm stream}=2m+ms(b+1)+Kb+sb+b+(K-s)
+\lceil\log_2(m+1)\rceil+1.
$$

This includes row controls, errors, coefficient fields, nonzero/padding
flags, weight counter, herald, decoded candidate, prediction and comparison
work. Initialization of every one of these wires is charged.

The full-memory generator admits at most 256 logical wires and 250,000
records for primes through 61 and radii one/two. Its sparse replay admits
at most forty wires, 65,536 records,
250,000 raw-support entries and a 256-MiB conservative map envelope.
Streaming generation admits primes through 17, jet lengths through four,
cutoffs zero/one, at most 100,000 entries, 200,000 records and 256 wires.
Default replay bounds support at 131,072 and its map at 256 MiB.
All runs have deadlines. Wider generation demonstrates retargeting; refusing
simulation at a width/support boundary is a retained bounded result.

| Generated full-memory family | Radius | Logical wires | Unitary primitives | Generator seconds |
|---|---:|---:|---:|---:|
| $q=5,m=4,K=3$ | 1 | 36 | 4,068 | 0.0215 |
| $q=7,m=6,K=3$ | 1 | 44 | 16,946 | 0.0508 |
| $q=7,m=6,K=5$ | 2 | 40 | 24,210 | 0.1127 |
| $q=11,m=10,K=3$ | 1 | 76 | 79,114 | 0.2255 |

These are actual bounded source-generation observations. The $q=11$ source
is retained and its raw replay is refused before execution because 76 wires
exceed the simulator's forty-wire bound. Generation success and simulation
success remain separately recorded.

The CPU map needs $O(S)$ amplitudes and approximately $O(GS k_{\max})$
dictionary/control work for raw support $S$. The full-memory reference uses
$q^{m+K}$ character pairs, with up to $O(K)$ phase/moment work per pair
and additional $O(q^m mK)$ error-syndrome work. Streaming reference enumerates
$q^K$ polynomials and evaluates their jets in $O(q^K mKs)$ field-term work.
Those validators are separate from quantum work and streaming space.

## Reproduce and inspect

The [complete notebook](../../notebooks/optimization_opi_complete.ipynb) and
bundle generation command perform bounded fresh preparations, sparse
logical simulations, independent references and elementary exports. Records
disclose runtimes, raw mass, errors, failures, sampler semantics and source
hashes. CPU categorical draws use the complete joint Born table with tiny
sampling-mass normalization disclosed. They are distinct from fresh quantum
executions and perform no hardware shots.

After unpacking the download, use a Python 3.12 environment and run from its
`source/` directory:

```bash
python -m pip install -r requirements.txt
python scripts/generate_opi_complete.py --output ../fresh-opi-run --seconds 120
python -m pytest
```

The generator defaults to fresh replay and requires a new output directory.
The public packet reuses previously executed passing source-bound replays;
its [full-memory binding record](../../assets/generated/optimization/opi-complete-20261123/full-memory/retained-source-binding.json)
checks numerical-source structure and emitted literal equality across the
resource-report change. Original as-run sources remain included. Replay
scope is explicit in every case, so release assembly is not counted as a
second simulation.

Inspect the [logical primitive trace](../../assets/generated/optimization/opi-complete-20261123/full-memory/primitive-trace.json.gz)
and the exported [full-memory](../../assets/generated/optimization/opi-complete-20261123/full-memory/circuit.qasm3.gz),
[ordinary](../../assets/generated/optimization/opi-complete-20261123/ordinary/circuit.qasm3.gz)
and [Hermite](../../assets/generated/optimization/opi-complete-20261123/hermite/circuit.qasm3.gz)
OpenQASM 3 circuits. The [simulation and formal-tool index](../../SOURCES.md)
links Qiskit and SQIR/VOQC resources; those external tools do not provide a
reproduced OPI proof here.

Source and exposition are original MIT project work. The executable
environment pins Python 3.12.14, NumPy 2.5.4 and Qiskit 2.6.2; licenses and
dependency bindings accompany the bundle. Although sparse arithmetic uses
Python math and complex values, importing the package also imports Qiskit:
the runnable dependency closure is not standard-library-only. Primary versions
are Rosmanis `2601.15171v1` and Wu--Yang `2610.01902v2`, read and
fingerprinted on November 23, 2026. Full manuscript bodies stay out of the
public bundle.

The [November 19 saved-evidence notebook](../../notebooks/optimization_opi.ipynb)
and [immutable F5 packet](../../assets/generated/optimization/opi-f5-n3-20261119/OPI-F5-N3-PACKET.zip)
remain a different fixed-shell experiment. Its old repetition, wire and
probability values apply to that source. Earlier failures and their as-run
sources are preserved.

No local Lean, Rocq or other mechanized theorem for these complete circuits
has been reproduced. The cited papers prove mathematical algorithms under
their stated parameters/access assumptions; exhaustive components,
independent references and full-state checks supply finite implementation
evidence. Arbitrary-precision source certification, discrete synthesis,
hardware execution and fault-tolerant scheduling remain explicit assumptions
in the conditional estimates.

## References

```{bibliography}
```
