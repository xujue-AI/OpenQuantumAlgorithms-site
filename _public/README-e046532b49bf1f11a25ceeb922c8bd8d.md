# Phase-corrected inverse GQSP saved replay

Four compiled QASM downloads preserve the complete global phase. Every original packet byte, native word and calibration remains unchanged. The independently pinned original report is replayed for all nine physical rows: exact source/routing, actual one-wire words and phases, full substitution signatures/events/guard estimates, bounded small full unitaries, and the same count-only surface-code/factory model. No phase solve, native synthesis or QDK search runs.

The original producer snapshot records the historical generation code; current verifier/exporter snapshots describe this deterministic correction. Missing or changed scientific source/calibration files are refused. The mapped physical model and all source/canonical-angle certificate caveats remain conditional.

The independent review also multiplied the accepted circuit's 4,828 retained literal unitary gates. Restoring its recorded phase gives operator error about 7.915e-7; omitting that phase gives error about 1.826. The original numerical estimate, conditional resource assumptions and every native word are preserved.

From the extracted public source package root, with the locked Python 3.12 environment:

```sh
python scripts/verify_simulation_gqsp_inverse_physical_saved.py \
  --logical-manifest-sha256 b43335588215fe4d0dbaf1001d0b382f36152f4e79e8bc51da873e57de2ee202 \
  --study-sha256 e4606f44508c35eb0c949eb0343d74780985b4e95cfee94fb1bcfc325e734205 \
  --physical-manifest-sha256 faced20e093eca318373b764f4f2d3d0ee8090b34d2b8e74b5399375bd0bbf37 \
  --report-sha256 b28d51cac988ca4373118f8f9aff08f9fb98662164e733017be895ebe12b3c56
```

All four pins identify independently retained original files; they are not computed from the files being verified. Add `--companion-dir assets/generated/simulation/gqsp-phase-generation-physical-verified --companion-manifest-sha256 <independent companion manifest pin>` to compare the corrected downloads and deterministic technical report too. The companion manifest binds this review receipt separately from its technical report, avoiding a hash cycle.
