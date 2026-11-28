# Finite sampler interface versus the continuous Gaussian target

November 25, 2026. This proof concerns the pinned pilot's returned `final_x`,
not its trace's `normal`/`raw_next` fields or an unrounded mathematical Langevin process.

The source uses three signed input bits and one fractional bit, validates its
initial state with `encode_fixed`, rounds each update to integer units, rejects
units outside -4 through 3 before assigning the new state, and returns the state
only on completion. Thus every successful returned state belongs to
G={-2,-3/2,-1,-1/2,0,1/2,1,3/2}. Aborted runs return `None`.
This is eight states; the eight-bit keys 0 through 128 belong to mean decoding
and are not the state interface.

Use the measurable space X=R disjoint-union {bottom}, with the usual Borel
sets on R and a measurable abort/failure tag. Retain abort mass: do not
renormalize successful observations. Any normalized law P of the specified
state-delivery interface is supported on the finite measurable set
A=G union {bottom}. The original article specifies pi proportional to exp(-f)
and f0=(x+1)^2/2, f1=3(x-1)^2/2. Their average is
f=x^2-x+1=(x-1/2)^2+3/4, so the named target is Q=N(1/2,1/2),
consistent with the source's analytic-target metadata. Extend Q to X with
Q({bottom})=0. Its density on R is
q(x)=pi^(-1/2) exp(-(x-1/2)^2), so it is non-atomic. Hence

P(A)=1, Q(A)=0, P(X\A)=0, Q(X\A)=1.

For statistical total-variation distance d_TV(P,Q)=sup_B |P(B)-Q(B)|,
the event A gives d_TV(P,Q)>=1, and probabilities bound it above by 1.
Therefore d_TV(P,Q)=1 (the unhalved signed-measure variation norm is 2).
Since P is not absolutely continuous with respect to Q, D_KL(P||Q)=infinity
by the definition of relative entropy. The complement X\A similarly proves
Q is not absolutely continuous with respect to P and D_KL(Q||P)=infinity.
This requires no distribution weights, Gaussian CDF, trajectories or shots.

Consequently this fixed output interface cannot attain any statistical-TV
error strictly below 1 or any finite KL bound against that continuous target,
regardless of how much resource is assigned to the same interface. There is
no finite end-to-end resource cost attaining those particular target bounds.
The result still holds if a mathematically exact continuous normal is used
before the source's explicit final rounding: rounding, not a claim about
Gaussian-service hardware, supplies the finite returned-state support.

The claim is deliberately limited. Implementing the exact finite stopped
program is a different task; its Gaussian/feedback service costs remain unknown.
The saved rounded/normalized-grid TV and W2 diagnostics are different targets.
This singular-support proof gives no W2 lower bound and does not preclude
weak/Wasserstein convergence of increasingly fine discretizations. It is not
a universal physical sampling impossibility, a theorem for a changed continuous
output interface, or a numerical convergence certificate for the ideal manuscript
algorithm. The source already sets its continuous-mixing claim to false.
No original failure flags, observations, target tolerances or population data
are modified, and no original scientific computation is run.
