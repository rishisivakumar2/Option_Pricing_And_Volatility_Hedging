# Research notebooks

[`01_black_scholes_validation.ipynb`](01_black_scholes_validation.ipynb) contains
executed benchmark tables, independent payoff quadrature, pricing identities,
Greek finite-difference checks, boundary checks, and reproducible plots. It also
illustrates the separate American engine's early-exercise premium and convergence.

Notebooks import `options_lab`; reusable pricing and Greek code belongs in
`src/options_lab`. Install the package with `.[dev]` before execution.

From the repository root, execute every cell in a fresh kernel with:

```powershell
.\.venv\Scripts\python.exe scripts/run_validation_notebook.py
```

The runner uses its own Python interpreter for the kernel, saves outputs into
the notebook, and regenerates the figures in `figures/`. It stops on errors or
failed assertions. For interactive work, select the project's `.venv` kernel in
VS Code or launch `.\.venv\Scripts\python.exe -m jupyterlab`.
