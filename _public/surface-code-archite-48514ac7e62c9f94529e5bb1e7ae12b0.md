---
title: "Surface-code fault-tolerant architecture"
description: "Rotated surface-code patches, code distance scaling, lattice surgery, routing layout overhead, and magic-state distillation versus cultivation."
---

## From logical circuits to physical processors

An ideal quantum circuit specifies unitary operations on noiseless qubits. Real physical qubits experience gate infidelities, readout errors, crosstalk, and decoherence during idle cycles. Fault-tolerant quantum computation bridges this gap by encoding each logical qubit across an array of physical qubits and repeatedly measuring local parity-check stabilizers (syndromes) to detect and correct errors without collapsing the encoded quantum state {cite:p}`ft_fowler_2012,ft_dalzell_2025`.

The **rotated surface code** has emerged as the baseline fault-tolerant architecture across superconducting, neutral-atom, and trapped-ion roadmaps because it requires only nearest-neighbor two-dimensional connectivity, tolerates high circuit-level physical error rates near $p_{\mathrm{th}} \approx 1\%$, and supports fast real-time syndrome decoding {cite:p}`ft_fowler_2012,ft_beverland_2022`. This chapter develops the architectural anatomy of a surface-code computer—code patches, distance scaling, lattice surgery, routing overhead, and magic-state production—that underpins the quantitative resource estimates throughout this handbook.

## Rotated surface-code patches and distance scaling

A single rotated surface-code patch of **code distance** $d$ (an odd integer $d \ge 3$) encodes $k = 1$ logical qubit using $d^2$ physical data qubits arranged on a $d \times d$ square grid interleaved with $d^2 - 1$ syndrome-measurement ancilla qubits, for a total patch footprint of

$$
n_{\mathrm{patch}}(d) = 2d^2 - 1 \approx 2d^2 \text{ physical qubits per logical patch.}
$$

The code distance $d$ is the minimum weight (number of single-qubit Pauli operators) of an undetectable logical error chain connecting opposite boundaries of the patch: rough boundaries terminate logical $X_L$ strings and smooth boundaries terminate logical $Z_L$ strings.

One **surface-code cycle** measures every weight-4 (interior) and weight-2 (boundary) $X$- and $Z$-type stabilizer in parallel via a depth-4 CNOT schedule, single-qubit Hadamard rotations, and ancilla readout/reset. With single-qubit gate time $t_{1q}$, two-qubit gate time $t_{2q}$, and measurement time $t_{\mathrm{meas}}$, the QDK surface-code cycle model {cite:p}`ft_beverland_2022` evaluates one syndrome cycle as

$$
t_{\mathrm{cycle}} = t_{1q} + 4\,t_{2q} + t_{\mathrm{meas}}.
$$

For the handbook's baseline superconducting profile ($t_{1q} = t_{2q} = 100\text{ ns}$, $t_{\mathrm{meas}} = 500\text{ ns}$), one syndrome cycle takes exactly $t_{\mathrm{cycle}} = 1{,}000\text{ ns} = 1\,\mu\mathrm{s}$.

Below threshold ($p < p_{\mathrm{th}}$), the logical error rate per logical qubit per syndrome cycle is exponentially suppressed in $d$:

$$
p_L(d) = \alpha \left(\frac{p}{p_{\mathrm{th}}}\right)^{(d+1)/2},
$$

where the baseline QDK rotated surface-code parameters use crossing prefactor $\alpha = 0.03$ and threshold $p_{\mathrm{th}} = 0.01$ {cite:p}`ft_beverland_2022`. Every increment of $d$ by $+2$ reduces the logical error rate by a factor of $p_{\mathrm{th}}/p$: a $10\times$ suppression per step at $p = 10^{-3}$, and a $100\times$ suppression per step at $p = 10^{-4}$.

| Physical error rate $p$ | Suppression factor $p_{\mathrm{th}}/p$ | Distance for $p_L \le 10^{-6}$ | Distance for $p_L \le 10^{-10}$ | Physical qubits per patch ($2d^2 - 1$) at $p_L \le 10^{-10}$ |
|---:|---:|---:|---:|---:|
| $10^{-3}$ | $10\times$ | 9 | 17 | 577 |
| $3\times 10^{-4}$ | $33.3\times$ | 7 | 11 | 241 |
| $10^{-4}$ | $100\times$ | 5 | 9 | 161 |
| $10^{-5}$ | $1{,}000\times$ | 3 | 5 | 49 |

