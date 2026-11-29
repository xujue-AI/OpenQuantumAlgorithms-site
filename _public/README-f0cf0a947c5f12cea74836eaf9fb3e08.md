# DQI compiled-resource replay and phase supplement

All original generation, physical, source and word bytes are preserved under `retained/`. The two new `*-compiled-with-phase.qasm` downloads carry the exact scalar phase via standard zero-wire `gphase`. The shared exporter rejects hidden/custom definitions; these streams are literal Clifford+T instruments. No optional QASM3-importer roundtrip is claimed.

The no-native replay authenticates the original word records, re-lowers the bound source, checks each 2x2 word and its full phase, and reconstructs substitutions/events/counts/guards. It does not rerun the large ideal state simulation, refit synthesis, query QDK, or establish a formal certificate.

The 22-wire row uses the retained fixed-instance ideal optimum probability 81/256 and 13 complete draws, plus separate .005 physical and .005 factory budgets. The 31-wire row supplies a workload only; its output quality and run-wide algorithm confidence remain unvalidated. Both include an explicit fixed Boolean score/equality/first-witness network under the declared controller-slot scenario. Physical candidates are restricted to the supplied catalog in the separate serialized instrument model.

From `code/`, verify with the locked Python environment and `PYTHONPATH=src`:

```sh
python scripts/verify_scalable_instrument_saved.py ../retained/dqi22/saved-compilation.json --sha256 6b3f453181cf40b9eb06176b9a157529a75029d91ad5a0f16c95dc87552152b5
python scripts/verify_scalable_instrument_saved.py ../retained/dqi31/saved-compilation.json --sha256 ad26a5b2752570881b2237af1d9081aec9a741834d7f4b36d04164552340ab56
```

The source and replay tests are included. The current producer uses the phase-safe exporter for future compilations; the old authoring snapshots under `retained/code/` preserve the earlier exporter behavior.
