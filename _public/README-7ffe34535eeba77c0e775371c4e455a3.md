# Normalized accepted-output stochastic QSP

Original MIT implementation of the finite Martyn--Rall ensemble
(npj Quantum Information11,47,2025; DOI10.1038/s41534-025-01003-2).
No authors' code or phases are copied. The exact infinite target is
F(x)=(3/2-x^2)/(9-8*x^2). Nine actual circuits at degrees12..28 use
d28/cut10; the matched deterministic truncation has degree20.

The output is normalized Z0 after mixing UNNORMALIZED success maps.
All failed preparations/access/readouts are charged by the full attempt cap.
The unconditional score in the older stochastic-QSP packet is a different
contract. No quantum shots are sampled by this producer.

Reproduce repository or flat source download in a fresh directory:

    python generate_simulation_stochastic_qsp_normalized.py --output-dir fresh-run

Generation without any dense simulator or plotting:

    python generate_simulation_stochastic_qsp_normalized.py --output-dir large-run --sizes 32 --generate-only

Physical compilation, only from the repository with its retained factory data:

    python scripts/generate_simulation_stochastic_qsp_normalized.py --output-dir physical-run --sizes 1 --physical

The six source-scaling widths1,2,4,8,16,32 are generation evidence. Only1/2
data wires have independent matrix/circuit/reset/readout checks. Actual source
control realization and full synthesis interval certificates are prerequisites;
numerical checks and guarded native compilation do not supply such proofs.
Physical rows are conditional restricted-catalog scenarios, not hardware
performance, the unchanged Grover/PSSPC baseline or a fault-tolerant advantage.
Locked Python3.12; Qiskit Apache-2.0, NumPy/SciPy BSD-3-Clause, Matplotlib
PSF-compatible. Exact source bytes, phases, QASMs and environment are attached.
