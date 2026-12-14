"""Tests (pytest style). Run:  pytest -v    (or: python tests/test_simulation.py)"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import simulation as s  # noqa: E402

CONTROLLERS = [s.FixedController, s.AdaptiveController]


def _run(seed, cls):
    sim, _ = s.run_one(seed, cls)
    return sim


def test_yellow_phase_always_between_switches():
    for cls in CONTROLLERS:
        for seed in range(5):
            log = _run(seed, cls).log
            i = 0
            while i < len(log):
                if log[i][0] == "Y":
                    j = i
                    while j < len(log) and log[j][0] == "Y":
                        j += 1
                    assert j - i == s.YELLOW, "yellow must last exactly 3 s"
                    assert all(l == log[i][1] for _, l in log[i:j])
                    i = j
                else:
                    i += 1
            # a green lane may never be followed directly by a different green
            for a, b in zip(log, log[1:]):
                if a[0] == "G" and b[0] == "G":
                    assert a[1] == b[1], "lane changed without yellow"


def test_only_one_green_at_a_time():
    for cls in CONTROLLERS:
        sim = _run(1, cls)
        assert len(sim.log) == s.DURATION      # exactly one signal state per second
        greens_per_second = {}
        for t, lane in sim.departures:
            greens_per_second.setdefault(t, set()).add(lane)
        assert all(len(v) == 1 for v in greens_per_second.values())


def test_no_car_departs_without_green():
    for cls in CONTROLLERS:
        sim = _run(2, cls)
        for t, lane in sim.departures:
            assert sim.log[t] == ("G", lane), f"car left lane {lane} at t={t} without green"


def test_departure_rate_is_one_car_per_two_seconds():
    for cls in CONTROLLERS:
        times = [t for t, _ in _run(3, cls).departures]
        assert all(b - a >= s.RELEASE_EVERY for a, b in zip(times, times[1:]))


def test_same_seed_gives_same_arrivals_for_both_controllers():
    a1 = s.generate_arrivals(7)
    a2 = s.generate_arrivals(7)
    assert np.array_equal(a1, a2)
    assert not np.array_equal(a1, s.generate_arrivals(8))
    _, m_fixed = s.run_one(7, s.FixedController)
    _, m_adapt = s.run_one(7, s.AdaptiveController)
    assert m_fixed["cars_arrived"] == m_adapt["cars_arrived"] == int(a1.sum())


def test_no_lane_starves():
    # Under adaptive control every lane gets served and nobody waits forever.
    bound = s.STARVATION_LIMIT + s.MAX_GREEN + 2 * s.YELLOW + 60
    for seed in range(10):
        sim, m = s.run_one(seed, s.AdaptiveController)
        assert m["max_wait"] <= bound, f"seed {seed}: max wait {m['max_wait']}"
        assert {lane for _, lane in sim.departures} == set(range(len(s.LANES)))


def test_adaptive_beats_traditional_on_uneven_traffic():
    rows = s.run_experiments(num_seeds=5)
    summary = s.summarize(rows)
    assert summary["time_saved_pct"] > 0


if __name__ == "__main__":      # fallback runner when pytest is not installed
    failed = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("PASS", name)
            except AssertionError as e:
                failed += 1
                print("FAIL", name, e)
    sys.exit(1 if failed else 0)
