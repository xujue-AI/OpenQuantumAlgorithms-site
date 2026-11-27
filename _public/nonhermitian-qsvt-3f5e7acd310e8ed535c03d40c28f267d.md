---
title: "Non-Hermitian Pauli linear systems"
description: "An actual Hermitian-dilation inverse circuit for complex Pauli matrices, with preparation, sector readout and bounded independent checks."
downloads:
  - file: ../../notebooks/linear_systems_nonhermitian.ipynb
    title: "Executable notebook"
  - file: ../../assets/generated/linear-systems/nonhermitian-qsvt-phase/measured-trial.qasm
    title: "Complete measured trial"
  - file: ../../assets/generated/openquantum-code.zip
    title: "Implementation and tests"
---

## Motivation and intuition

Many linear systems have complex, nonsymmetric matrices. Their singular values, rather than their generally complex eigenvalues, control how much an inverse can amplify the input. This method turns an explicitly supplied complex Pauli matrix into a larger Hermitian matrix, then uses the [signed-interval reciprocal QSVT](reciprocal-qsvt.md). A separate qubit records which side of that enlarged matrix holds the output. QSVT and matrix-inverse algorithms provide the general framework {cite:p}`linsys_qsvt2019,linsys_cks2017,reciprocal_qsvt_martyn2021`.

The extra qubit is operational: it is reset, participates in every access call, and is measured as part of the success predicate. Counting only the original data register would miss those costs.

:::{note} Implemented scope

An original complex-Pauli loader, Hermitian dilation, prepared odd-QSVT circuit and complete reset/readout trial are implemented. A default nonsymmetric two-by-two solve and a two-data-wire case have bounded independent checks. Larger all-active circuits are generated separately. The mathematical polynomial and stored-phase bounds assume exact access; numerical loading, Clifford+T synthesis, physical reset/readout and formal correspondence have separate limits. This is not an arbitrary dense matrix loader or a quantum-advantage benchmark.
:::

## Fundamental construction and output contract

Supply explicit rows $(r_j,s_j,P_j)$ describing

$$A=\sum_j(r_j+i s_j)P_j=R+iS.$$

The Pauli words are Hermitian, so $R$ and $S$ are real-coefficient Hermitian Pauli sums. Equal words are combined using exact rational arithmetic. On a new sector qubit, form

$$\mathcal H=X_s\otimes R-Y_s\otimes S
=\begin{pmatrix}0&A\\A^\dagger&0\end{pmatrix}.$$

The minus sign on the $Y_s$ terms matters: changing it exchanges the positions of $A$ and $A^\dagger$. The sector is the highest signal-data bit; the original data retain Qiskit's rightmost-character-to-q0 convention. The actual PREPARE/SELECT/unprepare uses these explicit real Pauli terms, with normalization

$$\alpha=\sum_j(|r_j|+|s_j|),\qquad B=\mathcal H/\alpha.$$

This normalization can exceed $\sum_j|r_j+i s_j|$; the separate real/imaginary access must be charged. No dense matrix, singular vector or inverse solution constructs a gate.

For nonsingular $A$,

$$\mathcal H^{-1}=\begin{pmatrix}0&(A^\dagger)^{-1}\\A^{-1}&0\end{pmatrix},\qquad
\mathcal H^{-1}|0\rangle_s|b\rangle=|1\rangle_s A^{-1}|b\rangle.$$

The Hermitian eigenvalues are the positive and negative singular values of $A$. The input therefore includes a promise $\delta\le\sigma(A)/\alpha\le1$. An **odd** reciprocal polynomial maps the sector-zero input into sector one. The requested output is one conditional $X$, $Y$ or $Z$ mean on original data wire zero in $A^{-1}b/\|A^{-1}b\|$; the algorithm does not report every vector entry or its norm.

## Default nonsymmetric example

The default fixes

$$A=I+\frac18X+\frac i8Y=\begin{pmatrix}1&1/4\\0&1\end{pmatrix},\qquad
|b\rangle=\frac{|0\rangle+i|1\rangle}{\sqrt2}.$$

H followed by S actually prepares $b$. The classical answer is

$$|x\rangle=\frac{(4-i)|0\rangle+4i|1\rangle}{\sqrt{33}},\qquad
\langle Z\rangle_x=\frac1{33}.$$

The access terms are $XI+XX/8-YY/8$, with $\alpha=5/4$. The analytically promised normalized gap is $3/5$; the bounded reference finds actual normalized singular values about .70623 and .90623. A stronger off-diagonal-$1/2$ test has its own gap and $Z=1/9$ answer. It does not inherit this example's $3/5$ promise.

## Actual small circuit and important reciprocal choice

