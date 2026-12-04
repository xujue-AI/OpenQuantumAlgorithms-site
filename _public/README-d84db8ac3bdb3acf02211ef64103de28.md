# QADMM full controller, November 23, 2026

The final finite condition-four K8 attempt committed **8/8** updates. Full controller flag: **True**; raw full-case target flag: **True**. Independent numerical replay has its separate authenticated report. All archived circuit copies include preparation, failed herald outcomes, resets and readout. Actual device shots are zero.

- [Raw result, every iterate and separate classical comparator](RESULT.json)
- [Classical SDP certificate and exact/quartic comparators](CLASSICAL-COMPARISON.json), [raw-preserving recovery bridge](RECOVERED-OUTPUT.json)
- [Final full-source circuit capture](capture/packet.zip), [manifest](capture/manifest.json), [run receipt](capture/RUN-RECEIPT.json)
- [Independent replay](INDEPENDENT-REPLAY.json)
- [Real-kernel companion execution](NOTEBOOK-EXECUTION.json)
- [Conditional space/time and actual CPU analysis](RESOURCE-ANALYSIS.md), [machine-readable accounting](RESOURCE-ANALYSIS.json)
- [Runnable source package](qadmm-full-source.zip), [source guide](source/README.md), [source pins](source/SOURCE-MANIFEST.json)
- [Complete source, saved evidence and executable companion bundle](qadmm-full-companion.zip)
- [Original 900-second failed attempt](failures/original-900s/RUN-RECEIPT.json), [template-reuse 900-second failed attempt](failures/template-reuse-900s/RUN-RECEIPT.json)
- [Original current-code prefix replay](checks/original-prefix-verification-attempt3-current.json)
- [Complete n4 construction and bounded norm law](n4-construction/RESULT.json), [actual terminal recount](n4-construction/ACTUAL-TERMINAL-AND-RECOUNT.json)
- [Actual inverse excerpt](circuits/k00-y-norm.svg), [full inverse transcript](circuits/k00-y-norm.qasm)
- [Actual quartic slack-entry excerpt](circuits/k00-s-entry-0-1.svg), [complete transcript](circuits/k00-s-entry-0-1.qasm)
- [Actual independent complementary-entry excerpt](circuits/k00-x-entry-1-0.svg), [complete transcript](circuits/k00-x-entry-1-0.qasm)

Run from the repository using CPython3.12.14, NumPy2.5.4 and Qiskit2.6.2:

```sh
python -I -B scripts/generate_qadmm_full.py --output my-new-k8 --wall-seconds 1800
python -I -B src/openquantum/optimization_qadmm_verify.py --capture my-new-k8 --manifest-sha256 MANIFEST_SHA --archive-sha256 ARCHIVE_SHA --require-full --wall-seconds 600 --report replay.json
```

The run receipt prints the exact two hashes for a new run. This saved capture has manifest `a7094532496896bb761e56153cc473b038762821745a591ae3228794c6f500fb` and archive `5baa34a2e6b20668814ca76d6b916089c2eb08bbdde994aad8f29f6d4f8d01a8`. Generation-only mode `--mode generate --dimension 4 --wall-seconds 600` emits complete coherent instruments without simulation. The adaptive API accepts a supplied sampler under independent wire, operation and time caps; a callback is not assumed to provide physical or numerical accuracy without evidence.

The 1800-second operational cap differs from the two earlier 900-second caps. The problem, eight updates, quartic maps, N, seed and readout contract are preserved. Stronger cache validation preserves exact literal gate order and global phase, fingerprints every actual controlled body, uses expected-only canonical memoization, returns independent copies and restores patched functions under ownership lock. It claims zero quantum-gate/trial reduction.

Public sidecars replace machine home paths by symbolic labels; [projection hashes](PUBLIC-PROJECTIONS.json) retain the original private-file identities and the displayed-file hashes. The exact original900s packet is retained in the workspace and represented publicly by scrubbed failure metrics and [historical scope](failures/original-900s/HISTORICAL-SCOPE.json). Its old numerical replay remains tied to the original private archive hashes. The full current capture and template-reuse packet are unchanged downloads.

[SQIR/VOQC](https://github.com/inQWIRE/SQIR) is an available formal ecosystem. No mechanized QADMM proof or hardware/synthesis result is included. Rational feasibility recovery is classical postprocessing and keeps raw output/flags intact.
