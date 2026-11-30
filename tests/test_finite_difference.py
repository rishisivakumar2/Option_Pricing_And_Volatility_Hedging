"""Independent prices, obstacle conditions, and convergence of American FD."""

import numpy as np
import pytest
from scipy.optimize import minimize_scalar

from options_lab.black_scholes import black_scholes_price
from options_lab.finite_difference import american_option_price, _solve_obstacle


BASE = dict(S=100.0, K=100.0, T=1.0, r=0.05, sigma=0.2, option_type="put", q=0.0)


@pytest.mark.parametrize(
    "S, T, expected",
    [(36, 1, 4.4867), (36, 2, 4.8483), (40, 1, 2.3194),
     (40, 2, 2.8897), (44, 1, 1.1132), (44, 2, 1.6936)],
)
def test_published_american_put_benchmarks(S, T, expected):
    # Cantarutti & Guerra (2017), Table 2, Black–Scholes American column:
    # https://cemapre.iseg.ulisboa.pt/archive/preprints/788.pdf
    # K=40, r=6%, sigma=20%, no dividends; published to four decimals.
    # 0.003 allows time/space discretization error as well as rounding.
    price = american_option_price(S, 40, T, 0.06, 0.2, "put")
    assert price == pytest.approx(expected, abs=0.003)


def test_published_dividend_paying_call_benchmark():
    # Ju (1999), Exhibit 6, as recorded in QuantLib's American test suite:
    # https://github.com/lballabio/QuantLib/blob/master/test-suite/americanoption.cpp
    # Published approximate reference, independently established from this solver.
    price = american_option_price(100, 100, 3, 0.03, 0.2, "call", 0.07)
    assert price == pytest.approx(9.065, abs=0.005)
    assert price > black_scholes_price(100, 100, 3, 0.03, 0.2, "call", 0.07) + 1


@pytest.mark.parametrize("S, T, r, sigma", [(80, 0.5, 0.04, 0.3), (100, 1, 0.05, 0.2),
                                           (120, 2, 0.0, 0.25)])
def test_no_dividend_call_matches_european_when_rates_nonnegative(S, T, r, sigma):
    # Do not use a closed-form shortcut in the American implementation: this
    # comparison independently validates the PDE, discounting, and interpolation.
    inputs = dict(S=S, K=100, T=T, r=r, sigma=sigma, option_type="call")
    assert american_option_price(**inputs) == pytest.approx(
        black_scholes_price(**inputs), abs=0.006
    )


def test_negative_rate_put_matches_european_when_q_is_zero():
    inputs = BASE | {"r": -0.02}
    assert american_option_price(**inputs) == pytest.approx(
        black_scholes_price(**inputs), abs=0.004
    )


@pytest.mark.parametrize(
    "changes",
    [{}, {"S": 80}, {"S": 120}, {"T": 1e-3}, {"sigma": 0.05},
     {"sigma": 0.6}, {"option_type": "call", "q": 0.08},
     {"option_type": "call", "r": -0.02}, {"q": -0.01}],
)
def test_intrinsic_and_european_lower_bounds(changes):
    inputs = BASE | changes
    value = american_option_price(**inputs)
    sign = 1 if inputs["option_type"] == "call" else -1
    assert value >= max(sign * (inputs["S"] - inputs["K"]), 0)
    # The PDE price has grid error, so the European bound uses an explicit
    # numerical allowance. The implementation does not clamp to European BS.
    assert value >= black_scholes_price(**inputs) - 0.006
    assert type(value) is float


@pytest.mark.parametrize(
    "S, r, q, option_type, expected",
    [(50, 0.05, 0, "put", 50), (150, 0.01, 0.10, "call", 50),
     (150, -0.05, 0, "call", 50)],
)
def test_immediate_exercise_regions(S, r, q, option_type, expected):
    assert american_option_price(S, 100, 1, r, 0.1, option_type, q) == pytest.approx(
        expected, abs=1e-8
    )


def test_policy_iteration_satisfies_complementarity():
    # Coupled two-state obstacle with exact solution [1, 0.5]. A one-time
    # projection of the unconstrained solution [0, 0] would give [1, 0].
    rhs = np.zeros(2)
    payoff = np.array([1.0, 0.0])
    values = _solve_obstacle(-1, 2, -1, rhs, payoff, rhs, 1e-12, 10)
    residual = np.array([[2, -1], [-1, 2]]) @ values - rhs
    gap = values - payoff
    np.testing.assert_allclose(values, [1, 0.5], atol=1e-12)
    assert np.min(residual) >= -1e-12
    assert np.min(gap) >= -1e-12
    np.testing.assert_allclose(residual * gap, 0, atol=1e-12)


def test_grid_refinement_reduces_european_reference_error():
    inputs = BASE | {"option_type": "call"}
    reference = black_scholes_price(**inputs)
    errors = [
        abs(american_option_price(**inputs, space_steps=n, time_steps=2*n) - reference)
        for n in (100, 200, 400, 800)
    ]
    assert all(fine < coarse for coarse, fine in zip(errors, errors[1:]))
    assert errors[-1] < 0.001


def test_american_put_grid_refinement_stabilizes_price():
    prices = [
        american_option_price(**BASE, space_steps=n, time_steps=2*n)
        for n in (100, 200, 400, 800)
    ]
    changes = np.abs(np.diff(prices))
    assert np.all(changes[1:] < changes[:-1])
    assert changes[-1] < 0.002


def test_expanding_domain_at_fixed_log_spacing_preserves_price():
    # Doubling log width and interval count keeps spatial resolution fixed.
    narrow = american_option_price(
        **BASE, s_min=25, s_max=400, space_steps=400, time_steps=1000
    )
    wide = american_option_price(
        **BASE, s_min=6.25, s_max=1600, space_steps=800, time_steps=1000
    )
    assert wide == pytest.approx(narrow, abs=1e-5)