Because logical error rates drop exponentially with $d$ while patch footprint grows quadratically ($2d^2$), even a $3\times$ improvement in physical gate error rate reduces the physical-qubit footprint dramatically. On the frozen 3-qubit Grover baseline (28 $T$ states, 2 serial trials, 1% total failure target), lowering $p$ from $10^{-3}$ to $10^{-4}$ reduces data code distance from $d=21$ to $d=7$ and cuts total physical qubits by **$8.1\times$** (from 26,092 to 3,204); reaching $p = 10^{-5}$ drops distance to $d=3$ and eliminates magic-state distillation altogether (205 physical qubits).

(explorer-surface-code)=
## Interactive exploration: surface-code physical footprint & Pareto scaling

Adjust the logical qubit count $Q_L$, non-Clifford T-count, and physical error rate $p$ below to explore how code distance $d$, data patch overhead, and parallel magic-state factories shape the physical qubit vs. runtime Pareto frontier.

::::{div}
:class: explorer-frame

```{iframe} /OpenQuantumAlgorithms-site/interactive/surface-code.html
:width: 100%
:title: Surface-code physical footprint and Pareto explorer
```

::::

## Lattice surgery and routing overhead

Transversal CNOT gates between two planar surface-code patches require non-local physical interactions across overlapping layers. On a strictly 2D nearest-neighbor chip, fault-tolerant logical entangling gates are instead executed by **lattice surgery** {cite:p}`ft_horsman_2012,ft_litinski_2019`: adjoining boundaries of two patches are merged into a single larger patch for $d$ syndrome cycles (measuring their joint multi-qubit Pauli operator $Z_1 Z_2$ or $X_1 X_2$ fault-tolerantly) and then split back apart.

One fault-tolerant logical lattice-surgery operation therefore defines the natural unit of fault-tolerant time, the **logical cycle** (or "tock"):

$$
T_{\mathrm{logical}} = d \cdot t_{\mathrm{cycle}}.
$$

Crucially, **logical algorithm qubits are not the full logical patch count**. To connect arbitrary pairs of data patches via lattice surgery without colliding paths, a planar layout must allocate dedicated **routing ancilla corridors** and temporary measurement patches alongside the data patches {cite:p}`ft_litinski_2019,ft_beverland_2022`. Under QDK's Parallel Synthesis Sequential Pauli Computation (PSSPC) layout model, an algorithm with $Q_{\mathrm{alg}}$ logical qubits requires roughly

$$
Q_{\mathrm{compute}} \approx 2 Q_{\mathrm{alg}} + \lceil \sqrt{8 Q_{\mathrm{alg}}} \rceil + 1
$$

logical patches in the compute block (plus additional buffer patches for small registers). On the 3-qubit Grover circuit ($Q_{\mathrm{alg}} = 3$), PSSPC allocates **$12$ logical compute patches**—a $4\times$ routing overhead on tiny circuits that amortizes toward $\approx 2\times$ at hundreds of logical qubits. This routing overhead is explicitly included in every QDK physical estimate in this handbook rather than hidden behind idealized all-to-all logical counts.

## Why non-Clifford gates dominate: distillation vs. cultivation

By the Eastin–Knill no-go theorem, no quantum error-correcting code can implement a universal gate set purely transversally {cite:p}`ft_eastin_knill_2009`. In the surface code, Clifford operations ($H, S, CX$, and Pauli-product measurements) are compiled away or executed natively via lattice surgery and Pauli-frame tracking {cite:p}`ft_litinski_2019`. Universal computation requires a non-Clifford gate—typically the $T = \operatorname{diag}(1, e^{i\pi/4})$ gate (or a Toffoli / $CCZ$ gate)—injected via **gate teleportation** using a distilled magic state $\lvert T\rangle = (\lvert 0\rangle + e^{i\pi/4}\lvert 1\rangle)/\sqrt{2}$.

### Magic-state distillation factories

Raw physical state injection produces a noisy logical $\lvert T\rangle$ state with infidelity $\sim O(p)$. **Magic-state distillation** consumes multiple noisy magic states inside a Clifford error-detecting code (such as the 15-to-1 Reed–Muller protocol) to output fewer states with cubically suppressed error $p_{\mathrm{out}} \approx 35\,p_{\mathrm{in}}^3$ {cite:p}`ft_bravyi_kitaev_2005,ft_litinski_distillation_2019`. Because factories run internally at smaller code distances ($d_X, d_Z, d_m$) tuned to the asymmetric error channels of the 15-to-1 circuit, compact factory layouts save an order of magnitude over early naive estimates {cite:p}`ft_litinski_distillation_2019`.

