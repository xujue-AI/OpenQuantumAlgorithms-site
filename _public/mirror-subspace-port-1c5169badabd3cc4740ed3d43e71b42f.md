---
title: "Portable reproduction of the Mirror subspace study"
description: "A separately recorded plot-cache layout adapter for the unchanged copied Mirror source, with complete study coverage and independent reproduction limits."
downloads:
  - file: ../../scripts/generate_mirror_subspace_portable.py
    title: "Portable plot-cache adapter"
---

# Reproduce Mirror with a portable plot-cache directory

The [Mirror chapter](../../algorithms/energy-estimation/mirror-subspace.md)
describes the original two-spin study, source-only scaling and remaining
accuracy/resource assumptions. This separate current adapter runs the exact
copied producer with one captured-AST directory literal changed. The original
article, notebook source, producer, reference, tests and packet stay unchanged.

Get the complete code layout from the [verification page](../../verification.md)
and the original packet from the chapter's download menu.

## Keep the original source copy separate

Use Python 3.12 and the original `requirements-lock.txt` environment. Copy the
packet's unchanged `code/` tree into a fresh directory outside the repository.
That copied tree must retain exactly its 15 source/dependency/test inputs.
The new adapter, its test and this guide stay outside it; the producer's output
also belongs outside both the copied tree and the original packet.

From the complete current code layout:

```bash
mirror_driver="$(pwd)/scripts/generate_mirror_subspace_portable.py"
mirror_source_root="$(mktemp -d /tmp/openquantum-mirror-source.XXXXXX)"
cp -R assets/generated/mirror-subspace/code/. "$mirror_source_root/"
(
  cd "$mirror_source_root"
  PYTHONPATH=src python -B "$mirror_driver" \
    --output /tmp/mirror-reproduction-new \
    > /tmp/mirror-reproduction-new.stdout.jsonl
)
```

Choose fresh output paths. `-B` prevents bytecode files from changing the closed
source tree. `PYTHONPATH=src` selects its original modules in a fresh interpreter;
the adapter checks their paths and before/after source hashes. It forwards the
original producer arguments, including the separate `--source-only` mode.

## The one permitted layout change

The raw producer has one audited call in `plots`:

```python
os.environ.setdefault('MPLCONFIGDIR',
    tempfile.mkdtemp(prefix='mirror-mpl-', dir='/private/tmp'))
```

The adapter authenticates the raw producer and all 15 copied inputs, captures
the producer AST, and substitutes only that call's directory constant with the
resolved standard-library temporary directory. Restoring that constant must
recover the complete original AST, including locations. It changes no global
`tempfile` or math function, source file, model, scalar input, sampler or cap.

The new layout receipt goes to stdout beside the original producer report,
not into the produced packet. It records the adapter/raw-source hashes,
before/after source maps, the single changed constant and whether the producer
completed. Its `historical_scientific_source_or_packet_acceptance_transferred`
field remains false.

## Reproduction limits

The full producer retains the complete 52-file study semantics, prescribed
case coverage, failures/refusals and source-only size rows. Fresh derived
floating values, plot serialization and container bytes need not be
bit-identical across environments. A layout receipt is not a numerical,
confidence, synthesis, hardware or large-system accuracy certificate.

Evaluate a fresh output under its own declared source, numerical and resource
checks. The canonical packet remains separately authenticated by its original
manifest/archive hashes and unchanged saved reader. The previous scientific
receipt supplies no new execution acceptance, and original notebook kernels,
PRNG assumptions, native/physical pricing and publication remain distinct.
