---
title: "Quantum-addressable memory for optimization"
description: "Explicit classical-bit reads and quantum-cell swaps, with loading, routing, uncomputation and bounded generator limits."
downloads:
  - file: ../../notebooks/current/optimization_qram.ipynb
    title: "Executed quantum-memory saved-reader notebook"
  - file: ../../notebooks/optimization_qram.ipynb
    title: "Retained original quantum-memory notebook"
---

## Motivation and task

A quantum algorithm may need to look up data while its address is in a
superposition. For example, an optimization routine can ask whether a field
value belongs to an acceptable set without first measuring which set or value
was selected. The memory interface must preserve that coherence, and its cost
includes the stored data and the circuit that reaches it.

Quantum random-access memory is an input-access model as well as a possible
hardware design. Two interfaces with similar names have different actions:
one reads a classical bit without changing the input; the other exchanges a
quantum memory cell with an interface qubit. The distinction matters for
loading, cleanup and resource accounting {cite:p}`frontier_dqi_rosmanis_2026`.

:::{warning} Bounded circuits generated; current public fixtures checked; full applications pending
This page describes original elementary-gate source for the two access
interfaces. Three small public circuits and their figures were materialized on
November 20, 2026. That generation performed no amplitude simulation or sampling.
A separate run passed all 36 CPU fixtures for the original frozen source.
On November 25, 2026, the same 36-method suite also passed against the exact
current public snapshot, including its authenticated adjacent-file loader;
the [dated verification record](../../assets/generated/optimization/qram-public-verification-20261125/REPORT.json)
binds the source and checker bytes. These fixtures cover their bounded
primitive and interface cases. They do not validate the larger F5
materialization, application-level OPI integration or general state delivery.
The fault-tolerant section has a separate conditional estimate for one
initialized classical-bit service. The current companion completed four saved-reader
code cells in a Python 3.12.14 kernel, authenticating source and circuit records
and displaying three component figures. This reader run retains the separate
circuit and application execution scopes.
:::

## Classical input and quantum workspace

Rosmanis's version-1 memory model distinguishes quantum access to classical
memory, QRAMC, from addressable quantum memory, QRAMQ. The address is binary
and the interface contains one qubit. For classical input
$i=(i_0,\ldots,i_{N-1})$, the read operation is

$$
R_C\lvert a,b\rangle\lvert i\rangle
 =\lvert a,b\mathbin\oplus i_a\rangle\lvert i\rangle,
\qquad 0\le a<N.
$$

The input is a fixed computational-basis string. The address and interface
can be coherent or entangled with other workspace. The net operation leaves
the classical bank and address unchanged. A multi-bit word requires an
explicit bit-address or multi-port construction; a one-bit service does not
provide a word read at the same cost.

For quantum memory cells $\ell_0,\ldots,\ell_{M-1}$, the other interface is

$$
R_Q\lvert a,b\rangle
       \lvert\ell_0,\ldots,\ell_a,\ldots,\ell_{M-1}\rangle
 =\lvert a,\ell_a\rangle
       \lvert\ell_0,\ldots,b,\ldots,\ell_{M-1}\rangle,
\qquad 0\le a<M.
$$

This is an addressed SWAP. It moves the selected state, including its
entanglement, and places the old interface state in that cell. It does not
copy an unknown quantum value. The standalone service needs $M$ memory
qubits, $\lceil\log_2M\rceil$ address qubits and one interface qubit.

The OPI/DQI algorithm uses a hybrid of these models: classical input through
QRAMC and initially zero quantum workspace through QRAMQ. Testing the swap
on an entangled memory register is useful primitive coverage; it does not
change that algorithm's input promise. These definitions and their valid
address domains are from Section 2.1 of `arXiv:2601.15171v1`
{cite:p}`frontier_dqi_rosmanis_2026`.

Both maps are involutions. For a classical membership phase, start the
interface in $\lvert0\rangle$, query, apply the phase to the interface, then
unquery it back to zero. For quantum workspace, the same
query–operation–unquery pattern applies a specified unitary interface operation
to the addressed cell. It does not erase an intervening measurement or an
arbitrary operation on other memory, and changing the address requires a
separate contract.

## Constructive access circuit

Our generator places every payload bit in a bank cell. For a payload of $B$
bits or qubits, set $k=\lceil\log_2B\rceil$ and $K=2^k$. The implementation
has $K$ bank cells, $k$ little-endian address qubits and one interface qubit.
The $K-B$ extra cells are an explicit padding extension.

