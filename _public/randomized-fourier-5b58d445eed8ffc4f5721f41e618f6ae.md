---
title: "Randomized Fourier estimation"
description: "Actual paired Hadamard circuits, corrected Fourier decoding, bounded residual-noise checks and complete source workloads."
---

:::{note} Bounded implementation and resource scope
This contribution constructs and simulates actual controlled gates, retains every paired shot, and compares the resulting inference with independent scalar answers. Its all-active product-phase access is deliberately classically easy. Larger circuits have a separate generator and are labelled generation-only. Complete reset, preparation, repeated-access and readout counts are available; actual Clifford+T synthesis and the complete frozen surface-code pricing are pending. The notebook and public-release gates are coordinator responsibilities.
:::

## Motivation and intuition

A long controlled evolution can reveal a fine phase in one coherent experiment, but it also consumes a long sequence of protected operations. Randomized Fourier estimation (RFE) spreads the measurement work across many one-ancilla experiments. A randomly selected power supplies one noisy sample of a time signal. Classical Fourier processing finds the signal's peak. A single sample is poor evidence; the collective peak can still identify the phase.

The method is an **incoherent phase-estimation procedure**: it outputs a classical phase estimate. It does not supply the coherent QPE register required by an application such as an unmodified Shor or HHL circuit. Kshirsagar, Katabarwa and Johnson introduced RFE to study how binary-measurement bias affects early fault-tolerant algorithms {cite:p}`rfe_kshirsagar_2024`.

## Fundamental algorithm and corrected convention

The input contract is a supplied unitary and prepared eigenstate,

$$U|\psi\rangle=e^{i\theta}|\psi\rangle,\qquad 0\le\theta\le\pi.$$

We report phase angles modulo $2\pi$ and use circular distance for the error. This makes the zero-angle boundary explicit. For each of $M$ pairs, draw one $k$ uniformly from $\{0,\ldots,K-1\}$. Run a fresh real Hadamard experiment and a fresh imaginary experiment at this **same** $k$. The chosen policy prepares the target again for each quadrature; keeping it between measurements would require a different instrument/joint-distribution contract.

In both circuits, record the raw outcome $1-2b$, where $b$ is the measured ancilla bit. The imaginary circuit uses the standard $S=\operatorname{diag}(1,i)$ on the control before its final H. Thus

$$\mathbb E[c\mid k]=\cos(k\theta),\qquad
\mathbb E[s\mid k]=-\sin(k\theta).$$

