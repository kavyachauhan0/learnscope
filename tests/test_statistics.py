import pandas as pd
import pytest

from learnscope.statistics import outcome_statistics, wilson_interval


def outcome_table(counts):
    return pd.DataFrame(
        [
            {"engagement_band": group, "final_result": outcome, "learners": count}
            for group, passed, failed in counts
            for outcome, count in [("Pass", passed), ("Fail", failed)]
        ]
    )


def test_wilson_interval_known_values_and_boundaries():
    assert wilson_interval(0, 10) == pytest.approx((0, 0.2775327999))
    assert wilson_interval(10, 10) == pytest.approx((0.7224672001, 1))
    assert wilson_interval(0, 0) == (None, None)
    with pytest.raises(ValueError):
        wilson_interval(11, 10)
    with pytest.raises(ValueError):
        wilson_interval(1.5, 10)


def test_association_effect_size_matches_hand_calculation():
    result = outcome_statistics(outcome_table([("A", 40, 10), ("B", 10, 40)]))
    assert result["chi_square"] == pytest.approx(36)
    assert result["cramers_v"] == pytest.approx(0.6)
    assert result["p_value"] < 0.001
    assert result["total_learners"] == 100


def test_equal_rates_have_no_association():
    result = outcome_statistics(outcome_table([("A", 25, 25), ("B", 25, 25)]))
    assert result["cramers_v"] == 0
    assert result["p_value"] == 1


def test_sparse_counts_use_repeatable_monte_carlo():
    table = outcome_table([("A", 3, 0), ("B", 0, 3)])
    first, second = outcome_statistics(table), outcome_statistics(table)
    assert "Monte Carlo" in first["test"]
    assert first["p_value"] == second["p_value"]
    assert 0 < first["p_value"] < 0.3


def test_single_outcome_does_not_fabricate_a_significance_test():
    result = outcome_statistics(outcome_table([("A", 5, 0), ("B", 10, 0)]))
    assert result["status"] == "insufficient variation"
    assert result["p_value"] is None
