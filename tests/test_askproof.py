import math

import numpy as np
import pytest

from askproof import (
    RequestBook,
    SecretDraw,
    calibrated_delta,
    false_closure_limit,
    pass_rate_limits,
    solve_request_mix,
    verify_draw,
    worst_case,
)
from askproof.bound import THETAS
from askproof.experiments import closures_needed, redraws, small_samples, usual_interval
from askproof.simulate import PATTERNS, run


# --- limit ---

@pytest.mark.parametrize("p", [0.05, 0.1, 0.5, 1.0])
@pytest.mark.parametrize("theta", THETAS)
def test_each_step_has_mean_at_most_one(p, theta):
    kappa = -math.log(1 - p + p * math.exp(-theta))
    for caught in (p, (1 + p) / 2, 1.0):  # an auditor may be better than promised, never worse
        mean = (1 - caught) * math.exp(kappa) + caught * math.exp(kappa - theta)
        assert mean <= 1 + 1e-12
        if caught == p:
            assert mean == pytest.approx(1)


@pytest.mark.parametrize("caught", [0, 1, 9, 100])
@pytest.mark.parametrize("p", [0.05, 0.1, 0.5])
def test_limit_is_the_last_count_below_the_threshold(caught, p):
    n = 10**6
    most = round(false_closure_limit(n, caught, p, audits_pending=0) * n)

    def average(false):
        return sum(math.exp(-t * caught) * (1 - p + p * math.exp(-t)) ** -false for t in THETAS) / len(THETAS)

    assert average(most) < 20 <= average(most + 1)


def test_worst_case_matches_following_every_path():
    p, jobs = 0.2, 300
    alive, broken = {0: 1.0}, []
    for t in range(1, jobs + 1):
        step = {}
        for caught, chance in alive.items():
            for c, w in ((caught, 1 - p), (caught + 1, p)):
                step[c] = step.get(c, 0.0) + chance * w
        alive = {c: x for c, x in step.items() if false_closure_limit(t, c, p, audits_pending=0) == 1}
        broken.append(1 - sum(alive.values()))
    assert worst_case(p, jobs) == pytest.approx(broken)


@pytest.mark.parametrize("p", [0.03, 0.1, 0.5, 1.0])
def test_worst_case_never_passes_delta(p):
    chance = worst_case(p, 3000)
    assert np.all(np.diff(chance) >= 0)
    assert chance[-1] <= 0.05


def test_no_strategy_beats_always_cheating():
    """Try every deterministic strategy over a few closures, by working backwards."""
    p, delta, jobs = 0.5, 0.5, 14

    def best(t, false, caught):
        if t == jobs:
            return 0.0
        now = false_closure_limit(10**6, caught, p, delta, audits_pending=0) * 10**6
        if false + 1 > round(now):
            miss = 1.0
        else:
            miss = best(t + 1, false + 1, caught)
        return max(best(t + 1, false, caught), (1 - p) * miss + p * best(t + 1, false + 1, caught + 1))

    assert 0 < best(0, 0, 0) == pytest.approx(worst_case(p, jobs, delta)[-1])


def test_calibrated_delta_is_tighter_and_still_safe():
    d = calibrated_delta(0.1, 1000)
    assert d > 0.05
    assert 0.045 < worst_case(0.1, 1000, d)[-1] <= 0.05
    assert false_closure_limit(1000, 3, 0.1, d, audits_pending=0) < false_closure_limit(1000, 3, 0.1, audits_pending=0)


def test_worst_case_when_detection_is_overstated():
    assert np.array_equal(worst_case(0.1, 200), worst_case(0.1, 200, assumed_p=0.1))
    assert worst_case(0.2, 200, assumed_p=0.1)[-1] < worst_case(0.1, 200)[-1]
    exact = worst_case(0.1, 200, assumed_p=0.2)[-1]
    caught = np.cumsum(np.random.default_rng(0).random((4000, 200)) < 0.1, axis=1)
    limits = np.array([false_closure_limit(10**6, c, 0.2, audits_pending=0) * 10**6 for c in range(caught.max() + 1)])
    assert exact == pytest.approx((np.arange(1, 201) > np.round(limits[caught])).any(axis=1).mean(), abs=0.03)
    assert exact > 0.05


