import math

import numpy as np
import pytest

from askproof import RequestBook, SecretDraw, false_closure_limit, solve_request_mix, verify_draw
from askproof.bound import LAMBDAS
from askproof.simulate import PATTERNS, run


# --- limit ---

@pytest.mark.parametrize("q", [0.05, 0.1, 0.5, 1.0])
@pytest.mark.parametrize("lam", LAMBDAS)
def test_each_step_has_mean_one(q, lam):
    kappa = -math.log(1 - q + q * math.exp(-lam / q))
    mean = (1 - q) * math.exp(kappa) + q * math.exp(-lam / q + kappa)
    assert mean == pytest.approx(1)


@pytest.mark.parametrize("pattern", PATTERNS)
def test_limit_holds_when_cheating_adapts(pattern):
    r = run(pattern, audit_rate=0.10, jobs=1500, cities=600, seed=7)
    assert r["broken"] <= 0.05
    assert r["limit"] > r["true_rate"]


def test_limit_never_below_what_audits_found():
    for found in (0, 1, 10, 100):
        assert false_closure_limit(100, found, 1.0) >= found / 100


def test_limit_shrinks_with_more_clean_audits():
    limits = [false_closure_limit(n, 0, 0.1) for n in (10, 500, 5000)]
    assert limits[0] == 1.0
    assert limits[0] > limits[1] > limits[2]


@pytest.mark.parametrize("args", [(0, 0, 0.1), (10, 11, 0.1), (10, 1, 0.0), (10, 1, 1.1), (10, 1, 0.1, 0.0)])
def test_limit_rejects_bad_input(args):
    with pytest.raises(ValueError):
        false_closure_limit(*args)


# --- request mix ---

def test_known_game():
    mix = solve_request_mix([[1, 0], [0, 1]])
    assert mix.probabilities == pytest.approx([0.5, 0.5])
    assert mix.worst_pass_rate == pytest.approx(0.5)


def test_never_worse_than_uniform_or_one_fixed_request():
    rng = np.random.default_rng(0)
    for _ in range(100):
        p = rng.random((4, 6))
        best = solve_request_mix(p).worst_pass_rate
        assert best <= p.mean(axis=0).max() + 1e-9
        assert best <= p.max(axis=1).min() + 1e-9


def test_floor_and_cost():
    p = [[0.1, 0.1], [0.9, 0.9]]
    assert solve_request_mix(p, floor=0.1).probabilities == pytest.approx([0.9, 0.1])
    equal = solve_request_mix([[0.2], [0.2]], costs=[60, 10], cost_weight=0.01)
    assert equal.probabilities == pytest.approx([0, 1])


def test_mix_rejects_bad_input():
    for bad in ([[1.2]], [[float("nan")]], []):
        with pytest.raises(ValueError):
            solve_request_mix(bad)
    with pytest.raises(ValueError):
        solve_request_mix([[0.1], [0.2]], floor=0.6)


# --- audit draw ---

def test_draw_rate_and_public_check():
    draw = SecretDraw(0.1, key=b"k" * 32)
    picks = [draw.selected(f"job-{i}") for i in range(20000)]
    assert abs(np.mean(picks) - 0.1) < 0.01
    key = draw.reveal()
    assert verify_draw(draw.commitment, key, 0.1, "job-5", picks[5])
    assert not verify_draw(draw.commitment, key, 0.1, "job-5", not picks[5])
    assert not verify_draw(draw.commitment, b"x" * 32, 0.1, "job-5", SecretDraw(0.1, b"x" * 32).selected("job-5"))
    assert not verify_draw(draw.commitment, key, 0.2, "job-5", SecretDraw(0.2, key).selected("job-5"))


def test_audit_everything():
    assert all(SecretDraw(1.0).selected(str(i)) for i in range(100))


def test_short_key_rejected():
    with pytest.raises(ValueError):
        SecretDraw(0.1, key=b"short")


# --- proof requests ---

def test_request_is_single_use_and_tied_to_job():
    book = RequestBook()
    r = book.issue("a", ["sweep"], [1])
    assert book.redeem("b", r.request_id) is None
    assert book.redeem("a", "wrong") is None
    assert book.redeem("a", r.request_id) == r
    assert book.redeem("a", r.request_id) is None


def test_request_expires_and_new_one_cancels_old():
    now = [0.0]
    book = RequestBook(seconds=60, clock=lambda: now[0])
    old = book.issue("a", ["sweep"], [1])
    new = book.issue("a", ["sweep"], [1])
    assert book.redeem("a", old.request_id) is None
    now[0] = 61
    assert book.redeem("a", new.request_id) is None


def test_request_rejects_bad_probabilities():
    for bad in ([0.5], [0.5, 0.6], [1.5, -0.5]):
        with pytest.raises(ValueError):
            RequestBook().issue("a", ["x", "y"], bad)
