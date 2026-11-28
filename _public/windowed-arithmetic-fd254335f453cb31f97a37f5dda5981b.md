---
title: "Windowed modular exponentiation"
description: "Actual coherent table lookup, ripple arithmetic and inverse cleanup, with checked small factoring laws and explicit resource limits."
downloads:
  - file: ../../notebooks/shor_windowed.ipynb
    title: "Windowed-arithmetic notebook"
  - file: ../../assets/generated/shor/windowed-arithmetic/download.zip
    title: "Circuits, records and source snapshots"
---

## Motivation and intuition

Shor order finding repeatedly multiplies a data register by powers of a public base. A bitwise implementation handles each exponent bit separately. Windowing handles several bits together: their joint value selects a precomputed residue, so one block replaces several individual multiplications. A second window groups multiplicand bits inside that block {cite:p}`windowed_gidney_2019`.

The important change is the address. Rather than first loading a quantum multiplier and invoking an unspecified multiplication oracle, the lookup uses both the exponent window and the multiplicand window. It retrieves the exact modular offset that the arithmetic circuit will add. This preserves an inspectable gate construction and exposes the cost of the table access.

:::{note} Implemented scope

The bounded source constructs actual XOR lookups, additions, borrow restoration, swaps, inverse multiplication and the complete phase-estimation trial. The recorded $N=15$ and $N=21$ circuits have independent full complex-amplitude checks and actual continued-fraction/power/gcd recovery. Their sampled transcripts are classical samples from checked ideal laws, rather than device shots or repeated executions of every gate stream.

Standard-basis exports retain unsynthesized phase rotations. **Hardware-calibrated fault-tolerant compilation remains outside this model; a conditional complete windowed-source surface-code baseline is included below.** The paper's optimized coset arithmetic, QROM and measurement-assisted unlookup costs are not this implementation's costs {cite:p}`windowed_gidney_ekera_2021`. No hardware advantage or formal proof is claimed.
:::

## Fundamental algorithm and actual access

Supply an integer $N$, a coprime base $a$, $n=\lceil\log_2N\rceil$ data bits and $t$ phase bits. The arithmetic contract is

$$|e\rangle|x\rangle|0\rangle_{\rm work}
\longmapsto |e\rangle|a^e x\bmod N\rangle|0\rangle_{\rm work},
\qquad 0\le x<N.$$

Order finding prepares $x=1$ and a uniform exponent register, applies that arithmetic, then the full inverse QFT. Each complete trial resets all source wires and reads every phase bit. Dirty arithmetic workspace and $x\ge N$ have a reversible circuit extension, without a promised modular interpretation.

For an exponent window at offset $i$, let its value be $e_i$. For a multiplicand window at offset $j$, let its value be $v_j$. The actual table is

$$c_i[e_i]=a^{e_i2^i}\bmod N,\qquad
T_{i,j}[e_i,v_j]=c_i[e_i]v_j2^j\bmod N.$$

Every row lies in $[0,N)$. Classical modular powers and inverses construct these tables from $N$ and $a$; the order and factors are not inputs to construction. An exponent-zero address selects multiplier one. A whole exponent window is omitted only when its entire public multiplier table is one; the identity check and table data requirements are still recorded.

### Literal lookup and modular addition

The lookup toggles the low bits of a work word according to the selected row. Negative address bits are surrounded by actual X gates. The default implementation computes an AND chain, applies controlled target flips, then uncomputes that chain. The lookup word's unused high bit supplies one clean predicate bit; any additional predicate scratch is allocated explicitly. This is a gate network, with no assumed unit-cost memory query.

One table-driven modular addition implements $Y\leftarrow Y+T_{i,j}\bmod N$. It uses **five ripple additions and six coherent lookup/unlookup operations**. A Cuccaro-style MAJ/UMA chain preserves its addend and restores its carry {cite:p}`windowed_cuccaro_2004`. The table word is unloaded before it is reused for subtraction of $N$ or a borrow-controlled addition of $N$.