def test_exact_rejects_bad_input():
    for args in ((0, 10), (1.1, 10), (0.1, 0), (0.1, 10, 1.0)):
        with pytest.raises(ValueError):
            worst_case(*args)


def test_redraws_help_the_cheater():
    assert redraws(1, tables=50) < redraws(2, tables=50) < redraws(10, tables=50)


def test_missed_audits_raise_the_limit():
    assert false_closure_limit(3000, 9, 0.1, audits_pending=0, auditor_miss_rate=0.2) == false_closure_limit(
        3000, 9, 0.1 * (1 - 0.2), audits_pending=0
    )
    ignored = run("steady", 0.10, jobs=1500, cities=600, seed=7, miss=0.5, assumed_miss=0.0)
    allowed = run("steady", 0.10, jobs=1500, cities=600, seed=7, miss=0.5)
    assert ignored["broken"] > 0.05 >= allowed["broken"]
    for bad in (-0.1, 1.0):
        with pytest.raises(ValueError):
            false_closure_limit(10, 0, 0.1, audits_pending=0, auditor_miss_rate=bad)


def test_repeated_looks_break_the_usual_interval_but_not_ours():
    r = usual_interval(false_rate=0.10, cities=1000)
    assert r["usual"]["last"] <= 0.05 < r["usual"]["any"]
    assert r["ours"]["any"] <= 0.05


def test_closures_needed_is_exact():
    n = closures_needed(0.05, 0.1)
    assert false_closure_limit(n, 0, 0.1, audits_pending=0) <= 0.05 < false_closure_limit(n - 1, 0, 0.1, audits_pending=0)


@pytest.mark.parametrize("pattern", PATTERNS)
def test_limit_holds_when_cheating_adapts(pattern):
    r = run(pattern, audit_rate=0.10, jobs=1500, cities=600, seed=7)
    assert r["broken"] <= 0.05
    assert r["limit"] > r["true_rate"]


def test_limit_never_below_what_audits_found():
    for found in (0, 1, 10, 100):
        assert false_closure_limit(100, found, 1.0, audits_pending=0) >= found / 100


def test_limit_shrinks_with_more_clean_audits():
    limits = [false_closure_limit(n, 0, 0.1, audits_pending=0) for n in (10, 500, 5000)]
    assert limits[0] == 1.0
    assert limits[0] > limits[1] > limits[2]


@pytest.mark.parametrize("args", [(0, 0, 0.1), (10, 11, 0.1), (10, 1, 0.0), (10, 1, 1.1), (10, 1, 0.1, 0.0)])
def test_limit_rejects_bad_input(args):
    with pytest.raises(ValueError):
        false_closure_limit(*args, audits_pending=0)


def test_pending_audits_count_as_false():
    all_in = false_closure_limit(3000, 30, 0.1, audits_pending=0)
    assert false_closure_limit(3000, 10, 0.1, audits_pending=20) == all_in
    assert false_closure_limit(3000, 10, 0.1, audits_pending=0) < all_in


def test_pending_audits_must_be_given_and_possible():
    with pytest.raises(TypeError):
        false_closure_limit(3000, 10, 0.1)
    for pending in (-1, 8):
        with pytest.raises(ValueError):
            false_closure_limit(10, 3, 0.1, audits_pending=pending)


def test_simulation_uses_the_real_limit(monkeypatch):
    monkeypatch.setattr("askproof.simulate.false_closure_limit", lambda *a, **k: 0.0)
    r = run("steady", audit_rate=0.10, jobs=300, cities=20)
    assert r["limit"] == 0
    assert r["broken"] > 0.9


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


def test_pass_rate_limits():
    # No passes in 30 attempts: the limit solves (1 - x)^30 = delta.
    assert pass_rate_limits([[0]], [[30]])[0, 0] == pytest.approx(1 - 0.05 ** (1 / 30))
    limits = pass_rate_limits([[0, 3], [10, 0]], [[10, 10], [10, 0]])
    assert limits[0, 0] < limits[0, 1] < 1
    assert limits[1].tolist() == [1, 1]  # always passed, and never tried
    for x, n in (([[3]], [[2]]), ([[-1]], [[2]]), ([[0.5]], [[2]]), ([[1, 2]], [[2]]), ([], [])):
        with pytest.raises(ValueError):
            pass_rate_limits(x, n)


