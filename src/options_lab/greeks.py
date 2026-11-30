"""Scalar analytical Greeks for European calls and puts with dividend yield.

Theta is calendar-time decay per year (minus the maturity derivative).
Vega and rho are per unit change in the annual decimal volatility/rate;
divide by 100 for sensitivity to a one-percentage-point change.
"""

from dataclasses import dataclass

import numpy as np
from scipy.special import ndtr

from .black_scholes import _validate_inputs


@dataclass(frozen=True)
class Greeks:
    """European sensitivities in the units documented at module level."""

    delta: float
    gamma: float
    theta: float
    vega: float
    rho: float


def black_scholes_greeks(
    S: float,
    K: float,
    T: float,
    r: float,
    sigma: float,
    option_type: str,
    q: float = 0.0,
) -> Greeks:
    """Return delta, gamma, theta, vega, and rho for a European option.

    Inputs follow ``black_scholes_price``. This Greek API requires strictly
    positive T and sigma. At T=0 or sigma=0 it raises ValueError for every
    Greek, even where a particular one-sided derivative could be defined.
    This uniform boundary policy avoids assigning derivatives at payoff
    kinks or silently substituting limiting conventions. Pricing at those
    boundaries remains available from ``black_scholes_price``.

    Raises:
        TypeError: A financial input is not a real scalar or is a boolean.
        ValueError: Inputs are invalid or T/sigma is zero.
        OverflowError: A calculation or Greek exceeds floating-point range.
    """
    _validate_inputs(S, K, T, r, sigma, option_type, q)
    S, K, T, r, sigma, q = (float(v) for v in (S, K, T, r, sigma, q))
    if T == 0:
        raise ValueError("Greeks require positive T; expiry Greeks are outside this API")
    if sigma == 0:
        raise ValueError("Greeks require positive sigma; zero-volatility Greeks are outside this API")

    try:
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            sqrt_T = float(np.sqrt(T))
            vol_sqrt_T = sigma * sqrt_T
            scaled = (float(np.log(S)) - float(np.log(K)) + (r - q) * T) / vol_sqrt_T
            d1 = scaled + 0.5 * vol_sqrt_T
            d2 = scaled - 0.5 * vol_sqrt_T
            discount_q = float(np.exp(-q * T))
            discounted_spot = S * discount_q
            discounted_strike = K * float(np.exp(-r * T))
            # Multiplication in Python floats lets far-tail d1 values yield
            # exp(-inf)=0 without overflow when forming their squared density.
            density = float(np.exp(-0.5 * d1 * d1)) / float(np.sqrt(2 * np.pi))
            sign = 1.0 if option_type == "call" else -1.0
            cdf1, cdf2 = float(ndtr(sign * d1)), float(ndtr(sign * d2))
            result = Greeks(
                delta=sign * discount_q * cdf1,
                gamma=discount_q * density / (S * vol_sqrt_T),
                theta=(
                    -discounted_spot * density * sigma / (2 * sqrt_T)
                    + sign * q * discounted_spot * cdf1
                    - sign * r * discounted_strike * cdf2
                ),
                vega=discounted_spot * density * sqrt_T,
                rho=sign * T * discounted_strike * cdf2,
            )
            if not all(np.isfinite(value) for value in vars(result).values()):
                raise OverflowError("Black-Scholes Greeks exceed floating-point range")
            return result
    except (FloatingPointError, ZeroDivisionError) as exc:
        raise OverflowError("Black-Scholes Greek calculations exceed float range") from exc


def delta(S: float, K: float, T: float, r: float, sigma: float,
          option_type: str, q: float = 0.0) -> float:
    """Return dV/dS; see ``black_scholes_greeks`` for domain and units."""
    return black_scholes_greeks(S, K, T, r, sigma, option_type, q).delta


def gamma(S: float, K: float, T: float, r: float, sigma: float,
          option_type: str, q: float = 0.0) -> float:
    """Return d²V/dS²; see ``black_scholes_greeks`` for domain and units."""
    return black_scholes_greeks(S, K, T, r, sigma, option_type, q).gamma


def theta(S: float, K: float, T: float, r: float, sigma: float,
          option_type: str, q: float = 0.0) -> float:
    """Return -dV/dT per year; see ``black_scholes_greeks`` for the domain."""
    return black_scholes_greeks(S, K, T, r, sigma, option_type, q).theta


def vega(S: float, K: float, T: float, r: float, sigma: float,
         option_type: str, q: float = 0.0) -> float:
    """Return dV/dsigma per unit; divide by 100 for one volatility point."""
    return black_scholes_greeks(S, K, T, r, sigma, option_type, q).vega


def rho(S: float, K: float, T: float, r: float, sigma: float,
        option_type: str, q: float = 0.0) -> float:
    """Return dV/dr per unit; divide by 100 for one interest-rate point."""
    return black_scholes_greeks(S, K, T, r, sigma, option_type, q).rho
