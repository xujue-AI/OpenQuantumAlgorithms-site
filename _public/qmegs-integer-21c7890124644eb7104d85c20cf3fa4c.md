---
title: "QMEGS with integer powers"
description: "A normalized discrete Gaussian, literal signed unitary powers and circular eigenphase recovery, with complete source and scaling costs."
downloads:
  - file: ../../notebooks/qmegs_integer.ipynb
    title: "Integer-power QMEGS notebook"
  - file: ../../assets/generated/qmegs-integer/download.zip
    title: "Circuits, data, generator and tests"
  - file: ../../assets/generated/qmegs-integer/manifest.json
    title: "Source and result manifest"
---

## Motivation and task

The [real-time QMEGS method](qmegs-current.md) measures a correlation at Gaussian
evolution times. Some applications instead provide a circuit for one unitary
$U$, together with its inverse. Repeating that circuit supplies $U^k$ for
integer $k$, but does not supply arbitrary real powers. Appendix C of QMEGS
adapts the sampling distribution and searches for phases on a circle
{cite:p}`qmegs_integer_appendix_c_2024,qmegs_journal_2024`.

We use the paper's sign convention

$$U|\psi_m\rangle=e^{-i\lambda_m}|\psi_m\rangle,\qquad
C(k)=\langle\psi|U^k|\psi\rangle
     =\sum_m p_m e^{-ik\lambda_m}.$$

The output estimates $\lambda_m$ modulo $2\pi$; the ordinary complex argument
of the eigenvalue of $U$ is $-\lambda_m$. This distinction determines the
demodulation sign. Energies can be reconstructed only when an additional
Hamiltonian normalization and spectral enclosure remove the ambiguity.

The example constructs

$$H_n=bI+\sum_{j=1}^n(zZ_j+xX_j),\qquad
U=e^{-iH_n/\Lambda},\qquad
\Lambda\ge\frac{|b|+n(|z|+|x|)}3.$$

Thus $\|H_n/\Lambda\|\le3<\pi$. The first data wire is prepared in $|+Y\rangle$
using H then S; each remaining wire uses X then an explicit $R_y$ rotation
to prepare its onsite ground state. This classically easy family has two
equally populated energy modes. It supplies a checkable unitary circuit and
an independent reference rather than a claim of computational advantage.

:::{note} Implemented scope
The code executes complete small controlled-power operators and dirty-input
reset channels, seeded X/Y observations, the discrete sampling law and the
circular greedy decoder. Larger circuits are generated separately. The
finite-grid score bound below is an independent ideal-model statement;
it is not a finite localization theorem or hardware guarantee. Arbitrary
interacting unitary access and compiled fault-tolerant words remain separate
application requirements.
:::

## Fundamental algorithm and discrete Gaussian

Define the normalized periodic Gaussian

$$\phi_T(\theta)=W_T\sum_{j\in\mathbb Z}
e^{-T^2(\theta+2\pi j)^2/2},\qquad \phi_T(0)=1.$$

Its integer Fourier weights sum to one:

$$p_T(k)=\frac{e^{-k^2/(2T^2)}}{Z_T},\qquad
Z_T=\sum_{k\in\mathbb Z}e^{-k^2/(2T^2)}
=\sqrt{2\pi}\,T\sum_{j\in\mathbb Z}e^{-2\pi^2T^2j^2}.$$

The implementation evaluates the last, rapidly convergent expression for
$T\ge1$. It retains the numerical normalizer, represented CDF and endpoint
adjustment. For $K=\lfloor\sigma T\rfloor$, the actual finite sampling law is

$$a(0)=p_T(0)+\sum_{|k|>K}p_T(k),\quad
a(k)=p_T(k)\ \ (1\le|k|\le K).$$

Omitted mass joins the identity at zero. Conditioning a redraw on the window,
normalizing only its retained weights, or rounding a continuous Gaussian
would implement different laws.

![Discrete Gaussian sampling law with its retained zero atom](../../assets/generated/qmegs-integer/integer-law.svg)

For every nonzero sampled integer, perform two fresh interference experiments.
Both reset every wire, prepare the input, put a Hadamard on the ancilla, and
apply controlled $U^k$. The X readout ends with H and measurement. The Y readout
uses $S^\dagger$ before H and measurement. Zero/one outcomes map to $+1/-1$,
and $Z_k=X_k+iY_k$ satisfies $\mathbb E Z_k=C(k)$. At $k=0$, record $Z_0=1$
without a quantum preparation or measurement. Keep that record in the full
dataset denominator.

