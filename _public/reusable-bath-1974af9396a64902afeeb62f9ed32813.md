---
title: "Thermal and ground states from a reusable bath qubit"
description: "The original full-XX bath procedure, fresh full-state checks, directed finite-source bounds and complete conditional preparation costs."
---

:::{note} Completed bounded implementation, 23 November 2026

The original 17-frequency, 192-round procedure now has fresh primitive,
reset-composition and directed interval checks. Its averaged thermal state
has half trace distance **0.005779** from the true Gibbs state; ground mode
has distance **0.002241** from the ground projector. The new companion runs
actual small circuits and independent state comparisons.

These are results for the specified finite source and input. Ideal angle
bounds, binary64 diagnostics and physical assumptions remain separate.
The earlier failed validation and saved-only replay are preserved in the
archived in repository history.
:::

## How the bath prepares a mixed state

Prepare a bath qubit, evolve it with the system, and discard/reset it.
The system retains a reduced state, while the bath carries away information.
Ding, Zhan, Preskill and Lin analyze thermal and ground-state preparation
through this forward interaction {cite:p}`frontier_thermal_bath_2026`.
Their mixing and temperature/gap conditions belong to the mathematical
algorithm; this finite circuit has its own explicit output contract.

The implementation retains both parity sectors of XX, Gaussian pulses and
random bath frequencies. There is no bath acceptance branch. The
[same-H chain](reusable-bath-local-spin.md) extends the source construction
with separate one- and two-spin results. The
[Gaussian detailed-balance sampler](detailed-balance-gibbs.md) implements a
different generator with a nonzero coherent correction.

## The original procedure and its gates

With $\hbar=1$, system S, bath E and $\beta=1$, use

$$
H_S=Z_S/2,\quad H_E(\omega)=-\omega Z_E/2,\quad
H_\omega(t)=H_S+H_E(\omega)+0.08f(t)X_SX_E,
\quad f(t)=e^{-(t-8)^2/8},\quad 0\le t\le16.
$$

The width is $\sigma=2$. Every round draws a fresh frequency from the
17-point Gauss–Legendre representation of the uniform law on $[0,2]$.
The source and interval analysis retain the recorded 53-bit CDF/bath-cell
law. Thermal mode samples a bath bit with
$p_1(\omega)=1/(1+e^\omega)$; ground mode uses bath $|0\rangle$.
Reset followed by an optional X prepares the sampled bit. The coupling
proposal is fixed at $X_S$.

The system starts in $|0\rangle$, the excited state of $+Z/2$.
Each of $K=192$ rounds ends with bath discard/reset. Retain the final reduced
state or measure its Z output. With round unitaries $U_j$ and weights $w_j$,

$$
\Phi(\rho)=\sum_jw_j\operatorname{Tr}_E
[U_j(\rho\otimes\rho_E(\omega_j))U_j^\dagger],
\qquad \rho_K=\Phi^{192}(|0\rangle\langle0|).
$$

Independent choices every round give this channel power. A fixed exported
schedule gives a conditional state; repeating it does not implement the
averaged preparation or the later population-sampling contract.

Use $L=256$ midpoint Strang steps with $\Delta t=1/16$:

$$
e^{-iH_0\Delta t/2}
e^{-i0.08f(t_\ell)X_SX_E\Delta t}
e^{-iH_0\Delta t/2},\qquad H_0=H_S+H_E.
$$

Each free half emits $RZ_S(1/32)$ and $RZ_E(-\omega/32)$.
The central RXX angle is $0.01f(t_\ell)$, decomposed into H on both wires,
CX, RZ on the bath, CX and H on both wires. A step therefore has
**five RZ, four H and two CX** instructions. Rotations remain unsynthesized.

```{figure} ../../assets/generated/simulation/reusable-bath/fixture-thermal.svg
:name: simulation-reusable-bath-current-fixture
:alt: Two-wire source fixture with bath reset, X, explicit rotations and CX, and final system readout.

Original tiny two-step bath-bit-one source drawing. It explains the primitive
and discard/reset contract; the quantitative result uses GL17, 256 steps and
192 rounds.
```

The independently rebuilt even/odd sectors have detunings $(1-\omega)/2$
and $(1+\omega)/2$. Both the resonant and counter-rotating transitions are
checked. No target-density matrix becomes a quantum gate.

## Full-state comparisons and ideal bounds

Diagonal system/bath inputs remain system-diagonal under full XX and bath
discard. The parity recurrence thus determines the full state. The directed
calculation encloses finite-law transition probabilities and propagates them
through 192 rounds. Interval midpoints are used only for display.

The independently normalized targets are

$$
\rho_\beta=\frac{e^{-Z/2}}{\operatorname{Tr}(e^{-Z/2})}
=\operatorname{diag}(0.26894142137,0.73105857863),\qquad
\rho_g=|1\rangle\langle1|.
$$

| Mode | Averaged $\rho_{00}$, display | Half trace distance, display | Ideal finite-source state upper bound | Fixed-schedule raw half trace difference |
|---|---:|---:|---:|---:|
| Ground | 0.00224071 | 0.00224071 | 0.00224071 | 0.00316816 |
| Thermal | 0.27472036 | 0.00577894 | 0.00577894 | 0.01720216 |

The [fresh summary](../../assets/generated/simulation/reusable-bath-one-spin-resumed-20261123/summary.json)
contains full states, outward Z intervals, exact rational upper bounds and
fixed-schedule raw states. The
[certificate](../../assets/generated/simulation/reusable-bath-one-spin-resumed-20261123/certificate.json)
states the ideal finite-source argument. Fixed-schedule states and traces are
not renormalized to improve their errors.

