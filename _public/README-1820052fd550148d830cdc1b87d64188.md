# Existing unpurified QDP: retained-state output

This companion reuses the actual existing
quantum_dynamic_programming.build_circuit(config, measure=False) API. It does
not introduce or rewrite a generic quantum algorithm. The named input is one
qubit, two levels, eight copies per memory call, one call per level, root
state zero, known rotation 2/5 and negative memory duration 1/5.

The unmeasured source has 815 operations and its primitive lowering has 3,415
operations on four source wires. Output wire 0 remains unmeasured; wires 1, 2, 3
are garbage/scratch. The full source includes 81 literal root preparations,
80 consumed instructions and 245 resets. The current actual tapes equal the
retained measured-mode tapes except for the omitted terminal data measure
and classical bit. Both full completion DAG depths remain 2,270: final
instruction reset overlaps the old data measure. Removing a readout does
not establish a physical timing or co-design gain.

RetainedLegacyState owns the full four-wire CPU density backend after source
completion and exposes the actual output-qubit handle. A later unitary on
wire 0 acts on that same full backend. The new two-H continuation check uses
no second preparation or reduced-density initializer. Density arrays are
diagnostics; none becomes a quantum input.

For the ideal exact preparation/rotation model, the finite-copy half-trace
error bound is 1443/40000 at the intended ideal two-level QDP state. This is
the inherited-error recurrence for the unpurified source, not a purity or
single-bit condition and not general Theorem 12. The new independent finite
and ideal matrix recurrences check the actual output numerically. Matching
one bit distribution or X expectation cannot replace that state check.

The report prices no physical resources. physical-input.json binds exact
wire IDs, every primitive/reset, first/last touches, full scalar phase and
complete delivery point. It requests one retained output and no observable
shots. It does not inherit 512 illustrative readouts or the 38,009 trials
in the earlier v5 bit-probability pricing. Arbitrary-angle synthesis, source
rounding, logical/physical faults, factories, idle/reset/controller/routing
latencies and external state transport require a new frozen-model intake.
The remaining ideal-state error margin is 557/40000; those additional terms
must be allocated before an end-to-end accuracy claim.

The post-delivery hold of one logical cycle is an explicit model input,
not measured timing. All allocated wires remain provisioned through full
source completion unless a separate mapper proves shorter lifetimes. The
two H gates are a live-state continuation check and are not included in
the delivered-source resource counts.

Use the existing locked Python 3.12.14 environment and complete project/code
root, which contains the existing algorithm and retained phase-export
snapshot. No shared dependency file is copied or changed by this companion.

    python -I -B generate_legacy_state_output.py --source-root PROJECT_CODE_ROOT --output FRESH_DIRECTORY
    LEGACY_STATE_OUTPUT_REPORT=FRESH_DIRECTORY python -I -B test_legacy_state_output_report.py

The report includes source/primitive QASM and words, a state/garbage/live
continuation check, the physical-model input contract, measured-role
comparison and a manifest. CONTEXT-private.json records exact runtime and
source identity; exclude it and raw command logs from public downloads.

Current report-v3 completed one new unmeasured source/lowering/full-state
execution and two live H operations. Ten new controls passed, including
source-loader FIFO/size/digest refusal and cumulative continuation caps.
Earlier v1/v2 candidates and their actual code bytes are retained. No
existing whole producer, saved reader, old core suite, real kernel, native
phase synthesizer, QDK/physical estimator, GPU or publication run occurred.

Original handbook source is MIT work. The exact reused algorithm module
SHA is 34664db3bb3a206fbe2a74931679c9e746d927592b4a5b7c8b53c2fa593fa14f;
the retained phase-export helper SHA is
2c82a55b1053bfac9ca89c03724b3a1f9cebe04d4d540e6c6d8d0e72fb37343a.
Qiskit 2.6.2, NumPy 2.5.4 and SciPy 1.18.1 from the locked environment supply
the imported runtime. The new matrix reference uses NumPy and standard math;
SciPy is imported through the existing algorithm. SOFTWARE-CREDIT.json records
the upstream license metadata, including NumPy's bundled-license expression.
See the
existing QDP chapter and references/quantum-dynamic-programming.bib for
the primary Son–Gluza–Takagi–Ng method and exact package citations.

General convergence, formal proof, native/physical mapping, current notebook
kernel execution and verified publication remain separate open work.
