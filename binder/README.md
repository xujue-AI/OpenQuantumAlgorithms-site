# Binder environment for Open Quantum Algorithms

The interactive Binder launch unpacks the compact public code archive (`assets/generated/openquantum-code.zip`), installs the lightweight scientific runtime pinned in `binder/requirements.txt` (Qiskit 2.6.2, NumPy 2.5.4, SciPy 1.18.1, Matplotlib 3.11.2, Pandas 3.1.1, SymPy 1.14.0, ipywidgets 8.1.8), and installs the `openquantum` package without external build steps.

Microsoft QDK (`qdk[qre]`) is intentionally omitted from the lightweight Binder demo image to keep launches fast; full surface-code physical resource reproduction uses `requirements-lock.txt` locally.
