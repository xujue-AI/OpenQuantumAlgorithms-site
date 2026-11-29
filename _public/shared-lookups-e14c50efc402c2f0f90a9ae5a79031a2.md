---
title: "Shared lookups and lazy residue arithmetic"
description: "Original shared-address RNS circuits, measured cleanup, complete tiny factoring trials and streamable larger gate sources."
downloads:
  - file: ../../notebooks/shared_lookup_residue.ipynb
    title: "Companion notebook"
  - url: https://github.com/xujue-AI/OpenQuantumAlgorithms/blob/main/assets/generated/shor/shared-lookup-residue/packet.zip
    title: "Complete retained source and evidence packet"
---

:::{note} Implementation and estimate scope
The logical circuits, bounded superposition replay, independent small Kraus
checks and complete fixed-base trials have executed. Larger examples generate
actual gate sources without simulating their states. The arithmetic has an
explicit seven-T Toffoli export; inverse-QFT rotations, routing and complete
surface-code pricing remain separate requirements. No RSA-2048 runtime or
hardware improvement is inferred from these examples. Current notebook,
full-package and publication checks are separate release gates.
:::

## Motivation and intuition

A residue-number system replaces one large product by many small-prime
computations. Those primes read the same exponent window. Sharing its address
logic can serve several output words at once. Keeping a predecessor residue
also permits cleanup without reconstructing it; subsequent arithmetic can
delay canonical reduction until the residue is actually needed.

Sharma and Lau combine these mechanisms in their November 6, 2026 preprint
{cite:p}`shared_sharma_lau_2026`. We read version 1 and inspected its supporting
archive. This page provides an original, explicitly counted implementation.
Its address decoder, adders and immediate measurement corrections differ
from the benchmark's optimized prices. Their external factoring estimates
are not results of our source.

## Computational task and fundamental construction

Supply an odd modulus $N$, an invertible base $g$, an $m$-bit exponent, fixed
windows, and distinct small primes. Classical preprocessing computes the
window powers modulo $N$ and their logarithms in each prime group. A shared
lookup packs the change from each slot's previous prime to its next prime.
Each slice is added to its own register; carries never enter another slice.
The sentinel prime has zero logarithms and clears every slot.

With $W=\lceil m/w_1\rceil$, the log-word width satisfies
$L=\operatorname{bitlength}(W(2^\ell-1))$ and $W\le2^{L-\ell}$.
The low word after reversible division contains the log modulo $p-1$.
The first two selector windows directly prepare a residue. Remaining windows
multiply it using tables addressed by the selector and predecessor digits.

The lazy form retains those predecessors and adds ordinary integers:

$$r_j=\sum_u (M_{j,a}v_u2^{u w_3}\bmod p),\qquad
r_j\equiv M_{j,a}r_{j-1}\pmod p.$$

Choose $R$ with $\lceil R/w_3\rceil\le2^{R-\ell}$ to prevent wraparound.
One final division supplies the canonical residue for the CRT output, then
is undone before predecessor-based cleanup {cite:p}`shared_sharma_lau_2026`.

## Actual oracle, cleanup and variants

Our source contains X, CX, CCX, H, Z, explicit phase gates, resets and
measurements. It has no modular-exponentiation matrix or arithmetic callback.
An unoptimized monomial address network computes each needed Boolean product
once, then CNOTs write every bit of the packed word. Its scratch is restored.
MAJ/UMA carry chains implement addition, including every loaded constant,
borrow flag and inverse operation {cite:p}`shared_cuccaro_2004`.

Lookup output bits are erased by actual H, Z-basis measurement and conditioned
X. Their address-dependent signs are corrected while the address monomials
remain available. This immediate correction is equivalent in the ideal data
channel to postponing the same diagonal correction, but has different
controller and source counts. Any surviving input-independent transcript
scalar is recorded explicitly; tests do not fit away an incorrect phase.

Three separately constructed variants share the same output contract:

