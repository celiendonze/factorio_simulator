import pytest
from factorio_simulator.simulation import (
    Quality,
    get_quality_chances,
    roll_quality,
    simulate_craft_item,
    simulate_recycle_item,
    run_recycling_simulation,
)


def test_get_quality_chances_bounds():
    # Value errors for invalid chances
    with pytest.raises(ValueError):
        get_quality_chances(-0.1)
    with pytest.raises(ValueError):
        get_quality_chances(1.1)

    # Check valid chance bounds
    matrix = get_quality_chances(0.0)
    for row in matrix:
        assert abs(sum(row) - 1.0) < 1e-9

    matrix = get_quality_chances(0.248)
    for row in matrix:
        assert abs(sum(row) - 1.0) < 1e-9

    matrix = get_quality_chances(1.0)
    for row in matrix:
        assert abs(sum(row) - 1.0) < 1e-9


def test_get_quality_chances_values():
    # 0% chance: no upgrades, diagonal is 1.0
    matrix_zero = get_quality_chances(0.0)
    for i in range(5):
        for j in range(5):
            if i == j:
                assert matrix_zero[i][j] == 1.0
            else:
                assert matrix_zero[i][j] == 0.0

    # 24.8% chance: should match the original matrix
    matrix_orig = get_quality_chances(0.248)
    expected_row0 = [0.752, 0.2232, 0.02232, 0.002232, 0.000248]
    for val, exp in zip(matrix_orig[0], expected_row0):
        assert abs(val - exp) < 1e-6

    # Epic (value 3) at 24.8%:
    # Epic -> Epic: 1.0 - 0.248 = 0.752
    # Epic -> Legendary: 0.248
    assert abs(matrix_orig[3][3] - 0.752) < 1e-6
    assert abs(matrix_orig[3][4] - 0.248) < 1e-6


def test_roll_quality():
    matrix_zero = get_quality_chances(0.0)
    # With 0% base chance, it should never upgrade
    for q in Quality:
        for _ in range(50):
            assert roll_quality(q, matrix_zero) == q

    matrix_legendary_only = get_quality_chances(1.0)
    # With 100% chance:
    # Normal (0) should go to Legendary (4) since:
    # P(Normal->Uncommon) = 1.0 * 0.9 = 0.9
    # P(Normal->Rare) = 1.0 * 0.1 * 0.9 = 0.09
    # P(Normal->Epic) = 1.0 * 0.01 * 0.9 = 0.009
    # P(Normal->Legendary) = 1.0 * 0.001 = 0.001
    # Oh! Wait. If base_chance is 1.0:
    # Upgrade roll succeeds.
    # The probabilities are:
    # Uncommon: 0.9
    # Rare: 0.09
    # Epic: 0.009
    # Legendary: 0.001
    # So even at 100% base chance, the maximum quality is not guaranteed because of the recursive 10% rules!
    # But it will always be AT LEAST Uncommon (value >= 1).
    for _ in range(50):
        rolled = roll_quality(Quality.NORMAL, matrix_legendary_only)
        assert rolled.value >= 1


def test_simulate_craft_item():
    # 0% chance: crafting preserves input quality
    for q in Quality:
        assert simulate_craft_item(q, 0.0) == q


def test_simulate_recycle_item():
    # Test deterministic yield
    items = simulate_recycle_item(
        item_quality=Quality.RARE,
        ingredient_count=4,
        base_chance=0.0,
        yield_chance=0.25,
        deterministic_yield=True,
    )
    assert len(items) == 1
    assert items[0] == Quality.RARE

    # Test stochastic yield
    # Over many trials, mean count should be around 1.0 (for count=4, yield=0.25)
    counts = []
    for _ in range(200):
        items = simulate_recycle_item(
            item_quality=Quality.NORMAL,
            ingredient_count=4,
            base_chance=0.0,
            yield_chance=0.25,
            deterministic_yield=False,
        )
        counts.append(len(items))
    assert min(counts) >= 0
    assert max(counts) <= 4
    # The average should be roughly 1.0
    avg = sum(counts) / len(counts)
    assert 0.7 < avg < 1.3


def test_run_recycling_simulation():
    # Test with 0% chance - no Legendary items should be obtained if we start with Normal and have 0% chance
    legendary_count = run_recycling_simulation(
        num_items=100,
        start_quality=Quality.NORMAL,
        base_chance=0.0,
        ingredient_count=4,
        yield_chance=0.25,
        deterministic_yield=True,
    )
    assert legendary_count == 0

    # Test with normal parameters running without error
    legendary_count = run_recycling_simulation(
        num_items=1000,
        start_quality=Quality.NORMAL,
        base_chance=0.248,
        ingredient_count=4,
        yield_chance=0.25,
        deterministic_yield=True,
    )
    assert isinstance(legendary_count, int)
    assert legendary_count >= 0