The base controlled circuit uses the existing onsite access: target
$R_y(-\vartheta)$, controlled $R_z(2\omega/\Lambda)$, then
$R_y(\vartheta)$, with $\omega=\sqrt{z^2+x^2}$ and
$\vartheta=\operatorname{atan2}(x,z)$. A phase gate
$P(-b/\Lambda)$ on the **control** preserves the scalar term. Every integer
power repeats this actual body; negative integers repeat its literal adjoint.
The generator does not replace repeated access by one rotation whose angle
is multiplied by $k$.

## Circular recovery and important differences

Evaluate the full finite-grid score

$$S_N(\theta)=\frac1N\sum_{a=1}^N Z_a e^{+i\theta k_a},\qquad
G_N(\theta)=|S_N(\theta)|.$$

The grid contains $M$ unique points $\theta_j=-\pi+2\pi j/M$, $j=0,\ldots,M-1$.
It includes no duplicate $+\pi$ endpoint. Select the greatest eligible score;
ties use the smallest grid index. Exclude an **open circular arc** and repeat.
The implementation decides exclusion using exact integer cyclic distances:

$$\min((j-j_*)\bmod M,(j_*-j)\bmod M)<r.$$

This keeps both arc endpoints and handles the seam without fragile floating
comparisons. The effective source parameters are $q=2\pi T/M$ and
$\alpha=rq$, so $\alpha/q=r$ is an integer. The decoder receives the integer
transcript, its complex observations and these search parameters. Reference
phases and weights are consulted only after decoding.

The paper's gapless coverage result assumes $p_{\min}>p_{\rm tail}$ and
appropriate overlap-dependent cutoff, grid, block and sample parameters.
Its query orders are $\widetilde O(1/\epsilon_\lambda)$ maximum power and
$\widetilde O((p_{\min}-p_{\rm tail})^{-2}/\epsilon_\lambda)$ total power.
Coverage may assign nearby dominant phases to the same selected point; it
does not automatically establish a distinct-mode bijection. Big-O constants
do not certify the finite demonstration.

## Small circuit and empirical performance

The main example uses $n=1$, $(z,x,b)=(1,0.25,0.125)$, $T=8$, $\sigma=3$,
$M=512$, $r=32$, 512 data pairs and seed 17. Its two independent phase
references are the principal representatives of $(b\pm\sqrt{z^2+x^2})/\Lambda$.
The saved result retains every integer, X/Y sign and selected grid point.
The notebook uses a smaller 128-pair run for interactive reproduction; the
downloaded benchmark above uses 512 pairs, and its separate score profile
uses 8192 pairs.

![Actual negative-power Y experiment; the primitive base is repeated](../../assets/generated/qmegs-integer/circuit.svg)

```{include} ../../assets/generated/qmegs-integer/summary.md
```

![Seeded Fourier profile and independent phase references](../../assets/generated/qmegs-integer/phase-spectrum.svg)

For each distinct nonzero integer, the checker compares the complete complex
controlled operator with an independently constructed matrix exponential. It
also compares both complete reset channels and quadrature probabilities.
No global phase is fitted. Reusing the same integer's classical simulation
avoids redundant SDK work; the quantum ledger still charges every fresh
experiment and all repeated base calls.

A second executed profile uses 8192 pairs, $T=16$, $M=1024$ and $r=40$.
It illustrates increased sampling and resolution. Both results are seeded
classical observations from checked ideal circuit laws, rather than QPU shots
or an experimentally measured quantum runtime.

### Independent finite-score bound

Let $r_K$ be the omitted discrete probability. Folding it into zero changes
the periodic kernel by

$$r_K-\sum_{|k|>K}p_T(k)e^{ik\theta}.$$

Symmetry makes this correction nonnegative and at most $2r_K$. A discrete
geometric bound uses $K+1$ as its first omitted integer:

$$r_K\le\frac{2e^{-(K+1)^2/(2T^2)}}
{Z_T[1-e^{-(2K+3)/(2T^2)}]}.$$

The code supplies a more conservative **positive rational** bound using
$Z_T>12T/5$, a positive Taylor lower bound on $e^x$, and $e^x\ge1+x$.
This remains valid for noninteger $\sigma T$. A continuous tail integral
starting at $\sigma T$ can miss the first omitted discrete term.

For independent ideal data, the real and imaginary demodulated observations
lie in $[-\sqrt2,\sqrt2]$. Coordinatewise Hoeffding and a union bound imply

$$\Pr\left(\max_{j<M}|S_N(\theta_j)-S_{\rm periodic}(\theta_j)|
>2r_K+u\right)\le4M e^{-Nu^2/8}.$$