- **Canonical with recomputation:** measure the predecessor, reconstruct it
  with the inverse multiplier during cleanup, correct its recorded phases,
  then clear the successor.
- **Canonical with checkpoints:** keep the predecessor and directly clear
  the successor. Individual additions still reduce modulo the prime.
- **Lazy with checkpoints:** keep widened predecessors, omit intermediate
  modular reductions, normalize once for CRT, and undo normalization before
  subtracting the actual forward table values.

Off-promise binary inputs have no claimed modular meaning. Arithmetic helpers
test their stated valid domains and their reversible extensions separately.
All complete examples start with explicitly initialized clean work.

## Small circuit and complete fixed example

```{figure} ../../assets/generated/shor/shared-lookup-residue/small-shared-lookup.svg
:alt: Every logical gate and measured cleanup operation in the original two-word shared lookup primitive.

An original, fully initialized small shared-word circuit. It exposes all
logical gates; its downloadable source expands every CCX into fifteen
H/T/T-dagger/CX instructions. This primitive is separate from the full RNS
factoring circuit.
```

The complete example uses $N=15$, $g=2$, $m=8$, primes $(67,79,97)$,
$w_1=2$, and $w_3=w_4=3$. These primes contain no factor of $N$. Their product
is $513421>N^4$ and has remainder one modulo $N$. The source uses $L=R=9$;
the final selector is active, so the lazy construction is more than a direct
lookup. No known factor or order enters its tables or source precision.

Our independent reference forms the integer product of window powers,
computes its prime residues and CRT digit contributions, and evaluates the
complete Fourier marginal. It imports no producer. The approximate outputs
are $3,4,5,9$, rather than the exact modular outputs $1,2,4,8$, but still
form four distinct period-four classes in this fixed example. All three
actual circuits produce Fourier atoms at $0,64,128,192$ with ideal mass
$1/4$ each. Small floating residuals are retained.

The full source is replayed on a coherent superposition of all 256 exponents.
Every work register is checked clean, and every lookup-outcome probability
is checked against the uniform ideal law. Independent dense Kraus checks
execute the exported seven-T gates for all outcomes and every column of small
shared/unshared lookup channels. A wider actual helper has the lazy chain
$437\to1393\to806$ modulo 587; discarding widened source bits changes its
canonical residue. This is a component check, not a larger factoring claim.

The bounded classical recovery processes actual measured frequencies through
continued fractions, tests the proposed period by modular exponentiation,
and verifies a nontrivial gcd factor pair. Zero and half-period samples remain
inconclusive. The accepted aligned atoms supply an exact conditional lower
success probability $1/2$. Seven independent ideal complete trials give miss
at most $1/128$, while six give $1/64$. The executed seeded trial records
retain all failures and continue through the full allocated seven trials.
This is neither a PRNG certificate nor a reproduction of the preprint's
Ekerå–Håstad RSA-2048 recovery/repetition model.

## End-to-end source resources and scaling

```{figure} ../../assets/generated/shor/shared-lookup-residue/source-comparison.svg
:alt: Actual complete logical-source counts of the canonical, checkpointed and lazy fixed circuits.

Same modulus, base, exponent precision, prime set, windows, sharing and output
contract. Source counts include initialization, measured cleanup, inverse
QFT and exponent readout.
```

| Fixed $w_1=2$ source | Peak logical qubits | CCX | Resets | Measurements |
|---|---:|---:|---:|---:|
| Canonical/recomputation | 96 | 4,524 | 2,103 | 473 |
| Canonical/checkpoints | 96 | 3,666 | 1,740 | 377 |
| Lazy/checkpoints | 97 | 3,054 | 1,662 | 395 |

Each circuit additionally has 28 unsynthesized controlled inverse-QFT phases.
The seven-T arithmetic lower totals are 31,668, 25,662 and 21,378 per trial.
These are this explicit source's counts, including its unoptimized decoder
and carry chains. They are not the paper's $n-1$-Toffoli adder prices. The
record distinguishes static conditional sites from actually executed branches.
Every complete repeated workload multiplies the source costs by its allocated
trial count; observed early success does not erase later work.

