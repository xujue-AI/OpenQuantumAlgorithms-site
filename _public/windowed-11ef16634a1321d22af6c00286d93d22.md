---
title: "Windowed phase estimation"
description: "Explicit uniform, sine and Kaiser clock preparation, literal controlled access, independently checked phase laws and complete fresh-trial accounting."
downloads:
  - file: ../../notebooks/windowed_qpe.ipynb
    title: "Windowed-QPE notebook"
  - file: ../../assets/generated/windowed-qpe-physical-body/download.zip
    title: "Saved surface-code body supplement"
---

## Motivation and intuition

Textbook QPE starts from equally weighted clock states. Its finite Fourier transform produces a narrow main peak and oscillating tails. Shaping the clock amplitudes changes that spectral leakage. A sine or Kaiser clock can suppress distant tails while broadening the central peak; the best window depends on the error interval and the cost of preparing it {cite:p}`frontier_qpe_filter_2026`.

:::{note} Implemented scope

Uniform, sine and Kaiser clocks have actual rotation/CX preparation circuits and repeated controlled evolution. The fixed six-clock-bit, one-target-wire examples have bounded ideal circuit, dirty-input reset, full-complex-state and independent Fourier checks. Three seeded outputs sample those checked ideal laws. Source scaling exports are generation/accounting evidence, separately from exponential simulation. The conditional confidence argument assumes exact windows/access and a declared realization-error allowance. The [retained-output companion](window-filter-output.md) adds complete quantum filtering instruments, retry controllers and a bounded native/surface-code resource study. Concrete rotation certificates for this page's phase-confidence protocol, hardware confidence and efficient MPS/QSVT window preparation remain separate requirements.
:::

## Fundamental algorithm and conventions

Let $N=2^m$ and supply a prepared eigenstate $U|\psi\rangle=e^{2\pi i\phi}|\psi\rangle$. Replace the clock Hadamards by

$$|\chi_W\rangle=\sum_{j=0}^{N-1}a_j|j\rangle,\qquad \sum_j a_j^2=1.$$

The three implemented real windows use the discrete conventions of Sakuma and colleagues {cite:p}`frontier_qpe_filter_2026`:

| Window | Clock coefficient before normalization | Preparation used here |
|---|---|---|
| Uniform/rectangular | $1$ | $m$ H gates |
| Sine | $\sin(\pi j/N)$ | Full-table RY/CX loader |
| Kaiser | $I_0(\beta\sqrt{1-(2j/N-1)^2})$ | Full-table RY/CX loader, $0\le\beta\le4$ |

Our $\beta$ equals the paper's $\pi\alpha$. It is a bounded window parameter, not a temperature or failure probability. This grid differs from the symmetric $N-1$ coordinate convention of a generic classical Kaiser-window routine. The sine's $a_0=0$ is an **ideal coefficient property**; binary64 RY angles do not prove an exactly zero prepared branch.

For each clock bit $b$, the circuit applies the supplied controlled $U$ literally $2^b$ times. It then applies the full inverse QFT and measures all $m$ clock bits. It never substitutes a known-phase $P(2^b\theta)$ shortcut for repeated general access. An independent finite Fourier sum gives

$$p_W(y\mid\phi)=\frac1N\left|\sum_{j=0}^{N-1}a_j e^{2\pi i j(\phi-y/N)}\right|^2.$$

For a spectral mixture, the output is the weighted sum of these laws. That mixture is checked separately; its desired-eigenstate overlap is an application input, not inferred from a narrow phase peak.

## Actual window preparation

The implementation constructs a binary probability tree from $a_j^2$. At each target bit, a prefix has left/right subtree masses $L,R$ and needs $\theta=2\operatorname{atan2}(\sqrt R,\sqrt L)$. A zero left mass gives $\theta=\pi$; an unreachable zero-total prefix may use zero rotation. Higher bits are prepared before lower bits, with little-endian integer coordinates retained.

Each uniformly controlled RY layer is implemented using its Walsh-transformed angles in cyclic Gray order: RY, the CX for the next Gray edge, and so on. The final CX closes the cycle and restores the parity. This follows the controlled-rotation construction viewpoint {cite:p}`window_mottonen_2004`; all code and diagrams here are original. No `Initialize`, opaque `StatePreparation` or dense unitary supplies the clock.

