---
title: "Hamiltonian decoded quantum interferometry"
description: "Constructed component-MPS preparation, ordered Pauli access, reversible syndrome decoding and a verified polynomial-shaped mixed state."
---

:::{note} Bounded implementation; physical mapping and hardware calibration remains separate (the companion notebook is executed)
The examples execute literal one/two-qubit gate sources and compare the complete
mixed state and its purification with an independent dense calculation. Large
sources are generated without statevector allocation. Arbitrary rotations are
unsynthesized; no measured hardware runtime or generic quantum advantage is claimed.
The notebook is an original executable companion, with its real-kernel and
publication gates tracked separately by the coordinator.
:::

## Motivation and intuition

DQI uses decoding to remove information that would otherwise distinguish
interfering branches. Hamiltonian DQI applies that idea to operators. Start
with a coherent reference over Pauli products, apply each product to half of
a Bell state, and erase the reference label using its Pauli syndrome. Undoing
the Bell transform leaves a purification of a polynomial-shaped state.
Discarding the other half gives

$$\rho_P(H)=\frac{P(H)^2}{\operatorname{Tr}P(H)^2}.$$

This is a quantum-state output, not a bitstring optimizer or a classical density
matrix supplied for free. An appropriate polynomial can approximate a Gibbs
state; a low-degree arbitrary polynomial does not automatically meet a thermal
accuracy target. The implementation follows the **November 16, 2026 v2** of Bu,
Gu and Li {cite:p}`hdqi_bu_gu_li_v2_2026`.

## Task, fundamental method and variants

Inputs are a table of distinct nonidentity Pauli words, exact rational real
coefficients, and a real polynomial with nonzero $P(H)$. A word is written q0
first. Identity terms are refused: they must first be absorbed into the
polynomial by replacing $P(x)$ with $P(x+c_I)$. This avoids confusing the
vacuum label with an identity-term syndrome.

For a general linear polynomial, the reference is

$$|R\rangle=\frac{a_0|0^m\rangle+
 a_1\sum_i c_i|e_i\rangle}{\sqrt{a_0^2+a_1^2\sum_i c_i^2}}.$$

Negative amplitudes remain signed. Controlled rotations and clean compute/
uncompute ladders prepare it; no initializer or dense-unitary instruction is
emitted. Distinct nonidentity Pauli words have distinct vacuum/singleton
syndromes, so an explicit equality-translation decoder suffices even when the
full symplectic column set is dependent. Its off-promise action is a reversible
translation, not a reset of arbitrary data.

Higher degree uses the paper's component MPS. Within a bounded anticommutation
component, multiplication by $\sum_i c_iP_i$ updates an exact rational table
over subset labels. The sign of inserting $P_i$ counts the anticommuting lower
indices it crosses. The site matrices have entries

$$A_t(y)_{ij}=\binom ji\,\beta_t^{(j-i)}(y),\qquad j\ge i,$$

and bond dimension at most $l+1$. Exact rational Gram matrices and LDL factors
determine the rank. **No small positive eigenvalue is clipped.** Reverse site
isometries are converted into two-level Givens rotations, Gray routing,
controlled RY, and explicit fifteen-gate CCX words. Only ordinary H, X, Z,
S/S-dagger, T/T-dagger, CX and RY reach the exported circuit.

The materializer admits degree at most four and components of at most three
terms. It requires a full-rank binary symplectic matrix at higher degree.
Gaussian elimination supplies an actual left inverse; its parity operations
become CX gates that clear the address while preserving the syndrome.
Arbitrary decoding codes and large connected components remain outside this
bounded implementation.

The noncommuting Pauli products are applied in **decreasing chronological
index order**, producing the increasing-index matrix product in Theorem 30.
Our standard H/CX Bell unpreparation labels the low bits by z and high bits by
x. Y contributes its actual $(-i)$ Bell phase. That phase is retained through
decoding and canceled only by the same inverse Bell transform. A changed
controlled phase cannot be aligned away as a global phase.

## Small circuits and independent checks

