from risk import risk_analysis_calculator


def test_risk_calculation():
    result = risk_analysis_calculator(100, 95, 110, 500)
    assert result["risk_per_unit"] == 5
    assert result["potential_reward_per_unit"] == 10
    assert result["risk_to_reward_ratio"] == 2
    assert result["maximum_position_quantity"] == 100
    assert result["total_planned_cash_risk"] == 500


def test_invalid_entry_below_stop():
    try:
        risk_analysis_calculator(90, 95, 110, 500)
    except ValueError as exc:
        assert "greater than" in str(exc)
    else:
        assert False


def test_negative_or_zero_values():
    for values in [(0, 95, 110, 500), (100, 95, 110, 0)]:
        try:
            risk_analysis_calculator(*values)
        except ValueError:
            assert True
        else:
            assert False
