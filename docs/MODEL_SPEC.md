# Black–Scholes model specification

## Scope and assumptions

European calls and puts under constant volatility, a constant continuously compounded risk-free rate, and a constant continuous dividend yield. The underlying follows geometric Brownian motion. The model assumes frictionless markets and continuous trading. `black_scholes.py` provides the European analytical reference. A separate American finite-difference extension is described below. Discrete cash dividends are outside the current implementation.

## Inputs

| Symbol | Meaning | Convention |
| --- | --- | --- |
| S | Current underlying price | Positive, finite |
| K | Strike | Positive, finite, same currency as S |
| T | Remaining time to expiry | Nonnegative, finite, years |
| r | Risk-free rate | Finite annual continuously compounded decimal; negative values allowed |
| sigma | Volatility | Nonnegative, finite, annualized decimal |
| q | Dividend yield | Finite annual continuous decimal; default zero |
| option_type | Payoff type | Explicit call or put |

Rates and volatility use decimals: 0.20 denotes 20%. No calendar-date or day-count conversion is required in the first version; the caller supplies T in years.

## Outputs and Greek conventions

- Price is per underlying unit. Apply an option contract multiplier separately.
- Delta is the first derivative with respect to S.
- Gamma is the second derivative with respect to S.
- Theta is the calendar-time derivative, equal to minus the derivative with respect to remaining maturity T, with other inputs fixed. Report per year.
- Vega is the derivative with respect to sigma, per unit change. Divide by 100 for a one-percentage-point change.
- Rho is the derivative with respect to r, per unit change. Divide by 100 for a one-percentage-point change.

## Analytical formulas for positive T and sigma

Let N denote the standard normal cumulative distribution function.

```text
d1 = [ln(S/K) + (r - q + sigma²/2) T] / (sigma sqrt(T))
d2 = d1 - sigma sqrt(T)

Call = S exp(-qT) N(d1) - K exp(-rT) N(d2)
Put  = K exp(-rT) N(-d2) - S exp(-qT) N(-d1)
```

## Analytical European Greeks

`options_lab.greeks.black_scholes_greeks` accepts the same scalar inputs as the
European price function and returns an immutable `Greeks` result with `delta`,
`gamma`, `theta`, `vega`, and `rho` fields. Individual functions with those names
return a single sensitivity. These are European sensitivities; they do not
differentiate the American finite-difference solver.

Let `phi` denote the standard-normal density, `eta=+1` for a call and `eta=-1`
for a put, and let `d1`, `d2` be defined above. For positive T and sigma:

```text
delta = eta exp(-qT) N(eta d1)
gamma = exp(-qT) phi(d1) / (S sigma sqrt(T))
theta = -S exp(-qT) phi(d1) sigma / (2 sqrt(T))
        + eta q S exp(-qT) N(eta d1)
        - eta r K exp(-rT) N(eta d2)
vega  = S exp(-qT) phi(d1) sqrt(T)
rho   = eta T K exp(-rT) N(eta d2)
```

Theta is the calendar-time derivative per year, not the remaining-maturity
derivative. Vega and rho are per unit decimal change; divide by 100 for a
one-percentage-point change. Fixed standard-case references, price finite
differences at three bump sizes, differentiated put–call parity, and the
Black–Scholes PDE identity validate these formulas in `tests/test_greeks.py`.

## European boundary policies

The scalar European implementation returns intrinsic payoff at T = 0. At sigma = 0 and T > 0, it returns the deterministic discounted payoff:

```text
Call = max(S exp(-qT) - K exp(-rT), 0)
Put  = max(K exp(-rT) - S exp(-qT), 0)
```

The Greek API has a uniform smooth-domain policy: require T > 0 and sigma > 0. It raises `ValueError` at T = 0 or sigma = 0 for every Greek, including away from payoff kinks where a particular derivative or one-sided limit could be defined. This explicitly avoids assigning ordinary derivatives at nondifferentiable points or silently choosing a limiting convention. The aggregate and individual Greek functions use the same policy. Invalid financial inputs are validated before checking these boundaries.

The scalar API rejects invalid option types, negative T or sigma, nonpositive S or K, and nonfinite inputs with clear errors. Numeric strings, booleans, complex numbers, and arrays are unsupported. Invalid numeric types raise `TypeError`; invalid domains and option types raise `ValueError`. Specify array broadcasting and invalid-element behavior before adding array support.

## Validation requirements

Put–call parity:

```text
Call - Put = S exp(-qT) - K exp(-rT)
```

Discounted European bounds:

```text
max(S exp(-qT) - K exp(-rT), 0) <= Call <= S exp(-qT)
max(K exp(-rT) - S exp(-qT), 0) <= Put  <= K exp(-rT)
```

Compare analytical Greeks with finite differences at smooth interior points. For theta, account for the sign difference between calendar time and remaining maturity. Use multiple step sizes to distinguish truncation error from floating-point cancellation.

Test ordinary parameter combinations and difficult regions. For small option values, use absolute tolerances alongside relative tolerances. Reference prices must be established independently of the implementation under test.

## Initial demonstration inputs

For S = 100, K = 100, T = 1 year, r = 0.04, sigma = 0.20, q = 0, the European call is approximately 9.9250537173 and the put is approximately 6.0039976325. The tests establish reference prices through separate benchmark constants and independent discounted-payoff quadrature.