For each address bit $a_j$, controlled swaps exchange all bank pairs whose
indices differ by $2^j$. The combined permutation sends index $r$ to
$r\oplus a$ and brings the selected cell to bank position zero. A central
CX from that cell to the interface implements the classical read; a central
SWAP implements quantum access. Reversing all bank permutations restores
every bank position. The query network depends on the bank size and address
wires, rather than the supplied table values.

Every SWAP expands into three CX gates. A Fredkin expands into two CXs and
one exact Toffoli; the Toffoli expands into two H, six CX, four T and three
T-dagger gates. The source therefore exposes only X, H, T, T-dagger and CX
unitary records. Initialization and readout appear as explicit reset and
measurement events. No addressed-memory, arithmetic or dense-matrix callback
substitutes for the gate sequence.

In Rosmanis's QRAMC model, ordinary gates act only on workspace and the read
is a primitive. This standard-circuit realization temporarily operates on
the bank while implementing the same net read. Its expanded gate count must
therefore be used when comparing ordinary circuits; it does not establish a
unit-cost physical memory.

The line-topology option replaces every remote CX at distance $d$ with
adjacent swaps that move its control to the target's neighbor, the CX, and
the reverse swaps. It uses $1+6(d-1)$ CXs and restores placement after each
remote operation. All these movements are charged. The export records a
serial event count and a wire-dependency schedule depth; disjoint bank pairs
do not automatically make an entire controlled stage depth one.

For a non-power-of-two payload, classical loading initializes padding to
zero, so a padded read leaves the interface unchanged. Quantum access swaps
with the actual padded cell and can store the old interface there. It is not
an invalid-address identity. The primary paper leaves unused binary labels
unspecified; this is the implementation's stated extension.

## Small circuit records

The two-cell example uses address wire 0, interface wire 1 and bank wires 2
and 3. The classical query contains 35 elementary unitary records; the
quantum query contains 37. They have the same data-independent bank routing
and different central operations. The figures display the complete bounded
record sequence generated from the public source snapshot. Its record/figure
manifest binds every displayed elementary gate, rather than a symbolic
memory-operation box.

```{figure} ../../assets/generated/optimization/qram-public-20261120/classical-query.svg
:alt: All elementary gates of the two-cell classical-bit query on one address, one interface and two bank wires.

All 35 generated elementary unitary records of the four-wire QRAMC example.
Its net contract is addressed XOR and bank preservation. This public
materialization is generation-only; it is separate from the original-source
CPU fixture result.
```

```{figure} ../../assets/generated/optimization/qram-public-20261120/quantum-query.svg
:alt: All elementary gates of the two-cell quantum-memory query, with the central addressed exchange decomposed into CX gates.

All 37 generated elementary unitary records of the four-wire QRAMQ example.
The selected bank cell and interface exchange states under its net contract.
This generation-only artifact is not a complete optimization algorithm or
hardware experiment.
```

For classical bits $(0,1)$ and basis address 1, the analytic read contract
returns bit 1. The complete initialized program resets all five wires, writes
the supplied payload, prepares the address, queries, CX-copies the classical
read bit to a distinct output, unqueries and measures that output. It contains
73 unitary records, five resets and one readout: 79 represented events. The
net contract returns the interface to zero before measurement and restores the
bank. This copy is
valid under the classical-input promise.

```{figure} ../../assets/generated/optimization/qram-public-20261120/classical-draw.svg
:alt: Complete two-cell classical read with explicit initialization, dynamic payload write, address preparation, query, output copy, unquery and measurement.

All 79 generated events of the five-wire initialized classical read for
payload $(0,1)$ and address 1: 73 unitary records, five resets and one readout.
The expected output follows from the XOR contract; this figure asserts no
observed output or new probability-replay result.
```

The [generation summary](../../assets/generated/optimization/qram-public-20261120/GENERATION-SUMMARY.json)
and [figure manifest](../../assets/generated/optimization/qram-public-20261120/FIGURE-MANIFEST.json)
bind the generated records, inputs, source snapshot and figures. The summary
explicitly records `GENERATION_ONLY`, with amplitude simulation, model
sampling, full optimization-controller execution and physical estimation all
absent. The three programs have widths 4, 4 and 5 and event totals 35, 37 and
79. Their public source manifest supplies the exact source identity.

## Loading, OPI membership and cleanup

The classical loader takes supplied 0/1 bits, resets all $K$ cells, and emits
X for each input one. Zero entries still occupy memory and require a write.
The delivery ledger includes $B$ input-entry reads and $B$ writes. A reload
repeats the resets and applicable Xs. Python validation, bit-processing cost
and elapsed loading time remain unmeasured; the entry ledger is not a CPU
benchmark.

