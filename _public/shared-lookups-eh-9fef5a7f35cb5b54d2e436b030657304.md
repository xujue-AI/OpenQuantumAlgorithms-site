---
title: "Ekerå–Håstad factoring with shared residue lookups"
description: "An original two-register EH circuit, rounded CRT output, retained tiny trials, exact bounded recovery and explicit resource limits."
downloads:
  - file: ../../notebooks/shared_lookup_eh.ipynb
    title: "Companion notebook"
  - url: https://github.com/xujue-AI/OpenQuantumAlgorithms/blob/main/assets/generated/shor/shared-lookup-eh/successor-packet-v1/packet.zip
    title: "Complete retained source and evidence packet"
---

:::{note} Executed evidence and remaining scope
Three separate cohorts have completed 32 logical-source queries each: a fixed
rounded-output example, a full-output-mask failure control, and a randomized
public-output-multiplier example. Their instruction streams, measurement
records, independent finite references and bounded decoder results are saved.
The decoder follows **arXiv:1702.00249v1**. The companion notebook is a new,
unexecuted draft. Native phase synthesis, physical resources, formal
correspondence, notebook execution and publication are separate requirements.
:::

## Motivation and intuition

Ekerå–Håstad factoring reduces the problem to recovering a short discrete
logarithm. Two coherent input registers probe a relation between public group
elements. Fourier readout turns that relation into samples for a classical
lattice search {cite:p}`eh_ekera_hastad_2017_v1,eh_ekera_hastad_2017_published`.
The arithmetic is substantial: producing each group value must be counted,
rather than hidden behind a modular-exponentiation oracle.

Our implementation builds that arithmetic from small-prime residue
computations. A shared address circuit supplies several prime-log words;
checkpointed lazy arithmetic delays reduction until the residue is needed.
These mechanisms are motivated by Sharma and Lau's version-1 preprint
{cite:p}`shared_sharma_lau_2026`. The address networks, adders, immediate
measurement corrections and complete EH protocol here are original project
code. The preprint's external RSA-2048 estimates do not price this source.

## Computational task and fundamental algorithm

The public input is an odd integer $N$, a unit $g$ modulo $N$, a declared short
logarithm bound $m$, a second-register width $l$, and a fixed subset size $s$.
For the unshifted RSA convention, compute the public element

$$x=g^{(N-1)/2}\bmod N.$$

Under the distinct-odd-prime promise $N=pq$, the mathematical short logarithm
is $d=(p+q-2)/2$. The constructor receives neither $p,q$, $d$ nor the group
order. A supplied $k$-bit-prime promise permits the public choice $m=k$, since
$0<d<2^k$; $m$ is not inferred from the answer. The printed 2017 RSA lower
bound is inconsistent, so we use this explicit upper-bound promise
{cite:p}`eh_ekera_hastad_2017_v1,eh_ekera_hastad_2017_published`.

Prepare independent uniform registers with $m+l$ and $l$ qubits and evaluate

$$F(a,b)=g^a x^{-b}\bmod N,\qquad
0\le a<2^{m+l},\quad 0\le b<2^l.$$

Apply separate **positive** QFTs to the two registers and read $(j,k)$. Our
source measures the group-output register before these QFTs. That readout
commutes with operations on the input registers, and its actual measurements
are included. Concatenating the bits and using an ordinary $g^e$ oracle would
implement a different function. Our variable windows stop at the $a/b$
boundary; every resulting window is charged.

The original theorem requires $r=\operatorname{ord}_N(g)\ge
2^{m+l}+2^l d$. This is a conditional promise checked only in a separate tiny
validation. A fixed $g=2$ example does not implement a random-base factoring
controller. Under the theorem's assumptions, an ideal good pair satisfies

$$\left|\operatorname{centered}_{2^{m+l}}(dj+2^m k)\right|
\le2^{m-2}.$$

The ideal good-pair lower bound and the original $8s$ sampling schedule do not
by themselves certify the success probability of our rounded source or a
capped lattice search {cite:p}`eh_ekera_hastad_2017_v1`.

