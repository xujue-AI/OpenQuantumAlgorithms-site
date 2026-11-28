# QADMM complete resource accounting

Recorded November 23, 2026. This report independently counts authenticated retained records; it executes no circuit or packet source. Numerical acceptance comes from the separate saved-packet replay.

The packet contains **8 committed iterations**, 104 sampled instruments, 104 retained programs and **3,938,128 complete events**. The declared full-controller flag is `true` and raw full-target flag is `true`.

| Quantity | Independently recounted value |
|---|---:|
| Modeled independent-copy bounds | [109051904, 109051904] |
| Complete N-weighted event bounds | [4,129,426,505,728, 4,129,426,505,728] |
| Serial repeated dependency-layer bounds | [2,917,736,120,320, 2,917,736,120,320] |
| Maximum instrument wires | 12 |
| Maximum instrument complete events | 51,066 |
| Maximum instrument dependency depth | 36,060 |
| Continuous rotation occurrence bounds | [1140750024704, 1140750024704] |
| Existing T/TDG occurrence bounds | [822083584000, 822083584000] |

Preparations, signed SELECT, every walk repetition, inverse preparations, work computation/uncomputation, resets and readouts are included. Failed herald outcomes still use a complete copy. The CPU's single Born-law evolution followed by a binomial draw represents these independent copies; it does not reduce device gate work. Global scalar phase is retained without inventing an extra gate.

Known refusals before a draw have zero modeled copies. A retained program with unknown sampling progress receives a [0,N] workload range. Incomplete compiler work remains in the observed CPU totals; a diagnostic construction upper bound is not presented as an emitted circuit.

Physical readouts also require classical aggregation: sum_j N_j counter updates, or conservatively O(sum_j N_j log(N_j+1)) bit work, plus inspection of sum_j N_j c_j measured bits. With serial instruments, a streaming count uses O(log(N_max+1)) live counter bits plus P c_max readout-buffer bits. Saving all zero-outcome indicators adds sum_j N_j bits; saving full readout bitstrings adds sum_j N_j c_j bits. The CPU's single Binomial(N,p) draw is a modeling shortcut and does not eliminate this device-output processing.

## Logical schedules and space

For instrument j with emitted length L_j, occupied-wire depth D_j and N_j copies, serial work is sum_j N_j L_j and serial layers are sum_j N_j D_j. A layer advances every occupied quantum wire; disjoint wires may advance simultaneously. Operations have unit duration in this ideal count.

With P=32 independent copies per instrument batch, the conservative sequential-instrument schedule needs dependency-layer bounds [91179253760, 91179253760] and at most 384 logical instrument wires plus 192 readout bits. The general expressions are sum_j ceil(N_j/P)D_j and P max_j q_j. Adaptive iterations remain sequential because measured data is reloaded.

## Source storage and observed CPU resources

The archive occupies 1,440,114 bytes; expanded members occupy 2,330,395 bytes. Source members occupy 306,381 bytes. Compact program JSON expands to 42,110,316 bytes; its exact eight-byte records occupy 31,505,024 bytes. A largest single complex128 statevector contains 65,536 bytes. Python/SDK objects, tensor workspaces and serialization buffers make process memory larger.

Dense inputs take O(m n^2) real words, the Gram table O(m^2), and the two classical matrix iterates O(n^2). Retaining histories and programs adds O(K(n^2+m)+sum_j L_j+S_max) words/events, where S_max is the pre-factor expanded source/control representation. A streaming generator retains a single source S_j and lowered instrument L_j plus dense feedback data and construction temporaries; this is a scaling expression, not a fixed peak-memory guarantee.

The supplied run receipt reports wall 791.4279316669854 s, CPU 789.4819130000001 s and peak RSS 630931456 bytes. Its wrapper failure is `None`. These are actual CPU receipts; wrapper return and full-controller acceptance are separate.

Recorded committed classical counters:

```json
{
  "classical_iterate_entries_written": 80,
  "dense_loader_table_entries_processed": 128,
  "rhs_inner_product_multiplications": 128
}
```

The counters omit some norm, clipping, projection, averaging, compiler and serialization arithmetic; measured CPU totals include the executed wrapper work. Fixed n=2 recovery adds twelve-decimal rounding, exact rational PSD/equality checks and forty bisection steps after all quantum updates.

## Accuracy, conditioning and size scaling

J=K(m+2n^2+3); only exact-zero RHS may skip the m+1 inverse instruments, without reducing confidence reservation

N counts all fresh preparations and failed herald outcomes; one CPU Born evolution plus Binomial(N,p) models N independent device copies

sigma=sqrt(2 log(2J/delta)/N), E_F=n^(3/2) beta (sigma+eta_num); PSD padding adds E_F I and at most sqrt(n) E_F extra Frobenius error before radius clipping

For the exact radius-projected update at the same input, radial projection is nonexpansive and e_step <= e_poly+(1+sqrt(n)) E_F+e_input+e_synth, where e_poly=sqrt(n) alpha_V*(3/16) for S and /gamma for X; all premises are conditional

Let e_num=(1+sqrt(n))*n^(3/2)*beta*eta_num and a=epsilon_step-e_poly-e_num-e_input-e_synth. Only if a>0 can this bound guarantee the allowance using finite N; require N>=2 log(2J/delta)*[((1+sqrt(n))*n^(3/2)*beta)/a]^2 (rounded up, within implementation limits). a<=0 cannot be remedied by more copies under this fixed polynomial/premise

The finite-N inversion is for an assigned single-step after-padding/radius-projection error bound. It is not a uniform outer-controller convergence theorem or a guarantee for every error regime

