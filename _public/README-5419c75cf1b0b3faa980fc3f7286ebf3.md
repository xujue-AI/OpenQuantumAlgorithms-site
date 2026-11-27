# Current simulation source closure — November 23, 2026

This separate supplement pins the current local source dependencies of the three bath/Gibbs producers, the three executable companion notebooks, and the preparation resource helper. It also pins their reviewed repository input files and the four existing packet manifests. The original four packets are unchanged.

`source-closure.json` records recursive AST import edges, implicit Python package initializers, reviewed bath subprocess/helper source edges, and the two reviewed absolute-import compatibility aliases in older local modules. AST inspection includes imports in conditional and uncalled branches. It does not execute source code, establish which branches ran previously, or inspect arbitrary dynamic imports and third-party transitive dependencies. Notebook pins cover their complete current files, including saved outputs; those outputs are not revalidated by this audit.

All paths are relative to the repository. External distribution versions come from `requirements-lock.txt`; they are declarations, not verification of installed packages, external source, wheels, binaries, or their supply chains. The supplement makes no new numerical, circuit, hardware, or historical-acceptance claim. Current source hashes cannot retroactively extend the earlier producers' selected before/after pin maps.

The one-spin package reader requires an explicit protocol path in this checkout:

```python
source.load_protocol(project / "assets/generated/simulation/reusable-bath/source/reusable_bath_protocol.json")
```

From the repository root, verify the pinned files and rediscover the static edges using only Python's standard library:

```sh
python -B scripts/inspect_simulation_source_closure.py --check assets/generated/simulation/simulation-source-closure-20261123/source-closure.json
```

A changed file or import edge fails verification. Generate a distinct new audit file with `--output PATH` after reviewing an intended source change. This checker performs file reads, hashing, JSON parsing, and AST inspection; it imports no scientific package and runs no numerical job.