### Constructed shared-RNS oracle

Let $W=\lceil(m+l)/w_1\rceil+\lceil l/w_1\rceil$ be the actual number of
split variable windows. Classical construction forms their public powers,
small-prime primitive roots and prime-group logarithm tables. It selects
distinct same-width auxiliary primes, excludes zero prime-log inputs, and
checks both raw-product capacity and the signed CRT-wrap gap. The capacity
conditions are $P>N^W$ without a multiplier and $P>N^{W+1}$ with one, where
$P$ is the product of auxiliary primes.

Shared lookups load packed differences between each slot's previous and next
prime. Each word slice has its own carry chain. A zero sentinel clears all
slots. The log width uses every summand: $W+1$ when a public multiplier is
reserved. Reversible division, residue multiplication, retained predecessors,
final normalization, CRT addition and inverse cleanup are emitted as gates.
Our MAJ/UMA adders follow the ripple-carry construction
{cite:p}`shared_cuccaro_2004`.

Rounded CRT tables store **negative** offsets modulo
$M=\lfloor N/2^{n_N-f}\rfloor$. The accumulator starts in a pure coherent
uniform mask of length $H=2^h\le M$, made by Hadamards on its low $h$ bits.
There is no retained mask register or classical label. Lookup erasure uses
actual measurements and immediate conditioned corrections; an allowed
remaining transcript scalar is input independent. Correct basis outputs alone
would not establish this phase-clean channel.

### Public multiplier variant and output precision

The randomized variant fixes the RNS set **before** sampling
$1\le\beta<N$ with $\gcd(\beta,NP)=1$. It compiles the actual prime-log
constants for $\beta$ and their inverse transitions. There is no free quantum
multiplier register. Recovery ignores $\beta$; its saved reproducibility value
is never used to select favorable readouts.

A compact original bound explains the precision tradeoff. Put
$B=2^{n_N-f}$, $M=\lfloor N/B\rfloor$, and let $C$ be the total number of CRT
digit additions. With $\Delta=\operatorname{centered}_N(P)$, the unrounded
CRT pieces sum to the raw window product plus $KP$, for $0\le K<C$.
Rounding each piece contributes at most $B-1$, giving the circular raw bound

$$D=(C-1)|\Delta|+C(B-1).$$

Let $L=BH$ and $r_f=N-BM$. Comparing the approximate masked oracle with an
exact masked oracle after an independent low-bit mathematical dilation gives
an overlap lower bound $\alpha=\max(0,1-(D+r_f)/L)$, hence a readout error at
most $\eta_{\mathrm{CRT}}=\sqrt{1-\alpha^2}$. The dilation is a proof device,
not an extra executed source register. Infidelity $1-\alpha^2$ alone is not a
readout-event error bound.

For distinct $k$-bit primes, let $u=2^{k-1}$, $v=2^k-1$ and

$$\phi_{\mathrm{lo}}=\max\left(1,N-2v+1,
\left\lceil N(u-1)^2/u^2\right\rceil\right),\qquad t=(L-1)/N.$$

A uniform-unit multiplier makes the interval-mask phase weights uniform
within the four gcd orbits. Their nonnegative-mixture total variation gives
$\delta_{\mathrm{mask}}\le\min(1,2t,\max(t,(2v-2)/N))$.
Conditioning on the fixed RNS adds at most

$$\rho_{\mathrm{RNS}}\le\min\left(1,
\frac{\sum_{p_i\mid P}\lfloor(N-1)/p_i\rfloor}{\phi_{\mathrm{lo}}}\right).$$

Thus the beta-averaged, beta-blind readout error is bounded by
$\min(1,\eta_{\mathrm{CRT}}+\delta_{\mathrm{mask}}+\rho_{\mathrm{RNS}})$.
This separately reviewed mathematical argument requires the stated prime
promise, ideal independent random bits, a pure unlabelled coherent mask and
correct per-beta gate channels. Exact rational components and a squared
radical comparison implement the threshold check. It does not prove general
source correspondence or factoring confidence. The tiny beta cohort below
**fails** the $1/8$ readout-error threshold.

