# Complete retained-target Hamiltonian phase estimation

This packet implements the full **six phase bits, 41 retained rounds, two
independently prepared groups** energy-output task for two fixed Hamiltonians.
It includes explicit quantum source, a scalable Pauli/preparation generator,
bounded classical references, exact arithmetic certificates and proposed
surface-code accounting. The bounded studies preserve all 5,166 controlled
base calls and 492 readouts in quantum resource counts.

The H₂ construction uses the full four-wire Jordan–Wigner Hamiltonian,
including the stored nuclear contribution. Reset followed by X on data wires
0 and 2 prepares Hartree–Fock basis integer 5. It uses an actual controlled
33-step symmetric Pauli product formula. The second model is
`H = -Z0-Z1+X0X1/4`, reset input `|00⟩`, and the original complete 39-gate
controlled evolution. Neither source contains a dense evolution gate, a
loaded eigenvector or a free long-time controlled power.

Take each group's median phase word and the minimum decoded energy. This is
phase MIN for H₂ and phase MAX for the two-spin model. Targets remain coherent
between rounds and are reset independently between groups. The output is an
energy value; the selected first-group state is destroyed by the next reset.

## Included evidence

`reports/h2-r33` and `reports/two-spin-exact` contain the complete macro QASM,
exact source ledger, saved full transcripts, all 64 possible output-word
probabilities, and actual-source matrices. The classical study evaluates the
82 retained rounds through cached primitive-definition matrices and Kraus
maps; it does not execute the full literal stream or enumerate every raw
record. A fresh-target-every-round negative is saved separately. Matrix
residual tolerances are numerical checks, not failure-probability proofs.

The main source costs are 46,730,172 primitive operations for H₂ and 210,334
for the two-spin case. Their computed nominal failure masses are about
`1.5479e-4` and `1.4908e-5`. Their conditional source-error bounds are about
`0.07637365` and `3.197918e-5`. Hardware synthesis, physical faults,
initialization/readout, controller transfer and factory availability require
separate joined certificates before these can be hardware-confidence claims.
The old two-spin numeric failure target was not located; this reports its
achieved bound.

The H₂ six-bit energy tolerance is about 0.1184 Ha. It is not chemical
accuracy: a 1 mHa grid at this fixed width needs at least 13 bits. This packet
does not establish general molecular, input-preparation or algorithmic
advantage claims. All examples are classically small.

`certificates/` holds the exact fixed-model arithmetic, signed angle/source
correspondence, and full-Hilbert-space Hartree–Fock overlap/gap enclosures.
The overlap proof uses two exact 2×2 blocks plus twelve diagonal states,
without sector projection or an eigensolver. It retains the original 0.98
overlap lower bound in confidence accounting. These certificates are not
Lean formalizations or universal floating-point simulation proofs.

## Reproduce in the locked Python 3.12 environment

Use `requirements-lock.txt` in an isolated environment. The source study was
checked with Python 3.12.14, Qiskit 2.6.2, NumPy 2.5.4 and SciPy 1.18.1.
No GPU is required. Set `OPENBLAS_NUM_THREADS=1` and `OMP_NUM_THREADS=1`.

From this packet directory:

```bash
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python code/verify_hamiltonian_qpe_full_saved.py --packet-root .
FROZEN_PACKET_ROOT="$PWD" python -m pytest tests --basetemp /tmp/hamiltonian-qpe-tests -o addopts='' -p no:cacheprovider
python code/generate_full_output.py --output-dir /tmp/hamiltonian-qpe-new-study
python code/replay_certificates.py --output-dir /tmp/hamiltonian-qpe-new-certificates
```

Use fresh output and test directories. The generator keeps existing receipts
and rejects source/certificate/workload mismatches. The certificate adapter
preserves five original programs byte for byte and substitutes only their
input/output paths in temporary scripts. It regenerates angle, signed-source
and overlap certificates byte for byte in the locked environment. The fixed
contract has identical values except its recorded elapsed time. Its NumPy
reference is bounded to dimension sixteen; the other certificate programs
use the standard library.

The saved-packet verifier does not import packet code. A trusted external
root-manifest SHA may be supplied to authenticate the downloaded packet;
self-consistent internal hashes alone do not establish external authenticity.
The companion notebook is a saved-data reader and bounded replay of retained
records. Its real kernel execution is a separate book publication gate.
`evidence/` contains the bounded source and arithmetic replay receipts,
including the exact input/source/adapter hashes for the certificate replay.

`code/generate_hamiltonian_qpe_source.py` supports larger explicit source
construction with separate source, flattening and simulation limits. It
requires supplied accuracy/access/overlap promises and primitive preparation;
it does not infer those promises for arbitrary Pauli inputs. Native
Clifford+T synthesis and physical pricing have not executed in this packet.

## Source and licensing

The circuit, inference, arithmetic and notebook explanations are original
Open Quantum Algorithms work under `LICENSE`. The fixed H₂ coefficients,
Hartree–Fock and nuclear inputs are credited to
`qiskit-community/qiskit-nature`, exact commit
`d86d4a0306f8f4af8918c9eb9e3eae4622192f45`, Apache-2.0; see
`licenses/qiskit-nature-APACHE-2.0.txt`. The coefficient source is the stored
output in `docs/tutorials/06_qubit_mappers.ipynb` and the nuclear term is from
`docs/tutorials/01_electronic_structure.ipynb`. Their exact notebook SHA values
remain in the generator's fixture metadata. The stored tag/release label is
historical and its current pointer was not independently reverified.
Integrals, SCF and fermion mapping were not rerun or priced as free access.

`references.bib` gives the phase-estimation, quantum-eigenvalue,
two-nearest-bin probability and product-formula error papers. No survey text
or figures are copied. The planned physical proposal in `accounting/` freezes
the existing surface-code profile; qubits, runtime and physical prices remain
null. The stronger 465-step proposal remains on hold under the current
occurrence-weighted numerical realization guard.