@pytest.mark.parametrize("option_type", ["call", "put"])
@pytest.mark.parametrize("S", [80, 100, 120])
@pytest.mark.parametrize("sigma", [0.0, 0.2])
def test_expiry_returns_exact_intrinsic(option_type, S, sigma):
    sign = 1 if option_type == "call" else -1
    value = american_option_price(**(BASE | {
        "option_type": option_type, "S": S, "T": 0, "sigma": sigma,
    }))
    assert value == max(sign * (S - 100), 0)


@pytest.mark.parametrize("option_type, r, q", [("call", 0.1, 0.05), ("put", 0.05, 0.1)])
def test_zero_volatility_can_have_an_interior_optimal_exercise_time(option_type, r, q):
    # At t=log(2)/0.05 the discounted payoff is 50-25=25, exceeding
    # both immediate exercise (0) and exercise at T=20 (~23.25).
    assert american_option_price(100, 100, 20, r, 0, option_type, q) == pytest.approx(25)


@pytest.mark.parametrize("option_type", ["call", "put"])
@pytest.mark.parametrize("r, q", [(0.05, 0.0), (-0.02, 0.03), (0, 0), (-0.05, -0.05)])
def test_zero_volatility_against_independent_numerical_maximization(option_type, r, q):
    S, K, T = 105, 100, 2
    sign = 1 if option_type == "call" else -1

    def discounted_payoff(t):
        return max(sign * (S * np.exp(-q*t) - K * np.exp(-r*t)), 0)

    optimum = minimize_scalar(lambda t: -discounted_payoff(t), bounds=(0, T), method="bounded")
    reference = max(discounted_payoff(0), discounted_payoff(T), -optimum.fun)
    assert american_option_price(S, K, T, r, 0, option_type, q) == pytest.approx(reference)


def test_low_volatility_drift_dominated_grid_stays_nonnegative():
    price = american_option_price(**(BASE | {"sigma": 1e-5, "option_type": "call"}))
    reference = black_scholes_price(**(BASE | {"sigma": 1e-5, "option_type": "call"}))
    assert price >= 0
    assert price == pytest.approx(reference, abs=0.015)


def test_monotonicity_in_spot_volatility_and_maturity():
    price = american_option_price(**BASE)
    assert american_option_price(**(BASE | {"S": 110})) < price
    assert american_option_price(**(BASE | {"sigma": 0.3})) > price
    assert american_option_price(**(BASE | {"T": 2})) > price


@pytest.mark.parametrize(
    "changes, error, message",
    [({"S": 0}, ValueError, "S"), ({"K": -1}, ValueError, "K"),
     ({"T": -1}, ValueError, "T"), ({"sigma": -0.1}, ValueError, "sigma"),
     ({"r": np.nan}, ValueError, "r"), ({"q": np.inf}, ValueError, "q"),
     ({"S": [100]}, TypeError, "S"), ({"sigma": True}, TypeError, "sigma"),
     ({"option_type": "invalid"}, ValueError, "option_type")],
)
@pytest.mark.parametrize("boundary", [{}, {"T": 0}, {"sigma": 0}])
def test_financial_validation_even_at_boundaries(changes, error, message, boundary):
    with pytest.raises(error, match=message):
        american_option_price(**(BASE | boundary | changes))


@pytest.mark.parametrize("name", ["space_steps", "time_steps", "max_iterations"])
@pytest.mark.parametrize("value", [True, 4.5, "400", None])
def test_reject_noninteger_controls(name, value):
    with pytest.raises(TypeError, match=name):
        american_option_price(**BASE, **{name: value})


@pytest.mark.parametrize("name, value", [("space_steps", 3), ("time_steps", 0),
                                        ("max_iterations", 0)])
def test_reject_out_of_range_integer_controls(name, value):
    with pytest.raises(ValueError, match=name):
        american_option_price(**BASE, **{name: value})


@pytest.mark.parametrize("name", ["tolerance", "s_min", "s_max"])
@pytest.mark.parametrize("value", [0, -1, np.nan, np.inf])
def test_reject_invalid_positive_controls(name, value):
    with pytest.raises(ValueError, match=name):
        american_option_price(**BASE, **{name: value})


@pytest.mark.parametrize("name", ["tolerance", "s_min", "s_max"])
@pytest.mark.parametrize("value", [True, "1", [1]])
def test_reject_nonscalar_controls(name, value):
    with pytest.raises(TypeError, match=name):
        american_option_price(**BASE, **{name: value})


@pytest.mark.parametrize("bounds", [{"s_min": 100}, {"s_max": 100},
                                   {"s_min": 200}, {"s_max": 50}])
def test_domain_must_strictly_enclose_spot_and_strike(bounds):
    with pytest.raises(ValueError, match="both S and K"):
        american_option_price(**BASE, **bounds)


def test_coarse_negative_rate_time_grid_is_rejected():
    with pytest.raises(ValueError, match="time_steps"):
        american_option_price(**(BASE | {"r": -2.0}), time_steps=1)


def test_iteration_failure_is_reported():
    with pytest.raises(RuntimeError, match="did not converge"):
        american_option_price(**BASE, space_steps=40, time_steps=10, max_iterations=1)


def test_numpy_scalar_inputs_and_integer_controls():
    result = american_option_price(
        np.float64(100), np.int64(100), 0, 0.05, 0.2, "put",
        space_steps=np.int64(40), time_steps=np.int64(10),
    )
    assert type(result) is float
    assert result == 0