## Small circuit, empirical results and verification

```{figure} ../../assets/shared-lookups-eh.svg
:alt: Register schematic of independent a and b preparation, constructed shared-residue output arithmetic, group readout, two positive QFTs and exact bounded recovery.

An original register/algorithm schematic. Its arithmetic box denotes the
supplied full gate source and QASM; this drawing is not a literal rendering
of the thousands of emitted gates.
```

All three cohorts use $N=143$, $g=2$, $m=4$, $l=1$, $s=4$, window widths $w_1=2$, $w_3=3$, $w_4=8$, sharing factor $2$, and seed 17.
The separate validation has $d=11$, $r=60$ and theorem threshold 54. These
values do not enter preparation or decoder inputs. Independent references
form the integer product of public window values, its prime residues,
rounded CRT digits and the two-register positive Fourier law.

| Actual logical-source cohort | Output and RNS | Complete queries | Retained result |
|---|---|---:|---|
| Fixed rounded output | $f=7$, $h=1$; primes $(131,137,149,191)$; $P=510753673$, $\Delta=+1$ | 32 | Exact modular/factor-product witness for $(11,13)$ |
| Full real-output mask control | Same primes; $f=2$, $M=H=2$ | 32 | Every $(j,k)=(0,0)$; recovery inconclusive |
| Public multiplier | $f=7$, $h=1$; primes $(149,151,157,173,191)$; $P=116719209749$, $\Delta=-1$; reserved $W+1=5$ | 32 | Exact modular/factor-product witness for $(11,13)$ |

A saved independent reconstruction of the beta sources' pure coherent-mask
Fourier laws has maximum discrepancy $1.15\times10^{-16}$ from the retained
reference laws. A retained-mask-label control changes one probability by
0.017578125. This is a saved independent classical reconstruction, not a new
gate execution. It checks why an unlabelled coherent mask is part of the
contract.

The full-mask failure is informative: making the output mask cover its whole
real modulus removes the input phase information. It remains in the packet.
The fixed cohort has raw bound $D/N=7/143$ and finite maximum raw distance 3.
The beta cohort has $D/N=9/143$ and no RNS-conditioning loss because all its
auxiliary primes exceed $N$; its raw mask length is only 4, so the general
coherent-overlap certificate is vacuous.

The implemented beta sampler requests raw `bit_length(N)`-bit integers and
accepts values in $[1,N-1]$ coprime to $N$ and $P$. Across these 32 queries it
uses **56 raw draws, 448 random bits and 68 GCD calls**. Proper divisors are
discovered on queries 2, 15, 18 and 26. This review protocol retains those
classical factor records, continues to an accepted beta, and completes all
32 quantum queries. None of those factors is fed into construction or
recovery. This is an explicit full-workload review schedule, not an
expected-runtime or quantum-advantage experiment. Seeded PRNG replay does
not certify ideal randomness.

The separately reviewed classical sampler study uses a different range
mapping and stops on a classical factor success. Its branch probabilities,
constructor counters and timings belong to that reference study; they are
not the current quantum cohort's 68-GCD trace.

### Exact bounded lattice recovery

The decoder builds the integer row lattice generated by
$2^{m+l}e_i$ and $(j_1,\ldots,j_s,1)$, with target
$(\operatorname{centered}(-2^m k_i),0)$. It uses exact rational LLL and capped
sphere enumeration. A candidate's final coordinate supplies $d$; acceptance
checks $g^d=x$, $c=d+1$, an exact square $c^2-N$, nontrivial factors and their
product. It receives no known $d$, order or factors. Its factor witness does
not separately certify primality.

