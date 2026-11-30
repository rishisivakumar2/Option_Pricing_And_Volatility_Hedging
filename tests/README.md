# Tests

Scalar pricing tests cover independent reference prices, put–call parity,
discounted bounds, monotonicity, expiry and zero-volatility cases, and input
validation.

American finite-difference tests cover published reference prices, comparisons
with the European engine, early exercise and complementarity, negative rates,
expiry, deterministic optimal stopping, grid refinement, domain expansion, input
validation, and convergence failure. Benchmark sources and numerical tolerances
are recorded in the tests and `docs/MODEL_SPEC.md`.

European Greek tests cover fixed references, bump-and-reprice comparisons over
three step sizes, differentiated put–call parity, the Black–Scholes PDE identity,
units, and explicit boundary errors. Array tests remain planned work.

Run `python -m pytest` from the repository root with the package and development
dependencies installed.