```{figure} ../../assets/generated/hamiltonian-dqi/small-circuit.svg
:alt: Complete four-wire linear-HDQI circuit with every initialization, reference rotation, Pauli access and decoder gate.

The complete original small source, including all four resets. It implements
$H=(4/5)Z+(3/5)X$ and $P(x)=1-x/2$, with no postselection.
```

For this linear example, the Hamiltonian has eigenvalues $\pm1$. The target
populations in that basis are $0.9$ and $0.1$, with mean energy $-0.8$.
The complex density matrix is compared directly, not inferred from a selected
measurement outcome.

The higher-degree example is the paper's restricted transverse-field Ising
family,

$$H_r=\sum_{j=0}^{2r-1}Z_jZ_{j+1}
  +\frac12\sum_{t=0}^{r-1}X_{2t+1},\qquad N=2r+1.$$

Its anticommutation graph consists of three-term components, and its $3r$
symplectic columns are independent. At $r=1$, the full component-MPS circuit,
Bell access and decoder prepare quadratic and cubic polynomial states. A
separate example has two noncontiguous anticommutation components. Independent
dense Horner arithmetic and literal-gate replay check the complete density,
absolute purification and address/bond/work cleanup. A degree-three adjacent
noncommuting access swap is retained as a detected failure.

```{figure} ../../assets/generated/hamiltonian-dqi/stages.svg
:alt: Original HDQI stage diagram with actual gate intervals and counts.

The reference, Bell preparation, ordered access, syndrome conversion, decoder
and Bell restoration have separate source ranges and counts. Boxes compress
structure; the QASM and gate records expose every primitive.
```

The [case records](../../assets/generated/hamiltonian-dqi/cases.json) and
[complete small-state manifest](../../assets/generated/hamiltonian-dqi/manifest.json)
retain numerical residues. No fitted phase or normalization changes the
independent density/purification comparison.

## Decoder errors

Version2 corrects the earlier blanket shellwise robustness statement. The
fraction of correctly decoded labels does not determine the output error
when the reference amplitudes are unequal. Our failed example omits one
address-output row from the actual reversible decoder. The remaining address
then destroys some interference when discarded.

The exact MPS transfer calculation gives the reference weight $\eta$ of
incorrect labels. For this concrete decoder and its orthogonal Bell labels,
the purification overlap is $1-\eta$, implying the derived trace-norm bound
$2\sqrt{2\eta-\eta^2}$. This is an instance-specific weighted bound, not a
replacement blanket claim. The complete failed density is independently
reconstructed from groups with equal residual address.

## End-to-end resource analysis and size scaling

The output contract is a mixed quantum state on B. Discarding A, C, bond and
work is part of that contract; reading every density entry would require a
separate tomography workload. Every fresh preparation initializes all wires,
constructs the reference, executes each controlled Pauli, computes and clears
the syndrome address, restores the Bell state, and retains the output B.
Ideal success is one for the admitted exact decoder; there is no heralded
success branch to select.

The [scaling records](../../assets/generated/hamiltonian-dqi/source-scaling.json)
materialize actual degree-two sources through $r=64$, $N=129$. They do not
simulate those larger states. At fixed degree and component size, the quantum
MPS preparation is linear in component count. Our explicit Gaussian decoder
can use $O(mN)$ CX gates, and generic Pauli access has $O(mN)$ support work.
Space is $m+2N+O(\log(l+1)+\mathcal M)$ for the MPS endpoint; the generated
quadratic Ising source uses $7r+7$ wires. Generic linear singleton decoding
instead includes its clean equality workspace.

For $D=l+1$ and $q=2^{\mathcal M}$, this explicit isometry/Gray compiler has
the construction bound $O(mqD^2\log^2(qD))$ primitive reference-preparation
work, followed by the Bell, Pauli-access and decoder terms above. The classical
matrix construction has bounded local dimensions, rather than a $2^m$ table
of full reference amplitudes.

Classical costs include reading all $mN$ Pauli symbols, constructing the
anticommutation graph, binary elimination, exact rational transfers, local
matrix factors, Givens/Gray instruction generation and output serialization.
Exact rational results have a 4096-bit cap, and Gram-entry bit measurements are
recorded; exact arithmetic is not assumed to have constant bit cost. The finite local isometry/reduction errors
are recorded. The current accuracy evidence is numerical, not a rigorous
global rounding or synthesis certificate for every large source.

