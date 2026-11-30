# Option Pricing and Volatility Hedging

A Python research project exploring European and American option pricing, volatility, and dynamic hedging. The first milestone is a validated analytical Black–Scholes pricing engine, with a separate American finite-difference extension already implemented.

## Status

Scalar European Black–Scholes pricing, analytical European Greeks, and a separate finite-difference American option engine are implemented. The executed validation notebook includes independent price benchmarks, Greek comparisons, boundary checks, and plots. Array pricing, automated workflows, and release verification remain planned work.

The current test suite has **323 passing tests**: 107 European pricing tests, 95 European Greek tests, and 121 American finite-difference tests. Milestone 0 is complete; Milestone 1 remains in progress. See the [milestone checklist](docs/ROADMAP.md) for completed work and the remaining release requirements.

## Pricing example

```python
from options_lab.black_scholes import black_scholes_price
from options_lab.finite_difference import american_option_price

inputs = dict(S=100, K=100, T=1, r=0.05, sigma=0.20, option_type="put")

print(black_scholes_price(**inputs))      # European: approximately 5.57353
print(american_option_price(**inputs))  # American: approximately 6.08787

# Refine the numerical approximation when accuracy matters.
print(american_option_price(**inputs, space_steps=800, time_steps=1600))
# Approximately 6.08918
```

