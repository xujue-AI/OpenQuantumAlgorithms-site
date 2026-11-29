---
title: "Portable verification of inverse GQSP"
description: "Replay all nine original inverse-GQSP rows while checking fresh diagnostics against their original numerical guards."
downloads:
  - file: ../../scripts/verify_simulation_gqsp_inverse_physical_saved_portable.py
    title: "Portable inverse-GQSP verifier"
---

# Replay inverse GQSP

The [inverse-GQSP chapter](../../algorithms/simulation/gqsp-phase-generation.md)
describes the phase solution, accepted output, unconditional score and
conditional resource model. Get the original packets from the chapter's
download menu and the complete code layout from the
[verification page](../../verification.md).

From that complete layout, run:

```bash
python -I -B scripts/verify_simulation_gqsp_inverse_physical_saved_portable.py \
  --logical-manifest-sha256 b43335588215fe4d0dbaf1001d0b382f36152f4e79e8bc51da873e57de2ee202 \
  --study-sha256 e4606f44508c35eb0c949eb0343d74780985b4e95cfee94fb1bcfc325e734205 \
  --physical-manifest-sha256 faced20e093eca318373b764f4f2d3d0ee8090b34d2b8e74b5399375bd0bbf37 \
  --report-sha256 b28d51cac988ca4373118f8f9aff08f9fb98662164e733017be895ebe12b3c56 \
  --companion-dir assets/generated/simulation/gqsp-phase-generation-physical-verified \
  --companion-manifest-sha256 91dec5178ffdeba1a55db103b63ca53cff611eabdd26e453ed89a0d674285bba
```

The helper authenticates the original logical, physical and companion packets
and their source roles. It runs the unchanged original verifier in a fresh
output directory, reconstructing the accepted and unconditional main cases and
the seven accepted-output sizes `1, 2, 4, 8, 16, 32, 64`. It retains every word,
scalar phase, signature, event, controller and conditional physical-model
check. It also repeats the companion authentication and four exact corrected
QASM checks. The original sources and packets remain unchanged.

## Fresh diagnostics under the original guards

The original report contains twenty-two computed scalar positions: nine
replayed operator estimates, nine guarded summaries and four small full-unitary
errors. The helper records retained and fresh values separately. Each replayed
estimate must be finite, nonnegative and within its original synthesis
allowance. Each guarded summary must equal the exact maximum of the retained
compilation estimate and fresh replay estimate, and remain within that
allowance.

For rows with at most two data wires, the full-unitary error must also remain
within the original allowance and satisfy the original comparison with
`abs_tol=1e-12` and `rel_tol=1e-9`. Larger rows keep the original `None` value;
they do not form a global state. Every other JSON type, key, array length and
value must match exactly, including floating-point words. No additional
floating-point window is introduced.

The output identifies both report hashes, lists any changed computed values,
and states whether the technical reports have identical bytes. The reader
retains the original 180-second deadline. Its pass covers these fixed source
computations and conditional resource models. It supplies no new interval
certificate, hardware calibration, executed population or historical execution
identity. Phase fitting, native synthesis, larger state simulation and
publication acceptance remain separate.
