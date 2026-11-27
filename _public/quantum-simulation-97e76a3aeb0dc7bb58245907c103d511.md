---
title: "Quantum simulation"
description: "Checked dynamics, open channels and finite Gaussian and reusable-bath thermal preparation with conditional resources."
---

## Motivation and intuition

Quantum simulation asks for a specified state transformation or an observable of a physical model. This umbrella separates three tasks because their inputs, quantum circuits, accuracy requirements and readout costs differ.

| Track | Task | Current evidence |
|---|---|---|
| [Hamiltonian dynamics](hamiltonian-simulation.md) | Approximate $e^{-iHt}$ or measure a stated observable after evolution | Checked product formulas, corrected and multiproduct circuits, [word-indexed Taylor LCU](simulation/word-taylor.md), [retargetable QSP](simulation/retargetable-qsp.md), [oblivious amplification](simulation/amplification.md) and interaction-picture variants; bounded logical and conditional physical studies |
| [Open systems](simulation/open-systems.md) | Implement a specified quantum channel or Lindblad evolution | Explicit damping, [one-spin splitting](simulation/lindblad.md) and [interacting chains](simulation/lindblad-chain.md); uniform ideal-channel workloads for two, three and four spins, with wider physical studies pending |
| [Thermal/Gibbs preparation](simulation/gibbs-preparation.md) | Prepare a thermal state, its purification, or estimate a thermal observable | Diagonal preparation and coherent filtering, the [Gaussian detailed-balance sampler](simulation/detailed-balance-gibbs.md), [original reusable bath](simulation/reusable-bath.md) and [same-H local chain](simulation/reusable-bath-local-spin.md); bounded full-state checks, guarded generators and separate conditional physical reports |

Each example fixes the physical model, input, units, requested output and measurement protocol. Hamiltonian dynamics uses explicit noncommuting Pauli models. Open-system dynamics includes absorbing decay and positive-time splitting of driven and interacting spin models. Thermal preparation separates exhaustive diagonal coefficient loading, a Bell-input filter with known-input reflection, a finite Gaussian sampler and chronological reusable-bath evolution. These tasks have different access, output and repetition contracts; their reported costs do not form an equal-task comparison.

The dense classical answers check actual gate/dilation/preparation circuits; they are not quantum algorithm implementations. Parameterized generators and simulators have separate limits. Classical weights for the diagonal thermal example also permit direct classical sampling, so that circuit supplies no efficiency claim.

Postselected circuits include acceptance/retry accounting. Complex QSP and word-Taylor dynamics have actual integer-round oblivious-amplification paths; the thermal filter has a separate known-input amplification circuit that preserves the accepted purification's direction and can overrotate. Deterministic amplification for these paths, unrestricted scalable thermal guarantees and uniformly certified synthesis remain open. Channel and thermal circuits distinguish retained state output from measured trials, count or disclose preparation/reset/discard/readout, and separate approximation, coherent synthesis, statistical error and physical faults. No example supplies a completed fault-tolerant application pipeline or a claimed hardware advantage.

## Fundamental methods and circuit demos