Sine and nonzero-beta Kaiser clocks have exactly $N-1$ RY gates and $N-2$ CX gates. A uniform clock, including beta-zero Kaiser, uses $m$ H gates. The generic coefficient/tree/Walsh work is $O(Nm)$ classical time and $O(N)$ storage. These are full-table implementations. They do not inherit an efficient preparation cost from a vector or a compositional resource call graph.

![The original complete m3/n1 sine-window demonstration, lowered to gates with explicit initial resets and clock readout](../../assets/generated/windowed-qpe/circuit.svg)

The small figure uses $m=3$, $n=1$ and $\phi=0.3$ so the whole circuit is visible. It is an implementation check, with no three-bit confidence claim. The complete primitive export is [available as phase-preserving QASM](../../assets/generated/windowed-qpe-phase-safe/small-sine-demo.qasm).

## Checked six-bit comparison and classical simulation

The prescribed comparison has $m=6$, one target wire, phase $0.3$ and Kaiser $\beta=4$. Its supplied access is $U_n=\bigotimes_{i=1}^nP(2\pi\phi/n)$, with an actual X preparation of $|1\rangle^{\otimes n}$. Every target is active. This commuting family is a pedagogical correctness model, with no application-advantage claim.

Each complete fresh trial starts with resets on all $m+n$ wires and ends with all clock readouts. The validator checks the coherent gate state, primitive lowering and the independent Fourier law. A density-matrix check starts from an all-plus dirty input and executes the literal initial resets, verifying their ideal semantics rather than assuming that the input was already zero. Physical encoder/reset noise remains outside these ideal checks.

![Explicit clock windows and checked phase-readout probabilities](../../assets/generated/windowed-qpe/phase-distributions.svg)

```{include} ../../assets/generated/windowed-qpe/summary.md
```

The uniform window recovers a grid phase exactly in the ideal model; shaped windows generally do not. The off-grid example therefore does not establish dominance at all phases. The record retains actual output probabilities, fixed seeds 7/8/9, all fresh phase words, median outputs, comparison residuals and the complete measured gate streams. Sampling here means classical samples of checked ideal probabilities, not device shots or an empirical confidence certificate.

## Conditional phase confidence and repetitions

Fix a circular good radius $\epsilon_\phi=b/N$ with integer $b\ge2$. For a nonnegative unimodal clock, discrete summation by parts bounds the Fourier numerator by $2a_{\max}/|1-e^{2\pi i d}|$. With $\sin(\pi|d|)\ge2|d|$ on the circular half-interval and two shifted-lattice integral tails,

$$\Pr(|\widehat\phi-\phi|_{\rm circle}\ge b/N)\le q_W=\frac{C_W}{2(b-1)},\qquad N a_{\max}^2\le C_W.$$

This bound includes the boundary. On either tail, the first distance in grid units is $a\ge b$, and $\sum_{j\ge0}(a+j)^{-2}\le\int_{a-1}^{\infty}t^{-2}\,dt=1/(a-1)\le1/(b-1)$. Thus a good trial has strict circular error below $\epsilon_\phi$.

We use exact constants $C_{\rm uniform}=1$ and $C_{\rm sine}=2$. For Kaiser $0\le\beta\le4$, at least $N/2$ clock coordinates satisfy $|2j/N-1|\le1/2$. On these coordinates, $r\ge\sqrt3/2>6/7$ and

$$\frac{I_0(\beta r)}{I_0(\beta)}\ge e^{-\beta(1-r)}\ge1-\beta/7,$$

so $C_{\rm Kaiser}=2/(1-\beta/7)^2$ is conservative; at $\beta=4$ it is $98/9$. The beta-zero special case uses the uniform constant.

Reserve per-trial output-TV allowances $10^{-5}$ for numeric window realization and $9\times10^{-5}$ for synthesis. They raise the bad-event bound to $q'=q_W+10^{-4}$; they are not phase-angle errors or independent random faults. For odd $R$, the scalar median has the conditional IID failure bound