Version matters. The implemented v1 search uses
$4\|u-v\|^2<(s+4)2^{2m}$; the published chapter uses the smaller
$16\|u-v\|^2<(s+16)2^{2m}$
{cite:p}`eh_ekera_hastad_2017_v1,eh_ekera_hastad_2017_published`.
The beta witness uses subset indices $(0,1,3,4)$ and squared distance 345.
It is inside the v1 radius bound 512 and outside the published bound 320.
Its residuals $(12,8,0,-4)$ are not all good pairs. This valid v1 witness
cannot be transferred to the published-radius decoder. The fixed cohort's
squared distance 388 is similarly version specific.

Every supplied phase sample is retained, including duplicates, zero-information
samples and quantum trials after early successes. For $s=4$, the original
budget contains $\binom{32}{4}=35,960$ positional subsets. The beta decoder
actually considers 30 subsets, completes 29 eligible searches and checks 13
candidates before its first verified witness; it does not enumerate the full
budget after success. The full-mask control considers all 35,960 repeated-pair
subsets and has no eligible subset. Skips and bounded search work are recorded.
A cap without a verified witness is inconclusive. The polynomial-in-$m$
statement treats $s$ as fixed; the dependence on $s$ is exponential. Our exact
bounded implementation supplies no efficient worst-case general factoring
claim and no measured 0.99 recovery guarantee.

## End-to-end resource accounting and scaling

The following per-query source counts include clean initialization, all
lookups/adders, measured cleanup, mask and input preparation, group readout,
positive QFTs and input readout. Each CCX has an explicit seven-T export;
controlled QFT phases remain unsynthesized.

| Cohort/source | Peak logical qubits | Source events | CCX | Measurements | Resets | Seven-T arithmetic T | Unpriced CP |
|---|---:|---:|---:|---:|---:|---:|---:|
| Fixed rounded output, one query | 319 | 31,549 | 6,804 | 606 | 3,596 | 47,628 | 10 |
| Full-mask control, one query | 304 | 24,839 | 6,604 | 581 | 3,531 | 46,228 | 10 |
| Beta cohort, all 32 actual queries | 321 maximum | 1,338,098 | 291,072 | 24,384 | 153,888 | 2,037,504 | 320 |

The beta row sums 32 separately compiled actual sources; constants can change
its X count. The fixed/control full workloads multiply their per-query
counts by 32. Peak width is provisioned once for a sequential schedule; it
is not multiplied by the number of sequential trials. Scheduling and depth
have not yet been compiled.

Classical costs include public $x$ and inverse construction, prime eligibility
and subset search, primitive-root/log generation, every window/CRT table,
constant compilation, random draws, GCD/rejection/factor branches and lattice
recovery. Materialization metadata counts scalar construction requests and
actual table entries; it does not measure their bit complexity or external
I/O. The fixed and beta prime searches retain compact eligible-prime and
rejection metadata with 28 and 34 attempted subsets respectively, rather
than individual raw subset logs. New logged scaling runs are a separate
artifact; compact historical traces are not relabeled as fully logged runs.
No QRAM, synthesis, random sampling, repetitions or readout is supplied free.

At fixed window widths, the table-entry workload grows with the actual
number of primes, split windows and addressed digits. Let $L_{\log}$ be the
reserved log width, $J=\lceil\ell/w_3\rceil$, $R$ the lazy residue width and
$q_{\mathrm{share}}$ the simultaneous prime slots. Source width includes

$$O(m+2l+f+q_{\mathrm{share}}L_{\log}+JR+2^{a_{\max}}),$$

where address/carry work is counted by the actual materializer. This is a
width description, not validated factoring complexity. Changing $N$ also
changes the public $m,l,f,h$, prime selection and required approximation
budget; those parameters must accompany any scaling row. Precision and
success cannot silently change between comparisons.

### Larger materialized profiles

Two larger profiles have complete source and seven-T QASM exports, sealed
receipts and full candidate/subset-search streams. **No state, quantum query or
lattice recovery is executed for either profile.** Both use $g=2$, $s=4$,
$w_1=2$, $w_3=3$, two shared prime slots, a reserved beta term and seed 17.
Their output precision and CRT windows vary, so these are explicitly specified
materialization profiles rather than a matched-accuracy scaling curve.

