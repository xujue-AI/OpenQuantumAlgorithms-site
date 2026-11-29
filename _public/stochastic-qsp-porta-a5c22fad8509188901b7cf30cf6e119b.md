---
title: "Saved replay for stochastic QSP"
description: "Verified full saved replay with canonical inputs and a finite 900-second verification protocol."
downloads:
  - file: ../../scripts/verify_simulation_stochastic_qsp_physical_saved_portable.py
    title: "Portable saved-replay entry point"
---

# Saved replay for stochastic QSP

The current 900-second verification protocol completed all 30 circuit roles,
six strict physical-model comparisons and the complete 63-file output in
**224.5 seconds on the hosted Linux runner**. Independent saved-data checks
joined the source, phase, numerical, QASM, model and process receipts. The two
earlier 180-second hosted attempts remain timeout failures; this completion
does not establish that historical contract.

One ordinary macOS check of the exact public internal reader also completed
the full workload in **69.1 seconds** under the current 900-second cap. It used
the reviewed direct-child fallback. It does not establish Linux process
ownership on macOS or support for the advertised Linux wrapper there.

The entry point retains the `DRAFT` notice in its frozen source and `--help`
text. That notice records the preparation checkpoint; it is not a live status
report. The measured checks above concern the current internal reader. The
final publication batch checks the exact public Linux wrapper and exported
code layout.

The [stochastic-QSP chapter](../../algorithms/simulation/stochastic-qsp.md)
contains the original logical and physical evidence. This separate entry point
uses those exact saved inputs and the original reader's checks. It dispatches
the six independent size cases to two worker interpreters; it preserves the
five original roles per size and the original final artifact assembly.

## Required download and environment

Use the complete current code ZIP from the [verification page](../../verification.md)
with the deliberately registered portable family. The global
ZIP extracts to **`openquantum-examples`**. Its layout must include:

- `scripts/verify_simulation_stochastic_qsp_physical_saved_portable.py`;
- all five files under `scripts/stochastic_qsp_saved/`: `reader.py`,
  `source_output_support.py`, `process_scheduler.py`, `case_contract.py` and
  `case_worker.py`;
- the unchanged `scripts/compiled_replay_portable.py`, original saved reader,
  original generator and their complete imported local source/input closure;
- the canonical logical/physical packets and independent review at the paths
  used below, plus `requirements-lock.txt`.

The raw **63-file phase-safe companion includes a 61-member ZIP**, with only
the original 22 source copies. It does not contain the new portable actors or
the shared helper and cannot by itself supply this replay's executable
closure. Use the complete code layout and its file manifest for the portable
replay.

Use Linux with GNU `timeout`, Python **3.12.14**, and the locked environment. Invoke
the virtual environment's Python launcher directly with `-B`; keep the BLAS,
OpenMP, MKL and VECLIB thread counts at one. For a newly extracted layout, create
the environment from its lock file before the bounded replay:

```bash
cd /absolute/path/to/openquantum-examples
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
```

The process scheduler relies on Linux `/proc` visibility, process start-time
identities and `pidfd` APIs to establish worker/descendant ownership, observe
resource use and complete cleanup. Missing or unknown ownership observations
are failures. This contract does not establish support for macOS or Windows.

## Linux command

Run from the canonical extracted root. Choose a fresh **absolute** output path
outside that root. The output, its sibling `.work` directory and sibling
`.receipt.json` must all be absent, disjoint and free of symlinks or `..` aliases.
No additional required flags are introduced.

```bash
cd /absolute/path/to/openquantum-examples
replay_output=/absolute/path/outside/openquantum-examples/stochastic-qsp-saved-replay
PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
  timeout --signal=TERM --kill-after=10s 900s .venv/bin/python -B \
  scripts/verify_simulation_stochastic_qsp_physical_saved_portable.py \
  --logical-packet assets/generated/simulation/stochastic-qsp \
  --physical-packet assets/generated/simulation/stochastic-qsp/physical \
  --independent-report assets/generated/simulation/stochastic-qsp/phase-safe-20261118/independent-review.json \
  --independent-report-sha256 fa0a8cced6ed3061710d382ad8ebed07f20d2c1bd40cfe0aff4e8b1312a75b79 \
  --output-dir "$replay_output"
```

The first two options retain their canonical defaults and may be omitted. The
independent report, its hash and the output directory remain required. Both
relative canonical input paths and their exact absolute equivalents are
accepted. Alternate packet/report paths and alternate review hashes are
explicitly refused before the controller loads; the flags are never silently
ignored. The wrapper authenticates these unchanged metadata files:

| Input | SHA256 |
|---|---|
| Logical `manifest.json` | `e11c99164f5070960dee99b8219c3007fcd60c0e493429e64c705a02553b2023` |
| Physical `manifest.json` | `14682b8c7cc9b328d8673bea41eadcba4a39af725879fa596d3c1fcf772cff13` |
| Independent review | `fa0a8cced6ed3061710d382ad8ebed07f20d2c1bd40cfe0aff4e8b1312a75b79` |

For the example output, process artifacts are derived automatically as
`stochastic-qsp-saved-replay.work` and
`stochastic-qsp-saved-replay.receipt.json` beside the final output. They are
separate from the original reader's final 63-file companion. Inspect the exit
status and receipt, including all case joins, input/source preservation,
deadline and cleanup evidence. A partial output, a timeout or a worker success
alone cannot establish complete replay.

## What the checks establish

All six sizes retain the original five circuit roles. Source reconstruction,
retained gate words, local matrix guards, exact scalar phases, instruction
bodies, counts and QASM signatures are checked. The 80 computed reporting
diagnostics keep their original guards; all 30 phase identities and 40
larger-domain nulls remain exact. Larger full quantum states are not simulated.
The six complete fixed-machine resource models retain their original hardware
assumptions and qualifications; no physical shots or new hardware certificate
are added.

The copied independent review remains historical, with its original technical
report hash. It does not attest to the exact bytes of a freshly generated
report. The current Linux consistency review and macOS saved-data audit are
separate checks of the new receipts and their original source/input identities.

The 20 admission tests use only inert parser, path and small pinned-file checks.
They do not execute the algorithm. The ordinary macOS internal-reader check
establishes complete source/output parity and direct-child closure; the public
five-flag wrapper remains explicitly Linux-only. The executable bytes retain
their reviewed pre-proof draft notices. Current protocol and internal-reader
evidence is recorded above; exact public-wrapper and extracted-layout checks
remain required in the final Linux publication batch. Publication acceptance
is a separate decision.
