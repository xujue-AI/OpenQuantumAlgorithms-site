---
title: "Retained-state output from QDP"
description: "Separate legacy, fixed-pool and hybrid companions that retain one live output register, with explicit controller, cleanup and state-error boundaries."
downloads:
  - file: ../../reproducibility/qdp-state-delivery/batch/packet-v1/delivery.zip
    title: "Fixed-pool state-delivery source and evidence"
  - file: ../../assets/generated/qdp-hybrid-state-output/runs/bounded-v1/companion.zip
    title: "Hybrid retained-state source and evidence"
  - file: ../../reproducibility/qdp-state-delivery/math-review/STATE-DELIVERY-CONTRACT-v2.md
    title: "One-state mathematical contract"
---

## Motivation and output contract

A later quantum operation needs a quantum register, rather than a measured
probability or a diagnostic density matrix. These companions preserve one
unmeasured output and expose a live bounded CPU simulation handle. A known
continuation acts on the same full backend; it does not prepare the source
again or use a cached reduced density as an input. The underlying QDP and
filtering references are {cite:p}`qdp_broader_son2025,qdp_broader_son_v2`.

:::{note} Separate evidence and cost roles
The legacy, A4, mathematical and state-output records retain different source
identities. The linked evidence records bounded source generation and CPU
checks; this page adds no new execution. Hardware state transport, current notebook kernels and native synthesis remain separate work; the new study below evaluates conditional retained-output physical candidates. The earlier bit-probability price does not price a retained
state or the fixed-pool controller.
:::

## Algorithms and important variants

### Existing unpurified recursion

The [legacy companion](../../reproducibility/qdp-legacy-state-output/README.md)
uses the existing `build_circuit(config, measure=False)` API for the named
one-qubit, two-level, eight-instruction-copy rotation task. It omits the
terminal data measurement while retaining the full preparation and cleanup.
Output wire zero stays live; three other wires remain provisioned scratch or
garbage. The recorded primitive source has 3,415 operations, 81 root
preparations and 80 consumed instructions. Complete dependency depth remains
2,270, so removing a readout establishes no timing gain.

The conditional exact-rotation half-trace bound is $1443/40000$ for this
specific ideal two-level state. It is neither a purity bound nor a guarantee
from one bit's distribution. The
[independent state check](../../assets/generated/qdp-legacy-state-output/state-check.json)
and live continuation record compare full-state diagnostics separately.

### Fixed-pool filtering and one output port

The [batch companion](../../reproducibility/qdp-state-delivery/batch/README.md)
implements an outcome-driven controller for one QDP update followed by a
whole-register symmetric filter. For survivor threshold $K$, it constructs
$4K$ raw states, measures every disjoint pair's herald, counts successes and
transfers the first survivor to a fixed port. Failed batches reset all wires
and return no state. This is a complete adaptive program rather than a replay
of one favorable flag chronology.

The output is **one state**, including when $K=32$. That threshold does not
promise 32 delivered states, a joint-copy error bound or another adaptive
multi-stage QDP pool. At $K=1$, the layout uses $6n+1$ source wires and fixed
output port $[5n+1,\ldots,6n]$. One attempt charges $4K(8+1)$ root preparations,
$4K\cdot8$ collisions, all heralds, controller decisions, transfer and cleanup.

