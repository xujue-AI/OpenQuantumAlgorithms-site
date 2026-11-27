# Fibonacci factoring saved packet

This packet contains original MIT source and tests, exact package/dependency snapshots, and saved scientific outputs from a bounded CPU producer. It is an implementation of the inverse-paired Fibonacci schedule and exact support filtering, with slower schoolbook/ripple arithmetic and a paid Gaussian prefix table.

The manifest schema is `openquantum.regev_rv.packet.v1`. A trusted external handoff supplies the manifest SHA256, archive SHA256 and reader SHA256. Hashes in an untrusted downloaded packet are not their own trust anchor. The ZIP contains exactly the listed regular payloads and `manifest.json`; it contains no private papers, operational receipts, raw logs, SSH coordinates, credentials or Git state.

Verify the reader's SHA256 against the separately supplied value before executing it. Its filesystem admission uses POSIX no-follow directory descriptors, targeting Linux and macOS. Use the locked Python interpreter in isolated mode:

```bash
python -I -S -B code/scripts/verify_regev_rv_saved.py --packet . \
  --manifest-sha256 TRUSTED_MANIFEST_SHA256 \
  --archive-sha256 TRUSTED_ARCHIVE_SHA256
```

Supply `--archive /path/to/packet.zip` if the archive is stored separately. The reader has no anchor defaults. It verifies regular files, closed ZIP membership/hashes, streamed compressed QASM limits/opcodes/chronology digests, complete joint Born probabilities against an independent scalar DFT, rational filter combinations and modular/gcd certificates. This is a saved-byte reader, not a new quantum-source replay or a formal proof of a generator.

## Saved evidence

- `quantum-result.json`: one complete ideal 76-wire N35 source replay, 1,562,318 primitive events; all joint readout rows, q0 least significant; coordinate residual below 9.03e-17 and workspace-zero/norm within 2e-15 of one.
- `controllers.json`: three seeds, 14 complete 76-bit CPU categorical draws each, retained k10; all three return certified factors 5 and 7. Selected corrupted indices are retained, including [3,7] and [2,6,9]. Filter input contains no corruption labels, known factors or known orders. A scale64 comparison reprocesses identical readouts with zero additional draws.
- `full-source.qasm.gz` and `full-source.json`: complete reset/preparation/arithmetic/uncomputation/QFT/readout source, with 30,191,046 expanded bytes. Its primitive chronology digest agrees with the actual source replay.
- `n9-source.qasm.gz` and `n9-source.json`: 118 wires and 5,791,220 streamed primitives at N323; 113,939,098 expanded bytes. Source generation only; state/factor validation did not execute.
- `resources.json`: all 14 instruments provisioned per controller, 21,872,452 primitive events, 1,064 resets/readout bits; three cases retain 3,192 bits. Declared seven-T-Toffoli contribution and continuous rotation allocation are conditional, unrealized synthesis quantities. Physical qubits/time/distance/factories remain null.
- `recovery-matrix-diagnostic.json`: both explicit recovery matrix modes. The literal v5 display is a failed diagnostic on exact synthetic dual samples; the proof-consistent mode follows the scaled identity in Regev v3 and the v5 proof. These synthetic samples are not quantum-source input.

The theorem-admission flag is false. The tiny Gaussian/noise parameters do not establish the paper's asymptotic recovery guarantees; well-spread, finite asymptotic terms and short-relation assumptions remain unproved. No quantum hardware shots, native synthesis, QDK pricing, GPU job, real notebook kernel or reproduced formal kernel executed in this packet. The frozen surface-code baseline is unchanged.

## Reproduction and limits

The source snapshots reside in `code/src/openquantum/`; `code/src/openquantum/__init__.py` and arithmetic dependencies are exact package context, not replacements for a differently revised checkout. Use Python 3.12.14 and `code/requirements-lock.txt`: Qiskit 2.6.2 (Apache-2.0), NumPy 2.5.4 (BSD-3-Clause); original code is MIT (`code/LICENSE`). Other lock entries do not imply that their tools executed. Bibliographic exact versions and successor distinctions are in `references.bib`.

Keep the authenticated packet unchanged. For fresh saved outputs, use a new directory outside the packet whose parent already exists; suppress bytecode and pytest cache writes:

```bash
python -B code/scripts/generate_regev_rv.py --output /existing/parent/fresh-results
PYTHONPATH=code/src python -B -m pytest -p no:cacheprovider -c code/pyproject.toml \
  code/tests/test_regev_rv.py code/tests/test_regev_rv_arithmetic.py
# Separate larger source stream, without state simulation:
python -B code/scripts/generate_regev_rv.py --source-only \
  --output /existing/parent/fresh-stream
```

The two owned science suites passed 83 tests on current snapshots. Reader rejection tests have separate acceptance and do not renew science execution. The packet manifest identifies each actual byte snapshot. Source-export timing fields are observed classical generation wall times and need not be byte-identical in a new run.

The full constructor cap is two million primitives/128 wires; sparse support 8,192 and work 150 million gate-state applications are separate limits. Reference cardinality is at most 4,096 and preflight occurs before large construction/table conversion. Streaming caps are eight million events, 256 MiB expanded bytes and a 180-second soft deadline. Partial output/refusals must remain explicit. None of these caps ensures efficient execution for all requested parameters.

The separate prepared book notebook defaults to the tiny N5 source plus saved N35 results. It is outside this immutable science archive and has its own exact cell/identity profile and pending real-kernel gate. Complete physical mapping and canonical publication remain separate work.