The figure below expands one actual four-wire Pauli dilation access. It is not a one-call inverse: the full five-wire solver adds a real-part flag and repeats this complete access **33 times**, with **34 projector phases**. The [full primitive QASM](../../assets/generated/linear-systems/nonhermitian-qsvt-phase/measured-trial.qasm) contains every reset, preparation gate, signed access operation, projector phase, basis change and measurement.

![Actual Pauli dilation PREPARE, signed SELECT and unprepare](../../assets/generated/linear-systems/nonhermitian-qsvt/dilation-access.svg)

![Full measured solver macro linked to the primitive stream](../../assets/generated/linear-systems/nonhermitian-qsvt/solver-circuit.svg)

We reuse the reciprocal method's original geometric polynomial

$$p_K(x)=c\,x\sum_{j=0}^K(1-x^2)^j,\qquad
c=1/\lceil\sqrt{K+1}\rceil.$$

At $K=16$, degree 33 and $c=1/5$, the frozen phase sequence is already available. This conservative choice meets the default gap-$3/5$ accuracy target; it is not an optimal condition-dependent reciprocal compiler. The [reciprocal page](reciprocal-qsvt.md) derives boundedness, exact target-polynomial error and the rational stored-phase certificate. Here the same polynomial is applied to the actual Hermitian dilation.

With $E=(1-\delta^2)^{K+1}$, the exact target has normalized inverse trace-distance bound $E/(2-E)$ and Pauli bias bound $2E/(2-E)$. The stored-phase correction gives a default uniform ideal Pauli bound about **.00050719** and joint success lower bound just below **1/25**. These assume exact normalized dilation access. A certificate for the stored phases does not certify floating PREPARE angles, physical reset, synthesis or readout.

## Independent classical simulation and checked results

The checker builds the original complex matrix only inside its bounded reference path, takes its singular values, independently assembles the block dilation, and applies the spectral polynomial. It separately solves the original $Ax=b$ using NumPy. The generator never calls those matrix operations.

For the default actual five-wire circuit, the [saved check](../../assets/generated/linear-systems/nonhermitian-qsvt/validation.json) records joint acceptance about .06445249, polynomial-branch error $2.39\times10^{-15}$, normalized inverse trace distance $3.86\times10^{-6}$, and Z bias $9.28\times10^{-7}$. The implemented Z mean is about .03030210; the classical value is .03030303. This numerical agreement is fixed-instance evidence, not a uniform floating-access or hardware certificate.

The focused tests also check the full actual dilation block, a wrong-Y-sign negative, the stronger triangular parameter's separate gap, a two-original-wire solve, all X/Y/Z readouts, and complete reset behavior starting from dirty density matrices. Lowering preserves the full reset instrument without assuming the initial qubits are zero. Invalid and hidden nonunitary/dense preparations are refused. A large generation test forbids dense solve, SVD and eigensolve calls. No Lean theorem or integrated formal correspondence covers this endpoint.

## System-size scaling

Every data wire participates in the scalable family

$$A_n=I+\frac{t}{2n}\sum_{j=0}^{n-1}(X_j+iY_j),\qquad t=1/4.$$

Since $\|(t/n)\sum_j\sigma_j^+\|\le t$, singular values lie in $[1-t,1+t]$. The exact dilation coefficient norm is $\alpha=1+t$, so the uniform normalized gap is $(1-t)/(1+t)=3/5$. Fixing $t$, gap, degree and output precision gives $2n+1$ explicit dilation terms and

$$n+\lceil\log_2(2n+1)\rceil+2$$

logical wires: original data, sector, Pauli labels and real-part flag. Every complete access contains its coefficient preparation, signed label controls and uncomputation. The high-level access has $O(n)$ selected Pauli operations plus label-control setting; lowering those multi-controls determines the actual primitive cost. It is not correct to price every selected Pauli as one free query.

| Original data wires | Logical wires | Actual primitives per complete attempt | Independent simulation |
| --- | --- | --- | --- |
| 1 | 5 | 3,327 | yes |
| 2 | 7 | 13,597 | yes |
| 4 | 10 | 50,490 | no; generated |
| 8 | 15 | 154,036 | no; generated |
| 12 | 19 | 228,442 | no; generated |
| 20 | 28 | 550,705 | no; generated |

![Generated complete-attempt counts and conditional capped work](../../assets/generated/linear-systems/nonhermitian-qsvt/scaling.svg)

The [scaling CSV](../../assets/generated/linear-systems/nonhermitian-qsvt/scaling.csv) records exact parameters and simulation status for every row. Generation is separately limited to 23 original data wires, 48 expanded dilation terms and one million lowered operations. Dense references allow four original/12 total wires; routine generation runs only the first two original-wire sizes through simulation. No larger-row behavior is claimed from generation alone.