The [state-error contract](../../reproducibility/qdp-state-delivery/math-review/STATE-DELIVERY-CONTRACT-v2.md)
defines the intended ideal QDP state independently of the finite-copy channel.
Under its exact named-gate and rational-angle assumptions, the declared
one-level raw error and complete filtering instrument yield a delivered
half-trace bound below $0.01$. The exact $K=1$ failure bound is $1/4096$;
the tiny pool does not inherit the paper's coarse concentration condition.
The
[$K=32$ record](https://github.com/xujue-AI/OpenQuantumAlgorithms/blob/main/reproducibility/qdp-state-delivery/batch/packet-v1/n1-K32-accepted.json)
retains all pair tests before deciding success.

### Hybrid retained output

The [hybrid companion archive](../../assets/generated/qdp-hybrid-state-output/runs/bounded-v1/companion.zip)
preserves the A4 `rotation-s1-m8` preparation with its terminal readout omitted.
Its three-wire source has 552 operations: 524 unitaries and 28 resets. Complete
dependency completion remains layer 414. The live CPU handle and
[H continuation](../../assets/generated/qdp-hybrid-state-output/runs/bounded-v1/checks/n1-live-continuation.json)
are separate from the diagnostic reduced density. The ideal-gate suffix
half-trace bound is $3/200$; rounding, native synthesis and physical errors
still need their own allocations.

## Small sources and independent checks

The [legacy unmeasured QASM](../../assets/generated/qdp-legacy-state-output/unmeasured-primitive.qasm)
contains the actual source and exposes the live output wire. The batch archive
contains its controller, complete primitive words, all four $K=1$ herald
patterns for $n=1,2$, failures and normalized matrix-instrument checks. Its
[live continuation](../../reproducibility/qdp-state-delivery/batch/packet-v1/live-H-continuation.json)
uses the delivered backend. Hybrid density checks cover $n=1,2$; larger rows
are source generation or explicitly bounded prefix checks.

Full density arrays are diagnostic evidence. They never replace the live
register with a dense initializer. Binary64 agreement supplies numerical
consistency and does not certify PRNG, matrix-rounding or real-device errors.

## End-to-end resources and size scaling

Resource input must include roots, consumed instructions, measurements, every
controller branch, fixed-port transfer, failed attempts, discard/reset and
the retained state's lifetime. Removing a terminal readout does not remove
the preceding work or prove a shorter completion schedule. Provisioned wires
stay charged through cleanup unless a separate mapper demonstrates shorter
lifetimes. A one-logical-cycle post-delivery hold is a model input.

The batch collection materializes fixed-$K=1$ sources through $n=64$ without
simulating those large states. Its source and CPU limits are distinct. Hybrid
generation reaches $n=32$ at the named controls; its 95-wire, 24,302-primitive
source is generation-only. These rows do not establish general fixed-quality
state preparation scaling.

The [legacy mapping input](../../assets/generated/qdp-legacy-state-output/physical-input.json)
and [batch mapping input](../../reproducibility/qdp-state-delivery/batch/packet-v1/n1-K1-mapping-input.json)
request one retained output, not the old 512 illustrative readouts or 38,009
bit-probability trials. Synthesis, source rounding, logical/physical faults,
factories, routing, reset/controller latencies and transport remain conditional implementation requirements; the new matched surface-code intake below states its modeled processor and output boundaries. Off-device transport remains excluded.

```{include} ../../fragments/resources/20261125/qdp-state-output-surface.md
```

## Reproduction and formal availability
The implementations and companion explanations are original MIT work. Exact
dependency identities and package licenses are recorded in the linked
archives and
[legacy software credit](../../reproducibility/qdp-legacy-state-output/SOFTWARE-CREDIT.json).
Qiskit and NumPy are used at the locked versions
{cite:p}`qdp_broader_qiskit,qdp_broader_numpy`; each companion retains its own
source and parameter contract. Its README gives bounded reproduction commands.

For a fresh public legacy source/state check, use the
[bounded reproduction guide](../../docs/reproduction/qdp-state-output.md) and
the [complete code archive](../../assets/generated/openquantum-code.zip).
That command uses public source dependencies and a new local report; it does
not reconstruct or authenticate an excluded historical job context.

The mathematical exact-word bounds, floating numerical checks and live CPU
continuations have separate scopes. General Theorem 12 convergence,
multi-stage/multi-output delivery, formal proof, real kernels and physical
co-design remain open. No full QDP Lean proof or transported hardware state
is claimed here.
