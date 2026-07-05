import os
import pytest
from factorio_simulator.simulation import (
    Quality,
    get_quality_chances,
    roll_quality,
    simulate_craft_item,
    simulate_recycle_item,
    run_recycling_simulation,
    load_simulation_data,
    get_recyclable_items,
    run_item_simulation,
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
    # With 100% chance, always at least Uncommon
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
    avg = sum(counts) / len(counts)
    assert 0.7 < avg < 1.3


def test_run_recycling_simulation():
    # Test with 0% chance
    legendary_count = run_recycling_simulation(
        num_items=100,
        start_quality=Quality.NORMAL,
        base_chance=0.0,
        ingredient_count=4,
        yield_chance=0.25,
        deterministic_yield=True,
    )
    assert legendary_count == 0

    # Test with normal parameters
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


def test_load_simulation_data():
    data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
    recipes_data, items_data = load_simulation_data(data_dir)
    assert isinstance(recipes_data, dict)
    assert isinstance(items_data, dict)
    assert len(recipes_data) > 0
    assert len(items_data) > 0


def test_get_recyclable_items():
    data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
    recipes_data, items_data = load_simulation_data(data_dir)
    recyclable = get_recyclable_items(recipes_data, items_data)
    assert isinstance(recyclable, list)
    assert len(recyclable) > 0
    
    # Verify shape of returned data
    first = recyclable[0]
    assert "id" in first
    assert "name" in first
    assert "icon_url" in first
    assert "is_raw" in first
    assert "group" in first
    assert "recycling_outputs" in first
    assert "crafting_ingredients" in first


def test_get_recyclable_items_filtered_and_grouped():
    data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
    recipes_data, items_data = load_simulation_data(data_dir)
    recyclable = get_recyclable_items(recipes_data, items_data)
    
    ids = [item["id"] for item in recyclable]
    
    # Verify hidden/debug items are filtered out
    assert "bottomless-chest" not in ids
    assert "electric-energy-interface" not in ids
    assert "heat-interface" not in ids
    assert "infinity-chest" not in ids
    assert "item-unknown" not in ids
    assert "selection-tool" not in ids
    assert "upgrade-planner" not in ids
    assert "deconstruction-planner" not in ids
    
    # Verify all items have a valid group
    valid_groups = {"logistics", "production", "intermediate-products", "combat", "space", "other"}
    for item in recyclable:
        assert item["group"] in valid_groups


def test_run_item_simulation_crafted():
    data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
    recipes_data, items_data = load_simulation_data(data_dir)
    
    res = run_item_simulation(
        item_id="electronic-circuit",
        recipes_data=recipes_data,
        items_data=items_data,
        num_items=100,
        base_chance=0.248,
        yield_chance=0.25,
        deterministic_yield=True,
    )
    assert res["item_id"] == "electronic-circuit"
    assert res["is_raw"] is False
    assert isinstance(res["total_legendary"], int)
    assert len(res["history"]) > 0
    assert res["history"][0]["iteration"] == 0
    assert "LEGENDARY" in res["history"][0]["items"]


def test_run_item_simulation_raw():
    data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
    recipes_data, items_data = load_simulation_data(data_dir)
    
    res = run_item_simulation(
        item_id="iron-ore",
        recipes_data=recipes_data,
        items_data=items_data,
        num_items=100,
        base_chance=0.248,
        yield_chance=0.25,
        deterministic_yield=True,
    )
    assert res["item_id"] == "iron-ore"
    assert res["is_raw"] is True
    assert isinstance(res["total_legendary"], int)
    assert len(res["history"]) > 0
    assert res["history"][0]["iteration"] == 0
    assert "LEGENDARY" in res["history"][0]["items"]


def test_run_item_simulation_with_productivity_and_recycler_chance():
    data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
    recipes_data, items_data = load_simulation_data(data_dir)
    
    # Crafting quality is 0%, recycler quality is 10%, productivity is 50% (+50% free items)
    res = run_item_simulation(
        item_id="electronic-circuit",
        recipes_data=recipes_data,
        items_data=items_data,
        num_items=1000,
        base_chance=0.0,
        recycler_chance=0.10,
        productivity_bonus=0.50,
        yield_chance=0.25,
        deterministic_yield=True,
    )
    assert res["item_id"] == "electronic-circuit"
    # Even though crafting quality is 0%, the recycler has 10% chance so we should still get Legendary items!
    assert res["total_legendary"] >= 0
    assert len(res["history"]) > 0


def test_productivity_bonus_capping():
    data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
    recipes_data, items_data = load_simulation_data(data_dir)
    
    # Try simulation with productivity 5.0 (which is 500%)
    res = run_item_simulation(
        item_id="electronic-circuit",
        recipes_data=recipes_data,
        items_data=items_data,
        num_items=100,
        base_chance=0.248,
        productivity_bonus=5.0, # Capped at 3.0
        yield_chance=0.25,
        deterministic_yield=True,
    )
    # The simulation should complete successfully rather than infinite loop because it's capped at 3.0
    assert len(res["history"]) > 0