N_entry=O(n^3 beta^2 log(J/delta)/epsilon_F^2); 2n^2 matrix entries per iteration give O(K n^5 beta^2 log(J/delta)/epsilon_F^2) copies before multiplying by circuit events/depth

Quartic scalar positive-part bias is 3/16 on [-1,1]; matrix Frobenius bias <=sqrt(n) alpha_V*3/16 (and /gamma for X). More copies do not remove this bias

alpha_V <=1+R_y+||y_raw-y_clipped||_1+gamma R_X, using ||C||_F,||A_i||_F<=1

p(t)=(3sqrt(3)/4)(t-t^3), beta_G=(3sqrt(3)/4)det(G)^2/||G||_F^3; readout scale 1/beta_G=Theta(kappa_G^2) for [[1,rho],[rho,1]]

At fixed ||u||, confidence and output precision, direct inverse-vector shots can scale Theta(kappa_G^4); constant cubic query count does not remove readout cost

If alpha_V=Theta(sqrt(n)), direct matrix copy work above becomes O(K n^6 log(J/delta)/epsilon_F^2), with explicit solution/radius growth; this is not optimized n^2 tomography

The guarded row loader uses per-prefix Gray parity, not optimal multiplexing/QROM: the raw n-vector loader costs sum_k 2^k*2^k=O(n^2) literal leaves; row selection and n rows give conservative O(n^4) Frobenius-access leaves. Selecting r<=6 components gives O(r^2 n^4); fixed quartic words/powers add a constant multiplier. These are guarded-source extrapolations, not unbounded-n execution claims

Using the fixed-quartic full norm/entry bound L_max=O(r^2 n^4), direct all-entry matrix tomography gate work is O(K r^2 n^9 beta_max^2 log(J/delta)/epsilon_T^2). beta_max is the matrix readout reconstruction scale, not inverse beta_G or expanded-source storage S_max. If beta_max=Theta(sqrt(n)), this becomes O(K r^2 n^10 log(J/delta)/epsilon_T^2)

The n^9/n^10 expressions assume an assigned per-iteration, pre-padding tomography allowance epsilon_T. Total optimization error requires epsilon_T(K,epsilon), independent polynomial/input/synthesis/numerical allowances and padding amplification; inverse-vector tomography adds its own RHS norm and kappa_G-dependent work. No uniform end-to-end convergence theorem is inferred from the fixed demo

Dense table reads are Theta(r n^2), with row norms/tree arithmetic conservatively O(r n^2 log n). Gate expansion and classical input reads have different scaling

A leaf with k controls and w clean-work bits has conservative O(w+2^(k-w)) expansion; guarded k<=11,w<=8. Enough clean work can reduce this to O(k), but pre-factor construction/validation still materializes expanded definitions S_j. Reuse only saves repeated compute for identical consecutive control tuples and retains the full resulting leaves

For emitted length L_j/depth D_j, total complete work=sum_j N_j L_j, serial logical layers=sum_j N_j D_j, P-copy batches=sum_j ceil(N_j/P)D_j; compiler memory includes raw expanded source S_j as well as L_j

## Conditional synthesis and physical conversion

The following are explicit conditional conversions; no synthesized circuit, routing schedule, code distance or factory realization has been executed.

Choose per-occurrence operator error epsilon_rot with R_total epsilon_rot <=epsilon_synth for a conservative whole-run union/telescoping bound; a per-copy/Born error budget may be less conservative if justified separately

T_total <=T_native+R_total tau_T(epsilon_rot), if each retained continuous rotation has a certified synthesis with <=tau_T T/TDG operations; parameter sharing saves compiler work, not per-occurrence device gates

D_serial_synth <=D_serial+R_total tau_D(epsilon_rot) is a conservative insertion bound before routing; exact certified schedules may be tighter

Replace each literal/synthesized gate by its routed implementation; bound depth by chi_route D_synth only when the topology/scheduler supplies that certified expansion factor

T_logic <=tau_layer D_route for a uniform logical-layer duration, or sum of duration-weighted dependency layers; include reset/readout and classical feedback T_fb separately

Q_phys=a_data d^2 Q_logic+F Q_factory(d)+Q_route(d), given an explicit code/layout coefficient a_data, code distance d, factory count F and routing space

T_compute=tau_cycle c_layer(d) D_route+T_fb. With a proven buffered schedule/factory throughput r_T, T_FT >=max(T_compute,T_total/(F r_T)); T_compute+T_total/(F r_T)+T_startup is a conservative provisioned schedule bound

Allocate p_fail between statistical sampling, numerical/synthesis and physical faults. Require N_locations p_L(d)<=delta_phys only when a code/noise model supplies p_L(d); it is not a numerical-premise certificate

Inputs still required for a numerical physical estimate: certified rotation synthesis, hardware topology/routing, logical gate/reset/readout durations, code/noise model, factory throughput/space, feedback latency.

## Authentication and limits

Manifest SHA-256: `a7094532496896bb761e56153cc473b038762821745a591ae3228794c6f500fb`. Archive SHA-256: `5baa34a2e6b20668814ca76d6b916089c2eb08bbdde994aad8f29f6d4f8d01a8`. Counting utility SHA-256: `f29acf5f3a85dd93ce92c99139fd1de39f9ef5edd1fadac0cd3d3d80fe2057f5`.

The JSON companion retains every per-instrument count and depth, lower/upper workload ranges, raw flags, source/storage accounting and replay correspondence. This report cannot turn an interrupted prefix into a complete controller or establish quantum hardware, generic paper-complexity or formal acceptance.
