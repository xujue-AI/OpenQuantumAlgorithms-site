# Fresh fixed two-round instrument evidence

The executor reads the pinned primitive QASM. It performs the complete six-wire conditional trial with all visible heralds, resets and accepted Z readout; unobserved weak outcomes are summed, never postselected. All 32 correction blocks are rebuilt independently instead of borrowing saved failure matrices.

The target is the finite two-round corrected-channel Z observable, not Gibbs accuracy. The evaluated N/R values are ideal conditional workload projections; no shots or large retry population were executed. Repeated source retains separate eleven-bit classical records for each attempt and reuses six initialized quantum wires. Rotations remain unsynthesized and physical routing/reset/controller/factory/error costs are excluded. Historical flags/evidence are unchanged. Source SHA256 snapshots define the new execution when files were uncommitted; a checkout base revision is not falsely adopted as their source commit.

The original construction specifies Chen et al., Efficient quantum thermal simulation, Nature 646 (2025), Eq.19, DOI10.1038/s41586-025-09583-x. Project sources/figure use MIT. Qiskit2.6.2 (Apache-2.0), NumPy2.5.4 (BSD-3-Clause), SciPy1.18.1 (BSD-3-Clause) are pinned in the lock; SciPy is recorded but no expm is needed by the closed Pauli reference.

For a new ordinary replay, supply a fresh output directory and CPU thread settings equal to 1, then run source/generate_thermal_two_round_execution.py --output-dir ../new-run --source-dir inputs --max-seconds 60. This downloaded-source mode is separate from historical once-only supervisors and supplies no authority to execute them.
