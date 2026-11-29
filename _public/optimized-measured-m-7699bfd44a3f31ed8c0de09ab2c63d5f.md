---
title: "Optimized measured-adders inside full modular order finding"
description: "Literal controlled modular arithmetic, useful and failed complete Shor endpoints, and separate source, synthesis and physical costs."
downloads:
  - file: ../../notebooks/current/shor_optimized_measured_modular.ipynb
    title: "Executed measured modular Shor companion"
  - file: ../../notebooks/shor_optimized_measured_modular.ipynb
    title: "Retained original measured modular notebook"
  - file: ../../assets/generated/shor/optimized-measured-modular/measured-modular-shor-v1.zip
    title: "Closed source, full circuits, outcomes and cost packet"
---

## Motivation and intuition

The [temporary-AND adder](measured-and.md) saves T gates by measuring a carry
helper and correcting its known phase. A carry gadget alone does not specify
Shor's arithmetic oracle. This implementation composes the optimized adder
into controlled modular addition, multiplication and complete fixed-base order
finding, followed by verified-period and gcd recovery {cite:p}`shor_original_1997`.
Its source and figures are original. The preserved carry construction follows
Gidney's addition method {cite:p}`shor_gidney_addition2018`; the exact project
source identities and package credits are in the
[software ledger](../../assets/generated/shor/optimized-measured-modular/packet-v1/SOFTWARE-CREDIT.json).

The accepted domain is x<N, with zero accumulator, borrow, constant and carry
work. Dirty helpers and invalid x have no promised modular interpretation.
These bounded ideal-circuit endpoints are executed. Actual rotation synthesis,
physical surface-code resources and full formal correspondence remain separate.
The [current companion](../../notebooks/current/shor_optimized_measured_modular.ipynb)
completed three code cells in Python 3.12.14: a bounded complete N15/t4 order
check, a small measured-adder drawing, and authenticated saved output laws.
Its [execution profile](../../reproducibility/release-notebook-profiles.json)
records the kernel run. The
[original notebook](../../notebooks/shor_optimized_measured_modular.ipynb)
is retained unchanged; build and publication checks remain separate.

## Fundamental construction and complexity

Let n=(N-1).bit_length() and m=n+1. Prepare a classical constant in an m-wire
register using X, CX or the fully expanded seven-T CCX, according to its zero,
one or two controls. The preserved zero-carry adder performs
|a,b>→|a,a+b mod2^m>, restores a, and clears its m−1 helpers. Unprepare the
constant after the correction has finished. Controls remain outside both
operands and the helpers during that block.

The reverse arithmetic needs a semantic inverse rather than a reversed
measurement list. Bitwise complement J maps b to 2^m−1−b, so J, ADD(a), J
performs b−a modulo 2^m. Its two X layers are charged. We reverse the modular
addition's five constant-add blocks and flag operations, replacing each add
with this constructed inverse. Measurements and conditional corrections keep
their original execution order.

For multiplication, n controlled weighted modular additions compute ax modN
into the accumulator; n controlled swaps move it into x; weighted subtractions
using a⁻¹ modN erase the old input and restore all work. Classical pow chooses
only gate constants. No arithmetic permutation matrix, lookup oracle or
simulated modular operation supplies the output.

The complete clock circuit resets its allocated wires, prepares x=1 and the
uniform clock, executes each nonidentity controlled modular power, applies all
literal IQFT operations and measures every clock bit. One result bit is reused
only after a helper's full CZ correction and conditional X clear. The full
allocation is t+4n+3 quantum wires and t+1 classical bits.

Each nonzero modular addition uses five width-m carry cores: 20n carry-core
T/Tdg gates and 5n measured-helper decisions. Constant loading adds its own
non-Clifford demand; each controlled swap adds seven T/Tdg. A nonidentity
multiplier therefore has 40n² carry-core T/Tdg and 10n² decisions, plus loader
and swap costs. Across K≤t nonidentity powers, source work is O(tn²+t²), with
O(t+n) allocated wires. The t² IQFT term includes unsynthesized controlled
phases. Literal source counts are not a physical advantage claim.

