Measured thermal resource replay companion (2026-11-25).

This separate package preserves every file of the sealed 20-case measured
thermal packet under measured/. Its original manifest, study, packet ZIP,
programs, CSV, plots and scopes are byte-identical. The exact historical
29,749-byte mapper (SHA256 047935b0fc9fefe670c676028b0c48076828af7bd639328d88f3337c952b0fc6)
matches the source pin already published in measured/study.json. It is copied
verbatim, with the exact selected frozen v5 arithmetic/factory dependencies.

Unzip this companion, obtain its manifest SHA256 from the trusted publication,
then run from its extracted directory using only Python's standard library:
python code/verify_saved.py . --manifest-sha256 TRUSTED_COMPANION_MANIFEST_SHA256
python code/verify_saved.py . --manifest-sha256 TRUSTED_COMPANION_MANIFEST_SHA256 --replay

The default checker imports no project/model/science module. It authenticates
both packet manifests, the sealed inner ZIP and the outer ZIP when present
beside the extracted directory, and decompresses all20 complete source programs,
recounts raw events/routing/signatures, checks whole-workload budget arithmetic,
factory provenance and common-machine joins, runtime/area/qubit-seconds,
failure/refusal flags, Pareto coverage and minimum CSV parity.

The optional --replay first completes those saved checks, then imports only
the authenticated historical stdlib mapper. It recounts each authenticated
primitive program, uses the complete saved case as a retained pricing intake,
loads the exact frozen v5 model and factory reports, overwrites derived pricing
fields deterministically and compares the entire replayed case to the sealed
record. It generates no SDK circuits, state references, shot populations,
synthesis words or native calibration. Host and rendering timings are not
replayed. This reproduces historical conditional resource arithmetic; it does
not move these historical cases onto the current retained-state workload API.

Source-references are exact repository-layout references matching the measured
study's original source-file pins, not standalone scientific generator/test
entrypoints. The primitive programs and historical stdlib mapper close the
arithmetic replay without requiring those scientific modules or packages.
The original full v5 manifest is included as an immutable model identity;
its unused original science payloads are outside this compact companion.

Ground/full-state failures and the interacting Gibbs failure remain failed.
The original measured Z0/copy contracts do not establish retained Gibbs state
preparation. The new retained-state supplement is a separate publication.