The borrowed sign flag is also restored. For a selected residue $b<N$ and $Y=y<N$, write $s=y+b$. After subtracting $N$, the high bit records whether $s<N$. Conditional restoration produces $u=s\bmod N$. Subtracting $b$ leaves either $y$ or $y-N$ in the extended word, whose high bit is the complement of the recorded borrow. The sign-controlled cleanup therefore clears the borrow, and the last addition of $b$ restores $u$. The address stays unchanged throughout this sequence, so each lookup uncomputes its own selected value coherently.

### Multiply, swap and clear the old input

For each exponent window, the code performs these operations:

1. Add the windowed products into a zero accumulator, producing $Y=c_i[e_i]x\bmod N$.
2. Physically swap the low $n$ bits of $x$ and $Y$.
3. Use tables built from $c_i[e_i]^{-1}\bmod N$ to subtract the new input's inverse product from $Y$.

The accumulator and all lookup, carry, borrow and predicate work return to zero. The same reasoning gives identity on the exponent-zero branch. Tests also cover both sectors of a separately controlled block, without fitting away a scalar phase.

The fixed output register makes this implementation charge $n$ physical SWAP gates per active exponent window. The original alternating-buffer construction relabels the two data buffers and needs a final physical swap only when necessary {cite:p}`windowed_gidney_2019`. That alternative is not silently used here.

## Small circuit, phase law and factor recovery

![The complete prepared N15 trial, with the implemented window block and final inverse QFT](../../assets/generated/shor/windowed-arithmetic/complete-N15-trial.svg)

The overview groups the implemented arithmetic block for readability. Its [source QASM](../../assets/generated/shor/windowed-arithmetic/N15-t4-source.qasm) expands actual standard gates. The inset below shows a complete $N=15$ lookup for one exponent bit and one multiplicand bit: the four residues are $(0,0,1,2)$.

![Actual N15 lookup masks, target flips and restored address bits](../../assets/generated/shor/windowed-arithmetic/small-N15-lookup.svg)

The prescribed full trials use base two and windows $w_e=w_v=2$. A bounded sparse simulator applies the source gates to complex amplitudes without truncating them. The independent reference is the direct Fourier sum of $|e\rangle|a^e\bmod N\rangle$. It checks the full joint state and clean workspace, rather than phase probabilities alone.

| Task | Source wires | Complete source operations | Full complex residual | Fixed-instance factor probability | Planned repetitions |
|---|---:|---:|---:|---:|---:|
| $N=15$, $t=4$ | 21 | 3,206 | $2.73\times10^{-15}$ | $0.5$ | 8 |
| $N=21$, $t=4$ diagnostic | 24 | 8,023 | $2.66\times10^{-15}$ | $0$ | Unavailable |
| $N=21$, $t=6$ | 26 | 12,018 | $1.07\times10^{-14}$ | $0.287989137$ | 16 |

The plain decoder takes convergent denominators of $y/2^t$, verifies a period using an actual modular power, then computes and verifies gcd factors for an even period. It neither enumerates the order nor performs trial division. A verified period is not claimed to be the minimal order. The decoder retains its first verified-period policy, including odd or unsplitting outcomes.

The seeded complete traces return factors **3 and 5** for $N=15$, and **3 and 7** for $N=21,t=6$. All selected phase words and recovery operations are retained. The $N=21,t=4$ circuit is correct, but none of its outcomes produces factors under this convergent-only decoder. This is a retained precision/decoder failure, not an impossibility statement about order finding or an invitation to borrow a different recovery theorem.

![Checked ideal phase laws for the two successful small task definitions](../../assets/generated/shor/windowed-arithmetic/phase-laws.svg)

