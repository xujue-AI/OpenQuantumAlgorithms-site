# Reproduce the structured-Dyson source

This runner executes the original `structured_dyson` modules supplied with the
selected public packet. It preserves that packet's 20 original source, test and
support files and its 29-file transport inventory. It adds a public invocation
adapter; it does not copy the private producer, bootstrap or test-runner entry.

Use Python 3.12 with the supplied `source/requirements-lock.txt`. Launch with
`-B`, so imports cannot add bytecode files to the immutable source tree. The
runner externally pins the published source guard and manifests, captures each
module and test body, and compiles those captured bytes through a snapshot
loader. The exact six dependency versions are checked before scientific/test
imports. Its result records the new import pins and newly observed interpreter
file pin; a historical interpreter receipt supplies no new acceptance.

Compute the current executable hash using the same Python that will run the
reproduction:

```bash
dyson_python_sha=$(python -I -S -B -c 'from pathlib import Path; import hashlib, sys; print(hashlib.sha256(Path(sys.executable).resolve().read_bytes()).hexdigest())')
```

Use a fresh output directory for each invocation:

```bash
python -I -B scripts/reproduce_structured_dyson_portable.py \
  --asset-root assets/generated/simulation/interaction-dyson-structured-public-v1 \
  --expected-python-sha256 "$dyson_python_sha" \
  --mode tests --output /tmp/dyson-source-tests-new

python -I -B scripts/reproduce_structured_dyson_replay_portable.py \
  --asset-root assets/generated/simulation/interaction-dyson-structured-public-v1 \
  --expected-python-sha256 "$dyson_python_sha" \
  --mode replay --output /tmp/dyson-numerical-replay-portable-new

python -I -B scripts/reproduce_structured_dyson.py \
  --asset-root assets/generated/simulation/interaction-dyson-structured-public-v1 \
  --expected-python-sha256 "$dyson_python_sha" \
  --mode generate --n-data 12 --degree 2 --grid 16 \
  --output /tmp/dyson-generated-source-new
```

The tests command uses `reproduce_structured_dyson_portable.py`, a separate
layout adapter bound to the preserved 20,723-byte runner SHA256
`5c8d72f6ede2c392141a55a4facca60b5c106b8b12c1a4441ec1032523f9c886`.
It compiles the exact runner into a fresh namespace and supplies a local
`tempfile` proxy. Only the literal
`mkdtemp(prefix="structured-dyson-source-tests-", dir="/private/tmp")` call
uses the resolved platform temporary directory. All other calls, CLI arguments,
source/version/runtime guards and CPU/wall/work caps are preserved. The global
stdlib module is not monkeypatched. The earlier 149-test receipt belongs to
the original local invocation; metadata checks of this new layout adapter do
not transfer that scientific acceptance. Its CLI still needs its own admitted
execution, and its separate stdout record identifies the adapter bytes.

`tests` runs the six unchanged archived test modules with their actual assertions
and pytest fixtures. These tests create fresh small temporary packets; they do
not require the omitted private 135-array producer or replay utility. The new
runner authenticates their bytes and supplies their import environment. Pytest
plugins are not auto-loaded, its cache is disabled, and its temporary directory
is outside the checkout.

`replay` constructs every standalone and controlled evolution in the five
primary examples. It executes their literal primitive gates, compares complete
clean columns with a separately constructed mathematical completion and an
independent matrix-exponential reference for continuous evolution, and preserves all output rows. It also runs
the four same-workspace known-zero real/imaginary consumers at powers one and
two. Their Z marginals are compared with the independent one-spin analytic
return amplitude. The resulting 30 fresh arrays are written and compared
entry by entry with the 30 selected historical arrays, without normalization,
postselection or a fitted global phase. Every original numerical threshold
and invocation cap remains in force.

The current portable replay separately authenticates all 18 selected primitive
streams and the original source inputs. Twelve streams require exact QASM bytes.
Six primary evolution streams may use only the diagnosed one-ULP binary64
alternatives at the 48 declared degree-loader RY occurrences. The source's exact
rational degree masses, loader recipe, axis, wire, inverse pairing and signed
scale are checked at every such occurrence; an unrelated angle, gate, position,
ledger or scalar-phase change is refused. Each ideal-program perturbation bound
is the exact rational sum of half the absolute rotation-angle differences:

| Selected evolution pair | Added operator bound for each stream |
|---|---|
| `one-k1-m2`: evolution and controlled evolution | $3/2^{51}$ |
| `small-full-k1-m1`: evolution and controlled evolution | $3/2^{52}$ |
| `two-edge-k1-m1`: evolution and controlled evolution | $3/2^{52}$ |

This is finite portable coefficient and literal-rotation checking. It preserves
the original words and reports any non-bit-identical current replay explicitly.
It does not certify floating-backend error, fault-tolerant synthesis, physical
failures or hardware execution, and supplies no general-size or conditional
accepted-state guarantee.

The preserved raw runner still offers the original exact-text route when local
angle reconstruction matches the snapshot words:

```bash
python -I -B scripts/reproduce_structured_dyson.py \
  --asset-root assets/generated/simulation/interaction-dyson-structured-public-v1 \
  --expected-python-sha256 "$dyson_python_sha" \
  --mode replay --output /tmp/dyson-exact-snapshot-replay-new
```

`generate` materializes a controlled-evolution circuit and emits `source.qasm`
and `source.json`. It accepts the original exact-input family and independent
source limits: at most 12 data spins, degree two, 16 clock cells, 64 segments,
64 total wires and 200,000 primitives. These limits do not mean that every
combination is admitted. Source output has a separate 32 MiB aggregate cap.
This mode allocates no quantum statevector and produces no numerical-accuracy
claim. Coefficients and time are supplied as bounded exact rational inputs.

Each Unix invocation has a 60-second wall alarm, a 45-second CPU limit and the
module's 180,000,000 cumulative primitive/reference-work reservation. Reference
arrays retain the original 12-wire, 16,384-clean-entry and six-wire full-operator
limits. These counters are source-work reservations, not measured FLOPs,
physical runtime or a process-tree memory certificate.

The module named `native` is the project's literal ideal gate representation;
this reproduction invokes no hardware, QDK resource provider, fault-tolerant
synthesis, GPU or remote job. Continuous-angle and binary64 diagnostics certify
no floating backend, PRNG or physical faults. The full 135-array replay, thirteen
generation-only numerical rows, proposed sampled trials, complete QPE/inference
pipeline, notebook kernels and physical frontier remain separate requirements.

All implementation here is original project MIT code. The original packet's
source and scientific figures keep their original versions and citations.
