# H₂ source-bound surface-code resource artifacts

These artifacts supplement the immutable [H₂ source packet](../simulation/qubitization-h2-energy-20261120/primary/cases/h2-b10-r45/). The [current reading chapter](../../../algorithms/simulation/qubitization-h2-energy-current.md) explains the algorithm, native words, physical model and scaling together.

The quantum output is ten-bit qubitized ground-energy estimation with 45 fresh Hartree–Fock trials, all 810 final wire bits retained, absolute source energy error at most 0.02 Ha and total conditional failure at most 0.01. This packet is bound to the authenticated fixed H₂ workload and its certificate. `--case-dir` relocates that fixed case; it does not attach its confidence to arbitrary Hamiltonians or reordered gate streams.

The baseline uses the original frozen physical parameters and a separately declared error allocation. A single factory, restored line routing and reserved retries make its times serialized worst-case quantum protocol costs. Factory geometry, encoded injection, internal QEC/factory decoding and the stated stochastic error model remain explicit conditional assumptions. The classical-recovery allowance is an assumption, with synthetic recovery CPU timing separately observed. No GPU/hardware run, quantum shot, optimized architecture or hardware advantage is claimed.

Reproduction from the repository root:

```sh
python scripts/generate_h2_resources.py
python scripts/generate_h2_resources.py --verify-saved
python -m pytest tests/test_h2_surface_resources.py -q
```

Default generation replays the saved nineteen native words and checks all 24 odd code distances 3…49. `--compile-words` instead performs at most 64 bounded native single-qubit compilations, followed by independent interval checks. Neither path flattens the 531,441,450-operation source program. The interval certificate works from exact stored angles and compiler scalars; it never fits away a phase.

Optional independent syntax/recount validation uses a separate parser environment:

```sh
python -m venv .cache/h2-qasm-parser
.cache/h2-qasm-parser/bin/python -m pip install 'openqasm3[parser]==1.0.2' 'antlr4-python3-runtime==4.13.2'
.cache/h2-qasm-parser/bin/python scripts/verify_h2_native_qasm.py
```

This validates compressed OpenQASM syntax, exactly recounts repeated gate definitions including adjoints, checks the complete analytic scalar and enumerates all 810 unique classical destinations. It does not execute the large circuit or use a reset-dropping estimator importer.

Files:

- `native-compilation/`: original bounded compiler source/input catalogue, emitted words and actual process receipt/streams. Its successful execution took 1.117427666 seconds; its CPU/wall caps were 150/180 seconds.
- `native-words.json`, `compiled-ledger.json`: actual words, all 40 signed P/RY/RZ interval certificates, exact operation counts, operand-dependent physical macros and known scalar.
- `native-workload.qasm`: phase-retaining repeated-body circuit, with all trial readout records retained. Source CX operands remain original; their restored line routing is explicitly priced in the ledger.
- `distillation-patterns.json`: all 32,768 fifteen-input independent-Z-error patterns, grouped by acceptance and logical-error weight.
- `physical-points.json`, `.csv`, `summary-table.md`, `qubit-time-frontier.svg`: 69 applicable factory/physical points; 48 feasible points executed through native QDK direct macro Trace. Table failure bounds are rounded outward.
- `report.json`: exact input/source pins, frozen profile, failure allocation, installed software/backend hashes and separately timed synthetic classical recovery.
- `generation/`: current successful generation receipt and output streams, under a 240-second CPU cap and 300-second wall cap.
- `qasm-parser-receipt.json`: actual OpenQASM parser/recount result and parser/runtime source identities.
- `tests-result.json` and test streams: 44 focused tests passed, covering phase/adjoints, exact source routing/counts, factory conditioning, raw preparation, retry/controller macros, readout retention and immutable source admission.
- `source-circuit.svg`, `source-circuit.json`: grouped actual-source trial diagram and its source binding. The diagram is a readable circuit view, not an oracle substituted into execution.
- `history-equal-allocation-proposal.py`: byte-exact earlier arithmetic-only producer (SHA256 `3669de5b7abdb62b79b0c49011a01dec4638f2154c8a06639e7b644cc415aafe`). Its equal-0.001 allocation refusal is historical; it does not prove every 0.01 allocation impossible.
- `references.bib`: primary synthesis, fault-tolerant estimation, distillation/layout and implementation references.
- `manifest.json`: SHA256 and byte pins for every retained artifact; reseal this manifest after adding fresh execution receipts or diagrams.

Executed dependency versions: Python 3.12.14, Qiskit 2.6.2 (Apache-2.0), QDK 1.34.0 (MIT), with installed source/native-backend file hashes in `report.json`. The current executable SHA256 is `fd6a9a25baeac2f807628268048be5473a498e781ab7a45941fdf35c8050f365`. No QDK source commit is asserted as installed-wheel provenance. Current catalogue generation took 6.796637750 seconds; synthetic 45-record recovery took 0.076559458 seconds and performed 990 comparisons/shifts without dropping a record.

The implementation and generators are original MIT project code. Open-source packages are credited above; the primary paper identities were checked against their arXiv records. Integer interval arithmetic and exact postselection-pattern enumeration are executable certificates, not Lean/Rocq mechanized proofs.
