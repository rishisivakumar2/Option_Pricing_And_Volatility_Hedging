"""American vanilla prices from the Black–Scholes obstacle problem.

A fully implicit time scheme on a uniform log-price grid is coupled to
policy iteration. Each policy uses SciPy's tridiagonal banded solver.
The European analytical reference remains in ``black_scholes.py``.
"""

from numbers import Integral, Real

import numpy as np
from scipy.linalg import solve_banded

from .black_scholes import _validate_inputs


def _positive_float(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise TypeError(f"{name} must be a real numeric scalar")
    try:
        value = float(value)
    except OverflowError as exc:
        raise ValueError(f"{name} must be positive and finite") from exc
    if not np.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be positive and finite")
    return value


def _deterministic_price(S, K, T, r, q, sign):
    """Maximize discounted intrinsic over all exercise times in [0, T].

    The discounted call difference is S exp(-q t) - K exp(-r t).
    Its extrema are at the endpoints or its single stationary point.
    Broadcasting also supplies the far-field boundary values for the PDE.
    """
    difference = S * np.exp(-q * T) - K * np.exp(-r * T)
    best = np.maximum(np.maximum(sign * (S - K), sign * difference), 0.0)
    if r != q and ((r > 0 and q > 0) or (r < 0 and q < 0)):
        stationary = (
            np.log(abs(r)) + np.log(K) - np.log(abs(q)) - np.log(S)
        ) / (r - q)
        exercise_time = np.clip(stationary, 0.0, T)
        difference = S * np.exp(-q * exercise_time) - K * np.exp(-r * exercise_time)
        best = np.maximum(best, sign * difference)
    return best


def _solve_obstacle(lower, diagonal, upper, rhs, payoff, initial, tolerance, max_iterations):
    """Solve min(A v - rhs, v - payoff) = 0 by policy iteration.

    Choosing exercise replaces a matrix row by v_i = payoff_i. All other
    rows retain the implicit PDE. Convergence checks the complementarity
    residual, rather than just the change between consecutive iterates.
    """
    values = initial.copy()
    bands = np.empty((3, values.size))
    for _ in range(max_iterations):
        residual = diagonal * values - rhs
        residual[1:] += lower * values[:-1]
        residual[:-1] += upper * values[1:]
        exercise = values - payoff < residual

        bands[0, 0] = bands[2, -1] = 0.0
        bands[1] = np.where(exercise, 1.0, diagonal)
        bands[0, 1:] = np.where(exercise[:-1], 0.0, upper)
        bands[2, :-1] = np.where(exercise[1:], 0.0, lower)
        values = solve_banded(
            (1, 1), bands, np.where(exercise, payoff, rhs), check_finite=False
        )

        residual = diagonal * values - rhs
        residual[1:] += lower * values[:-1]
        residual[:-1] += upper * values[1:]
        error = np.max(np.abs(np.minimum(residual, values - payoff)))
        if not np.isfinite(error):
            raise RuntimeError("American finite-difference solve produced nonfinite values")
        if error <= tolerance:
            return values
    raise RuntimeError(
        f"American finite-difference policy iteration did not converge within "
        f"{max_iterations} iterations; increase max_iterations or relax tolerance"
    )


def american_option_price(
    S: float,
    K: float,
    T: float,
    r: float,
    sigma: float,
    option_type: str,
    q: float = 0.0,
    *,
    space_steps: int = 400,
    time_steps: int = 1000,
    s_min: float | None = None,
    s_max: float | None = None,
    tolerance: float = 1e-8,
    max_iterations: int = 100,
) -> float:
    """Approximate an American call or put price per underlying unit.

    Financial inputs follow ``black_scholes_price``: T is in years, sigma
    is annualized, and r/q are continuous annual decimal rates. Negative
    rates and yields are supported. Only real scalar inputs are accepted;
    dividends are a constant continuous yield, not dated cash payments.

    ``space_steps`` is the number of log-price intervals (at least 4).
    ``time_steps`` is the number of fully implicit steps (at least 1).
    Positive finite domain bounds must strictly enclose both S and K.
    Automatic bounds extend beyond both by at least 0.5 log-price units,
    or six volatility standard deviations, plus absolute carry over T.

    At each step policy iteration enforces the exercise obstacle to the
    absolute residual ``tolerance`` in price units. ``max_iterations`` is
    a per-step limit. This tolerance does not bound discretization error:
    refine both grids and expand the domain to assess price accuracy.
    Time accuracy is first order; centered space accuracy is second order.
    A monotone upwind stencil is used when drift dominates diffusion.

    At T=0 return intrinsic. At sigma=0 maximize deterministic discounted
    intrinsic over all exercise times, including interior stationary times.
    At the truncated spatial boundaries use this deterministic far-field
    approximation. The returned price is linearly interpolated in spot.

    Raises:
        TypeError: A scalar or integer control has an unsupported type.
        ValueError: Inputs or domain bounds are invalid, or the grid is
            not representable. For negative r, require 1 + r*T/time_steps
            > 0 to preserve the implicit matrix's monotonicity.
        RuntimeError: Policy iteration does not converge to tolerance.
        OverflowError: Numerical calculations exceed floating-point range.
    """
    _validate_inputs(S, K, T, r, sigma, option_type, q)
    S, K, T, r, sigma, q = (float(v) for v in (S, K, T, r, sigma, q))
    for name, value, minimum in (
        ("space_steps", space_steps, 4),
        ("time_steps", time_steps, 1),
        ("max_iterations", max_iterations, 1),
    ):
        if isinstance(value, bool) or not isinstance(value, Integral):
            raise TypeError(f"{name} must be an integer")
        if value < minimum:
            raise ValueError(f"{name} must be at least {minimum}")
    tolerance = _positive_float(tolerance, "tolerance")
    if s_min is not None:
        s_min = _positive_float(s_min, "s_min")
        if s_min >= min(S, K):
            raise ValueError("s_min must be strictly below both S and K")
    if s_max is not None:
        s_max = _positive_float(s_max, "s_max")
        if s_max <= max(S, K):
            raise ValueError("s_max must be strictly above both S and K")

    sign = 1.0 if option_type == "call" else -1.0
    intrinsic = max(sign * (S - K), 0.0)
    if T == 0:
        return intrinsic

    try:
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            if sigma == 0:
                return float(_deterministic_price(S, K, T, r, q, sign))

            padding = max(0.5, 6.0 * sigma * np.sqrt(T)) + abs(r - q) * T
            x_min = np.log(s_min) if s_min is not None else min(np.log(S), np.log(K)) - padding
            x_max = np.log(s_max) if s_max is not None else max(np.log(S), np.log(K)) + padding
            grid = np.exp(np.linspace(x_min, x_max, space_steps + 1))
            dx = (x_max - x_min) / space_steps
            dt = T / time_steps
            if (
                not np.all(np.isfinite(grid)) or np.any(grid <= 0)
                or np.any(np.diff(grid) <= 0) or dt <= 0 or dx <= 0
            ):
                raise ValueError("Finite-difference grid is not representable")
            if 1.0 + r * dt <= 0:
                raise ValueError("time_steps is too small for negative r; increase time_steps")

            # Generator in x=log(S): D V_xx + drift V_x - r V.
            # Nonnegative neighbor weights give an M-matrix after stepping.
            drift = r - q - 0.5 * sigma**2
            diffusion = max(0.5 * (sigma / dx)**2, abs(drift) / (2.0 * dx))
            left = diffusion - drift / (2.0 * dx)
            right = diffusion + drift / (2.0 * dx)
            lower, upper = -dt * left, -dt * right
            diagonal = 1.0 + dt * (left + right + r)
            if not np.all(np.isfinite([lower, diagonal, upper])):
                raise ValueError("Finite-difference coefficients are not representable")

            payoff = np.maximum(sign * (grid - K), 0.0)
            values = payoff.copy()
            times = dt * np.arange(1, time_steps + 1)
            boundaries = _deterministic_price(
                grid[[0, -1], None], K, times[None, :], r, q, sign
            )
            for step in range(time_steps):
                rhs = values[1:-1].copy()
                rhs[0] -= lower * boundaries[0, step]
                rhs[-1] -= upper * boundaries[1, step]
                values[1:-1] = _solve_obstacle(
                    lower, diagonal, upper, rhs, payoff[1:-1], values[1:-1],
                    tolerance, max_iterations,
                )
                values[0], values[-1] = boundaries[:, step]

            return max(float(np.interp(S, grid, values)), intrinsic)
    except FloatingPointError as exc:
        raise OverflowError("American finite-difference calculations exceed float range") from exc