The 8192-pair profile's independently evaluated bound at $u=3/25$ has
failure below 0.01. It covers data-selected grid points because it holds on
the whole fixed grid. It does not cover arbitrary off-grid adaptive searches,
prove localization, certify the finite PRNG, or remove numerical CDF, grid
and circuit errors. These finite qualifications avoid transferring the
inspected source's overly strong tail exponent or omitted zero-atom term.

## End-to-end resources, fault tolerance and size scaling

Let $N_{\ne0}$ count nonzero integers and $S=\sum_a|k_a|$. One lowered base
body has $6n+1$ primitives. The two complete quadratures at a nonzero integer
contain $2(6n+1)|k|+6n+9$ operations. Consequently,

$$Q_U=2S,\quad N_A=2N_{\ne0},\quad
N_{\rm reset}=2(n+1)N_{\ne0},\quad N_{\rm readout}=2N_{\ne0},$$
$$G=2(6n+1)S+(6n+9)N_{\ne0}.$$

These counts include input preparation, scalar phases, frame reversal, all
literal base repetitions and final readout. The source requires $n+1$ logical
qubits. Every call represents physical evolution time $1/\Lambda$, so total
absolute evolution is $2S/\Lambda$. It differs from the number of gates and
from maximum coherent depth.

The [width study](../../assets/generated/qmegs-integer/scaling.csv) applies
the same recorded integers at $n=1,2,4,8,16,32$, with actual base/template
counts and generated compact sources. It does not claim successful wider
inference at fixed $T$: the visible phase gap shrinks as $1/\Lambda$.
For this fixed-coefficient family $\Lambda=\Theta(n)$. Holding physical
energy error $\epsilon_E$ fixed requires phase error
$\epsilon_\lambda=\epsilon_E/\Lambda$, hence $T=O(n/\epsilon_E)$ under the
source's stated overlap/search conditions. Source work is then
$O(nNT)$, or $\widetilde O(n^2/\epsilon_E)$ with fixed overlap and success.
A legal serial source spacetime bound adds the $n+1$ width factor.

For a surface-code model, data space scales as $O(d^2(n+1))$ plus magic-state
factories. A complete estimate must allocate a joint synthesis allowance
across all counted rotations and all observations, then include encoder/reset,
Clifford/T scheduling, factory throughput and quality, idle/routing exposure,
measurement and classical sampling/filter latency. One conservative allocation
is $\eta_{\rm rot}=\delta_{\rm synth}/(2A)$ for $A$ rotation occurrences,
conditional on an operator-error certificate for each compiled word. The
source exports retain unsynthesized rotations; their counts are not T counts.
The [frozen fault-tolerance baseline](../../appendices/fault-tolerance.md)
provides hardware assumptions, while numerical physical pricing remains a
separate compiler/estimator step. Classical Gaussian preprocessing takes
$O(K)$ stored weights; the implemented Fourier search evaluates $NM$ terms.

## Reproduction, classical simulation and formal resources
```bash
python scripts/generate_qmegs_integer.py --output-dir artifacts/qmegs-integer-fresh
pytest tests/test_qmegs_integer.py
# Compact 33-wire generation, without exponential state simulation:
python scripts/generate_qmegs_integer.py --n-data 32 --power 4096 \
  --no-simulation --no-confidence-profile --output-dir artifacts/qmegs-integer-large
```

All seven code cells in the current notebook passed a locked Python 3.12.14
Jupyter kernel, including its fresh 128-pair demonstration. The
[execution record](../../assets/generated/phase-filter-completion/qmegs_integer-notebook-execution.json)
preserves its source and cell identities; the packet's original raw notebook
remains unchanged.

The large source writes every primitive of the base inside a finite OpenQASM3
integer loop. Generation allows 32 data wires and $|k|\le4096$; SDK
materialization and dense validation stop at $|k|\le128$, with dense validation
at three data wires. The output and Fourier-evaluation caps are independent.
A test parser expands the compact subset and checks its full complex operator
and dirty-reset density against the materialized small circuit.

Qiskit 2.6.2, NumPy 2.5.4, SciPy 1.18.1 and Matplotlib 3.11.2 provide the
project's existing circuit, matrix, sampling and drawing tools. This is
original MIT project code; it reuses the existing onsite access and QMEGS
preparation/score code, not an upstream integer-QMEGS solver. Exact source,
environment and result hashes are in the download. No Lean or other
implementation-to-proof artifact is claimed. The notebook and saved figures
work without a website backend; interactive Python controls require a local
or hosted Jupyter kernel.

```{include} ../../fragments/resources/20261125/qpe-multi-qmegs-integer.md
```

## References

```{bibliography}
```