For these fixed tasks, the producer subtracts $10^{-10}$ from its computed success probability and chooses the first $R\le128$ satisfying $(1-q_{\rm lower})^R\le0.005$. This is conditional on the stated ideal IID law and floating-padding premise. The padding is not a formal probability enclosure, a PRNG proof or a synthesis/physical-confidence certificate. The complete [results](../../assets/generated/shor/windowed-arithmetic/results.json) separate that model from the sampled transcript.

## Complexity, variants and complete resource accounting

Let $E=\lceil t/w_e\rceil$ and $V=\lceil n/w_v\rceil$. Before identity-window omissions, a trial has $2EV$ table-driven modular additions, $12EV$ lookup/unlookup calls and $10EV$ ripple additions. Actual shortened windows and omitted identities appear in the ledger.

The default logical width is

$$W=t+3n+4+s,\qquad
s=\max\bigl(\min(t,w_e)+\min(n,w_v)-3,0\bigr).$$

The three data-sized registers are the input, extended accumulator and extended lookup word; borrow, carry and extra predicate bits are included. The canonical-MCX source alternative uses no extra predicate scratch and one fewer wire in the default examples. It retains its own explicit lowering limits, so smaller source width does not establish smaller compiled cost.

For this naive row network, one lookup has at most $O(2^{w_e+w_v}(n+w_e+w_v))$ source gates. Consequently a trial has

$$G_{\rm trial}=O\!\left(
EV\left[2^{w_e+w_v}(n+w_e+w_v)+n\right]+t^2+W
\right).$$

At fixed windows this is $O(tn^2+t^2)$; taking $t=2n$ gives cubic source scaling. Increasing a window reduces arithmetic calls while enlarging the table network. The logarithmic Toffoli reductions of optimized windowed constructions do not transfer to this lookup implementation.

### Preparation, repetition, readout and classical work

Each repeated workload charges $R G_{\rm trial}$, $RW$ initial resets and $Rt$ phase measurements. The default planned workloads are **25,648 source operations / 168 resets / 32 readouts** for $N=15$, and **192,288 / 416 / 96** for $N=21,t=6$. They price complete trial definitions; the packet does not claim those gate streams were physically reexecuted for the classical samples.

Table storage is $O(nEV2^{w_e+w_v})$ bits before possible classical sharing. Stored data requirements and actual preprocessing calls are separate: the $N=15$ cold-construction observation records twelve modular powers, eight modular inverses and 128 row multiplications. Duplicate computations are not renamed as unique values. Compiler, diagnostic and plotting work is identified separately, and recorded host time is not a processor latency/fault calibration.

Every sampled word is actually passed through the classical decoder. The records count continued-fraction updates/divisions, modular multiplications, gcd remainders, divisor checks and first-success selection. These are word-operation categories, not a certified processor implementation. An all-outcome diagnostic map used to calculate $q$ is separate from the per-draw recovery trace. Random-base selection and a general prime-power factoring prelude are outside this fixed-base variant; see the [factoring driver](factoring-driver.md) and [order-recovery chapter](order-recovery.md).

### Surface-code baseline and remaining physical work

