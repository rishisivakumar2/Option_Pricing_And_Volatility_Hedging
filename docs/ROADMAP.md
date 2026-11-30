# Project roadmap

## Milestone 0 — Repository and specification

- [x] Draft the README and project scope.
- [x] Define model conventions and validation requirements.
- [x] Create the GitHub repository `Option_Pricing_And_Volatility_Hedging`.
- [x] Publish the initial project documentation.
- [x] Choose Python 3.12 with pip, a local virtual environment, and `pyproject.toml` dependency declarations.
- [x] Create the installable `src/options_lab` package skeleton and a local development environment.

Milestone 0 is complete. The package installs and imports, and exact development dependency versions are recorded in `requirements-dev.lock.txt`. Setup instructions are in the README. Scalar European pricing and an American finite-difference extension are now implemented; the remaining Milestone 1 work is listed below.

## Milestone 1 — Analytical Black–Scholes engine

In progress: scalar pricing is complete. Analytical Greeks, array pricing, the validation notebook, automated workflows, and release verification remain open. The current pricing suite has 228 passing tests: 107 European tests and 121 American finite-difference tests.

### 1. Pricing

- [x] Implement scalar European call and put pricing with dividend yield.
- [x] Validate inputs and define expiry and zero-volatility behavior.
- [x] Establish independently verified reference examples.
- [x] Test put–call parity, discounted price bounds, and monotonicity.

### 2. Greeks

- [ ] Implement delta, gamma, theta, vega, and rho.
- [x] Document units and theta sign convention in `docs/MODEL_SPEC.md`.
- [ ] Define behavior at payoff kinks and other singular boundaries.
- [ ] Compare Greeks with finite differences over several step sizes.

### 3. Arrays and numerical behavior

- [ ] Define supported shapes and broadcasting behavior.
- [ ] Add NumPy array support and verify scalar consistency.
- [x] Check scalar deep in/out-of-the-money cases, short maturities, low volatility, dividends, and negative rates.
- [x] Set absolute and relative tolerances for the implemented scalar pricing tests.
- [ ] Extend numerical stress cases and tolerances to array prices and Greeks.

### 4. Demonstration and release

- [ ] Create a validation notebook with benchmark tables and plots.
- [ ] Plot call and put prices, delta, and gamma against spot.
- [ ] Explain analytical versus numerical Greek comparisons.
- [x] Add installation, example usage, and test instructions.
- [ ] Configure automated tests for pushes and pull requests.
- [ ] Verify reproduction from a fresh checkout.
- [ ] Tag `v0.1.0` only after validation is complete.

## Completed extension — American finite-difference pricing

Implemented ahead of the later research milestones. This extension does not complete the remaining analytical-engine release criteria.

- [x] Add a separate scalar American call/put API, keeping `black_scholes.py` as the European analytical reference.
- [x] Implement NumPy log-price grids, fully implicit time stepping, and SciPy banded solves.
- [x] Enforce early exercise through policy iteration and complementarity residual checks.
- [x] Handle expiry, zero-volatility optimal exercise, continuous dividend yield, and negative rates.
- [x] Validate published American prices, European limiting cases, and immediate exercise regions.
- [x] Test grid refinement, domain expansion, input validation, and iteration failure.
- [x] Document grid controls, benchmark tolerances, and numerical limitations.

Possible follow-ups are American Greeks, exercise-boundary output, discrete cash dividends, and higher-order time stepping. The current API supports prices with a constant continuous dividend yield.

## Milestone 2 — Implied volatility

Invert the pricing function using a bracketed method and Newton–Raphson. Investigate low-vega failure cases, admissible price bounds, convergence, and recovery of known synthetic volatilities.

## Milestone 3 — Monte Carlo

Simulate risk-neutral geometric Brownian motion, estimate discounted European option payoffs, and compare estimates and confidence intervals with analytical prices. Study convergence over repeated seeded experiments.

## Milestone 4 — Discrete delta hedging

Simulate stock paths, rebalance delta at discrete dates, and track a consistently defined self-financing cash account. Study terminal hedging-error distributions and convergence with hedge frequency.

## Milestone 5 — Volatility mismatch

Vary actual volatility while holding pricing volatility fixed. Compare hedging with implied volatility and with the assumed actual volatility. Explain the assumptions under which theoretical predictions apply.

## Milestone 6 — Transaction costs and project report

Add proportional trading costs and investigate the tradeoff between frequent hedging and trading expense. Produce reproducible figures and a concise report answering the central research question.

## Optional extensions

American finite-difference pricing is implemented as documented above. Remaining optional extensions include market-data volatility surfaces, binomial trees, additional PDE schemes, discrete dividends, and volatility forecasting. Prioritize new extensions alongside the unfinished core pricing and hedging investigation.

## Suggested GitHub issue titles

1. Define package environment and installation (completed in Milestone 0)
2. Implement European call and put pricing (completed)
3. Validate scalar pricing identities and boundary cases (completed)
4. Implement and validate analytical Greeks
5. Add array support and numerical stress cases
6. Build the Black–Scholes validation notebook
7. Add automated testing and prepare v0.1.0
8. Implement and validate American finite-difference pricing (completed)

These titles are a proposed backlog; GitHub issues have not yet been created.