## Small circuit and complete outputs

```{figure} ../../assets/generated/shor/optimized-measured-modular/packet-v1/results/reused-two-bit-carry-core.svg
:name: optimized-measured-modular-carry

A two-bit illustration from the preserved carry generator. Its projective
measurement, conditional phase correction and helper clear are shown. The
complete N15/N21 circuits use five-/six-bit carry cores from this generator,
with every modular and clock operation expanded in the linked QASM.
```

The circuit exports include every preparation, constant, control, helper
measurement, correction, semantic inverse, IQFT and final readout. The small
examples use a=2. Their actual classical recovery takes only sampled
continued-fraction denominators, verifies a^r=1 modN, and checks nontrivial gcd
factors; it does not enumerate an order or classically factor N.

| Complete endpoint | Quantum wires | Arithmetic T/Tdg | Helper measurements | Ideal reference factor success/trial | Ideal trials for 99% |
|---|---:|---:|---:|---:|---:|
| N15, t4 | 23 | 2,568 | 320 | 0.5 | 7 |
| N21, t4 | 27 | 7,948 | 1,000 | 0 | none |
| N21, t6 | 29 | 11,922 | 1,500 | 0.2879891370 | 14 |

The four-bit N21 circuit is a retained unsuccessful endpoint for this strict
recovery rule. It is not repaired by assigning more retries. Six clock bits
give a separately executed output and recovery contract. The useful endpoints
return 3 and 5, or 3 and 7, respectively. Fixed a=2 and the chosen precision
do not give an adaptive or arbitrary-input factoring guarantee.

- [N15 full circuit](../../assets/generated/shor/optimized-measured-modular/packet-v1/results/N15-a2-t4.qasm)
  and [all outcomes/recovery](../../assets/generated/shor/optimized-measured-modular/packet-v1/results/N15-a2-t4-full-output.json).
- [N21 four-bit full circuit](../../assets/generated/shor/optimized-measured-modular/packet-v1/results/N21-a2-t4.qasm)
  and [unsuccessful recovery record](../../assets/generated/shor/optimized-measured-modular/packet-v1/results/N21-a2-t4-full-output.json).
- [N21 six-bit full circuit](../../assets/generated/shor/optimized-measured-modular/packet-v1/results/N21-a2-t6.qasm)
  and [all outcomes/recovery](../../assets/generated/shor/optimized-measured-modular/packet-v1/results/N21-a2-t6-full-output.json).

## End-to-end costs, scaling and fault-tolerant analysis

The [task cost ledger](../../assets/generated/shor/optimized-measured-modular/packet-v1/END-TO-END-COSTS.json)
includes full prepared quantum trials, helper measurements and serial decisions,
constant loading/unloading, clean inverse work, terminal readout and the
continued-fraction/modular-pow/gcd recovery work. Classical gate-constant
construction is charged once, separately from reused quantum executions.
All 7 N15 trials require 17,976 arithmetic T/Tdg, 2,240 helper measurements,
161 initial resets and 28 clock measurements. The 14 N21/t6 trials require
166,908 arithmetic T/Tdg, 21,000 helper measurements, 406 initial resets and
84 clock measurements. Neither total includes synthesized IQFT rotations.

These repeat counts allocate 1% failure to ideal numerical-reference sampling
alone. They do not leave an assigned physical-fault budget or certify 99%
hardware success. Raw output masses are not renormalized: the three deficits
are −6.6613381e−16, −6.6613381e−16 and −9.9920072e−16. The independent Fourier
references are also binary64, not certified probability enclosures.

An explicit CP(θ) decomposition uses P(θ/2) on its control, CX, P(−θ/2) on the
target, CX, and P(θ/2) on the target. Each π/2 controlled phase then needs
three exact T/Tdg; the remaining P angles require approximation. The ledger
counts those rotations and gives a triangle-inequality error-allocation example.
The original packet contains no approximate rotation words. The matched
conditional example below adds independently checked single-gate words and
a conservative complete workload envelope.

