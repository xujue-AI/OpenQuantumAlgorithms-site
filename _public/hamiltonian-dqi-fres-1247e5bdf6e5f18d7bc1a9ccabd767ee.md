---
title: "Fresh-container verification for Hamiltonian DQI"
description: "Producer-declared fresh manifest/archive identities checked against the exact canonical 17-source roster and unchanged saved-reader tasks, with execution and historical identity kept separate."
downloads:
  - file: ../../scripts/verify_hamiltonian_dqi_fresh.py
    title: "Fresh declared-container verifier"
---

# Verify a declared fresh HDQI packet

The [Hamiltonian DQI chapter](../../algorithms/optimization/hamiltonian-dqi.md)
contains the original input promises, fixed examples and source/state checks.
This current helper keeps that canonical packet and raw saved reader unchanged.
It checks a separately produced container using the producer's declared hashes,
an exact trusted raw source tree, and the same saved-reader conditions.

Get the complete code layout from the [verification page](../../verification.md)
and the original packet from the chapter's download menu.

## Preserve the canonical source and packet

The canonical manifest and archive remain externally pinned:

- Manifest: `034b42eb3ddae87c0ac825e0d98e203fcee492ad8e835379e8bec03a0fb1b601`.
- Archive: `1279147184b644e3a79358400a06a5ce85df487bc3fff0e409c8a924f579f823`.

The trusted raw `code/` tree contains exactly the canonical 17 source inputs.
Use that original tree, rather than a whole current code layout or a notebook
with refreshed outputs, for `--source-root`. New helpers, tests, docs, output
files and producer reports stay outside this closed tree and canonical packet.

The original producer and its locked environment remain the reproduction
entry. For a fresh output and separate stdout declaration:

```bash
hdqi_source_root="$(pwd)/assets/generated/hamiltonian-dqi/code"
PYTHONPATH="$hdqi_source_root/src" python -B \
  "$hdqi_source_root/scripts/generate_hamiltonian_dqi.py" \
  --output-dir /tmp/hdqi-fresh-new \
  > /tmp/hdqi-producer-report-new.json
```

Choose paths that do not already contain an output. The producer run is a
separate operation; saving its stdout does not independently prove execution.

## Check the fresh declaration

From the complete current code layout, keep the new helper beside the unchanged
`scripts/verify_hamiltonian_dqi_saved.py`. The helper authenticates that local
reader's exact bytes and executes no code supplied by a fresh packet:

```bash
python -I -S -B scripts/verify_hamiltonian_dqi_fresh.py \
  --bundle /tmp/hdqi-fresh-new \
  --producer-report /tmp/hdqi-producer-report-new.json \
  --source-root assets/generated/hamiltonian-dqi/code \
  --canonical-bundle assets/generated/hamiltonian-dqi \
  --max-seconds 60
```

The helper first authenticates the canonical packet. It then requires the exact
17-name source roster and byte hashes in the trusted raw tree, producer report
and fresh embedded `code/` tree. The report's declared manifest/archive hashes
must match the fresh files, member count and payload-byte total. These fresh
container identifiers are distinct from the canonical hashes above.

The unchanged saved reader checks the fixed cases, complete arrays, source
structure and original false-acceptance flags with the fresh declared IDs.
All original reader limits, types, numerical thresholds and case requirements
remain in force. The source tree, declaration, canonical packet and reader
bytes are checked again before return.

## What a passed check means

A pass establishes the declared-container/source consistency and those saved
reader checks. Producer stdout is a declaration, not an independent trust
anchor for a new execution or historical scientific identity. Separate process
receipts and full payload review are needed for stronger reproduction claims.
A cross-platform equivalence claim also requires a separately inspected
complete-payload comparison.

The result retains `independent_fresh_container_authentication = false`,
`fresh_producer_execution_established = false`,
`historical_scientific_identity_established = false` and
`fresh_PRNG_certificate = false`. The raw reader's source/reference replay,
renewed scientific acceptance, notebook-kernel, native/QDK/GPU/physical and
formal/publication flags also remain false. It supplies no new theorem,
decoder promise, hardware accuracy or resource-estimation certificate.
