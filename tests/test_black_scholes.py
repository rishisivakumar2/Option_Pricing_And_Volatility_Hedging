"""Validate scalar pricing against independent references and identities."""

from math import exp, log, pi, sqrt

import numpy as np
import pytest
from scipy.integrate import quad

from options_lab.black_scholes import black_scholes_price, call_price, put_price


BASE = dict(S=100.0, K=100.0, T=1.0, r=0.04, sigma=0.20, q=0.0)


@pytest.mark.parametrize(
    "option_type, expected",
    [("call", 10.450583572185565), ("put", 5.573526022256971)],
)
def test_classic_benchmark(option_type, expected):
    # Standard S=K=100, T=1, r=5%, sigma=20%, no-dividend reference.
    assert black_scholes_price(**(BASE | {"r": 0.05}), option_type=option_type) == (
        pytest.approx(expected, rel=1e-12, abs=1e-12)
    )


@pytest.mark.parametrize("option_type", ["call", "put"])
@pytest.mark.parametrize("r, q", [(0.04, 0.0), (0.05, 0.03), (-0.02, 0.01)])
def test_price_against_integrated_risk_neutral_payoff(option_type, r, q):
    # Independently integrate the discounted lognormal payoff rather than
    # reproducing the closed-form d1/d2 pricing calculation.
    S, K, T, sigma = 103.0, 97.0, 0.75, 0.30
    drift = (r - q - sigma**2 / 2) * T
    scale = sigma * sqrt(T)
    exercise_z = (log(K / S) - drift) / scale
    sign = 1 if option_type == "call" else -1

    def integrand(z):
        terminal_spot = S * exp(drift + scale * z)
        payoff = max(sign * (terminal_spot - K), 0.0)
        return exp(-r * T) * payoff * exp(-z * z / 2) / sqrt(2 * pi)

    limits = (exercise_z, 12.0) if option_type == "call" else (-12.0, exercise_z)
    reference, error = quad(integrand, *limits, epsabs=1e-11, epsrel=1e-11)
    assert error < 1e-9
    assert black_scholes_price(S, K, T, r, sigma, option_type, q) == pytest.approx(
        reference, rel=1e-11, abs=1e-11
    )


@pytest.mark.parametrize("S", [80.0, 100.0, 120.0])
@pytest.mark.parametrize("sigma", [0.0, 0.2])
def test_expiry_returns_intrinsic_payoff(S, sigma):
    assert call_price(S, 100, 0, -0.02, sigma, 0.03) == max(S - 100, 0)
    assert put_price(S, 100, 0, -0.02, sigma, 0.03) == max(100 - S, 0)


@pytest.mark.parametrize("S", [80.0, 100.0, 120.0])
@pytest.mark.parametrize("r, q", [(0.04, 0.0), (-0.02, 0.03), (0.0, 0.0)])
def test_zero_volatility_returns_discounted_deterministic_payoff(S, r, q):
    difference = S * exp(-q * 2) - 100 * exp(-r * 2)
    assert call_price(S, 100, 2, r, 0, q) == pytest.approx(max(difference, 0))
    assert put_price(S, 100, 2, r, 0, q) == pytest.approx(max(-difference, 0))


@pytest.mark.parametrize(
    "changes",
    [{}, {"q": 0.03}, {"r": -0.02}, {"q": -0.01}, {"T": 1e-8},
     {"sigma": 1e-8}, {"S": 1.0}, {"S": 1000.0}, {"sigma": 2.0},
     {"T": 0.0}, {"sigma": 0.0}],
)
def test_put_call_parity_and_discounted_bounds(changes):
    inputs = BASE | changes
    call = call_price(**inputs)
    put = put_price(**inputs)
    spot = inputs["S"] * exp(-inputs["q"] * inputs["T"])
    strike = inputs["K"] * exp(-inputs["r"] * inputs["T"])
    assert call - put == pytest.approx(spot - strike, rel=1e-12, abs=1e-12)
    assert max(spot - strike, 0) - 1e-12 <= call <= spot + 1e-12
    assert max(strike - spot, 0) - 1e-12 <= put <= strike + 1e-12


@pytest.mark.parametrize("name", BASE)
@pytest.mark.parametrize("value", [float("nan"), float("inf"), -float("inf")])
def test_reject_nonfinite_inputs(name, value):
    with pytest.raises(ValueError, match=name):
        black_scholes_price(**(BASE | {name: value}), option_type="call")


@pytest.mark.parametrize("name", BASE)
@pytest.mark.parametrize("value", [True, "100", None, 1 + 0j, [100], np.array([100])])
def test_reject_unsupported_scalar_types(name, value):
    with pytest.raises(TypeError, match=name):
        black_scholes_price(**(BASE | {name: value}), option_type="call")


@pytest.mark.parametrize(
    "name, value",
    [("S", 0), ("S", -1), ("K", 0), ("K", -1), ("T", -1), ("sigma", -0.1)],
)
def test_reject_out_of_domain_inputs(name, value):
    with pytest.raises(ValueError, match=name):
        black_scholes_price(**(BASE | {name: value}), option_type="put")


@pytest.mark.parametrize("option_type", ["CALL", "Put", "invalid", "", None, 1, ["call"]])
def test_reject_invalid_option_type(option_type):
    with pytest.raises(ValueError, match="option_type"):
        black_scholes_price(**BASE, option_type=option_type)


@pytest.mark.parametrize("boundary", [{"T": 0}, {"sigma": 0}])
def test_boundaries_still_validate_other_inputs(boundary):
    with pytest.raises(ValueError, match="r"):
        call_price(**(BASE | boundary | {"r": float("nan")}))
    with pytest.raises(ValueError, match="option_type"):
        black_scholes_price(**(BASE | boundary), option_type="invalid")


def test_wrappers_default_dividend_and_scalar_return_type():
    for wrapper, option_type in [(call_price, "call"), (put_price, "put")]:
        result = wrapper(100, 100, 1, 0.04, 0.2)
        assert type(result) is float
        assert result == black_scholes_price(**BASE, option_type=option_type)
        assert wrapper(**(BASE | {"q": 0.03})) == black_scholes_price(
            **(BASE | {"q": 0.03}), option_type=option_type
        )


def test_numpy_real_scalar_inputs():
    result = call_price(np.float64(100), np.int64(100), 1, 0.04, np.float32(0.2))
    assert type(result) is float
    assert result == pytest.approx(call_price(100, 100, 1, 0.04, 0.2), rel=1e-7)


def test_unrepresentable_integer_has_clear_error():
    with pytest.raises(ValueError, match="S"):
        call_price(**(BASE | {"S": 10**1000}))


def test_prices_increase_with_volatility_and_have_expected_spot_monotonicity():
    for wrapper in (call_price, put_price):
        assert wrapper(**(BASE | {"sigma": 0.3})) > wrapper(**BASE)
    assert call_price(**(BASE | {"S": 110})) > call_price(**BASE)
    assert put_price(**(BASE | {"S": 110})) < put_price(**BASE)