$$\Pr(\text{bad median})\le\sum_{k=(R+1)/2}^R\binom Rk(q')^k(1-q')^{R-k}.$$

The planner evaluates this sum using exact `Fraction` arithmetic and chooses the first permissible odd $R\le501$. The decoder receives phase words and register size, never the true phase. **Scalar medians require the eigenphase in $[\epsilon_\phi,1-\epsilon_\phi]$**. Strict circular success then implies strict scalar success, including both phase-promise endpoints, and a majority of good trials places the scalar median in the same open interval. For example, at $\phi=1-\epsilon_\phi$, phase word zero has circular error exactly $\epsilon_\phi$ and is conservatively a failed trial. A circular-median implementation is not substituted implicitly.

The recorded comparison uses $b=16$, $\epsilon_\phi=1/4$, statistical failure $49/30000$ and a separately allocated physical failure $1/600$ per output. The three output targets sum to $0.01$. Their fresh-trial counts are 5, 7 and 111 for uniform, sine and Kaiser respectively. The large Kaiser count comes from a loose uniform analytic bound, not an experimentally optimized ranking of windows. This confidence statement remains conditional on exact input/access, the realization-TV promise, independent fresh trials and correct classical decoding. PSSPC's random-angle mean-fit scalar is not a certificate of that promise.

## End-to-end source resources and size scaling

Every phase output charges $R$ complete fresh trials:

$$Q_U=R(N-1),\qquad P_{\rm target}=R,\qquad I_{\rm reset}=R(m+n),\qquad M_{\rm readout}=Rm.$$

For this actual product-phase access, each controlled base call costs $5n$ primitive gates (three phase rotations and two CX per data wire). With $G_W=m$ for uniform or $G_W=2N-3$ for the generic loader, one trial has

$$G=5n(N-1)+n+G_W+m+5m(m-1)/2+3\lfloor m/2\rfloor+(m+n)+m.$$

The terms include the literal target X gates, clock preparation, inverse-QFT H/CP/swap lowering, resets and readouts. At the prescribed task, the complete primitive counts are 425 for uniform and 544 for each shaped window. The [CSV](../../assets/generated/windowed-qpe/scaling.csv) varies $n=1,2,4,8,16$ at fixed precision/confidence and also varies $m=6,7,8$ at fixed window radius in grid spacings. Larger rows are actual generated/lowered source accounting, with their density simulation explicitly unexecuted.

![All repetitions and input/reset/readout operations in the fixed-precision source scaling](../../assets/generated/windowed-qpe/source-scaling.svg)

For general access, replace $5n$ by the cost of the actual controlled circuit and retain its real preparation. At fixed $b$, $N=O(1/\epsilon_\phi)$; gate work is $O(R[C_U^{(c)}(n)/\epsilon_\phi+1/\epsilon_\phi+m^2])$ plus the supplied preparation and classical coefficient/median work. This generic window loader cannot establish a low preparation cost for DPSS/MPS, QSVT Kaiser loading or a large application Hamiltonian.

### Synthesis allocation and surface-code scope

The complete ledger divides the declared synthesis operator allowance equally among all counted arbitrary rotations, with telescoping error as its **conditional** connection to output TV. It records the audited QDK random-angle mean-fit cost proxy separately from that allocation. The rotations in these ideal exports are unsynthesized. No per-instance Clifford+T error or synthesis-runtime tail certificate is inferred from the proxy.

The optional `--estimate` mode runs the pinned QDK 1.34.0 surface-code/factory search on a separate **logical-zero-entry measured body** with a fresh context and the exact repeated-output budget. The static adapter rejects resets. Its result must therefore be labeled a conditional body projection: physical initial encoding/reset time and faults, classical median/controller work, detailed routed/idle exposure and factory interface certification are excluded. The actual full-reset trial and its counts remain downloadable. A successful body estimate cannot certify the complete hardware phase-confidence target.

```{include} ../../assets/generated/windowed-qpe-physical-body/summary.md
```