Use [product formulas and the executed spin-chain circuit](hamiltonian-simulation.md#fundamental-method-product-formulas) for unitary evolution; [dilation and its two-wire circuit](simulation/open-systems.md#fundamental-algorithm-and-small-circuit) for an irreversible channel; and [purification and its circuit](simulation/gibbs-preparation.md#fundamental-algorithm-and-small-circuit) for a thermal mixed state. Important methods have their own pages: [structured word-Taylor access](simulation/word-taylor.md), [QSP](simulation/qsp.md), [oblivious amplification](simulation/amplification.md), [one-spin Lindblad splitting](simulation/lindblad.md), [coupled-spin dynamics](simulation/lindblad-chain.md), [noncommuting thermal filtering](simulation/thermal-filter.md) and [known-input thermal amplification](simulation/thermal-amplification.md).

## Further algorithm families and recent thermal methods

The [Hamiltonian method map](hamiltonian-simulation.md#hamiltonian-method-map) extends the
original dynamics examples with bounded randomized methods,
[symplectic CPF4](simulation/general-cpf4.md),
[conditioned high-order multiproduct circuits](simulation/conditioned-multiproduct.md),
[left-grid Dyson access](simulation/interaction-dyson-left.md),
[structured controlled Dyson access](simulation/interaction-dyson-structured.md),
[hybrid Trotter/qDRIFT](simulation/hybrid-interaction.md) and
[hybrid qubitization](simulation/hybrid-qubitization.md) methods. Complete finite
circuits and independent output checks are distinct from the larger,
generation-only size catalogues. Large projected quantum-trial populations and matched
alternative-architecture comparisons remain unexecuted.

Recent Gibbs preparation has separate method pages. The
[Gaussian detailed-balance sampler](simulation/detailed-balance-gibbs.md),
following *Efficient quantum thermal simulation*
{cite:p}`frontier_thermal_chen_2025`, implements finite Gaussian access,
nonzero coherent correction, Taylor/OAA completion and discard/reset of every
environment outcome. Complete reduced-channel checks support a one-spin
Gibbs endpoint and an interacting two-spin refinement. Finite filtering and
correction bias, problem-dependent mixing, generator limits and the separate
conditional synthesis/physical models remain explicit.

The
[forward evolution with a reusable bath qubit](simulation/reusable-bath.md),
following *Simple and efficient end-to-end quantum thermal and ground state
preparation* {cite:p}`frontier_thermal_bath_2026`, and the
[same-H local-spin-chain companion](simulation/reusable-bath-local-spin.md)
construct chronological system–bath evolution with fresh bath choices and
discard/reset. Averaged thermal and ground outputs are checked as full
density states against independently computed Gibbs and ground targets.
Fixed schedules remain separate conditional outputs with their own errors.
The chain generator reaches 64 spins, while numerical accuracy checks stop at
two. Complete projected preparation populations have not been executed.
The conditional physical models charge native words, reset/readout, routing,
controller, factory and idle exposure; their conservative envelopes have no
candidate meeting the stated hardware allowance. This finite outcome gives
neither a hardware advantage nor a general impossibility result.

Mixing time, temperature, access and low-energy assumptions remain part of
each task. No universal mixing, arbitrary low-temperature guarantee,
all-order continuum bridge, hardware calibration or mechanized proof is
claimed. General coefficient/host timing and alternative layouts remain
outside the supplied physical models.

## End-to-end resource analysis

### Scaling parameters

Hamiltonian dynamics depends on system size, term structure, time and accuracy. Open-system work adds jump operators, channel discretization and fresh environment cost. Thermal preparation adds inverse temperature, normalization, acceptance where applicable and channel repetition or mixing. The diagonal thermal loader explicitly takes exponential classical work; the noncommuting filters and newer samplers have bounded access and simulation contracts. Each track keeps its own space/time ledger and simulator limits. Their finite outputs do not establish one common size-dependent physical frontier.

The [Hamiltonian-dynamics report](hamiltonian-simulation.md#end-to-end-resource-analysis) connects logical workloads with bounded conditional physical studies for product formulas, CPF4, conditioned multiproduct, QSP and original left-grid Dyson access. Structured Taylor and interacting-channel pages also provide prescribed size/time/accuracy workloads. The retargetable-QSP and thermal-spectral pages include actual Clifford+T measured circuits and complete-attempt physical ledgers for one and two spins. Gaussian and reusable-bath pages add separate conditional native-count and physical models for complete preparation workloads. All three tracks retain explicit limits; larger physical studies remain pending where reset, conditioning or synthesis contracts are unsupported.

| Track | Required output contract | Costs that must remain explicit |
|---|---|---|
| Hamiltonian dynamics | Unitary/state evolution or a measured observable at a stated time | Preparation, access, approximation, synthesis, postselection/amplification, measurements and repetitions |
| Open systems | A specified channel/state or observable | Environment/dilation preparation, reset/discard, channel approximation and measurement |
| Gibbs preparation | A density operator, purification or thermal observable | Temperature, Hamiltonian access, normalization/overlap assumptions, preparation and success costs |

These are different tasks. A cosine filter is not full complex evolution, and a classical matrix exponential is a reference rather than a quantum preparation algorithm. Align the task and accuracy before comparing costs.

Use separate approximation, sampling and physical-fault budgets. The static arbitrary-rotation adapter supplies conditional mean-fit projections. A separate serialized instrument model charges reset, readout, controller, idle and factory work for its checked bounded circuits. Actual synthesis sequences in that model still rely on numerical guards and stated routing/layout premises; they do not certify hardware confidence. The [fault-tolerance appendix](../appendices/fault-tolerance.md) explains these boundaries.

[Verification](#verification-and-formalization) · [Frozen illustrative hardware profiles](grover.md#end-to-end-resource-analysis)

## Verification and formalization

[Hamiltonian-dynamics verification](hamiltonian-simulation.md#verification-and-formalization) records the available circuit, operator/state, postselection and polynomial checks. Its evidence includes complex QSP and probabilistic amplification; certified physical synthesis, deterministic amplification and a formal proof remain absent.

Open-system circuits are compared with independent Kraus, Bloch-equation and Liouvillian references. Checks preserve the selected input, rates, time, observable and error metric, and distinguish a complete channel from a selected measurement branch. Additional Choi checks test complete positivity and trace preservation on the bounded models.

Thermal preparation compares actual prepared states and observables with normalized matrix-exponential targets at the same Hamiltonian and temperature. The Gaussian and reusable-bath checks retain complete reduced states and all environment outcomes; averaged and fixed-schedule outputs are separate. Classical preprocessing, normalization, acceptance and purification assumptions remain visible. Guarded source generation does not establish general many-body channel access or scalable Gibbs guarantees. No reproduced Lean formalization or uniform synthesis certificate is included.

[Physics background](../appendices/quantum-physics.md) · [Mathematics](../appendices/mathematics.md) · [Evidence policy](../verification.md)
