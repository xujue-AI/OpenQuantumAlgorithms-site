---
title: "Mixedness reduction in QDP"
description: "Whole-register symmetric filtering, fixed survivor batches, complete copy accounting and bounded primitive simulation."
---

## Motivation and intuition

A finite-copy memory call usually turns a pure QDP state into a mixed state.
Preparing more copies reduces this error, but recursive copy consumption can
be costly. Symmetric filtering uses two independently prepared states to
increase the weight of their common dominant eigenvector. It supplies actual
output states, with heralded failures and preparation costs.

We implement the symmetric filter and fixed-batch survival procedure in
Lemmas 10–11 of *Quantum Dynamic Programming*, arXiv `2403.09187v2`, dated
February 14, 2025. The published PRL describes the corresponding mixedness
stage; its later supplemental file was not independently compared here
{cite:p}`qdp_broader_son2025,qdp_broader_son_v2`.

:::{note} Executed scope
Every root copy, memory collision, herald measurement, failed pair and surplus
discard is included in a literal primitive controller. Small one- and two-spin
cases and two-stage batches are independently checked. Larger logical sources
are generated separately. Rotation synthesis, a complete surface-code mapping,
true notebook execution and general fast-convergence guarantees have separate
gates. No physical-performance advantage is claimed.
:::

## Fundamental filter and batch protocol

For independent identical inputs $\rho\otimes\rho$, an ancilla Hadamard test of
the **whole-register** SWAP projects onto $P_+=(I+S)/2$ on outcome zero. The
success probability and retained marginal are

$$p_+=\frac{1+\operatorname{Tr}\rho^2}{2},\qquad
\rho'=\frac{\rho+\rho^2}{1+\operatorname{Tr}\rho^2}.$$

All qubit-pair controlled swaps share the same flag. Independent local partial
swap exponentials would define a different operation. The implementation emits
each controlled SWAP as two CX gates and an exact fifteen-gate Toffoli; it uses
no dense-unitary instruction, initializer or free copy gate.

The paper's batch procedure tests **every disjoint pair** in a fixed pool. It
checks the survivor threshold after those measurements, keeps a predetermined
ordered subset and discards surplus outputs. Our exact-integer family chooses
$c=1/d$, $d\in\{2,4,8\}$. To retain $K$ copies after one round, it prepares
$2dK$ inputs, tests $dK$ pairs and requires at least $K$ survivors.
After $R$ rounds, the raw pool contains $(2d)^RK$ copies. Failure at a threshold
aborts the whole batch; it is retained rather than silently retried.

An additional sequential retry implementation demonstrates the same two-copy
filter. It stops when a copy succeeds and has a capped failure path. That
implementation is a distinct variant: its work and failure law do not reproduce
the fixed-pool protocol.

## Actual per-stage QDP circuit

The transparent root is a product of actual $R_Y(1/3)$ gates. A level uses the
known product $R_Y(2/5)$, then $M$ negative partial-SWAP collisions at total
duration $t=1/5$ (each uses $t/M$) with fresh
instruction copies. Filtering follows **every** level. A later QDP level uses
the surviving quantum registers themselves; their wire identities and all
discarded registers are recorded.

The sign convention is the negative collision convention of the main QDP
implementation. No initial-state reflection or preparation inverse substitutes
for the consumed instructions.

![Primitive heralding instrument](../../assets/generated/qdp-broader/figures/swap-test.svg)

This figure shows the filtering instrument. The complete recorded paths include
all input preparations and memory calls; they are downloadable with the
[notebook](../../notebooks/qdp_batch_imr.ipynb) and
[source packet](../../assets/generated/qdp-broader/packet.zip).

The batch study keeps a one-round case, two rounds, filtering at two QDP stages,
a two-spin case, a failed survivor batch and a 64-output-copy conditional-budget
case. The independent reference uses the collision channel and the normalized
matrix polynomial above; it is not supplied to the quantum sampler.

## Complexity, accuracy and end-to-end accounting

Let $b=M+1$, $f=(2d)^R$, $L$ be the number of QDP levels and $K$ the final copy
count. The fixed-pool source initially prepares

$$P_0=K(bf)^L$$

actual root registers. At stage $k$, it makes $fK(bf)^{L-k}$ raw outputs, each
consuming $M$ instructions and a working state. The generated ledger includes
all known rotations, collision gates, separate flags, resets, every pair
measurement, surplus discards, output readouts and their complete DAG depth.
No saved CPU probability cache reduces quantum repetitions.

