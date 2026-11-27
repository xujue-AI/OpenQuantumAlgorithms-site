# Approximate Fourier arithmetic

Original MIT circuit code uses pinned Qiskit (Apache-2.0), NumPy (BSD-3-Clause) and Matplotlib (PSF license). See study.json for exact versions, source/lock hashes, source commit and source dirtiness.

The four small N15/t4 examples include explicit all-wire resets, preparation, real modular additions/multiplications and inverse work, and phase readout. Their numerical probabilities retain all auxiliary outcomes. The controlled addition figure is a separate modulo-16 primitive. Every complete lowered trial is available as QASM. Its recorded global phase makes the export a measured-trial artifact, not a new phase-preserving controlled oracle.

The six size rows use N15, N21 and N35 with t=2n. They are actual source materializations, not full-state simulations or physical estimates. The strict whole-batch 0.005 omission budget is divided across a prior cap of 64 complete trials. It retains all phases at these small widths. Conditional repetition counts use the full omission/parameter bound and an explicitly uncertified 1e-10 reference-probability numerical allowance. Coarse gate reductions have no matched physical-accuracy claim. Initialization/reset faults, controller latency, routing, factories, synthesis and classical latency need a separate complete instrument model.

Reproduce from the full code archive and locked Python 3.12 environment:

```sh
python scripts/generate_shor_approximate.py --output-dir artifacts/shor-approximate-fresh
pytest -q tests/test_shor_approximate.py
```

Use a new/empty output directory. --no-sim and --no-scaling separately disable the bounded simulations and size materializations; disabled checks remain marked not_run.