@pytest.mark.parametrize("delta", [0, 1, -0.1, 1.5, float("nan")])
def test_delta_is_checked(delta):
    with pytest.raises(ValueError):
        false_closure_limit(10, 0, 0.1, delta, audits_pending=0)
    with pytest.raises(ValueError):
        pass_rate_limits([[1]], [[2]], delta)


def test_limits_keep_the_claim_honest_with_few_attempts():
    r = small_samples(trials=20, tables=200)
    assert r["raw"]["too_low"] > 0.5
    assert r["limits"]["too_low"] <= 0.05


# --- audit draw ---

def test_draw_rate_and_public_check():
    draw = SecretDraw(0.1, key=b"k" * 32)
    picks = [draw.selected(f"job-{i}", 1) for i in range(20000)]
    assert abs(np.mean(picks) - 0.1) < 0.01
    key = draw.reveal()
    assert verify_draw(draw.commitment, key, 0.1, "job-5", 1, picks[5])
    assert not verify_draw(draw.commitment, key, 0.1, "job-5", 1, not picks[5])
    assert not verify_draw(draw.commitment, b"x" * 32, 0.1, "job-5", 1, SecretDraw(0.1, b"x" * 32).selected("job-5", 1))
    assert not verify_draw(draw.commitment, key, 0.2, "job-5", 1, SecretDraw(0.2, key).selected("job-5", 1))


def test_audit_everything():
    assert all(SecretDraw(1.0).selected(str(i), 1) for i in range(100))


def test_reopened_job_gets_a_fresh_draw():
    draw = SecretDraw(0.5, key=b"k" * 32)
    first = np.array([draw.selected(f"job-{i}", 1) for i in range(4000)])
    second = np.array([draw.selected(f"job-{i}", 2) for i in range(4000)])
    assert abs(np.mean(first == second) - 0.5) < 0.05
    picks = [draw.selected("job-1", n) for n in range(1, 50)]
    assert len(set(picks)) == 2
    assert picks == [draw.selected("job-1", n) for n in range(1, 50)]


@pytest.mark.parametrize("closure", [0, -1, 1.0, True, "1"])
def test_draw_rejects_bad_closure(closure):
    draw = SecretDraw(0.1)
    with pytest.raises(ValueError):
        draw.selected("job-1", closure)


def test_whole_number_rate_gives_same_commitment():
    key = b"k" * 32
    assert SecretDraw(1, key).commitment == SecretDraw(1.0, key).commitment
    assert verify_draw(SecretDraw(1, key).commitment, key, 1.0, "a", 1, True)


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


def test_asking_again_keeps_the_type():
    now = [0.0]
    book = RequestBook(seconds=60, clock=lambda: now[0])
    kinds, mix = ["easy", "hard"], [0.5, 0.5]
    first = book.issue("a", kinds, mix)
    for n in range(2, 40):
        now[0] += 100 * (n % 2)  # some expire, some are replaced while open
        again = book.issue("a", kinds, mix)
        assert (again.kind, again.attempt) == (first.kind, n)
        if n % 3 == 0:
            assert book.redeem("a", again.request_id) == again  # using it up does not help either


def test_clear_cancels_and_allows_a_new_type():
    book = RequestBook()
    old = book.issue("a", ["sweep"], [1])
    with pytest.raises(ValueError):
        book.issue("a", ["angle"], [1])
    book.clear("a")
    assert book.redeem("a", old.request_id) is None
    new = book.issue("a", ["angle"], [1])
    assert (new.kind, new.attempt) == ("angle", 1)
    book.clear("never seen")


def test_request_rejects_bad_probabilities():
    for bad in ([0.5], [0.5, 0.6], [1.5, -0.5]):
        with pytest.raises(ValueError):
            RequestBook().issue("a", ["x", "y"], bad)
