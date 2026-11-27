# Hamiltonian GQSP endpoint

Original MIT implementation of explicit real-Pauli access, inverse-compiled Jacobi-Anger polynomial, offset and matched mixed-forward/inverse variants.

Use Python3.12 with requirements-lock.txt. Repository replay: `python scripts/generate_simulation_gqsp_hamiltonian.py --output-dir /an/absent/directory`. Flat-packet replay: `python generate_simulation_gqsp_hamiltonian.py --output-dir /an/absent/directory`. Output parent must exist; destination must be fresh.

Files ending `-mixed.qasm` replace L signal calls by D1(W†), absorbing the full unconditional inverse offset. Both variants preserve the same full unitary and every success/failure output. The readable macro SVG represents the mixed small case; PNG/QASM retain every literal gate.

All actual/reference matrices, unconditional joint probabilities, complete reset/readout source and generation-only larger exports are retained. The size family keeps alpha=1 and t=1 by scaling coefficients with n; it is not a fixed-local-coupling sweep. Every inverse signal or offset is charged on all branches. Accepted-output source .020/synthesis .005/sampling .025 and statistical .0225/.0225/physical .005 allocations are projected under explicit premises, not sampled.

Numerical Bessel/phase coefficients and primitive lowering are independently checked, not interval/mechanized/synthesis certificates. No hardware shots or native resource estimate ran. Source/query reductions do not establish physical advantage. Source commit and dirty status are separate from actual source hashes; final publication must identify its committed source.
