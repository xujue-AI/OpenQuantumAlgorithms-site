# Public-only H2 energy replay

This follow-up leaves the original 304-file contribution unchanged. Its supplied
full sixteen-dimensional H2 model, HF basis 5, ten phase bits, all phase/data/label
outcomes and 45 fresh-trial folded median are preserved. The correct query count
is **46,035**: 45 × (2¹⁰ − 1). The original HANDOFF.json's 46,535 is a transcription
error; the workload, certificate, resource ledger and 531,441,450-primitive total
agree on 46,035. The separate count correction binds the sealed originals.

The new `qubitized_energy.public_replay` adapter requires only the genuine public
layout, the external portable layout/index anchors and its own code digest. It
authenticates all 304 public files, thirteen source modules, the model, five
closed data packets, all 46 array records and 43 nested references before importing
scientific packages. It checks the complete 512×512 operator against both exact
512×256 public column records, verifies HF/QFT/readout/repetitions and then uses
the owned matrix as a bounded classical simulation backend. No private
SOURCE_BINDING, private-context specification, part-binding record or
QUBITIZED_ENERGY environment is reconstructed, required or authenticated.

The original private-cache entry remains unchanged. Use the separate public API
through `scripts/replay_qubitization_h2_public.py` for this public reproduction.
The original twelve creator/replay stages are not rerun. The adapter evaluates
one complete primary trial law, independent true and nominal-loaded laws, actual
IQFT versus FFT, folded/median distributions and all 35 consumer arrays. The eight
full-access operator arrays are authenticated as saved public data; their earlier
full creator/operator checks are not repeated solely for packaging.

## Run from an installed public layout

Use Python 3.12 and the supplied locked environment. Replace `PROJECT` with the
project directory, `OUT` with an absent fresh output directory, and use the exact adapter digest shown below. The portable layout digest
is `25e8daec014d5616f81e3107243f875c473d1939292c175d247291ba655471c9`;
the original evidence-index digest is
`73899359515e49cb1decc7b4ef484cb3290bc5e28059d4415e12aacc91f0e1df`.

```sh
python -I -B PROJECT/scripts/replay_qubitization_h2_public.py \
  --project-root PROJECT \
  --layout-binding PROJECT/assets/generated/simulation/qubitization-h2-energy-20261120/public-reproduction/PUBLIC_LAYOUT_BINDING.json \
  --layout-sha256 25e8daec014d5616f81e3107243f875c473d1939292c175d247291ba655471c9 \
  --index-sha256 73899359515e49cb1decc7b4ef484cb3290bc5e28059d4415e12aacc91f0e1df \
  --adapter PROJECT/src/qubitized_energy/public_replay.py \
  --adapter-sha256 06dc79bc7aa130b986ba3dc4126e9f4604ce72a8e94308a3dc766e2c6e5d32f5 --output OUT
```

The 28 metadata/integrity cases run with portable defaults and fixed external
pins in a fresh process:

```sh
python -I -B PROJECT/tests/isolated/qubitization_h2_public_checks.py
```

The ordinary `pytest` suite discovers
`tests/qubitized_energy/test_public_replay.py`, which runs those same 28 cases in
a bounded fresh subprocess. This keeps the absence-of-scientific-import checks
valid when neighboring tests have already imported numerical packages. The
separate `scripts/run_qubitization_h2_public_tests.py` accepts explicit source
and layout pins for captured test runs; it uses the same case bytes.

The installed-wrapper probe passed in 16.347 seconds wall/15.902 seconds CPU,
including the same 28 cases using default public paths and pins. The
[public execution record](../../assets/generated/simulation/qubitization-h2-energy-20261120/public-reproduction/EXECUTION_EVIDENCE.json)
keeps exact code, job, receipt and stream digests without local coordinates.

The source array and work limits remain one million complex entries, nine-wire
complete operators, twenty-wire trial states and 3,000,000,000 per-process proxy
work units. The adapter admits one numeric run per process, including across
alias imports, and refuses reused output directories. The fresh worker run used
240-second wall/210-second CPU limits and one requested thread. Twenty-eight
public-layout/integrity tests passed; the public primary replay passed in
14.772 seconds wall/14.292 seconds CPU with 516,775,196 work units. All 35
reproduced consumer arrays had zero maximum-entry differences. These are proxy
work units and process observations, not quantum query costs or measured FLOPs.

## Results and limits

The source workload remains 46,035 walks, 531,441,450 primitive occurrences and
810 resets/readouts (450 phase plus 360 data/label). The cache does not remove
PREPARE/unprepare, controlled SELECT/reflection, clock, QFT or readout costs.

The independent full-space ground energy remains −1.1373060357534 Ha, with gap
0.6009359571991293 Ha and HF weight 0.9875597343674857. The primary conditional
ideal emitted-source bound is 0.011624464374723765 Ha, with success lower bound
0.9953281768103697, meeting the 0.02 Ha/failure 0.01 request.

Raw floating artifacts are preserved: emitted phase mass
1.0000000001015115, emitted-versus-nominal TV diagnostic
5.0733375775065473e−11, and emitted median bad-mass diagnostic
−1.531202141660033e−16 with negative PMF roundoff mass
2.220446049250313e−16. Floating backend error remains uncertified. The ideal
source-TV bound 1.7243134806156143e−11 is separate; the larger floating TV includes
backend rounding. A negative or rounded-zero tail is not a zero-failure claim.
No probabilities are normalized or clamped to hide these diagnostics.

Fourteen-bit 1 mHa H2 and the two-copy family remain generation/error/accounting
only; the three-copy source-cap refusal is retained. No new native/provider/QDK,
notebook kernel, GPU, remote, physical pricing or publication jobs are performed.
Physical values remain null, and shared registrations and publication remain
coordinator-owned.
