# Reproduce a retained QDP state

Download and extract the book's complete code archive and use its locked
Python 3.12.14 environment. The archive supplies the original QDP module,
phase-export dependency and the retained-state adapters; the individual files
are inspection downloads rather than independent packages.

From the extracted code root, run a new bounded CPU check:

```bash
python -I -B scripts/check_qdp_state_output.py --source-root . --output /tmp/qdp-live-new
```

The command builds the existing unmeasured four-wire source, compares its
output with independent finite-copy and ideal recurrences, and applies two H
gates to the same retained backend. It writes source/primitive QASM and a new
state-output report. Use a fresh output directory. It needs no private plan,
coordination record or historical job context.

This is a fresh source/state example. The older legacy report suite is a
different fixture whose full controls require its fresh local runtime record;
the preserved public files do not reproduce that private fixture or renew its
historical acceptance. No private context is manufactured by this command.

The fixed-pool batch and hybrid archives include their own bounded source and
test commands in their READMEs. Their delivery policies, input parameters and
source epochs remain distinct from this unpurified legacy example. A CPU
backend continuation is not hardware state transport.

The new command retains the 16-source-wire, 100,000-operation, eight-dense-wire
and 8,000,000 operation-weighted density-entry limits of the published adapter;
the named example uses four wires and 3,415 primitives. A 60-second wall alarm
bounds the invocation on Unix. The exact-gate state-error contract is separate
from binary64 numerical checks, synthesis, physical faults and formal proof.
It executes no QDK provider, GPU, notebook kernel or publication workflow.
