---
title: "Portable saved verification for randomized Hamiltonian access"
description: "Exact signed-atan certificates for the unchanged RHA packet, with the canonical faithful neighboring word recorded separately from chronological and Born-law checks."
downloads:
  - file: ../../scripts/verify_randomized_hamiltonian_access_saved_portable.py
    title: "Portable saved-verification helper"
---

# Portable verification of the saved RHA packet

The [algorithm chapter](../../algorithms/qft-qpe/randomized-hamiltonian-access.md)
explains the signed-Pauli paired-Taylor construction and its conditional
spectral-threshold confidence statement. This current supplement verifies the
same saved packet with an exact signed-atan certificate. The original article,
notebook, raw verifier, source modules and recorded angles remain unchanged.

Get the complete code layout from the [verification page](../../verification.md)
and the original packet from the algorithm chapter's download menu.

## Run the portable saved verifier

Run from the complete current code layout. Both verifier scripts belong in
`scripts/`, outside the immutable packet directory. The portable helper
first authenticates the exact unchanged sibling
`verify_randomized_hamiltonian_access_saved.py`; keep that file with it.
It uses standard-library arithmetic and imports no producer or quantum SDK.

```bash
python -I -S -B scripts/verify_randomized_hamiltonian_access_saved_portable.py \
  --bundle assets/generated/qft-qpe/randomized-hamiltonian-access \
  --manifest-sha256 7ae274ef314ceb120a7752542705ebcd5eb476afa8b8614dd9e02bab2d398602 \
  --archive-sha256 fa0fb000ce3f6569644a92031daab0679ae43df002f7241da81d25a3c7ab9533 \
  --max-seconds 60
```

The unchanged raw verifier remains available with the same arguments. Its
signed-angle check uses the local platform's `atan` result and exact float hex
comparison, so its result can depend on the local math library:

```bash
python -I -S -B scripts/verify_randomized_hamiltonian_access_saved.py \
  --bundle assets/generated/qft-qpe/randomized-hamiltonian-access \
  --manifest-sha256 7ae274ef314ceb120a7752542705ebcd5eb476afa8b8614dd9e02bab2d398602 \
  --archive-sha256 fa0fb000ce3f6569644a92031daab0679ae43df002f7241da81d25a3c7ab9533 \
  --max-seconds 60
```

## What the angle certificate establishes

Each certificate binds the saved signed binary64 argument and angle. The
argument is the exact rational represented by the result of the original
binary64 operation order,
`(normalized_time / runtime) / (even_order + 1)`.
Rational alternating-series remainder bounds, range reduction and a Machin
pi enclosure locate its principal signed arctangent within strict binary64
midpoint cells. This does not certify the preceding input divisions, filter
special functions or a complete floating-point backend.

The canonical packet contains 47 distinct argument/angle pairs. Forty-six have
certified nearest-rounding cells. Its sole historically saved Darwin neighbor
is **not correctly rounded**. The helper separately certifies the correct
nearest neighbor's cell, retains the saved word as a faithful lower bracket,
and bounds its absolute angle defect below $2^{-54}$ radians.

| Canonical exceptional pair | Exact binary64 word |
|---|---|
| Argument | `-0x1.e44737e4196a7p-2` |
| Saved angle | `-0x1.c45bc70675566p-2` |
| Correct nearest neighbor | `-0x1.c45bc70675565p-2` |

That directed-neighbor admission applies only to this exact pair and both
canonical manifest/archive hashes above. It grants no tolerance for another
angle or a repinned packet. The original saved angle continues to drive the
chronological signed-Pauli word and independent Born-law comparison.

## Preserved replay and evidence limits

The verifier retains the original packet membership, size/deadline caps,
finite-value and type checks, chronological indices, signed-zero/principal-branch
rules, literal hex joins and source-byte authentication. It checks the same
stored trajectories and Born values with their original numerical thresholds;
it draws no new samples and changes no stored angle.

The output records the exact angle certificates and preserves
`source_execution_renewed = false`, `PRNG_execution_renewed = false`, and
`native_physical_formal_kernel_publication_accepted = false`.
The angle certificates do not renew source execution, random-generator
correctness, a notebook kernel, native synthesis, hardware calibration or a
full formal implementation proof. The chapter's numerical-realization,
normalization-weighted estimation and ideal-independent-sampling assumptions
remain part of its confidence statement.