| $N$ and bit size | $(m,l,f,h)$ | RNS size × prime bits | $w_4$ / wrap-gap bits | Actual subset attempts | Centered wrap |
|---|---|---|---|---:|---:|
| 60,491; 16 bits | $(8,2,14,7)$ | $12\times10$ | 5 / 12 | 1,018 | $+9$ |
| 4,292,870,399; 32 bits | $(16,4,24,19)$ | $35\times12$ | 6 / 20 | 285,887 | $+1,020$ |

The first set has $P=424952627454296357536143824380406269>N^7$.
The second has 12 variable windows and $P>N^{13}$. All actual attempted
subsets, including 1,017 and 285,886 rejected subsets, and all 256/1,024 odd
prime candidates are retained. The capped reverse-lexicographic search starts
from the descending eligible-prime list. It is a concrete bounded search,
not an efficient general prime-selection theorem. Each run allows at most
one million subset attempts and 60 seconds of search.

| One complete generated sampled-beta source | Logical qubits | Events | CCX | Measurements | Resets | Seven-T arithmetic T | Unpriced CP |
|---|---:|---:|---:|---:|---:|---:|---:|
| $N=60,491$, $\beta=34,208$ | 147 | 174,071 | 33,304 | 3,783 | 17,091 | 233,128 | 46 |
| $N=4,292,870,399$, $\beta=2,241,903,809$ | 235 | 1,082,793 | 177,128 | 19,403 | 89,301 | 1,239,896 | 196 |

Each sampler accepts its first raw draw, with 16 or 32 random bits and two
GCD calls, and discovers no classical factor. Actual search/constructor/sampler
GCD totals are 106 and 332. Runtime construction instrumentation reports
2,897/13,539 modular-power API requests, of which 382/1,880 are inverse
requests; the inverse counts must not be added again. Source metadata also
records all tables: 11,280/136,558 prime-log modular products,
288/1,680 public variable-window entries, 7,680/44,800 residue-window entries,
768/4,480 CRT digit entries and 14/37 beta constant transitions. These
are actual scalar requests and table sizes, not complete big-integer bit-cost
or external-I/O measurements. Static bound-validation work is recorded
separately from instrumented constructor work.

The 16-bit profile fails the exact $1/8$ readout-error test; its conditional
display bound is about 0.91494. Its separate public-fixture validation has
$\operatorname{ord}_{N}(2)=600<2^{m+l}+2^l d=2,004$, so the original EH
order promise also fails. The 32-bit profile passes the exact rational
$1/8$ test, with display bound about **0.0765954**. Separate validation checks
its declared distinct-16-bit-prime promise and
$\operatorname{ord}_{N}(2)=38,328,030\ge2,096,880$.
Factors, $d$ and orders are used only in that validation fixture, never by
source construction, prime search or beta sampling. The 32-bit certificate
remains a conditional mathematical beta-averaged readout bound: correct
source channels and ideal independent beta randomness are still premises.
It does not establish actual phase samples or successful factoring.

A 32-query allocation multiplying **this one generated sampled-beta source**
would contain 5,570,272/34,649,376 events and 7,460,096/39,676,672 known
arithmetic T gates, with 1,472/6,272 unsynthesized CP gates. This is an
unexecuted allocation, not 32 independently sampled/compiled beta queries;
a fresh independent-beta schedule can change its X/Z constants and counts.
The original $8s$ repetition schedule alone gives no finite recovery
confidence for these rows. Source caps are 1,024 wires and 1.5 million events;
owned generation runs additionally have 180-second/768-MiB bounds. Their
100-ms PID RSS sampling is not a process-tree or exact-peak certificate.
All full readouts and clean initialization are emitted, but simulation,
recovery, native synthesis and physical estimates remain excluded.

### Frozen fault-tolerant baseline