## Executed validation notebook

`notebooks/01_black_scholes_validation.ipynb` imports the package and validates
independent discounted-payoff quadrature, fixed price/Greek references, parity,
discounted bounds, boundary policies, and bump-and-reprice Greeks over multiple
step sizes. It explains theta's sign and the units of vega/rho and illustrates
truncation error versus floating-point cancellation. Price, delta, and gamma
plots against spot are exported to `figures/`, along with Greek error and American
grid-convergence figures.

Run `.venv/Scripts/python.exe scripts/run_validation_notebook.py` after installing
the development extra. The runner executes every code cell in a fresh kernel
using the invoking interpreter, fails on notebook errors, and saves the executed
outputs. This verifies the notebook in the current environment; fresh-checkout
installation and release verification remain separate roadmap tasks.

## American finite-difference extension

`options_lab.finite_difference.american_option_price` prices scalar American calls
and puts under the same constant-parameter model and input conventions. It returns
a Python float per underlying unit. The analytical European function is unchanged.
This extension provides prices; American Greeks and the exercise boundary are not
part of the returned API.

### Numerical method

Let `tau` be remaining maturity and `x = log(S)`. In the continuation region,

```text
dV/dtau = (sigma²/2) d²V/dx² + (r - q - sigma²/2) dV/dx - r V.
```

The expiry condition is intrinsic payoff. The solver uses a uniform log-price
grid, fully implicit (backward Euler) time stepping, and centered spatial
differences. When drift dominates diffusion, it switches to a monotone upwind
stencil. Centered space accuracy is second order; the upwind region and time
stepping have first-order accuracy.

Every time step solves the discrete complementarity problem

```text
A v - b >= 0,  v - payoff >= 0,
(A v - b) * (v - payoff) = 0  elementwise.
```

Policy iteration selects exercise or continuation at every interior node and
uses `scipy.linalg.solve_banded` for each tridiagonal policy system. It checks
the maximum absolute residual of `min(A v - b, v - payoff)` before accepting a
step. Failure to meet tolerance raises `RuntimeError` rather than returning an
unconverged price. See [Reisinger and Witte, policy iteration](https://arxiv.org/abs/1012.4976).

### Boundary and zero-volatility policies

At expiry return intrinsic exactly. With zero volatility, the American value is

```text
max over 0 <= u <= T of max(sign * (S exp(-q u) - K exp(-r u)), 0),
sign = +1 for calls, -1 for puts.
```

Evaluate both endpoints and any interior stationary time. For nonzero r and q
of the same sign and r != q, the candidate stationary time is
`log(r K / (q S)) / (r - q)`. A maximum can occur strictly before expiry, so the
European zero-volatility formula alone is insufficient.

At positive volatility, the same deterministic optimal-exercise value supplies
the far-field Dirichlet boundary approximation. Automatic bounds extend beyond
both spot and strike by `max(0.5, 6 sigma sqrt(T)) + abs(r-q) T` log-price units.
Both bounds are strictly positive. The final price is linearly interpolated in
spot, respecting immediate intrinsic payoff at the requested spot.

### Numerical controls and limitations

| Keyword | Default | Meaning |
| --- | --- | --- |
| `space_steps` | 400 | Log-price intervals; integer at least 4 |
| `time_steps` | 1000 | Implicit time steps; integer at least 1 |
| `s_min`, `s_max` | Automatic | Positive finite domain endpoints, strictly enclosing spot and strike |
| `tolerance` | 1e-8 | Positive finite absolute obstacle residual tolerance, in price units |
| `max_iterations` | 100 | Positive integer policy iteration limit per time step |

All supplied controls are validated, including at expiry and zero volatility.
With negative r, require `1 + r*T/time_steps > 0` for the implicit matrix's
monotonicity; otherwise increase `time_steps`. Invalid controls raise clear
`TypeError` or `ValueError` exceptions. Unrepresentable calculations can raise
`OverflowError`.

These are numerical approximations with no universal decimal-accuracy guarantee.
Refine space and time separately and expand the domain while maintaining spatial
resolution. Very short maturities, low volatility, large carry, or extreme prices
may need finer or wider grids. American prices may differ slightly from exact
theoretical bounds by discretization error; the solver does not clamp to the
European reference price. Discrete dividends, term structures, arrays, and Greeks
are outside this API.

### Validation

Tests cover American put benchmarks from Table 2 of
[Cantarutti and Guerra (2017)](https://cemapre.iseg.ulisboa.pt/archive/preprints/788.pdf),
using K=40, r=0.06, sigma=0.20, q=0 at several spots and maturities. These independent
prices are published to four decimal places; the default-grid allowance is 0.003.
A dividend-paying American call is compared with the published approximate
reference from Ju (1999), Exhibit 6, recorded in the
[QuantLib American test suite](https://github.com/lballabio/QuantLib/blob/master/test-suite/americanoption.cpp),
with a 0.005 allowance.

Additional checks cover no-dividend calls against the European analytical
reference for nonnegative rates, negative-rate cases, early exercise, the discrete
complementarity conditions, expiry, deterministic optimal stopping, refinement,
domain expansion, monotonicity, input validation, and iteration failure. European
put–call parity is not imposed on American prices.
