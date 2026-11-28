---
title: "Sine and Kaiser filters with a retained quantum output"
description: "Windowed phase-estimation circuits that keep accepted system states, with complete outcome checks and preparation, retry and fault-tolerant resource accounting."
downloads:
  - file: ../../notebooks/window_filter_output.ipynb
    title: "Executable retained-output notebook"
  - file: ../../assets/generated/window-filter-output/packet.zip
    title: "Recorded circuits, all output branches and original source"
  - file: ../../assets/generated/window-filter-output/large-source.zip
    title: "Generated 32-system-qubit, eight-bit-clock source"
  - file: ../../assets/generated/window-filter-output/resource-code.zip
    title: "Standalone native compilation and conditional resource estimator"
  - file: ../../assets/generated/openquantum-code.zip
    title: "Current implementation and scalable generators"
---

## Motivation and intuition

Phase estimation can prepare a quantum state as well as estimate a number.
Prepare a superposition of energy eigenstates, run phase estimation, and accept
only clock values in a desired spectral region. The accepted register contains
the corresponding filtered quantum state. Sine and Kaiser clock amplitudes
change the leakage outside that region. They also change the probability of
acceptance and the cost of preparing the clock
{cite:p}`frontier_qpe_filter_2026`.

This page implements the paper's classical postselection variant: measure the
complete clock word, reset the clock, and retain the original system register
if the word passes the cutoff. A rejection resets the system and starts a new
complete attempt. The accepted state can undergo further quantum operations;
it is not replaced by a classically computed density matrix.

The recorded study contains six complete one- and two-system-qubit instruments,
all 48 clock-word branches, and 27 larger source-generation rows. Current code
also permits a separate retry allowance so a whole-output confidence budget
can include synthesis and physical faults. The checked Hamiltonian is a
classically easy product family, intended to make access, phases and output
semantics inspectable.

## Fundamental algorithm and important variants

Write the actual implemented unitary as

$$U|E_j\rangle=e^{2\pi i\varphi_j}|E_j\rangle,\qquad
  |\psi\rangle=\sum_j c_j|E_j\rangle.$$

For $N=2^m$, the clock preparation has nonnegative, normalized amplitudes
$a_\ell$. Center the unitary at $\varphi_c$, apply the literal controlled
powers, and apply the inverse QFT. Measuring clock word $y$ applies the
system Kraus operator

$$
 K_y=\sum_j g_y(\varphi_j-\varphi_c)|E_j\rangle\langle E_j|,
 \qquad
 g_y(x)=\frac1{\sqrt N}\sum_{\ell=0}^{N-1}
       a_\ell e^{2\pi i\ell(x-y/N)}.
$$

The accepted set is the positive prefix $0\le y\le y_c$. The demonstration
uses $m=3$ and $y_c=1$. For input density matrix $\rho$, acceptance and the
state obtained when the measured word is forgotten are

$$
 p_{\rm acc}=\sum_{y=0}^{y_c}\operatorname{Tr}(K_y\rho K_y^\dagger),
 \qquad
 \rho_{\rm acc}=
 \frac{\sum_{y=0}^{y_c}K_y\rho K_y^\dagger}{p_{\rm acc}}.
$$

Summing density terms is essential. A coherent sum of different $K_y$ is a
different filter. The implementation also retains the individual measured-word
states, including rejected outcomes, before applying cleanup.

The three clock windows are

$$
 a_\ell\propto
 \begin{cases}
  1,&\text{uniform},\\
  \sin(\pi\ell/N),&\text{sine},\\
  I_0\!\left(\beta\sqrt{1-(2\ell/N-1)^2}\right),&\text{Kaiser}.
 \end{cases}
$$

The sine and Kaiser circuits use the actual uniformly controlled rotation
loader already described in [windowed QPE](windowed.md)
{cite:p}`window_mottonen_2004`. It costs $O(N)$ gates. This implementation does
not infer an efficient QSVT or MPS loader merely from the window's name.

