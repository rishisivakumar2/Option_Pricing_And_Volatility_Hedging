"""European Greek references, differential identities, and boundary policy."""

from dataclasses import FrozenInstanceError, asdict

import numpy as np
import pytest

from options_lab.black_scholes import black_scholes_price
from options_lab.greeks import (
    Greeks, black_scholes_greeks, delta, gamma, theta, vega, rho,
)


BASE = dict(S=100.0, K=100.0, T=1.0, r=0.05, sigma=0.20, q=0.0)


@pytest.mark.parametrize(
    "option_type, expected",
    [
        ("call", (0.6368306511756191, 0.0187620173458469, -6.414027546438197,
                  37.52403469169379, 53.232481545376345)),
        ("put", (-0.3631693488243809, 0.0187620173458469, -1.657880423934626,
                 37.52403469169379, -41.89046090469506)),
    ],
)
def test_standard_reference_greeks(option_type, expected):
    result = black_scholes_greeks(**BASE, option_type=option_type)
    np.testing.assert_allclose(list(asdict(result).values()), expected, rtol=1e-12)


@pytest.mark.parametrize("option_type", ["call", "put"])
@pytest.mark.parametrize(
    "changes",
    [{}, {"S": 80, "q": 0.03}, {"S": 120, "r": -0.02, "sigma": 0.3},
     {"T": 0.02}, {"sigma": 0.03}, {"T": 2, "sigma": 0.8, "q": -0.01}],
)
@pytest.mark.parametrize("relative_step", [1e-3, 3e-4, 1e-4])
def test_greeks_against_price_finite_differences(option_type, changes, relative_step):
    inputs = BASE | changes | {"option_type": option_type}
    analytic = black_scholes_greeks(**inputs)

    def first_derivative(name, step):
        up = black_scholes_price(**(inputs | {name: inputs[name] + step}))
        down = black_scholes_price(**(inputs | {name: inputs[name] - step}))
        return (up - down) / (2 * step)

    # Keep bumps small relative to the payoff's volatility width as well as
    # spot; low-volatility options change rapidly near the exercise kink.
    h_spot = inputs["S"] * min(1, 5*inputs["sigma"]*np.sqrt(inputs["T"])) * relative_step
    center = black_scholes_price(**inputs)
    up = black_scholes_price(**(inputs | {"S": inputs["S"] + h_spot}))
    down = black_scholes_price(**(inputs | {"S": inputs["S"] - h_spot}))
    numerical = dict(
        delta=first_derivative("S", h_spot),
        gamma=(up - 2*center + down) / h_spot**2,
        theta=-first_derivative("T", inputs["T"] * relative_step),
        vega=first_derivative("sigma", inputs["sigma"] * relative_step),
        rho=first_derivative("r", min(1, 5*inputs["sigma"]/np.sqrt(inputs["T"])) * relative_step),
    )
    for name, value in numerical.items():
        assert value == pytest.approx(getattr(analytic, name), rel=5e-4, abs=2e-6), name


@pytest.mark.parametrize("changes", [{}, {"q": 0.03}, {"r": -0.02, "q": -0.01}])
def test_differentiated_put_call_parity(changes):
    inputs = BASE | changes
    call = black_scholes_greeks(**inputs, option_type="call")
    put = black_scholes_greeks(**inputs, option_type="put")
    S, K, T, r, q = (inputs[n] for n in ("S", "K", "T", "r", "q"))
    assert call.delta - put.delta == pytest.approx(np.exp(-q*T))
    assert call.gamma == pytest.approx(put.gamma)
    assert call.vega == pytest.approx(put.vega)
    assert call.theta - put.theta == pytest.approx(q*S*np.exp(-q*T) - r*K*np.exp(-r*T))
    assert call.rho - put.rho == pytest.approx(T*K*np.exp(-r*T))


@pytest.mark.parametrize("option_type", ["call", "put"])
def test_greeks_satisfy_black_scholes_pde(option_type):
    inputs = BASE | {"q": 0.03, "option_type": option_type}
    result = black_scholes_greeks(**inputs)
    value = black_scholes_price(**inputs)
    residual = (result.theta + 0.5*inputs["sigma"]**2*inputs["S"]**2*result.gamma
                + (inputs["r"]-inputs["q"])*inputs["S"]*result.delta - inputs["r"]*value)
    assert residual == pytest.approx(0, abs=1e-12)


@pytest.mark.parametrize("function", [black_scholes_greeks, delta, gamma, theta, vega, rho])
@pytest.mark.parametrize("S", [80, 100, 120])
@pytest.mark.parametrize("boundary, message", [({"T": 0}, "positive T"),
                                              ({"sigma": 0}, "positive sigma")])
def test_explicit_boundary_errors(function, S, boundary, message):
    with pytest.raises(ValueError, match=message):
        function(**(BASE | {"S": S} | boundary), option_type="call")


@pytest.mark.parametrize(
    "changes, error, message",
    [({"S": 0}, ValueError, "S"), ({"K": -1}, ValueError, "K"),
     ({"T": -1}, ValueError, "T"), ({"sigma": -0.1}, ValueError, "sigma"),
     ({"r": np.nan}, ValueError, "r"), ({"q": np.inf}, ValueError, "q"),
     ({"S": np.array([100])}, TypeError, "S"), ({"sigma": True}, TypeError, "sigma"),
     ({"option_type": "CALL"}, ValueError, "option_type")],
)
def test_input_validation(changes, error, message):
    with pytest.raises(error, match=message):
        black_scholes_greeks(**(BASE | {"option_type": "call"} | changes))


@pytest.mark.parametrize("option_type", ["call", "put"])
def test_individual_functions_units_and_immutable_result(option_type):
    result = black_scholes_greeks(**BASE, option_type=option_type)
    assert isinstance(result, Greeks)
    for function in (delta, gamma, theta, vega, rho):
        value = function(100, 100, 1, 0.05, 0.2, option_type)
        assert type(value) is float
        assert value == getattr(result, function.__name__)
    with pytest.raises(FrozenInstanceError):
        result.delta = 0
    # A 1 bp bump is 0.0001 in decimal units, with quadratic remainder.
    for name, sensitivity in [("sigma", result.vega), ("r", result.rho)]:
        actual_change = black_scholes_price(**(BASE | {name: BASE[name]+1e-4}),
                                          option_type=option_type) - black_scholes_price(
                                              **BASE, option_type=option_type)
        assert actual_change == pytest.approx(sensitivity*1e-4, rel=1e-3)


@pytest.mark.parametrize("option_type", ["call", "put"])
@pytest.mark.parametrize("S", [1, 1000])
def test_extreme_moneyness_has_finite_greeks(option_type, S):
    result = black_scholes_greeks(**(BASE | {"S": S}), option_type=option_type)
    assert all(np.isfinite(v) for v in asdict(result).values())
    assert result.gamma >= 0 and result.vega >= 0


def test_numpy_real_scalars():
    result = black_scholes_greeks(np.float64(100), np.int64(100), 1, .05, .2, "call")
    assert all(type(value) is float for value in asdict(result).values())
