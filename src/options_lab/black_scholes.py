"""Scalar European Black–Scholes prices with continuous dividend yield.

The model assumes constant volatility, interest rate, and dividend yield.
Prices are per underlying unit; apply contract multipliers separately.
"""

from numbers import Real

import numpy as np
from scipy.special import ndtr


def _validate_inputs(
    S: float,
    K: float,
    T: float,
    r: float,
    sigma: float,
    option_type: str,
    q: float,
) -> None:
    """Reject unsupported scalar types and values before any calculation."""
    if not isinstance(option_type, str) or option_type not in ("call", "put"):
        raise ValueError("option_type must be 'call' or 'put'")

    for name, value in (
        ("S", S), ("K", K), ("T", T), ("r", r), ("sigma", sigma), ("q", q)
    ):
        if isinstance(value, bool) or not isinstance(value, Real):
            raise TypeError(f"{name} must be a real numeric scalar (not a boolean)")
        try:
            finite = np.isfinite(float(value))
        except OverflowError:
            finite = False
        if not finite:
            raise ValueError(f"{name} must be finite and representable as a float")

    if S <= 0:
        raise ValueError("S must be positive")
    if K <= 0:
        raise ValueError("K must be positive")
    if T < 0:
        raise ValueError("T must be nonnegative")
    if sigma < 0:
        raise ValueError("sigma must be nonnegative")


def black_scholes_price(
    S: float,
    K: float,
    T: float,
    r: float,
    sigma: float,
    option_type: str,
    q: float = 0.0,
) -> float:
    """Return a European call or put price for real scalar inputs.

    ``S`` and ``K`` must be positive. ``T`` is remaining maturity in years
    and ``sigma`` is annualized volatility; both must be nonnegative.
    ``r`` and ``q`` are annual continuously compounded rates. Rates and
    volatility use decimals (0.20 means 20%); negative rates are allowed.
    ``option_type`` must be exactly ``"call"`` or ``"put"``.

    At expiry, return the intrinsic payoff. At zero volatility with positive
    maturity, return the deterministic discounted payoff. All inputs are
    validated even at these boundaries.

    Raises:
        TypeError: A numeric input is not a real scalar, or is a boolean.
            Arrays, strings, and complex numbers are not supported.
        ValueError: An input is nonfinite, outside its permitted range, or
            the option type is invalid.
        OverflowError: Discount factors exceed floating-point range.
    """
    _validate_inputs(S, K, T, r, sigma, option_type, q)
    S, K, T, r, sigma, q = (float(value) for value in (S, K, T, r, sigma, q))
    is_call = option_type == "call"

    if T == 0:
        return max(S - K, 0.0) if is_call else max(K - S, 0.0)

    try:
        with np.errstate(over="raise", invalid="raise"):
            discounted_spot = S * float(np.exp(-q * T))
            discounted_strike = K * float(np.exp(-r * T))
    except FloatingPointError as exc:
        raise OverflowError("Discount factors exceed floating-point range") from exc

    if sigma == 0:
        difference = discounted_spot - discounted_strike
        return max(difference if is_call else -difference, 0.0)

    vol_sqrt_T = sigma * float(np.sqrt(T))
    # Separate logs avoid overflow/underflow in S / K for extreme ratios.
    scaled_moneyness = (float(np.log(S)) - float(np.log(K)) + (r - q) * T) / vol_sqrt_T
    d1 = scaled_moneyness + 0.5 * vol_sqrt_T
    d2 = scaled_moneyness - 0.5 * vol_sqrt_T

    if is_call:
        price = discounted_spot * ndtr(d1) - discounted_strike * ndtr(d2)
    else:
        price = discounted_strike * ndtr(-d2) - discounted_spot * ndtr(-d1)
    return float(price)


def call_price(
    S: float,
    K: float,
    T: float,
    r: float,
    sigma: float,
    q: float = 0.0,
) -> float:
    """Return a call price using the conventions of :func:`black_scholes_price`."""
    return black_scholes_price(S, K, T, r, sigma, "call", q)


def put_price(
    S: float,
    K: float,
    T: float,
    r: float,
    sigma: float,
    q: float = 0.0,
) -> float:
    """Return a put price using the conventions of :func:`black_scholes_price`."""
    return black_scholes_price(S, K, T, r, sigma, "put", q)
