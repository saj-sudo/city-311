import math

from city311.survival import km_curve, quantile, quantile_interval, wilson


def test_km_matches_hand_worked_example():
    # Six requests: closed at 1, 2, 2 and 5 days; two still open after 3 and 6 days.
    # At risk 6 -> S(1)=5/6. At risk 5, two close -> S(2)=5/6*3/5=1/2.
    # The one open at 3 drops out. At risk 2 -> S(5)=1/2*1/2=1/4.
    curve = km_curve([1, 2, 2, 3, 5, 6], [True, True, True, False, True, False])
    assert [t for t, *_ in curve] == [1, 2, 5]
    assert [round(s, 4) for _, s, *_ in curve] == [0.8333, 0.5, 0.25]
    assert quantile(curve, 0.5) == 2
    assert quantile(curve, 0.9) is None  # nine in ten have not closed yet


def test_open_requests_slow_the_median_down():
    closed_only = km_curve([1, 2, 3], [True, True, True])
    with_open = km_curve([1, 2, 3, 30, 30, 30], [True, True, True, False, False, False])
    assert quantile(closed_only, 0.5) == 2
    assert quantile(with_open, 0.5) == 3  # the plain median of closed tickets would say 2


def test_closing_and_dropping_out_on_the_same_day_counts_the_close_first():
    curve = km_curve([4, 4], [False, True])
    assert curve[0][1] == 0.5


def test_interval_brackets_the_median_and_stays_in_range():
    durations = [float(d) for d in range(1, 61)]
    curve = km_curve(durations, [True] * 60)
    lo, hi = quantile_interval(curve, 0.5)
    assert lo < quantile(curve, 0.5) < hi
    assert all(0 <= low <= s <= high <= 1 for _, s, low, high in curve)


def test_wilson_interval():
    lo, hi = wilson(40, 100)
    assert math.isclose(lo, 0.3094, abs_tol=1e-3) and math.isclose(hi, 0.4980, abs_tol=1e-3)
    assert wilson(0, 50)[0] == 0.0 and math.isclose(wilson(50, 50)[1], 1.0)
    assert wilson(0, 0) == (0.0, 1.0)