The [observable samples](../../assets/generated/hamiltonian-dqi/observable-samples.json)
use fresh full preparations followed by actual Pauli-basis readout. Every
shot repeats all resets and source gates, plus every B readout; the sampled
CPU outcomes come from one cached actual Born law. Raw numerical mass and
the categorical normalization are disclosed. For ideal independent outcomes
in $[-1,1]$, estimating a Pauli mean to error $\epsilon$ with failure $\delta$
requires at least $\lceil2\log(2/\delta)/\epsilon^2\rceil$ shots by Hoeffding.
This conditional sample bound is not a seeded-PRNG or hardware certificate.

### Fault-tolerant baseline

The known T/T-dagger occurrences come from emitted CCX words. They are
**partial T counts**: all arbitrary RY gates still need synthesis and error
allocation. A complete surface-code mapping must add the actual synthesis
words, initialization/discard/readout schedule, routing, controller reactions,
factories, code distance and repeated-readout budget at the same output task.
Those physical steps are pending. The book's frozen baseline is unchanged;
no body-only or uncharged-reset estimate is presented as a physical result.
For a later compiler with per-rotation cost $T_{\rm syn}(\epsilon)$, a
conditional complete T demand would include
$T_{\rm explicit}+N_{RY}T_{\rm syn}(\epsilon_{\rm syn}/N_{RY})$ per fresh
preparation. This is an unexecuted allocation template, not a numerical
surface-code estimate; all repetitions and non-synthesis error terms still
have to be joined.

## Reproduction, classical simulation and formalization
```python
from openquantum.hamiltonian_dqi import restricted_ising, generate, simulate_density
program, report = generate(restricted_ising(1))
state, density, checks = simulate_density(program)
large_source, counts = generate(restricted_ising(64), deadline_seconds=60)
# large_source is generated; simulate_density refuses its width.
```

```bash
python -B scripts/generate_hamiltonian_dqi.py --output-dir /tmp/hdqi-new
pytest tests/test_hamiltonian_dqi.py tests/test_hamiltonian_dqi_reference.py
python -I -S -B scripts/verify_hamiltonian_dqi_saved.py --bundle assets/generated/hamiltonian-dqi
```

The [notebook](../../notebooks/hamiltonian_dqi.ipynb) executes small sources and
saved large-source inspection. Optional bounded Python widgets require a live
kernel and are disabled in the static build. Download the
[source-bound packet](../../assets/generated/hamiltonian-dqi/packet.zip) and
[manifest](../../assets/generated/hamiltonian-dqi/manifest.json) together.
For the standalone per-algorithm packet, the data sits beside its `code/`
directory: run `python -I -S -B code/scripts/verify_hamiltonian_dqi_saved.py
--bundle .` from the unpacked packet root. Its notebook also locates that
adjacent manifest. External manifest/archive hashes from the website provide
authentication; an unanchored reader run checks self-consistency only.

The separate literal reference admits at most 16 wires,10,000 gates and100million
scalar gate-work units. Its source imports no Qiskit or production module;
the independent direct-source review avoids the ordinary package bootstrap.
Qiskit simulation has separate18-wire/30,000-gate limits.

The dense reference, literal-gate reference, tests, explanation and figures are
original project work under MIT. No upstream HDQI code was identified or
adopted from the inspected primary body. Qiskit 2.6.2 (Apache2.0) and NumPy 2.5.4
(BSD3-Clause) provide standard gates and bounded classical arrays. Matplotlib 3.11.2
draws the original source-derived circuit under its Matplotlib/PSF-based license
{cite:p}`hdqi_qiskit_262,hdqi_numpy_254,hdqi_matplotlib_3112`. No HDQI-specific Lean/Rocq proof is
adopted or reproduced; numerical tests, exact preprocessing and source hashes
have distinct scopes from formal algorithm correctness.

```{include} ../../fragments/resources/20261125/optimization-hdqi-state-surface.md
```

## References

```{bibliography}
```