In the [overview's negative phase-offset convention](../qft-qpe.md#shared-circuit-and-resource-contract), the standard-S experiment uses $\beta=-\pi/2$. S commutes with the controlled signal, so its placement immediately before or after the controlled power has the same meaning.

The corrected Algorithm 1 therefore accumulates

$$\widehat f_j={1\over M}\sum_{i=1}^{M}(c_i+i s_i)
e^{-2\pi i k_i j/K},\qquad
\widehat\theta=\left(-{2\pi\over K}\arg\max_j|\widehat f_j|\right)\bmod2\pi.$$

Its expected time signal is $e^{-ik\theta}$ in this raw-bit convention. A negative Fourier exponent consequently places the peak near the negative phase index. The final minus sign restores the desired angle. Reversing only one sign mirrors the answer.

:::{important} Version and convention
The actual author-corrected manuscript is arXiv `2209.11322v3`, dated **February 13, 2025**, and the publisher's corrected PDF identifies the update to Equation 4 and Algorithm 1. Some surrounding explanatory equations still use the older positive-sine convention. This implementation follows the displayed standard-S circuit, raw measured bits, and corrected negative decoding. Independent circuit and Fourier checks establish that convention; signs are not inferred from a copied diagram.
:::

### Complexity and conditional statistical budget

There are $2M$ complete experiments. The largest allowed power is $K-1$, while the realized total is

$$N_U=2\sum_i k_i,\qquad \mathbb E[N_U]=M(K-1).$$

The literal classical update has $MK$ complex accumulation steps. A separate FFT implementation sums the same integer-valued pairs in a $K$-entry histogram, then performs one FFT. Its classical cost is $O(M+K\log K)$; its quantum schedule and shot count are unchanged. The two implementations are compared with an independent scalar DFT.

The ideal Dirichlet response separates the nearest phase bins from non-adjacent bins. With a uniform valid per-quadrature **mean** bias at most $\bar\eta$, the remaining statistical buffer is

$$b={4\over9\pi}-\sqrt2\,\bar\eta,\qquad
\bar\eta<{2\sqrt2\over9\pi}.$$

Direct component-wise Hoeffding bounds and a union over the actual $K$ bins give the conditional failure bound

$$\delta_{\rm RFE}\le4K\exp(-Mb^2/8).$$

For an angle target $\epsilon$, choose $K\ge\lceil2\pi/\epsilon\rceil$ and

$$M\ge\left\lceil{8\over b^2}\log{4K\over\delta}\right\rceil.$$

This retains the rounded grid in the finite union bound. It assumes exact eigenstate preparation, independent valid binary experiments, the stated uniform mean-bias bound and exact arithmetic. The source's finite-grid gap argument is applied with circularly folded bin distances. These are conditional mathematical budgets, not certificates for Python floating-point arithmetic, a seeded PRNG or quantum hardware.

At zero bias, $K=O(1/\epsilon)$ and $M=O(\log(1/(\delta\epsilon)))$. More bias increases the sample multiplier; reaching the stated threshold removes this guarantee. A mean bias $\bar\eta$ corresponds to a probability bias $\bar\eta/2$.

## Small circuit and independent answer

The supplied access family prepares $|1\rangle^{\otimes n}$ with an X on every target and uses

$$U_n=\bigotimes_{q=1}^{n}P(\theta/n).$$

All targets are active and the total eigenangle stays $\theta=2.25$. Every power is implemented as $k$ literal repetitions of the $n$ controlled phase gates. The constructor knows this phase: the example is a transparent correctness check, not a Hamiltonian or application benchmark.

![Original imaginary Hadamard source, n1 and k3](../../assets/generated/rfe/small-circuit.svg)

The [primitive OpenQASM](../../assets/generated/rfe/small-primitive.qasm) expands each CP into three RZ and two CX instructions and retains its scalar phase. Full gates are compared without aligning away an incorrect phase. The control and target reset/preparation, standard S, final H and control readout are explicit.

![Measured Fourier estimates against independent signal](../../assets/generated/rfe/fourier-spectrum.svg)

The [study record](../../assets/generated/rfe/study.json) retains the 80-pair empirical example, an allocated conditional-budget example, valid control-dephasing examples and a one-pair diagnostic. Their actual errors and failures are reported rather than selected away. Circuit probabilities come from actual Qiskit gates; the scalar sine/cosine answer is only the independent check. Identical classical simulations are cached, but every quantum experiment is charged again. The [wrong-sign diagnostic](../../assets/generated/rfe/wrong-sign-diagnostic.json) processes retained data incorrectly to expose the mirrored answer; it performs no new quantum experiments.

## Residual-noise variants and their limits

### Valid bounded mean bias and control dephasing

The implemented dephasing channel is a valid Z mixture on the control after its repeated access. It multiplies the signal by $v_k=e^{-k/T_2}$. Therefore

$$\eta_{c,k}=(v_k-1)\cos(k\theta),\qquad
|\eta_{c,k}|,|\eta_{s,k}|\le1-e^{-(K-1)/T_2}.$$

The consistent BAN admission is

$${K-1\over T_2}< -\log\left(1-{2\sqrt2\over9\pi}\right)\approx0.1054.$$

Here $T_2$ is in units of one supplied-U call. Its conversion to physical time needs an implemented gate/code schedule. The paper's headline `0.916` dephasing ratio does not follow from this mean-bias definition and Equation 13, so this contribution does not use it as a certificate. The noisy examples are density-matrix checks of a declared channel, not measurements of a calibrated device.

### Gaussian profiles are a formal diagnostic

The manuscript also studies independently drawn Gaussian shifts, fixed for each time and quadrature. Unconstrained additive shifts can make a Bernoulli probability negative or larger than one; at $k=0$ the real ideal mean is already one. Silently clipping, rejecting or redrawing changes the distribution.

Our [Gaussian diagnostic](../../assets/generated/rfe/formal-gaussian-invalid-profile.json) retains the invalid locations and performs zero quantum experiments. Each real or imaginary Fourier component has formal variance $\sigma^2/K$; the complex variance is $2\sigma^2/K$. Independent finite-sample checks confirm the corresponding complex Gaussian tail direction. The printed Gaussian corollary and Appendix A.10 threshold calculation are not transferred as a physical confidence certificate. A future valid constrained-noise sampler must supply its own distribution and proof.

## End-to-end space-time accounting

For the supplied product-phase family, peak quantum space is $n+1$ logical wires. Every one of the $2M$ experiments includes $n+1$ initial resets, $n$ X preparations, two H gates and one ancilla readout. Each imaginary member adds S. With $N_U=2\sum_i k_i$, actual primitive source totals are

$$N_{R_Z}=3nN_U,\quad N_{CX}=2nN_U,\quad
N_X=2Mn,\quad N_H=4M,\quad N_S=M,$$

$$N_{\rm reset}=2M(n+1),\qquad N_{\rm readout}=2M.$$

All nonzero RZ instructions are conservatively treated as arbitrary rotations. Classical storage includes $2M$ measured bits, $M\lceil\log_2K\rceil$ power bits and $K$ complex Fourier accumulators. The complete time model must add random-power generation, input/angle loading, circuit construction, every reset/preparation, protected gates, sampling/readout and Fourier processing. Host simulator timings are separate diagnostics.

At fixed precision, confidence, total eigenangle and residual-mean model, the source workload scales as $O(nMK+nM)$ and space as $O(n)$. Increasing $n$ weakens the local phase to $\theta/n$; this is not fixed-local-Hamiltonian scaling. The [source envelopes](../../assets/generated/rfe/source-scaling.json) materialize the real/imaginary worst-power circuits through 64 targets and charge all $2M$ attempts. These are generated source envelopes, not simulated larger states or physical-clock estimates.

![Generated source workload scaling](../../assets/generated/rfe/source-scaling.svg)

### Frozen surface-code baseline

The intended matched mapping uses the book's unchanged physical profile, actual phase-preserving Clifford+T words, the serialized reset-aware instrument/count model, one provisioned machine across the complete source classes, explicit initialization/controller macros and the pinned factory reports. Preparation, all same-k pairs, resets and failures must remain in the workload. The synthesis-to-mean-bias allocation joins the statistical bound above.

This mapping is **pending**. The static PSSPC adapter rejects reset instructions; removing them to obtain a body-only estimate would not complete this analysis. No actual native synthesis, fault-tolerant runtime, Pareto frontier or co-design improvement is claimed by the source-count study. External I/O and measured classical-controller latency also require explicit models or exclusions before a complete end-to-end result.

```{include} ../../fragments/resources/20261125/qpe-rfe-surface.md
```

## Classical simulation, formalization and reproduction
The circuit simulator and generator have different limits. Source materialization permits up to 64 targets, power 4095, 100,000 CP calls and 600,000 primitive operations. Simulator calls stop at ten total wires and separate 20-million statevector/density work scores. The end-to-end sampler additionally caps the grid at 256, pairs at 20,000 and the aggregate work score; a soft 45-second between-call check does not guarantee a wall-time bound for a stalled library. Larger generation does not claim state validation.

No RFE-specific Lean, Rocq/Coq or other mechanized proof is adopted or reproduced here. Source hashes and numerical/analytic tests have different scopes from full formal correspondence. The original implementation and figures are MIT. Qiskit 2.6.2 supplies standard gates and the CPU Statevector/DensityMatrix classes under Apache-2.0; NumPy 2.5.4 is BSD-3-Clause; figures use Matplotlib 3.11.2 and its license {cite:p}`rfe_qiskit_262,rfe_numpy_254,rfe_matplotlib_3112`.

Run from the downloaded source tree in the locked Python 3.12 environment:

```bash
python scripts/generate_rfe.py --output /tmp/rfe-fresh-study
pytest tests/test_rfe.py tests/test_rfe_circuits.py
python scripts/generate_rfe.py --no-sim --target-wires 64 --power 78 \
  --output /tmp/rfe-n64-source
```

The [companion notebook](../../notebooks/randomized_fourier.ipynb) contains the small circuit, paired-shot inference and complete source accounting. The [manifest](../../assets/generated/rfe/manifest.json) binds retained data to exact sources and the environment lock. Actual notebook kernel execution, current-source package/site checks and public publication remain separate coordinator gates.

## References

```{bibliography}
```
