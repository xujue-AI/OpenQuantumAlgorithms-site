# Bounded original Regev sampler and recovery

Use the main public code package and its locked Python3.12 environment, then
run `python scripts/generate_regev_factoring.py --output-dir FRESH_DIRECTORY`.
The actual quantum source uses this project's MIT ripple arithmetic; Qiskit
is Apache-2.0, NumPy BSD-3-Clause, and Matplotlib PSF-compatible.

`full-trial.qasm` contains all Gaussian loading, modular arithmetic,
workspace initialization, positive Fourier transforms and terminal readouts.
`clifford-rotation-trial.qasm` also expands fixed Toffolis/SWAPs/controlled
phases; its continuous P/RY/RZ angles remain unsynthesized.

The primary algorithm reference is Oded Regev, *An Efficient Quantum
Factoring Algorithm*, JACM2025, DOI10.1145/3708471, arXiv2308.06572v3.
The implemented slower modular-power oracle must not inherit the paper's
faster repeated-square/product-tree cost. LLL and modular certificates run;
the conjecture and the full noisy-recovery theorem regime are not proved.

Larger scaling rows materialize source gates only; they have no dense quantum
simulation or factor-success observation. Bound refusals are retained in
scaling.json. The default run claims no surface-code physical result, actual
hardware shots or full formal verification. An explicitly admitted --estimate
job saves a separate physical-resources.json with exact compilation/model
scope or a retained cap failure; the default generator does not implicitly
revalidate that optional record. All provisioned failed batches and full
sample resets/readouts remain in the resource ledger.