At fixed $L,M,R,d,K$ and angles, the generated primitive work and allocated
data space grow linearly with the system size $n$. This is a specified product
root and known-gate recursion, not an arbitrary application-input loader.

![Generated primitive-source scaling](../../assets/generated/qdp-broader/figures/source-scaling.svg)

For the paper's input promise $x=1-\lambda_{\max}(\rho)\le1/3$, the conservative
mixedness bound is $x_R\le x\gamma(x)^R$, with
$\gamma(x)=(1+x)/(2-2x+x^2)$. The implementation separately records a tighter
independent spectral bound. It does not label that tighter bound as the
paper's printed equation.

A conditional survivor bound uses $p_j\ge1-x$ and

$$q_{\rm IMR}\le R\exp[-K(1-x-c)^2].$$

The recorded configuration allocates a total failure allowance across all QDP
stages and checks the finite parameter conditions. The single-copy illustration
does not certify the default one-percent allowance. The 64-copy, two-round
example meets the conditional concentration and mixedness parameter tests.
Those tests assume valid independent inputs and the declared mixedness promise;
they do not validate physical faults, a PRNG or numerical gate errors.
The retained hard case uses $t=4/5$ and known rotation 3 radians. Its raw
numerical mixedness is about 0.448, exceeding the supplied $1/8$ promise.
It is a deliberate negative case and receives no acceptance under that
conditional survival guarantee.

Filtering preserves eigendirections. Increased purity can move a state farther
from the intended pure target when its dominant eigenvector is wrong. The study
therefore reports distance from the ideal recursion separately. Theorem 12 also
requires fast spectral convergence and additional error conditions, which the
generic rotation example does not establish.

### Frozen fault-tolerant baseline

The source already contains fixed T/T-dagger gates from exact Toffoli
decompositions. Its continuous RZ occurrences remain unsynthesized. Physical
pricing must include their allocated synthesis errors, the full provisioned
register lifetimes, factories, routing, resets, measurement feedback, classical
threshold decisions and discarded-state storage. The surface-code assumptions
remain frozen. Physical qubit/time curves were absent from the original packet; the separate study below evaluates conditional fixed-pool resources. Co-design comparisons remain unexecuted; external input delivery and calibrated controller latencies are
excluded from the logical ledger.

```{include} ../../fragments/resources/20261125/qdp-imr-original-procedure-fidelity.md
```

```{include} ../../fragments/resources/20261125/qdp-batch-imr-surface.md
```

## Simulation, reproducibility and formal availability
The CPU backend starts from literal reset/preparation gates. It maintains exact
product factors between independent groups, merges only factors touched by a
primitive and splits measured/reset factors. This is valid for this source's
known independence structure; it is not a general simulation of a large
entangled register. The fully allocated logical source can have thousands of wires
while its bounded local density factors are small. Global density arrays are
not allocated. Independent small full-density checks test that factorization.
Matrix arithmetic is binary64; the recorded residuals do not supply an interval
or floating-point rounding certificate.

The generator has separate root-copy, wire and primitive caps. The simulator
additionally caps local factor width, total factor storage and operation-weighted
density work before allocation. Refusals and generation-only paths are retained.
A recorded-path QASM shows the exact primitive chronology of that path; the
adaptive survivor selection is implemented by the Python controller.

```bash
PYTHONPATH=src python scripts/generate_qdp_imr.py --output /tmp/qdp-imr-fresh
pytest tests/test_qdp_purification.py tests/test_qdp_batch_imr.py
python -I -S scripts/verify_qdp_imr_saved.py --bundle /tmp/qdp-imr-fresh
```

Code and figures are original MIT work. Qiskit 2.6.2 supplies standard circuit
objects and bounded CPU density operations; NumPy 2.5.4 supplies arrays and
seeded draws; Matplotlib 3.11.2 draws the original figures
{cite:p}`qdp_broader_qiskit,qdp_broader_numpy,qdp_broader_matplotlib`.
Optional manual notebook controls use ipywidgets 8.1.9 under BSD-3-Clause
{cite:p}`qdp_broader_widgets`.
No QDP-specific Lean or Rocq proof has been reproduced.

```{bibliography}
```