The book's surface-code assumptions remain fixed. A complete mapping must
synthesize every CP at a declared accuracy, allocate one total failure budget,
and include magic-state factories, live logical storage, Clifford work,
resets, readout, conditioned feedback, routing and classical recovery. For
$R_q$ allocated queries, the non-Clifford expression begins with

$$T_{\mathrm{total}}=\sum_{q=1}^{R_q}\left(
7N_{\mathrm{CCX},q}+\sum_i T_{\mathrm{phase}}(\theta_{q,i},\epsilon_{q,i})
\right).$$

The missing synthesis/layout/factory inputs are disclosed in the source
record. The original source record supplies no evaluated physical-qubit/runtime/Pareto point; the separate complete-source study below evaluates conditional candidates, and no
surface-code improvement is claimed. A future co-design comparison must
hold the problem, accuracy, success and physical assumptions equal.

## Reproduce, simulate and formalize
The [companion notebook](../../notebooks/shared_lookup_eh.ipynb) reads bounded,
SHA-pinned saved summaries and can construct the accepted tiny source using
fresh modules compiled from bounded, authenticated current-v3 bytes. Its
cells are new and unexecuted. Comparing materialized counts with a saved-v2
row does not renew the v2 quantum queries or source-channel acceptance. The full saved-reader/portable-packet schema is
under independent review; summary authentication does not validate every
instruction or renew a run. Full source and QASM exports preserve the actual
instructions, seven-T CCX expansion, conditional gates and all readouts.

```bash
python scripts/generate_shared_lookup_eh.py --output /tmp/eh-fixed-new
python scripts/generate_shared_lookup_eh_beta.py --queries 32 --seed 17 \
  --output /tmp/eh-beta-new
python scripts/generate_shared_lookup_eh_scaling.py --profile N32 --seed 17 \
  --max-subsets 1000000 --max-seconds 60 --output /tmp/eh-source-N32-new
pytest tests/test_shared_lookup_eh.py tests/test_eh_lattice_decoder.py
```

The output directory must be new, and its parent must exist. Use the locked
Python 3.12 environment. The source simulator is bounded separately from the
materializer; the independent integer/FFT reference has its own input,
array-element and overlap-work caps. Materialization is capped at 64 total
input bits, 12-bit auxiliary primes, 256 primes, 1,024 logical wires and
1.5 million source events. Sparse replay has independent caps of 131,072
states and 100 million state-event operations. A cap is a refusal, not a
truncated accepted source. Those bounds do not justify running a large
superposition merely because its gate source fits. The current focused
v4 source/decoder/scaling check reports 120 passed. Two deadline guards in
the shared source and one in the scaling producer now reject out-of-range
values before floating finiteness checks. The current scaling producer also
retains a nonunit public-base GCD discovery in a structured refusal, verifies
its factor division/product and charges prime-screening factor verification.
The earlier 106-check v2 and 118-check v3 results remain retained; all
fixed/beta/scaling execution snapshots remain bound to their own recorded
versions. Current-source tests do not renew those older runs. These checks
are distinct from notebook kernels, full-package validation and publication.

The modules, explanations and schematic are original project work under MIT.
NumPy 2.5.4 supplies independent finite array/FFT checks. No upstream
arithmetic implementation is adopted or executed. The inspected
`rsabench-v2.2.1` archive declares CC-BY-4.0 and is a cited reference
{cite:p}`shared_sharma_lau_archive_2026`; its benchmark prices and heuristic
keep fractions remain external.

The 2020 shifted RSA convention and its optimized heuristic postprocessing
are planned variants {cite:p}`eh_ekera_2020_postprocessing`. No local Lean or
Rocq theorem connects the current gate program to the EH/CRT argument.
Finite logical-source replay, independent classical references, formal
mathematics, native execution and fault-tolerant estimates retain separate
acceptance scopes.

```{include} ../../fragments/resources/20261125/shor-shared-lookups-eh-surface.md
```

```{include} ../../fragments/resources/20261125/shor-eh-original-procedure-fidelity.md
```

## References

```{bibliography}
```