Coherent success amplification is an important alternative. It preserves a
quantum success predicate and uses reflections and inverse preparation,
potentially reducing the cost of small acceptance probabilities. The
[amplitude-amplification chapter](../grover/fixed-point.md) explains the required
extra operations. The present source executes the complete classical
postselection controller; its retry counts cannot be transferred to a
coherently amplified circuit.

## Actual Hamiltonian access and small circuit

The source builds a tilted onsite eigenbasis $B=R_y(\pi/3)$ and the actual
dimensionless Pauli Hamiltonian

$$H_n=(\varphi_c+\Delta/2)I-
 \frac{\Delta}{4n}\sum_{j=1}^n(Z_j+\sqrt3 X_j).$$

Using the paper's positive-evolution convention, $U_n=e^{2\pi iH_n}$ is

$$
 U_n=e^{2\pi i\varphi_c}
 B^{\otimes n}
 \left(\bigotimes_{j=1}^n
       \operatorname{diag}(1,e^{2\pi i\Delta/n})\right)
 (B^\dagger)^{\otimes n},
 \qquad \varphi_c=3/16,\quad\Delta=3/10.
$$

Every system wire participates. Input preparation uses explicit Ry/Rz/Ry
gates and gives the center eigenstate population $3/4$ in the ideal model.
The generator supplies the actual basis rotations and phase gates. It does
not insert eigenvalues, an opaque matrix exponential, or an eigenstate loader
as a quantum oracle.

The centering scalar is inserted before controlling the unitary. Dropping
that scalar would change relative phases between the clock branches. The
source and primitive exports retain their global-phase metadata.

![Complete two-bit-clock source, with input reset, clock readout and conditional system cleanup](../../assets/generated/window-filter-output/packet/results/small-source-circuit.svg)

The notebook checks the all-word Kraus operators against an independent scalar
Fourier calculation. It then runs the complete reset-bearing circuit from a
deliberately dirty joint density input. Accepted branches receive two
Hadamards on the same retained backend; rejected branches finish at the
all-zero reset state. All six recorded examples have independent output,
cleanup and continuation checks, with maximum observed residual below
$4.4\times10^{-13}$.

```{include} ../../assets/generated/window-filter-output/packet/results/summary.md
```

![Acceptance and output population at the fixed one-qubit instance](../../assets/generated/window-filter-output/packet/results/acceptance-and-output.svg)

Acceptance and state quality are separate. At two system qubits, the same
three-bit cutoff accepts part of the first excited sector. The resulting
center population is about $0.79$, rather than the one-qubit sine example's
$0.999$. As $n$ grows, the phase gap is $\Delta/n$; a fixed clock size cannot
promise fixed ground-state quality.

## End-to-end resources and fault tolerance

One complete attempt includes initial system/clock reset, actual input and
window preparation, $N-1$ controlled base calls, inverse QFT, all $m$ clock
readouts, clock cleanup, a classical accept/reject decision, and conditional
system reset. Accepted data is retained, without measuring it. The source
ledger distinguishes successful and rejected paths.

For a coherent prefix with $G$ primitive operations, the successful path has
$G+n+3m$ operations. Rejection adds $n$ system resets. The scaling is

$$
 Q_{\rm logical}=n+m,\qquad
 G_{\rm attempt}=O(n2^m+2^m+m^2),\qquad
 G_{\rm capped}=O(RG_{\rm attempt}),
$$

plus $O(Rm)$ classical comparison/stop work. The explicit source counts,
quantum dependency depths and accepted/rejected paths are in
[the scaling CSV](../../assets/generated/window-filter-output/packet/results/scaling.csv).
The 27 rows are generated circuits and counts, rather than larger density
simulations.

The current larger-source CLI also supplies an explicit product-control
variant: each controlled onsite Ry/phase/Ry term is expanded into 13 elementary
operations, with an additional controlled scalar phase. Full small operators,
including their complex phase, agree with the generic constructor. This
admits the actual 40-wire source within its primitive cap instead of relying
on a generic control-expansion proxy. Its
[larger source example](../../assets/generated/window-filter-output/large-source.zip)
contains 255 controlled base calls and no density simulation. The recorded
six-case table and physical supplement use the original generic-control
source; their prices are not transferred to this different gate stream.

