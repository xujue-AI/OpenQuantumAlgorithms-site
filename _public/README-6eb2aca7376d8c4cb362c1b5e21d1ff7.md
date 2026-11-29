# Pauli retained-target ground-energy output

Original MIT implementation. H2 coefficients are the pinned Apache-2.0 Qiskit
Nature fixture credited in the handbook. The full confidence is conditional
on a true-H preparation overlap and ideal analytic-angle gates. The complete
output error budget charges all product-formula calls; it does not substitute
the approximate unitary's ground overlap. Physical/synthesis estimates and a
mechanized proof remain unavailable. Numerical reference promises are not
formal certificates.

Use Python 3.12 and the exact requirements-lock.txt. Reproduce into a NEW
directory, for example:

    python generate_energy_estimation_pauli_ground_output.py --output-dir replay

The source contains every controlled Pauli gate, reset and readout. The
small SVG shows every primitive of an illustrative two-wire access; the
separate full retained-group.qasm is the default H2 instrument. Larger
generation supports --no-sim; generation is not validation. Scaling is for
independent, classically easy spins at matched ideal error/failure promises,
and contains no physical estimates or large statevector results.

The default QASM defines one complete primitive QPE round and calls it R
times. It is executable circuit source, not an unnamed oracle. Its ledger
charges every call in the exact primitive expansion. --materialize-rounds
requests full expansion and refuses if the primitive cap would be exceeded;
compact source does not claim a materialized or simulated large expansion.