The [eight scaling rows](../../assets/generated/shor/optimized-measured-modular/packet-v1/results/scaling.json)
hold t=2n. Five full literal circuits are generated through n=6; their quantum
widths are 15, 21, 27, 33 and 39. The n7/n8/n11 requests are retained explicit
preflight refusals. The prime N3/N5 rows demonstrate arithmetic generation,
not factoring performance. No scaling row is a large quantum simulation or a
physical estimate. The n6 circuit has 35,858 arithmetic T/Tdg and 4,320 helper
measurements, with its complete source and dependency counts recorded.

The surface-code baseline is unchanged. Pricing this measured circuit requires
an accepted dynamic scheduler and matched state preparation, error, factory,
routing, injection, reset, measurement, controller, idle-storage and decoder
assumptions. Calibrated classical compilation, recovery and I/O latency are
also absent. Existing static-ripple or adder-only prices cannot be transferred.
The current project's static QDK circuit adapter rejects the required dynamic
operations; deleting those operations would change the implemented method.

```{include} ../../fragments/resources/measured-shor.md
```

## Verification, classical simulation and formalization

The 43 guarded core tests cover all tiny valid modular branches and semantic
inverses, all valid multiplier inputs through N21, coherent relative phase and
an untouched entangled spectator, complete clock circuits, recovery failures,
IQFT columns, and refusal before unbounded conversion/allocation. A separate
strict QASM reader reconstructs symbolic dyadic angles and the full dynamic
statement sequence. It is a scoped source reader, not a native QASM compiler.
The portable 45-case suite passed: the same 43 core cases plus two reader
cases, rather than 88 independent algorithm cases across the two layouts.

Arithmetic simulation applies every literal gate in exact Q(ζ16). It retains
both measured outcomes and checks exact state equality and helper-zero before
compressing the equal channel. Consequently all historical helper outcomes
have an independent uniform product law for the checked execution. The final
reused feedback bit and clock readout are supplied as a complete joint law;
terminal commuting projectors are evaluated from the raw amplitudes rather
than creating exponentially many identical collapsed arrays.
Exact zero coefficients are omitted from sparse arithmetic dictionaries; no
nonzero coefficient is truncated. Multiplication by exact √2 sums two equal
Kraus channels; it is not division by an empirical output mass. The subsequent
IQFT retains all computed binary64 entries, including zeros and near-zeros.

The following IQFT applies every literal H/CX/CP gate in unrenormalized binary64.
Maximum full-clock probability discrepancies from the independent direct
Fourier/residue sum are 1.6653e−16, 4.9960e−16 and 8.8471e−16; arithmetic work
is exactly zero before the IQFT and remains zero. These are bounded source
checks, not binary-angle realization enclosures, general proofs or noisy
hardware simulations. The older adder packets, sources and failed endpoints
remain distinct. This composition has no reproduced full Lean proof.

## Reproduce and generate larger sizes

Use Python 3.12 and the supplied locked environment. From the extracted packet:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=code python -B -m pytest -q code/test_measured_modular_shor.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=code python -B code/generate_measured_modular_shor.py --output NEW_RESULTS
```

For generation alone, import build_order and qasm3 from
[the original integration module](../../assets/generated/shor/optimized-measured-modular/packet-v1/code/measured_modular_shor.py),
then write qasm3(build_order(35,2,12)). The output includes all dynamic
instructions; it is generation-only. Materialization is bounded to 64 wires
and 500,000 source events, with a conservative arithmetic preflight.
Independent simulation has separate six-clock-bit, 4,096-support and
25-million gate-state-work caps. The CPU guardian limits are recorded in the
[validation ledger](../../assets/generated/shor/optimized-measured-modular/packet-v1/VALIDATION.json).
No system packages or GPU jobs are needed for these endpoints.

## References

```{bibliography}
```
