---
title: "Portable verification of Hamiltonian GQSP"
description: "Replay the original eight Hamiltonian-GQSP rows with the original numerical guards and separately recorded fresh diagnostics."
downloads:
  - file: ../../scripts/verify_simulation_gqsp_hamiltonian_physical_saved_portable.py
    title: "Portable Hamiltonian-GQSP verifier"
---

# Replay Hamiltonian GQSP

The [Hamiltonian-GQSP chapter](../../algorithms/simulation/gqsp-hamiltonian.md)
describes its offset and mixed strategies, accepted output and conditional
resource model. Get the original packets from the chapter's download menu and
the complete code layout from the [verification page](../../verification.md).

From that complete layout, run:

```bash
python -I -B scripts/verify_simulation_gqsp_hamiltonian_physical_saved_portable.py \
  --logical-dir assets/generated/simulation/gqsp-hamiltonian \
  --physical-dir assets/generated/simulation/gqsp-hamiltonian-physical \
  --logical-manifest-sha256 e04db2ceea93cb9b1b80c4e505c837f522ce820952801c72ac6f0b37a3ec506c \
  --logical-study-sha256 cbc8259bd35a6bdbf3e35a4fb96c72177c7ac856341e53fd951f8f686a8598b3 \
  --physical-manifest-sha256 963b50b5e9c564197c9460338af2e816e8cfe75f8d96d04be0556c7210b38722 \
  --physical-report-sha256 e1779387599a5cb121fedbb52caf1271bf15d31359cc05f85b3c28454c3bd93f \
  --companion-dir assets/generated/simulation/gqsp-hamiltonian-physical-verified \
  --companion-manifest-sha256 94bdc24033e8070b4a4ae85d6786a701fd22050b33becdc3f620893f45ec61d6 \
  --companion-summary-sha256 826ee2e30f7b6ae4ce2d6dd1b13c38e1603b34c03585a49ab156af94cb08bf2c \
  --max-seconds 90
```

The helper authenticates all six selected anchors, original source snapshots
and the separate portable compiler helper. It invokes the unchanged raw
`verify_release` function in its fresh-output mode inside the compiler's
`exact_adapter()` context. Every original word, scalar phase, source ledger,
signature, event, controller and numerical check still runs. The helper then
repeats the canonical companion joins and checks both corrected QASM files
exactly. Original sources and packets remain unchanged.

Within that context, the current reader uses fresh wire-index maps, a unique
canonical-constructor lookup and one leaf-class set per signature call. These
replace repeated lookup and allocation work in signature and packing loops.
Every gate, definition and feedback branch is still traversed; emitted records,
parameters, scalar phases and all original checks stay the same. The overlay
authenticates its starting functions and verifies that reversing its exact AST
changes recovers them. It restores all six affected aliases on exit. It caches
no circuit, routing result or digest, and leaves the shared compiler unchanged.

The eight rows retain their separate outcomes. The one-spin offset and mixed
rows and the chain with one system wire compute conditional restricted-catalog
models. The chains with two, four and eight wires compile and retain their
infeasible restricted-catalog outcomes. The sixteen- and thirty-two-wire chains
retain compiler-domain refusals. Four small rows form full unitaries; wider
compiled rows replay complete words and counts without forming a global state.

## Fresh diagnostics under the original guards

Twenty computed positions receive separate retained and fresh values: six
replayed operator estimates, six guarded summaries, four full-unitary errors,
two dense-result discrepancies and two corrected-QASM full-unitary errors.
Each value must be finite and nonnegative. For each compiled row, the guarded
summary must equal the exact maximum of the recorded compilation estimate and
fresh replay estimate, and remain within the original source allowance.

Each small full-unitary error must remain within that allowance and no larger
than the guarded summary plus the original `5e-10` guard. Global phase
alignment remains disabled. The main dense-result discrepancy must stay within
`5e-10`, and each corrected-QASM comparison within `5e-12`. Both retained and
fresh diagnostics satisfy these same original criteria. Every other JSON
field, type, array length and floating-point word must match exactly. The
helper introduces no additional window between runs.

The output retains all twenty diagnostic pairs, their hexadecimal words and
the source allowances before removing the temporary output. It identifies the
original and current source roles separately. The raw workload retains its
90-second budget; publication CI retains the 180-second external cap and
ten-second kill grace.

Use the locked Python environment and the single-thread settings used in
publication CI (`OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS`,
`VECLIB_MAXIMUM_THREADS` and `NUMEXPR_NUM_THREADS` set to `1`). Runtime depends
on the machine; the original deadline remains an enforced failure condition.

A pass covers these fixed source computations and conditional resource
models. The projected sampling populations remain unexecuted. This replay
supplies no new phase fitting, native synthesis, hardware calibration, formal
certificate or historical execution identity. Publication acceptance remains
separate.
