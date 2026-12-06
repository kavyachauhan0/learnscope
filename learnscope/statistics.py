"""Small, explainable statistical analyses. No learned model or causal estimates."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from scipy.stats import MonteCarloMethod, chi2_contingency, norm


def wilson_interval(successes: int, total: int, confidence: float = 0.95) -> tuple:
    if not all(
        isinstance(value, (int, float, np.number))
        and not isinstance(value, bool)
        and math.isfinite(value)
        for value in [successes, total, confidence]
    ):
        raise ValueError("Interval inputs must be finite numbers.")
    if (
        total < 0
        or successes < 0
        or successes > total
        or not 0 < confidence < 1
        or total % 1
        or successes % 1
    ):
        raise ValueError("Require 0 <= successes <= total and 0 < confidence < 1.")
    if total == 0:
        return None, None
    z = float(norm.ppf(0.5 + confidence / 2))
    p = successes / total
    denominator = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / denominator
    margin = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return max(0.0, centre - margin), min(1.0, centre + margin)


def outcome_statistics(outcomes: pd.DataFrame) -> dict:
    """One exploratory association test, with effect size and transparent assumptions."""
    data = outcomes.copy()
    required = ["engagement_band", "final_result", "learners"]
    if (
        not set(required) <= set(data.columns)
        or data[required].isna().any().any()
        or data.duplicated(["engagement_band", "final_result"]).any()
    ):
        raise ValueError("Outcome rows need nonmissing fields and unique band/outcome keys.")
    if (
        data.empty
        or not pd.api.types.is_numeric_dtype(data.learners)
        or pd.api.types.is_bool_dtype(data.learners)
        or not np.isfinite(data.learners).all()
        or (data.learners < 0).any()
        or not data.learners.mod(1).eq(0).all()
    ):
        raise ValueError("Outcome counts must be nonnegative whole numbers.")
    data["outcome_group"] = data.final_result.map(
        {
            "Pass": "Pass / distinction",
            "Distinction": "Pass / distinction",
            "Fail": "Fail / withdrawn",
            "Withdrawn": "Fail / withdrawn",
        }
    )
    if data.outcome_group.isna().any():
        raise ValueError("Unknown course outcome.")
    table = data.pivot_table(
        index="engagement_band",
        columns="outcome_group",
        values="learners",
        aggfunc="sum",
        fill_value=0,
    ).reindex(columns=["Pass / distinction", "Fail / withdrawn"], fill_value=0)
    table = table.loc[table.sum(axis=1) > 0]
    rows = []
    for band, counts in table.iterrows():
        passed, other = int(counts.iloc[0]), int(counts.iloc[1])
        low, high = wilson_interval(passed, passed + other)
        rows.append(
            {
                "engagement_band": band,
                "learners": passed + other,
                "passed": passed,
                "pass_share": passed / (passed + other),
                "ci_low": low,
                "ci_high": high,
                "small_sample": passed + other < 30,
            }
        )
    result = {
        "bands": rows,
        "total_learners": int(table.to_numpy().sum()),
        "status": "insufficient variation",
        "p_value": None,
        "cramers_v": None,
        "warnings": (
            ["Some groups have fewer than 30 learners; interpret their rates with care."]
            if any(row["small_sample"] for row in rows)
            else []
        ),
    }
    # A chi-square association test requires at least two nonempty categories on each axis.
    if len(table) < 2 or (table.sum(axis=0) == 0).any():
        return result
    chi = chi2_contingency(table.to_numpy(), correction=False)
    sparse = bool((chi.expected_freq < 5).any())
    if sparse:
        sampled = chi2_contingency(
            table.to_numpy(),
            correction=False,
            method=MonteCarloMethod(n_resamples=4999, rng=np.random.default_rng(42)),
        )
        p_value = float(sampled.pvalue)
    else:
        p_value = float(chi.pvalue)
    result.update(
        {
            "status": "computed",
            "test": "Monte Carlo chi-square (4,999 resamples; seed 42)"
            if sparse
            else "Pearson chi-square",
            "chi_square": float(chi.statistic),
            "p_value": p_value,
            "cramers_v": math.sqrt(
                float(chi.statistic) / (result["total_learners"] * min(table.shape[0] - 1, 1))
            ),
            "minimum_expected_count": float(chi.expected_freq.min()),
            "interpretation": "Exploratory association in one historical offering. "
            "This is not a causal effect. "
            "Bands are formed from full-course activity; withdrawal can affect exposure. "
            "Wilson intervals assume independent Bernoulli observations within bands. "
            "They are model-based intervals, not uncertainty about observed counts "
            "or guarantees for other cohorts.",
        }
    )
    return result