The bounded literal checker applies actual round gates and bath resets with
its small classical backend, verifying source chronology and readout weights.
It does not run the full million-instruction pair of exports as one monolithic
quantum trajectory. The fresh combined bath suite passed **78 tests**, including
independent parity/density, SDK, reset and interval checks. The bounded producer
for both bath procedures exited 0 in **19.59 seconds**.

This closes the specified finite experiment. It gives no uniform result for
other Hamiltonians or temperatures, no new all-order continuum bridge and no
hardware error certificate. Earlier ODE/mesh proxies and failure records remain
in the historical page.

## Complete resources and confidence

Reserve two quantum wires and one output bit. A preparation has
$5KL$ RZ, $4KL$ H, $2KL$ CX, $K+2$ resets, one readout and
$x\in[0,K]$ thermal bath X instructions:

$$I=11KL+K+3+x.$$

| Instruction | Ground | Worst fresh thermal preparation |
|---|---:|---:|
| RZ | 245,760 | 245,760 |
| H | 196,608 | 196,608 |
| CX | 98,304 | 98,304 |
| Reset | 194 | 194 |
| System measure | 1 | 1 |
| Bath X | 0 | 192 |
| **Total** | **540,867** | **541,059** |

The older recorded thermal schedule has 55 X instructions, giving 540,922.
Its realized count cannot price a future fresh population. Classical draws,
coefficients and controller storage/time have separate costs. Ideal interaction
duration is $16K=3072$; it is not physical wall time.

For simultaneous Z means in both modes, reserve algorithm bias at most
0.011558, synthesis mean bias 0.01 and sampling radius 0.02. Hoeffding with
sampling failure 0.04 gives **23,026 complete preparations per mode**.
Hardware-event failure 0.01 is allocated over the whole population. The
conditional total failure is 0.05 and Z error is below **0.041558**.
The conservative ledger charges the thermal maximum to both modes:
**46,052 preparations**, **24,916,849,068 instructions** and **46,052 readouts**.
This is an unexecuted sampling projection.

The [resource contract](../../assets/generated/simulation/reusable-bath-one-spin-resumed-20261123/resource_contract.json)
requires actual phase-sensitive synthesis witnesses within operator error
$1/49{,}152{,}000$ per rotation per preparation, and hardware-event probability
at most $1/4{,}605{,}200$ per preparation. Synthesis bias is charged to the
preparation's mean; hardware failure is divided across the population.
Routing, idle/reset/readout time, code distance, factories, physical qubits
and runtime remain unpriced. The complete conditional ledger supplies inputs
to that engineering calculation without asserting a physical advantage.

```{include} ../../fragments/resources/original-bath.md
```

## Execute and inspect

The [current four-cell notebook](../../notebooks/current/simulation_reusable_bath_completion.ipynb)
authenticates current pins, executes a tiny reset circuit, checks its density
state independently and compares the full averaged/target states. Its code and
cell IDs retain the original bounded workload. All four current cells passed
in a fresh Python 3.12 kernel, with unchanged inputs and kernel cleanup.

{download}`Download the current one-spin notebook <../../notebooks/current/simulation_reusable_bath_completion.ipynb>`

Its authenticated certificate also displays an ideal-only sampling count of
29,958 per mode at joint sampling failure 0.01. That count has different
premises from the synthesis/hardware-aware 23,026-per-mode contract above;
neither population was executed.

From the repository, use an absent output directory:

```bash
PYTHONDONTWRITEBYTECODE=1 python -B scripts/generate_reusable_bath_procedures_portable.py \
  --protocol assets/generated/simulation/reusable-bath-same-h-resumed-20261123/protocol.json \
  --output .cache/my-bath-portable-check --max-seconds 240
```

The [portable caller](../../scripts/generate_reusable_bath_procedures_portable.py)
authenticates the recorded same-H protocol words and delegates to the unchanged
[producer](../../scripts/generate_reusable_bath_procedures.py), which runs both
procedures and emits growing chain sources. Its `--describe-protocol` mode
checks these inputs without a new run. Load the original one-spin protocol
**explicitly**, for example
`load_protocol(Path("assets/generated/simulation/reusable-bath/source/reusable_bath_protocol.json"))`
from the repository root. The zero-argument historical default does not locate
the tracked protocol in this checkout. The
[one-spin source](../../src/openquantum/simulation/reusable_bath_one_spin_source.py)
and independent reference modules expose genuine primitive construction.

The [manifest](../../assets/generated/simulation/reusable-bath-one-spin-resumed-20261123/manifest.json),
[execution summary](../../assets/generated/simulation/reusable-bath-one-spin-resumed-20261123/EXECUTION_EVIDENCE.json)
and [selected source pins](../../assets/generated/simulation/reusable-bath-one-spin-resumed-20261123/SOURCE_PINS.json)
identify the fresh evidence. The separate
[imported-source closure](../../assets/generated/simulation/simulation-source-closure-20261123/README.md)
records the static dependency audit. Restored source and new numerical bytes
have distinct provenance. The recorded environment is Python 3.12.14, NumPy
2.5.4, SciPy 1.18.1 and Qiskit 2.6.2 {cite:p}`sim_scipy_1181,sim_qiskit_262`.
The narrative and circuits are original; mathematical literature and
mechanized/general implementation proofs retain separate status.

## References

```{bibliography}
```