Even so, distillation factories routinely dominate the physical footprint of small and medium fault-tolerant circuits. On the frozen 3-qubit Grover baseline at $p = 10^{-3}$ (min-qubit point, $d=21$), the 12 compute patches occupy **10,572 physical qubits**, whereas the 4 parallel round-based distillation factories occupy **15,520 physical qubits** (59.5% of the entire machine). Driving runtime down by adding parallel factory copies pushes the factory share above 97% (54,320 factory qubits vs. 1,164 compute qubits at $d=7$).

### Magic-state cultivation

**Magic-state cultivation** (Gidney, Shutty, and Jones {cite:p}`ft_gsj_2024`) replaces multi-patch distillation for moderate error targets ($p_L \gtrsim 10^{-9}$) by preparing a magic state on a tiny color-code patch ($d_c = 3$ or $5$), checking its transversal Clifford $H_{XY}$ stabilizer repeatedly with aggressive postselection (discarding any attempt that flags an error), and grafting the surviving high-fidelity state directly onto a larger rotated surface-code patch.

- **Regime of dramatic gains:** For workloads whose required $T$-state error rate lies at or above $p_L \sim 10^{-9}$ (covering up to $\sim 10^6$–$10^7$ $T$ gates), cultivation shrinks factory footprint by an order of magnitude. On the matched frozen 3-qubit Grover circuit at $p = 10^{-3}$, QDK's native `GSJ24Factory` cultivation model cuts total physical qubits from **26,092** to **1,618** ($16.1\times$ smaller) while running faster ($0.434\text{ ms}$ vs. $1.302\text{ ms}$).
- **Validity boundary:** Because postselection survival probability drops steeply with cultivation distance $d_c$ and physical noise $p$, standalone cultivation hits a practical fidelity floor around $p_L \sim 10^{-9}$ at $p = 10^{-3}$. Deep fault-tolerant algorithms consuming $10^9$–$10^{12}$ $T$ gates (such as RSA-2048 factoring or large-molecule chemistry) must still concatenate cultivated states into a lightweight distillation stage to reach $p_L \le 10^{-12}$.

## Beyond planar surface codes: qLDPC and yoked memories

Planar surface codes encode only $k = 1$ logical qubit per $2d^2$ physical qubits—an asymptotically vanishing code rate $k/n = O(1/d^2)$. Recent fault-tolerant memory codes improve this encoding rate substantially:

- **Bivariate-bicycle (BB) qLDPC codes** (Bravyi et al. {cite:p}`ft_bravyi_bb_2024`): Check-weight-6 toric-like codes such as the $\llbracket 144, 12, 12\rrbracket$ Gross code encode $12$ logical qubits in $288$ physical qubits (144 data + 144 check qubits)—roughly $10\times$ higher memory density than distance-12 surface codes at comparable $p \sim 10^{-3}$ thresholds—at the cost of long-range physical couplers (two non-local connections per qubit) and more complex belief-propagation / ordered-statistics decoding (BP-OSD).
- **Yoked surface codes** (Gidney et al. {cite:p}`ft_gidney_yoked_2025`): Concatenate rows or grids of smaller 2D surface-code patches with outer parity checks ("yokes") measured via lattice surgery, reducing idle memory overhead by $2$–$4\times$ while preserving strictly 2D local hardware connectivity.

Because universal low-latency computation directly inside high-rate qLDPC blocks remains difficult, near-term architectural proposals pair a **high-rate qLDPC or yoked memory block** (for idle algorithm registers) with a **rotated surface-code compute bus** (where active operands are teleported via lattice surgery for logical operations and $T$-gate injection). As quantified in [Matched co-design comparisons](codesign-comparisons.md), hybrid memories provide **zero benefit** on small compute-only circuits like 3-qubit Grover (where 100% of patches are actively computing), but cut total physical qubits by **$1.6\times$–$3.7\times$** on 100-logical-qubit memory-heavy workloads even after accounting for compute-bus routing and higher decoder latency.

## References

```{bibliography}
:filter: docname in docnames
```