The supplement retains exact [body QASM and report bindings](../../assets/generated/windowed-qpe-physical-body/manifest.json), the [sanitized execution summary](../../assets/generated/windowed-qpe-physical-body/run-summary.json) and authoring code snapshots. Removing the seven initial resets from each complete primitive trial yields its estimated body byte-for-byte. The saved verifier separately checks the frozen native-report/QASM/source hashes, full versus body counts, the exact median repetition allocation, serial physical-time/fault arithmetic and the absence of synthesis or hardware-confidence certificates. It imports no quantum SDK and makes no native query. The generic non-native producer refreshes the ideal/source packet; it does not replace this saved supplement.

```bash
python scripts/verify_windowed_qpe_physical_body_saved.py \
  --manifest-sha256 eedb07afcb83703b957ec05f4c458f8dceaf6d4c9a983185dd3ade4ced9d85b0 \
  --archive-sha256 97100f3d1b3cb99c51d463c054893e4fa64875f8b168621c43accb6e14fcc770
```

The frozen Grover/surface-code baseline is unchanged. Compare physical alternatives only after using the same output precision, confidence, input promise, complete initialization/readout protocol and hardware assumptions.

```{include} ../../fragments/resources/20261125/qpe-energy-windowed.md
```

## Verification, reproducibility and implementation sources
The [phase-preserving download supplement](../../assets/generated/windowed-qpe-phase-safe/manifest.json) retains explicit `gphase` for the demo and each complete or zero-entry trial. Its [correction record](../../assets/generated/windowed-qpe-phase-safe/correction.json) joins the original exports, retained scalar phases and source replay. Original native input bytes and physical receipts remain unchanged; the corrected body export supplies no additional reset, synthesis or hardware-confidence evidence. No QASM importer round trip is claimed.

The focused suite independently checks full complex clock amplitudes, all phase-state amplitudes, grid/off-grid/wrap phases, controlled scalar phases, a spectral mixture, primitive lowering, dirty-input reset semantics, analytic peak/tail bounds, exact median allocation and endpoint/refusal cases. Numerical agreement is fixed-instance evidence, with no Lean theorem or Python-to-formal correspondence claimed.

The [notebook](../../notebooks/windowed_qpe.ipynb), [constructor](../../assets/generated/windowed-qpe/windowed_qpe.py), [producer](../../assets/generated/windowed-qpe/generate_windowed_qpe.py), [study](../../assets/generated/windowed-qpe/study.json), [manifest](../../assets/generated/windowed-qpe/manifest.json), [lock](../../requirements-lock.txt) and [license](../../assets/generated/windowed-qpe/LICENSE.txt) make the small record inspectable. Use the complete source package; the copied module is an audit snapshot with shared module dependencies.

```bash
python scripts/generate_windowed_qpe.py --output-dir artifacts/windowed-fresh
pytest tests/test_windowed_qpe.py
# Larger generation is separate from exponential circuit simulation:
python scripts/generate_windowed_qpe.py --phase-bits 10 --no-sim --no-scaling \
  --output-dir artifacts/windowed-m10
```

Generator limits are 12 phase bits, 32 data wires, 64 total wires, 200000 source operations, a conservative controlled-expansion admission and one million lowered primitives. Simulation stops at eight total wires/20000 admitted operations; Fourier references stop at eight phase bits. Output stops at 32 MiB, and median planning at 501 fresh trials. These limits are separate from a validated asymptotic performance claim.

Qiskit **2.6.2** supplies circuit/control/lowering/statevector/density tools under Apache-2.0 {cite:p}`prim_qiskit_2_6_2`; NumPy **2.5.4** supplies arrays, Bessel coefficients and seeded ideal sampling under BSD-3-Clause; Matplotlib **3.11.2** draws original figures. Exact versions and source/lock hashes are recorded. Qualtran's pinned Kaiser class and the 2026 DPSS work remain external implementation references {cite:p}`frontier_qpe_dpss_2026`; this circuit does not reproduce their MPS compression or recycle three clocks. [Quantum postselection and retained filter output](window-filter-output.md) have a separate executable companion. General Hamiltonian preparation and wider formal/physical validation remain separate family gaps.

The [QFT/QPE background page](../qft-qpe.md#run-downloads-and-references) includes an optional phase-estimation video tutorial. The window notebook's bounded controls can help inspect the change in leakage with phase, clock size and Kaiser parameter.

## References

```{bibliography}
```
