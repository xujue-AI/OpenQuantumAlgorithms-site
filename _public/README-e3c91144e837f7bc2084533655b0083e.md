# Current public QRAM fixture verification — November 25, 2026

The exact `2026-11-20.public1` source and its adjacent-file checker passed all
36 bounded standard-library fixtures in a separate CPython 3.12.14 process.
The source and checker hashes are in `REPORT.json`; the unchanged historical
`qram-public-20261120/CHECKSCOPE.json` still describes the earlier original-source run.

Run the current public fixture suite from the complete project source:

```sh
python -I -S -B assets/generated/optimization/qram-public-20261120/source/check_qram_source.py -v
```

The checker resolves and authenticates `qram_source.py` next to its own file.
It does not search the working directory, `PYTHONPATH`, or installed packages.
The reported suite time was 0.770 seconds; the observed external process time
was 0.859300833 seconds, below the 30-second execution cap. These are CPU
fixture times. No new peak-RSS measurement was taken.

The suite checks literal primitive semantics, bounded loading/query/transfer,
coherence, routing and cleanup, plus mutation and domain-refusal cases. Its
replay limit is 12 total wires, 4,096 amplitudes, 100,000 records and 32 million
primitive-amplitude visits per replay, within a monotone 160-million suite
reservation. Reset is supported only for a definite computational-basis bit;
complex comparisons use absolute tolerance 2e-11 with no global-phase fit.

This result covers the 36 named fixtures on the current public snapshot.
It does not validate every input, a larger or complete F5 application, new
figure instances, optimization or ADMM performance, notebook execution,
physical hardware, or a formal/uniform operator-norm theorem. The original
source, checker, records, notebook, download ZIP and earlier scope receipt
were not changed. All publicly copied log text is in `fixture-stderr.txt`.