An exact-model retry bound follows when the target eigenstate has zero detuning ($\varphi_0=\varphi_c$) with center overlap at least $\eta$ and
$N\max_\ell a_\ell^2\le C$: since zero is accepted and $|g_0(0)|^2\ge 1/C$,
$p_{\rm acc}\ge\eta/C$ (an off-center eigenstate requires an explicit detuning margin). Thus choose the smallest admitted $R$ for which
$(1-\eta/C)^R\le\delta_{\rm retry}$. The implemented conservative constants
are $C=1$, $2$, and $2/(1-\beta/7)^2$ for uniform, sine and Kaiser respectively.
They are not fitted to the observed success probabilities.

A retry allowance of $0.005$, with $\eta=1/2$ and Kaiser $\beta=4$, gives
caps 8, 19 and 113. This leaves $0.005$ of a total $0.01$ failure allowance
for realization and physical errors. The original recorded caps 7, 17 and 98
used the entire $0.01$ for ideal retries; they supply no extra physical
confidence. The current controller and scalable generator accept the separate
retry allowance and recount every added attempt.

For a surface-code scenario, the data footprint has the form
$(n+m)(2d^2-1)$ physical qubits plus factories, transport and retained-state
workspace. Runtime includes synthesized rotation words, complete reset/readout,
factory supply, feedback and classical decisions. Choosing $d$ depends on the
whole capped workload's exposure, rather than on one successful trial. Current
bounded compilation and conditional model results are supplied in the
resource supplement below; numerical source/window and noise assumptions
remain explicit.

```{include} ../../assets/generated/window-filter-output/resources-summary.md
```

Holding $n$ fixed while increasing spectral resolution gives $N=O(1/\Delta_\varphi)$.
Holding clock size fixed while varying $n$ is a different study: the gap,
window response and conditional output quality also change. Native gate
counts and factory parameters must be recomputed at matched accuracy and
success before comparing a different window loader or fault-tolerant scheme.

## Reproduction, simulation and formal resources
```bash
# Regenerate the six bounded instruments and their figures in a new directory.
python scripts/generate_window_filter_output.py --output artifacts/window-filter-fresh
pytest tests/test_window_filter_output.py

# Materialize a larger source without density simulation.
python scripts/generate_window_filter_circuit.py --targets 32 --phase-bits 8 \
  --window sine --output artifacts/window-filter-n32-m8
```

The [current notebook](../../notebooks/window_filter_output.ipynb) runs the tiny
source, checks every output and retained-state continuation, and exposes an
optional Kaiser-beta control in a live kernel. The static book renders saved
outputs. All eight current code cells passed a locked Python 3.12.14 Jupyter
kernel; the [execution record](../../assets/generated/window-filter-output/notebook-execution.json)
separates that check from the archived raw notebook and physical-model study.
Simulation admits at most six coherent qubits and an explicit
density-work budget; source generation admits up to 32 target wires and eight
clock bits, subject to primitive/output caps. These are separate limits.

Qiskit 2.6.2 supplies circuits, lowering and statevector/density operations
under Apache-2.0 {cite:p}`prim_qiskit_2_6_2`. NumPy 2.5.4 supplies arrays and
seeded classical draws from the checked ideal laws; Matplotlib 3.11.2 supplies
the original figures. The implementation and independent Fourier reference
are original MIT code. The immutable download records the exact versions,
source hashes and installed license notices.

The independent classical Fourier calculation is a runnable implementation
check, not a proof-assistant theorem. No Lean or Rocq formalization is claimed
for this source. General chemistry performance and a uniform hardware
confidence certificate remain beyond the bounded demonstration.

```{include} ../../fragments/resources/20261125/qpe-energy-window-product.md
```

## References

```{bibliography}
```