Quantum workspace can be initialized to zero. To move externally supplied
quantum input into a separate known-zero bank, `quantum_transfer` emits one
SWAP per input qubit, or $3B$ logical CXs plus routing. Preparation of that
supplied state and the clean destination promise are additional input costs.
The routine does not reset unknown data or construct it from classical bytes.

For OPI, Appendix A.3 represents each set $S_r\subseteq\mathbb F_p$ by $p$
membership bits. A compact list must first be expanded into those bits. The
bounded adapter computes the zero-based address $rp+x$ reversibly, computes
a validity flag, performs a guarded read, and reverses the address operation.
The guard makes invalid row or field labels identity even when table cell
zero contains one. Address, flag and scratch must start zero; this promise
is preserved by uncomputation rather than enforced by resetting unknown
quantum data {cite:p}`frontier_dqi_rosmanis_2026`.

The four F5 lists $\{0,1\},\{2,4\},\{1,3\},\{0,2\}$ give a 20-bit table from
eight three-bit symbols. Its authored preprocessing ledger has 40 equality
comparisons, 20 OR reductions and 20 membership writes. Padding uses 32 bank
cells. The larger binary adapter is designed for 47 wires and 15,575 unitary
records per membership operation. **This F5 materialization and replay remain
unexecuted.** Its conservative line expansion would exceed the 100,000-record
source cap, so the generator is designed to refuse it. The tiny figure
materialization does not execute or validate this larger program.

The [existing OPI circuit](opi.md) accounts for compiled classical
multiplexing. Integrating these new memory operations would additionally need
the unary-to-binary row bridge, field preparation/Fourier operations,
syndrome arithmetic and reversible decoder, complete cleanup, repetitions
and answer readout. This membership adapter does not supply those steps.
Likewise, a bit service alone does not implement the amplitude data structure
assumed by [quantum ADMM](quantum-admm.md).

## Resource scaling and limits

Let $L=kK$. The elementary logical counts for one core query are emission
formulas for this bank-permutation design:

| Service | H | T | T-dagger | CX | Unitary records |
|---|---:|---:|---:|---:|---:|
| Classical XOR | $2L$ | $4L$ | $3L$ | $8L+1$ | $17L+1$ |
| Quantum SWAP | $2L$ | $4L$ | $3L$ | $8L+3$ | $17L+3$ |

Query plus inverse doubles H/CX and requires $7L$ T plus $7L$ T-dagger.
For a $W$-wire line, a conservative extra-record bound is
$6\max(W-2,0)$ times the logical CX count. The actual generated export must
retain its own routed counts. This construction scales as $O(K\log K)$
logical records; it is a different design from the paper's linear-gate
access alternatives. The nearly-linear OPI access-model result and the
paper's $O(p^2\,\mathrm{polylog}\,p)$ ordinary-circuit bound do not validate
our full loading/decoder pipeline {cite:p}`frontier_dqi_rosmanis_2026`.

A complete classical read with input popcount $h$ and basis-address popcount
$u$ uses $W=k+K+2$ wires, $34kK+3+h+u$ unitary records, $W$ resets and one
readout. Repeating it $R$ times multiplies every included quantum event and
delivery entry count by $R$. Here $R$ is a requested workload, not an
optimization-success certificate. A different reuse or coherent-address
preparation protocol needs its own cost and correctness contract.

| Capability | Implemented scope |
|---|---|
| Explicit bank materialization | Payload $B\le64$, total width $W\le128$, at most 100,000 expanded records per program; combined limits may reject an input below an individual ceiling |
| OPI membership materialization | $m\le16$, prime $p\le31$, $mp\le64$, plus the width/record limits; bounded equality-controlled address arithmetic |
| Count-only scaling API | Payload $B\le2^{20}$ and $R\le10^6$; no circuit or quantum state is allocated, and application-level operations are excluded |
| Independent tiny replay | At most 12 total wires, 4,096 amplitudes and 100,000 records; at most 32 million primitive-amplitude visits per replay and a monotone 160-million suite reservation |

The source preflights the conservative topology bound before allocation and
rejects unsupported sizes. Limits can be tightened, not relaxed. Circuit
materialization and count-only formulas are separate capabilities from
simulation. The replay counters exclude reference construction, Python
object overhead and total host CPU work; they are not measured wall-time or
RSS limits.

