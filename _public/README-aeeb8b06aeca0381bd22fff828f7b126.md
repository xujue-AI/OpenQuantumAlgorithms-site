# Inverse GQSP compiler example

Original MIT source, exact target coefficients, all five actual/reference records, full QASM programs and a generation-only size study. Use Python3.12 with the provided lock.

From the repository: `python scripts/generate_simulation_gqsp_phase_generation.py --output-dir /an/absent/directory`. From this flat packet: `python generate_simulation_gqsp_phase_generation.py --output-dir /an/absent/directory`. The parent must exist; outputs are fresh.

Degree<=16 and coefficient l1<=1/2 are the numerical compiler contract. Every finite Laurent coefficient and the complex forward reconstruction are checked; these binary64 checks are not an interval or rotation-synthesis certificate. The main target is mixed-parity/complex. Raw density/probabilities preserve failed-ancilla outcomes; no hardware shots ran. Conditional iid workload is projected, not sampled. General Hamiltonian access, concrete rotation synthesis, routing, factory/physical faults and mechanized proof remain open.

Source commit and dirty status are retained separately from the actual source-file hashes, allowing honest pre-commit development records. Publication must record the final source revision.
