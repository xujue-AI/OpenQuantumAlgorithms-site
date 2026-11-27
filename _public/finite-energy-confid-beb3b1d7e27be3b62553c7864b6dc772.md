# Reproduce the finite CDF and QMEGS confidence checks

These standard-library Python 3.12 implementations add separately scoped
finite logical confidence contracts. They preserve the original numerical
profiles and their source, sampling, synthesis and physical limitations.

For CDF, the original one-spin H=I/8+Z+X/4 problem uses 8,683 samples per
batch, 73 batches and 31 possible query nodes. The interval procedure gives
energy radius 11/32 and logical wrong-or-abort bound below 0.1. Full replay
requires the original complete spectral-CDF input directory; the new packet's
fixtures support the nine small tests, not the 633,859-pair replay.

```bash
python -I -S -B scripts/generate_spectral_cdf_finite_confidence.py \
  --input assets/generated/spectral-cdf --output /tmp/cdf-finite-new
```

For QMEGS, the new one-spin N=2048 profile has two output energies, radius
0.3 and simultaneous logical failure below 0.033. The packet includes its
captured reference and finite source/result files.

```bash
python -I -S -B scripts/generate_qmegs_finite_confidence.py /tmp/qmegs-finite-new
pytest tests/test_spectral_cdf_finite_confidence.py tests/test_qmegs_finite_confidence.py
```

Use a new output directory each time. The CLI wrappers execute hash-bound raw
source in the preserved packet context and disable bytecode writes. The test
wrappers collect the original nine/eight tests without changing their bodies.

The contracts assume ideal independent Born outcomes and the stated ideal
fair-bit or Gaussian input law. They do not certify historical PCG or software
Gaussian/cutoff laws, old NumPy recovery, floating backends, native synthesis,
hardware faults, a current Jupyter kernel, physical size scaling or publication.
QMEGS's zero-tail fixture is a finite separate argument, not an instantiation
of a positive-tail theorem. Source generation and resource estimates for larger
systems remain those of the original chapters under their stated assumptions.
