import duckdb
import pytest

from learnscope.analytics import investigate_week, load_bundle
from learnscope.contracts import ContractError, contract_demo, enforce_contracts
from learnscope.pipeline import run


def test_weekly_movements_are_exact_and_reconcile(tmp_path, archive):
    output = tmp_path / "reports"
    run(archive, output, "BBB", "2014J", "sql")
    bundle = load_bundle(output)
    result = investigate_week(bundle, 3)
    movement = result["movement"]
    assert movement["stayed_active"] == 0
    assert movement["paused"] == 2
    assert movement["first_active"] == 1
    assert movement["resumed"] == 1
    assert movement["inactive_both"] == 1
    assert movement["net_active_change"] == 0
    assert result["resource_changes"].click_change.sum() == -2
    assert len(bundle["weekly_transitions"]) == 3
    with pytest.raises(ValueError):
        investigate_week(bundle, 0)
    with duckdb.connect(str(output / "learnscope.duckdb")) as db:
        assert db.execute("select count(*) from weekly_transitions").fetchone()[0] == 3


def test_resource_type_absent_in_one_week_is_not_lost(tmp_path, archive):
    output = tmp_path / "reports"
    run(archive, output, "BBB", "2014J", "sql")
    changes = investigate_week(load_bundle(output), 1)["resource_changes"]
    quiz = changes.loc[changes.activity_type == "quiz"].iloc[0]
    assert quiz.previous_clicks == 0
    assert quiz.current_clicks == 3
    assert quiz.click_change == 3


def test_contract_demo_collects_multiple_failures():
    _, clean = contract_demo(broken=False)
    _, broken = contract_demo()
    assert clean.empty
    assert set(broken.column) == {"id_student", "final_result"}
    assert len(broken) == 3


def test_real_contract_rejects_duplicate_dimension_keys(selected):
    selected["studentInfo.csv"].loc[1, "id_student"] = 1
    with pytest.raises(ContractError) as error:
        enforce_contracts(selected)
    assert "field_uniqueness" in error.value.failures.check.tolist()