For fixed windows, preprocessing has modular-log construction over each
prime group and $|P|W2^{w_1}$ window-table entries. Its bit complexity and
external input I/O are not measured. The materializer counts its scalar
requests, all loaded table words, register resets, measurement records and
phase corrections. It does not supply free QRAM. RNS capacity and a small
CRT-wrap remainder are different conditions: the capacity-only larger rows
provide no generic approximation or factor-success certificate.

Let $J=\lceil\ell/w_3\rceil$. At fixed windows, the main width contributions
are the exponent/output, shared log slots and packed output, retained residue
checkpoints, and bounded address/carry work:

$$Q=O(m+f+kL+JR+2^{a_{\max}}).$$

Source time is obtained from actual generated instructions for every prime,
window and cleanup. The baseline uses forward multiplication, predecessor
recomputation and successor deletion; checkpoints remove the recomputation.
The larger rows materialize all gates at 5, 7, 10 and 15 modulus bits, with
their independent exponent widths. Their states and factor outcomes are
unexecuted. Generation caps are 32 exponent bits, 12-bit primes, 256 primes,
1,024 logical wires and 1.5 million logical events. The simulator has separate
state/work caps. Neither an omitted instruction nor a truncated source is
accepted as a complete larger example.

### Frozen surface-code model boundary

The [surface-code appendix](../../appendices/fault-tolerance.md) specifies
the book's frozen physical assumptions. A matched model must consume the
whole initialized source and all trials, including every readout, conditioned
correction and classical controller macro. With a certified phase compiler,

$$T_{\rm total}=R_{\rm trials}
\left(7N_{\rm CCX}+\sum_i T_{\rm phase}(\theta_i,\epsilon_i)\right).$$

One provisioned machine and its factories must cover all stages. Physical
space contains the complete live logical allocation plus factory workspace;
runtime must include Clifford gates, magic-state supply, resets/readouts,
feedback, transport and output verification. Factory rejection/failure,
logical exposure and synthesis error must fit the same total success budget.
The source counts alone do not provide those missing compiler/layout inputs.
The original source ledger supplies no evaluated physical-qubit/runtime/Pareto point; the separate complete-source study below evaluates conditional candidates, and the
existing baseline is unchanged. Lower Toffoli counts are not yet a physical
improvement.

## Reproduce, simulate and formalize
Use the [companion notebook](../../notebooks/shared_lookup_residue.ipynb),
the [immutable packet](https://github.com/xujue-AI/OpenQuantumAlgorithms/blob/main/assets/generated/shor/shared-lookup-residue/packet.zip)
and its manifest. Compressed sources preserve every instruction and record
the raw byte count and SHA-256. The saved verifier streams them; it does not
require the largest JSON to fit in memory.

```bash
python scripts/generate_shared_lookup_residue.py --output /tmp/shared-rns-new
python scripts/generate_shared_lookup_residue.py --no-sim --modulus 1023 \
  --exponent-bits 12 --output /tmp/shared-rns-large
pytest tests/test_shared_lookup_residue.py
```

The locked Python 3.12 environment is supplied. The source simulator uses
Python's standard library; independent matrix/FFT tests use NumPy 2.5.4.
The source, explanation and figures are original project work under MIT.
The Zenodo archive declares CC-BY-4.0 and contains candidate/simulator code;
we inspected it as a reference without adopting or executing that code
{cite:p}`shared_sharma_lau_archive_2026`.

The paper has a mathematical output-preservation argument. No local Lean or
Rocq proof connects this different gate source to that argument. The finite
column, channel and full-source checks have their own narrower scope.

```{include} ../../fragments/resources/20261125/shor-shared-lookups-surface.md
```

## References

```{bibliography}
```
