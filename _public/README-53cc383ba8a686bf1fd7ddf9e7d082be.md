Original MIT finite QADMM implementation. The nine original quantum modules retain their source provenance.

Run from this source folder with Python3.12.14 and the locked dependencies:

```sh
python -I -B scripts/generate_qadmm_full.py --output my-k8 --wall-seconds 1800
python -I -B src/openquantum/optimization_qadmm_verify.py --capture my-k8 --manifest-sha256 MANIFEST_SHA --archive-sha256 ARCHIVE_SHA --require-full --wall-seconds 600 --report replay.json
```

The first command performs a real bounded controller run. The second authenticates and numerically replays the complete saved records without executing packet source. Constructor compilation caching removes zero quantum events/trials.

Related formal project: [SQIR/VOQC](https://github.com/inQWIRE/SQIR). This package contains no mechanized QADMM proof.
