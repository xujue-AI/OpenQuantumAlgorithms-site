# Phase-preserving Pauli ground-output companions

The original pauli-ground-output packet remains unchanged. Its stock Qiskit
OpenQASM3 exports omit the QPE round's scalar phase inside a custom definition.
The corrected compact downloads explicitly use gphase in that definition.
The corrected flat downloads compose every literal round under the unchanged
500,000-operation cap and preserve the composed scalar. Reset/preparation,
readout maps, logical counts, numerical results and confidence scope are unchanged.

The verifier first authenticates the original packet and frozen mathematical
sources. It exactly recreates the legacy bytes and all corrected companion
bytes from those sources. This is no native synthesis or physical estimate,
no new full default simulation and no optional OpenQASM importer round trip.
Small full complex-operator and controlled-reuse regressions are in the public
test suite. Larger compact sources keep one validated literal definition and
explicitly do not claim a fully expanded or simulated workload.

Use the locked Python 3.12 environment. From the full downloaded source package:

    python scripts/verify_pauli_ground_output_phase.py --original assets/generated/pauli-ground-output --original-manifest-sha256 ORIGINAL_PIN --bundle assets/generated/pauli-ground-output-phase --manifest-sha256 COMPANION_PIN

Replace the two independent pins with the values printed in the handbook.
To reconstruct from these flat source snapshots, run this copied verifier with
--original /path/to/the/original/packet and --output-dir NEW_EMPTY_DIRECTORY
instead of --bundle and --manifest-sha256. Both directories must be available.
