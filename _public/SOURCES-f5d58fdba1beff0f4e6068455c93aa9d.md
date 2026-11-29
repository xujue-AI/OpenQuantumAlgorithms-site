# Primary sources and implementation registry

Updated November 27, 2026. This registry records the organizing textbook reference, actively used software dependencies, licenses, and external formal/co-design references across the handbook. Pins below reflect the project's locked Python 3.12.14 environment (`requirements-lock.txt`).

## Organizing textbook and core algorithm references

- **Dalzell et al., *Quantum Algorithms: A Survey of Applications and End-to-end Complexities***, Cambridge University Press (2025), DOI [10.1017/9781009639651](https://doi.org/10.1017/9781009639651). Guides the handbook's three-part organization (Primitives, Applications, Fault-Tolerant Architecture & End-to-End Resources). All explanations, circuits, and figures on this site are original; primary algorithm papers are cited directly in each chapter's bibliography.

## Active software registry

| Software | Version (locked) | License | Role in this handbook |
|---|---|---|---|
| **Jupyter Book 2 / MyST** | `jupyter-book 2.1.7` | BSD-3-Clause / MIT | Static documentation engine, equation rendering (KaTeX), BibTeX citations, notebook embedding, and downloadable exports. |
| **Qiskit** | `2.6.2` | Apache-2.0 | Explicit elementary-gate circuit construction, logical-basis transpilation (`qubits_initially_zero=False`), OpenQASM 3 export, and bounded CPU `Statevector` checks across all algorithm families. |
| **Microsoft QDK (`qdk[qre]`)** | `1.34.0` | MIT | Local rotated surface-code and magic-state factory physical resource estimator (`qdk.qre`), used for the frozen Grover baseline and matched application/co-design estimates. |
| **NumPy / SciPy / SymPy** | `2.5.4` / `1.18.1` / `1.14.0` | BSD-3-Clause | Independent exact matrix exponentials, dense linear solves, eigensolvers, exact rational/symbolic checks, and classical baselines. |
| **Matplotlib / Pandas** | `3.11.2` / `3.1.1` | PSF-based / BSD-3-Clause | Original publication-grade SVG circuit/scaling/Pareto figures and structured resource tables. |
| **rsgridsynth** | `0.2.2` | MIT | Concrete Ross–Selinger Clifford+T single-qubit rotation synthesis used by serialized instrument resource studies. |
| **Lean 4** | `v4.34.0-rc2` | Apache-2.0 | Reproducible classical finite reference proofs (`C4Reference.lean`, finite 2-bit ripple-adder reference); scope explicitly distinguished from quantum circuit and compiler verification. |
| **Quaspy (algorithm reference)** | `1.0.0a1` (reference only) | MIT | Inspected upstream reference for Ekerå order-recovery postprocessing; re-implemented in original standard-library integer Python with upstream license retained. |

## Evaluated & optional external frameworks

| Software | License | Scope & evaluation status |
|---|---|---|
| **Qualtran** | Apache-2.0 | Candidate compositional symbolic logical-resource backend for instances beyond full circuit materialization; not installed in the core environment. |
| **PennyLane / Cirq / OpenFermion** | Apache-2.0 | Cited tutorial and reference ecosystems; our fermion-to-qubit mappings (Jordan–Wigner, Bravyi–Kitaev), QSVT, and QAOA/VQE circuits are original Qiskit/NumPy implementations. |
| **Stim / Sinter / PyMatching** | Apache-2.0 | Candidate circuit-level stabilizer/decoder sampling tools for future QEC memory experiments; distinct from end-to-end algorithm estimation. |
| **SQIR / VOQC (Coq/Rocq) & QEDIA (Lean 4)** | MIT / research | Cited external quantum formalization projects; not claimed as machine-checked proofs of this repository's Python generators. |

## Attribution and provenance rules

Every algorithm chapter cites its primary paper(s), identifies its exact input/output contract, constructs explicit elementary gates without opaque matrix/oracle shortcuts, checks a small deterministic instance against an independent classical or analytic answer, and explicitly discloses every synthesis, preparation, reset, readout, or classical postprocessing exclusion in its resource ledger.