The source alphabet needs no arbitrary-angle synthesis, but physical T
factories, faults, code distance, reset/readout duration, hardware routing and
data delivery require an architecture model. The original access packet
contains no physical price; the matched conditional example below supplies
a model estimate. No co-design improvement is claimed. Any future comparison
must hold the problem, accuracy, success target and physical assumptions fixed
against the surface-code baseline.

```{include} ../../fragments/resources/quantum-memory.md
```

```{include} ../../fragments/resources/20261125/qramq-supplied-input-resources.md
```

## Independent verification and downloads
The original frozen implementation's 36-method standard-library suite passed
on November 20, 2026 with external exit zero. It interprets only elementary records
and compares full complex amplitudes with direct XOR/SWAP/address maps. It
retains every nonzero residue, uses an absolute tolerance and fits no global
phase. Coverage includes basis/coherent addresses, entangled quantum transfer,
restored line routing, dynamic tables, padding, initialized readout and
nonempty clean-scratch components. Mutation fixtures omit bank unpermutation,
replace a SWAP with a copy and add an unwanted phase. The recorded suite wall
time was 0.774510708 seconds and its reported peak resident set was 52,527,104
bytes. These are CPU fixture-process measurements, not quantum runtime or a
hard continuous RAM certificate. The result's exact source/test scope is
reported in the [fixture-scope record](../../assets/generated/optimization/qram-public-20261120/CHECKSCOPE.json).

This bounded fixture receipt covers those named primitive and checker cases
only. It does not establish a full F5 query pipeline,
efficient general arithmetic, a scalable decoder, an optimization-quality
guarantee, a uniform operator-norm/formal proof or a physical memory result.
It also supplies no quantum-ADMM controller result. The exact public
`2026-11-20.public1` snapshot was subsequently checked on November 25, 2026:
all 36 fixtures passed in a CPython 3.12.14 process using `-I -S -B`, with
the producer authenticated next to the checker before execution. The source
and checker remained unchanged. The suite reported 0.770 seconds, and the
external process completed in 0.859300833 seconds within a 30-second cap.
These are CPU fixture times; no new peak-RSS measurement was taken. The
[current-public verification summary](../../assets/generated/optimization/qram-public-verification-20261125/REPORT.json)
and [verbose fixture log](../../assets/generated/optimization/qram-public-verification-20261125/fixture-stderr.txt)
preserve that result separately from the earlier original-source receipt.
This run does not independently replay the three generated figure instances
or extend the fixture domain. Notebook execution requires its own matching
byte/source evidence.

The implementation, checker and exposition are original MIT project work.
The generator and independent checker use CPython 3.12.14 standard-library
modules; no external scientific implementation is adopted. Python uses PSF
License Version 2 with its historical notices {cite:p}`opt_cpython31214`.
The code-only public source version is `2026-11-20.public1`; runtime binaries
and third-party packages are not bundled. The software lock, license notices
and [source manifest](../../assets/generated/optimization/qram-public-20261120/source/SOURCE-MANIFEST.json)
accompany the downloadable snapshot.

- [Complete source bundle](../../assets/generated/optimization/qram-public-20261120/qram-public-source.zip)
- [Source API](../../assets/generated/optimization/qram-public-20261120/source/qram_source.py)
- [Independent checker and fixtures](../../assets/generated/optimization/qram-public-20261120/source/check_qram_source.py)
- [Current public fixture verification and reproduction](../../assets/generated/optimization/qram-public-verification-20261125/README.md)
- [MIT license](../../assets/generated/optimization/qram-public-20261120/source/LICENSE.txt)
- [Python license notices](../../assets/generated/optimization/qram-public-20261120/source/PYTHON-LICENSE.txt)
- [Environment lock](../../assets/generated/optimization/qram-public-20261120/source/requirements-lock.txt)
- [Exact-version references](../../assets/generated/optimization/qram-public-20261120/source/refs.bib)
- [Executed saved-reader companion](../../notebooks/current/optimization_qram.ipynb), with four completed code cells
- [Retained original source notebook](../../notebooks/optimization_qram.ipynb)
- [Notebook execution profile](../../reproducibility/release-notebook-profiles.json)

`build_query`, `basis_load`, `inverse`, `complete_classical_draw`,
`build_opi_membership` and `model_counts` expose the separate construction
contracts described above. Reading saved records or a generation manifest
does not invoke a quantum simulator or validate a new input. New generated
instances remain generation-only until their own independent checks complete.

## References

```{bibliography}
```

The circuit drawings use portable inline SVG styling; the equivalent reset label is `|0>`. The [presentation record](../../assets/generated/optimization/qram-public-20261120/PRESENTATION.json) records the formatting-only projection. Every gate record and generated count remains unchanged.