## End-to-end resource analysis

The [complete ledger](../../assets/generated/linear-systems/nonhermitian-qsvt/logical-resources.json) charges fresh resets, gate-built input, the extra sector, every PREPARE/SELECT/unprepare and projector phase, basis changes, all data/sector/label/flag readouts, and rejected attempts. The default lowering has **1,324 CX, 1,722 continuous rotations, five resets and five readouts**, with dependency depth 2,422. Source/dependency hashes and the recorded compiled global phase are supplied.

The pinned Qiskit QASM exporter omitted the whole-circuit scalar phase in the
[original export](../../assets/generated/linear-systems/nonhermitian-qsvt/measured-trial.qasm).
A [corrected companion](../../assets/generated/linear-systems/nonhermitian-qsvt-phase/phase-export-verification.json)
retains that packet unchanged and adds `gphase(0.3926990816985336)` to its
exact primitive stream {cite:p}`szegedy_openqasm3_gphase`. Bounded logical replay reproduces the original stream
byte for byte; adding this zero-wire declaration changes no resource counts.
All controlled relative phases remain literal gates. The exporter rejects
custom or nested gate definitions until they have been lowered; occupied-input
and controlled-phase tests compare full complex operators. No optional QASM
importer round trip was performed. Resets and readouts make this a measured
instrument; coherent reuse requires the separately constructed unitary source.
The [source-only refresh](../../assets/generated/linear-systems/nonhermitian-qsvt-phase/phase-source-refresh.json)
records the final exporter that rejects unsafe U-family aliases. The original
logical replay receipt and source snapshots retain their original identities;
the refresh verifies saved bytes and records no new circuit, simulation or
synthesis run.

For conditional Pauli error .05, the proposal reserves .01 algorithm bias, .01 synthesis bias and .03 sampling error, with .004 sampling, .001 empty-slot and .005 physical-fault allowances. Under the rounded ideal joint success lower bound, 13,811 accepted samples and 403 attempts per slot give **5,565,833 capped complete attempts**. Every failed slot pays the full reset/preparation/access/readout circuit. At fixed gap and degree this multiplier is independent of $n$; the actual complete-attempt cost supplies the recorded size dependence.

The repeated shots are an **unexecuted ideal workload proposal**. Rotations are unsynthesized in these records. The static surface-code importer cannot price the reset instrument without a separately validated adapter; **the original packet supplies no physical estimate; the separate complete-source study below evaluates conditional candidates and preserves the absence of an admissible target-cost point. No matched co-design improvement is claimed**. Reset/readout physical time and faults, routing, factories, decoder realization, classical preprocessing/compilation/readout latency and a uniform access-angle certificate remain separate requirements. The frozen surface-code baseline is unchanged. The exact sampling formula and a mathematical phase certificate do not replace those requirements.

```{include} ../../fragments/resources/20261125/nonhermitian-qsvt-resources-final.md
```

## Reproducibility and package credit
```python
from openquantum.linear_systems_nonhermitian import (
    raising_family, raising_family_gap, measured_nonhermitian_trial,
    compare_nonhermitian,
)

terms = raising_family(1, "1/4")
trial = measured_nonhermitian_trial(terms, delta=raising_family_gap("1/4"))
check = compare_nonhermitian(terms, delta=raising_family_gap("1/4"))
```

Use the [locked environment](../../requirements-lock.txt), [notebook](../../notebooks/linear_systems_nonhermitian.ipynb) and public code package. Generate larger circuits separately:

```bash
python scripts/generate_linear_systems_nonhermitian.py --qubits 12 \
  --no-sim --no-scaling --output-dir artifacts/nonhermitian-12
python scripts/generate_linear_systems_nonhermitian.py \
  --phase-companion-of assets/generated/linear-systems/nonhermitian-qsvt \
  --legacy-manifest-sha256 475b4830125454e26d1c564113a45c52ff3733d8733d74773bcd9971a9f17ff9 \
  --output-dir artifacts/nonhermitian-phase-fresh
pytest tests/test_linear_systems_nonhermitian.py
```

Original MIT code, prose and figures reuse this project's reciprocal-QSVT/Pauli-access modules, Qiskit **2.6.2** (Apache-2.0), NumPy **2.5.4** and SciPy **1.18.1** (BSD-3-Clause). The [manifest](../../assets/generated/linear-systems/nonhermitian-qsvt/manifest.json) links output bytes, parameters and source hashes. A dirty or newly authored module is attributed to its actual bytes, with `source_commit=null` until it belongs to a commit; it is not silently assigned the older base HEAD.