The American engine uses NumPy grids, fully implicit time stepping, and SciPy banded solves with policy iteration for early exercise. It supports constant continuous dividend yield and negative rates. Prices are per underlying unit. Increase both grid resolutions and expand the spatial domain to assess numerical error; the iteration tolerance controls the obstacle solve, not overall price accuracy. See the [model specification](docs/MODEL_SPEC.md#american-finite-difference-extension) for controls, limitations, and benchmark sources.

Both pricing APIs take `T` in years and annual rates/volatility as decimals (`0.20` means 20%). The model assumes constant parameters and frictionless trading. Discrete cash dividends and American Greeks are not implemented. The American solver returns an approximate scalar price; its default grid does not guarantee a fixed number of accurate decimal places.

## European Greeks and validation notebook

```python
from options_lab.greeks import black_scholes_greeks, delta

greeks = black_scholes_greeks(100, 100, 1, 0.04, 0.20, "call")
print(greeks.delta)       # Approximately 0.617911
print(greeks.vega / 100)  # Approximately 0.381388 per volatility percentage point
print(greeks.theta)       # Approximately -5.888522 per year
```

The module also provides individual `delta`, `gamma`, `theta`, `vega`, and `rho` functions. Theta is calendar-time decay per year; vega and rho are per unit decimal change. Greek calculations require positive maturity and volatility and raise `ValueError` at either zero boundary; the pricing APIs still handle those boundaries.

Open the executed [validation notebook](notebooks/01_black_scholes_validation.ipynb) to inspect benchmark tables, bump-size error analysis, European price/delta/gamma plots, and American grid convergence. Reproduce it with the project environment:

```powershell
.\.venv\Scripts\python.exe scripts/run_validation_notebook.py
```

The runner uses the invoking Python interpreter as its kernel, checks all assertions, saves notebook outputs, and regenerates the PNG files in `figures/`.

![European call and put prices, delta, and gamma against spot](figures/black_scholes_price_delta_gamma.png)

## Research direction

How does discrete delta-hedging P&L change when realized volatility differs from implied volatility, and how do hedge frequency and transaction costs affect the result?

The Black–Scholes engine will provide the reference prices and Greeks for these later experiments.

## First milestone: Black–Scholes engine

- European call and put prices, including a continuous dividend yield.
- Analytical delta, gamma, theta, vega, and rho.
- Documented units, model assumptions, input validation, and limiting cases.
- Scalar inputs first, then NumPy array support.
- Mathematical validation and an explanatory notebook.

The European engine evaluates the analytical pricing formulas. The American engine solves the Black–Scholes obstacle problem numerically. Implied-volatility inversion remains a separate extension.

## Development environment

Use **Python 3.12** (a standard CPython installation), a project-local `.venv`, and pip. The Python minor version is recorded in `.python-version` and enforced in `pyproject.toml`. Python 3.12 receives security support through October 2028; see the [Python release information](https://blog.python.org/2026/10/python-31022-31117/).

NumPy and SciPy are runtime dependencies. The `dev` extra adds pytest, Matplotlib, JupyterLab, ipykernel, and the package build tool. Setuptools provides the build backend. Dependency ranges are maintained in `pyproject.toml`; `requirements-dev.lock.txt` records the exact versions verified on Windows with Python 3.12. Resolve and verify a new snapshot when upgrading dependencies. The snapshot is a version pin file, not a cross-platform hash lock.

European pricing and Greeks evaluate analytical formulas with NumPy and SciPy's normal distribution function. The American engine uses `scipy.linalg.solve_banded`. Notebook execution uses nbformat, nbclient, and ipykernel from the `dev` extra.

## Get started on Windows

Install Python 3.12 if necessary, then run these commands in PowerShell:

```powershell
git clone https://github.com/rishisivakumar2/Option_Pricing_And_Volatility_Hedging.git
cd Option_Pricing_And_Volatility_Hedging
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.lock.txt
.\.venv\Scripts\python.exe -m pip install --no-build-isolation --no-deps -e .
.\.venv\Scripts\python.exe -c "import options_lab; print(options_lab.__file__)"
```

These commands use the virtual environment directly; PowerShell activation is optional. If your Python installation does not include the `py` launcher, use the path to your Python 3.12 executable for the environment creation command.

On macOS/Linux, create the environment with `python3.12 -m venv .venv` and use `.venv/bin/python` in place of `.\.venv\Scripts\python.exe` in subsequent commands. The pinned dependency snapshot was verified on Windows; other platforms may require a fresh dependency resolution.

For a fresh resolution of the declared dependency ranges instead of the snapshot:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

Launch notebooks with `.\.venv\Scripts\python.exe -m jupyterlab` from the repository root. Run the pricing tests with `.\.venv\Scripts\python.exe -m pytest`.

## Current structure

```text
.python-version
.gitignore
pyproject.toml
requirements-dev.lock.txt
src/options_lab/
    __init__.py
    black_scholes.py
    finite_difference.py
    greeks.py
tests/
    test_black_scholes.py
    test_greeks.py
    test_finite_difference.py
    README.md
notebooks/
    01_black_scholes_validation.ipynb
    README.md
scripts/run_validation_notebook.py
examples/README.md
figures/README.md
README.md
docs/
    ROADMAP.md
    MODEL_SPEC.md
```

Reusable calculations belong in the package; notebooks import the package and explain experiments. Pricing and Greek tests and the executed validation notebook are implemented. Standalone executable examples and the automated testing workflow remain planned work.

## Milestone completion criteria

1. Prices reproduce independently established benchmark values.
2. Put–call parity, discounted bounds, expiry payoffs, and zero-volatility limits pass validation.
3. Analytical Greeks agree with finite differences away from singularities.
4. Array results match repeated scalar evaluations.
5. A fresh checkout can install the package, run tests, and reproduce the validation notebook.
6. The README includes a working example, assumptions, conventions, and plots.

Only after these criteria are met should the first release be tagged `v0.1.0`.

## Project documents

- [Roadmap and implementation checklist](docs/ROADMAP.md)
- [Model conventions and validation specification](docs/MODEL_SPEC.md)

## Repository workflow

Use `main` for completed milestones and short feature branches for changes. Add automated Python testing with GitHub Actions when executable code and tests exist. Select a license before inviting reuse of the project.

## Later milestones

Black–Scholes and Greeks → implied-volatility inversion → Monte Carlo pricing → discrete delta hedging → realized versus implied volatility → transaction costs.