The [existing Shor surface-code baseline](../shor.md#fault-tolerant-analysis) stays frozen. A future comparison must hold $N,a,t$, decoder success, synthesis precision and physical assumptions fixed, and compile both complete reset/readout workloads. Source-gate totals give each operation the same counting weight; they cannot predict a factory schedule or establish an advantage over the [bitwise ripple construction](ripple-arithmetic.md).

The recorded standard-basis exports use X, H, CX, Clifford/T gates and literal P rotations. The $N=15,t=4$ lowering has nine P occurrences outside the Clifford/T angle lattice; $N=21,t=6$ has thirty. Actual phase synthesis has not run. The original packet supplies no full-workload physical price; the separate study below evaluates conditional source costs while preserving unachieved accuracy targets.

The remaining model must charge protected data/workspace, resets and readout, every phase's synthesis, factories and their retry/error budgets, code distance, routing and idle exposure. Classical preprocessing, decoding, RNG and communication need their own latency/fault assumptions. The surface-code dependence on distance and factories is explained in the [fault-tolerance appendix](../../appendices/fault-tolerance.md); it is background for future costing, not a computed estimate for these circuits.

### Important further variants

Alternating buffers, unary-iteration QROM, measurement-assisted unlookup, coset/runway arithmetic and shared lookups change gate counts, workspace or error contracts. They require their own actual circuits and complete comparisons. The published 2025 DAC optimization and its differently titled extended preprint remain separate references; neither implementation nor numerical improvement is reproduced here {cite:p}`windowed_luongo_dac_2025,windowed_luongo_preprint_2025`.

## Reproduce, scale and verify
```bash
python scripts/generate_shor_windowed.py --output-dir artifacts/windowed-fresh
python -m pytest -q tests/test_windowed_factoring.py
```

The default producer retains both successful tasks, the coarse $N=21$ diagnostic and a source-only size grid at the declared $t=2n$ precision convention. Those larger rows are actual source materializations or explicit refusals. They are not wider sampled factor-quality studies or physical estimates.

```python
from openquantum.windowed_factoring import build_order_finding_windowed, count_source

circuit = build_order_finding_windowed(
    modulus=35, base=2, phase_bits=12,
    exponent_window=2, value_window=2,
)
print(count_source(circuit))  # Generated source accounting; no simulation requested.
```

Source generation allows at most twelve integer bits, twenty-four phase bits, window widths one through four, 64 total wires and 100,000 source operations. Standard lowering has a separate 500,000-operation cap. A source CCX may expand into several elementary gates, so the two caps apply to different artifacts. The sparse simulator separately stops at 8,192 supported states and four million operation-state applications; the direct Fourier reference stops at eight phase bits. No amplitudes are discarded to pass a limit. Not every combination within the individual parameter bounds passes the combined guard.

Small numerical operator checks cover the actual lookup, ripple carry, controlled Boolean gates, scalar phase and occupied-input lowering. Whole-source sparse checks retain full complex phases and compare clean workspace with the independent modular-power/Fourier reference. Dirty arithmetic inputs are tested for reversible extension, not advertised as modular correctness. Initial resets are exercised on basis-state inputs; an arbitrary dirty density-matrix reset or physical encoder is not simulated.

The [module](../../assets/generated/shor/windowed-arithmetic/code/src/openquantum/windowed_factoring.py), [generator](../../assets/generated/shor/windowed-arithmetic/code/scripts/generate_shor_windowed.py), [manifest](../../assets/generated/shor/windowed-arithmetic/manifest.json), source snapshots and lock accompany the records. Literal QASM retains scalar phases. No optional QASM-importer round trip was performed. Source bindings provide provenance; the recorded circuit checks provide numerical evidence. Neither establishes Lean formalization or Python-to-proof correspondence.

The code reuses exact project snapshots of the MAJ/UMA adder and QFT constructor. Qiskit core **2.6.2** supplies circuit objects, small operator checks, deterministic standard-gate lowering and drawing; its license is Apache-2.0 {cite:p}`windowed_qiskit_262`. NumPy **2.5.4** and Matplotlib **3.11.2** supply arrays and original plots. New source and figures are MIT work. No external windowed-arithmetic package has been adopted at an audited immutable revision.

The [notebook](../../notebooks/shor_windowed.ipynb) supplies reusable bounded checks and optional local-kernel controls. Static builds disable those controls; the public document needs no Python server. Standard Jupyter-kernel execution and the book's publication checks remain separate release gates. Related formal artifacts in the [parent Shor chapter](../shor.md#verification-and-formalization) do not prove this implementation.

```{include} ../../fragments/resources/20261125/shor-windowed-arithmetic-surface.md
```

```{include} ../../fragments/resources/20261125/shor-windowed-standard-source-fidelity.md
```

## References

```{bibliography}
```
