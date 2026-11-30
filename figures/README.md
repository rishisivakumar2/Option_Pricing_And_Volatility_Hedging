# Figures

The executed validation notebook generates these figures:

- `black_scholes_price_delta_gamma.png`: European call/put prices, delta, and gamma against spot.
- `greek_finite_difference_errors.png`: sensitivity of numerical Greek error to bump size.
- `american_grid_convergence.png`: American call convergence and the put exercise premium.

Regenerate them with `.venv/Scripts/python.exe scripts/run_validation_notebook.py`
from the repository root. The same figures are embedded in the notebook outputs.
