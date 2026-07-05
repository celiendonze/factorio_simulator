import json
import os
from enum import Enum
from typing import Callable, Optional
from numpy import random


class Quality(Enum):
    NORMAL = 0
    UNCOMMON = 1
    RARE = 2
    EPIC = 3
    LEGENDARY = 4


# Map subgroups to official in-game item groups (tabs)
SUBGROUP_TO_GROUP = {
    # Logistics
    "belt": "logistics",
    "inserter": "logistics",
    "logistic-network": "logistics",
    "storage": "logistics",
    "train-transport": "logistics",
    "circuit-network": "logistics",
    "energy-pipe-distribution": "logistics",
    "barrel": "logistics",
    "energy": "logistics",
    
    # Production
    "production-machine": "production",
    "extraction-machine": "production",
    "smelting-machine": "production",
    "environmental-protection": "production",
    
    # Intermediate Products
    "raw-resource": "intermediate-products",
    "raw-material": "intermediate-products",
    "intermediate-product": "intermediate-products",
    "science-pack": "intermediate-products",
    "module": "intermediate-products",
    "uranium-processing": "intermediate-products",
    "agriculture-products": "intermediate-products",
    "agriculture-processes": "intermediate-products",
    "nauvis-agriculture": "intermediate-products",
    "agriculture": "intermediate-products",
    
    # Combat
    "military-equipment": "combat",
    "turret": "combat",
    "defensive-structure": "combat",
    "equipment": "combat",
    "utility-equipment": "combat",
    
    # Space
    "space-platform": "space",
    "space-material": "space",
    "space-related": "space",
    "space-interactors": "space",
    "vulcanus-processes": "space",
    "fulgora-processes": "space",
    "aquilo-processes": "space",
}


def get_quality_chances(base_chance: float) -> list[list[float]]:
    """Dynamically compute the 5x5 transition probability matrix for item quality.

    The probability calculation uses the standard Factorio 2.0 quality formula:
    - Upgrade chance of k tiers (where k >= 1 and output quality is not Legendary) is:
      base_chance * (0.1 ** (k - 1)) * 0.9
    - Upgrade chance to Legendary is the remaining upgrade probability:
      base_chance * (0.1 ** (k - 1)) * 1.0
    - Probability of keeping original quality is:
      1.0 - base_chance

    Args:
        base_chance (float): The base quality upgrade chance (between 0.0 and 1.0).

    Returns:
        list[list[float]]: A 5x5 transition probability matrix.
    """
    if not (0.0 <= base_chance <= 1.0):
        raise ValueError("base_chance must be between 0.0 and 1.0")

    chances = []
    for i in range(5):
        row = [0.0] * 5
        if i == 4:
            row[4] = 1.0
        else:
            # Probability of no upgrade
            row[i] = 1.0 - base_chance
            for j in range(i + 1, 5):
                k = j - i
                if j < 4:
                    row[j] = base_chance * (0.1 ** (k - 1)) * 0.9
                else:
                    # Legendary (remains of the upgrade chance)
                    row[j] = base_chance * (0.1 ** (k - 1))
        chances.append(row)
    return chances


def roll_quality(current_quality: Quality, matrix: list[list[float]]) -> Quality:
    """Roll upgraded quality based on the transition matrix.

    Args:
        current_quality (Quality): The initial quality tier.
        matrix (list[list[float]]): The transition probability matrix.

    Returns:
        Quality: The rolled quality tier.
    """
    row = matrix[current_quality.value]
    rolled_val = random.choice(
        a=[
            Quality.NORMAL,
            Quality.UNCOMMON,
            Quality.RARE,
            Quality.EPIC,
            Quality.LEGENDARY,
        ],
        p=row,
    )
    return rolled_val


def simulate_craft_item(
    ingredient_quality: Quality,
    base_chance: float,
    matrix: Optional[list[list[float]]] = None,
) -> Quality:
    """Simulates crafting an item from ingredients of a given quality."""
    if matrix is None:
        matrix = get_quality_chances(base_chance)
    return roll_quality(ingredient_quality, matrix)


def simulate_recycle_item(
    item_quality: Quality,
    ingredient_count: int,
    base_chance: float,
    yield_chance: float = 0.25,
    matrix: Optional[list[list[float]]] = None,
    deterministic_yield: bool = False,
) -> list[Quality]:
    """Simulates recycling a single item."""
    if matrix is None:
        matrix = get_quality_chances(base_chance)

    if deterministic_yield:
        returned_count = int(ingredient_count * yield_chance)
    else:
        returned_count = int(random.binomial(ingredient_count, yield_chance))

    return [roll_quality(item_quality, matrix) for _ in range(returned_count)]


def run_recycling_simulation(
    num_items: int,
    start_quality: Quality = Quality.NORMAL,
    base_chance: float = 0.248,
    ingredient_count: int = 4,
    yield_chance: float = 0.25,
    deterministic_yield: bool = False,
    on_iteration: Optional[Callable[[int, list[Quality]], None]] = None,
) -> int:
    """Run a complete recycling and crafting loop simulation."""
    matrix = get_quality_chances(base_chance)

    items_built = [
        roll_quality(start_quality, matrix) for _ in range(num_items)
    ]

    if on_iteration:
        on_iteration(0, items_built)

    final_legendary_count = items_built.count(Quality.LEGENDARY)
    non_legendary = [item for item in items_built if item != Quality.LEGENDARY]

    old_recycled_ingredients = []
    iteration = 0

    while True:
        iteration += 1

        recycled_ingredients = []
        for item in non_legendary:
            recycled_ingredients.extend(
                simulate_recycle_item(
                    item,
                    ingredient_count=ingredient_count,
                    base_chance=base_chance,
                    yield_chance=yield_chance,
                    matrix=matrix,
                    deterministic_yield=deterministic_yield,
                )
            )

        all_ingredients = recycled_ingredients + old_recycled_ingredients
        ingredient_counts = {q: all_ingredients.count(q) for q in Quality}

        new_items = []
        old_recycled_ingredients = []

        for q in Quality:
            count = ingredient_counts[q]
            built, remainder = divmod(count, ingredient_count)
            for _ in range(built):
                new_items.append(roll_quality(q, matrix))
            for _ in range(remainder):
                old_recycled_ingredients.append(q)

        if not new_items:
            break

        if on_iteration:
            on_iteration(iteration, new_items)

        final_legendary_count += new_items.count(Quality.LEGENDARY)
        non_legendary = [item for item in new_items if item != Quality.LEGENDARY]

    return final_legendary_count


def load_simulation_data(data_dir: str) -> tuple[dict, dict]:
    """Load items and recipes JSON files from the data directory."""
    items_path = os.path.join(data_dir, "items.json")
    recipes_path = os.path.join(data_dir, "recipes.json")

    with open(items_path, "r", encoding="utf-8") as f:
        items_data = json.load(f)
    with open(recipes_path, "r", encoding="utf-8") as f:
        recipes_data = json.load(f)

    return recipes_data, items_data


def get_wiki_icon_url(name: str) -> str:
    """Format an item ID into its corresponding Factorio Wiki image URL."""
    if name == "uranium-235":
        return "https://wiki.factorio.com/images/Uranium-235.png"
    if name == "uranium-238":
        return "https://wiki.factorio.com/images/Uranium-238.png"

    words = name.split("-")
    wiki_name = words[0].capitalize()
    for w in words[1:]:
        wiki_name += "_" + w
    return f"https://wiki.factorio.com/images/{wiki_name}.png"


def get_recyclable_items(recipes_data: dict, items_data: dict) -> list[dict]:
    """Scan recipes to extract all recyclable items."""
    recyclable_items = []

    for name, recipe in recipes_data.items():
        if not isinstance(recipe, dict) or recipe.get("category") != "recycling":
            continue

        ingredients = recipe.get("ingredients", [])
        if not ingredients:
            continue

        item_id = ingredients[0].get("name")
        if not item_id:
            continue

        # Filter out hidden or non-playable items
        item_def = items_data.get(item_id)
        if item_def and item_def.get("hidden") == True:
            continue

        # Skip parameter items and debug tools
        if item_id.startswith("parameter-") or item_id == "item-unknown" or item_id == "science":
            continue

        # Skip blueprint tools, selection tools, planners, and debug interfaces
        exclude_keywords = [
            "planner", "selection-tool", "blueprint", "interface", 
            "bottomless", "infinity", "linked-chest", "burner-generator", 
            "fusion-generator"
        ]
        if any(kw in item_id for kw in exclude_keywords):
            continue

        # Determine subgroup and group
        subgroup = item_def.get("subgroup") if item_def else None
        group = SUBGROUP_TO_GROUP.get(subgroup, "other")

        # Determine if it's a raw resource (returns itself)
        results = recipe.get("results", [])
        is_raw = any(res.get("name") == item_id for res in results)

        # Get display name
        display_name = item_id.replace("-", " ").title()

        # Build list of recycling outputs
        recycling_outputs = []
        for res in results:
            recycling_outputs.append({
                "id": res.get("name"),
                "name": res.get("name", "").replace("-", " ").title(),
                "amount": res.get("amount", 1),
            })

        # Infer crafting ingredients
        crafting_ingredients = []
        if not is_raw:
            for res in results:
                raw_amount = res.get("amount", 1)
                inferred_amount = int(round(raw_amount / 0.25))
                crafting_ingredients.append({
                    "id": res.get("name"),
                    "name": res.get("name", "").replace("-", " ").title(),
                    "amount": inferred_amount,
                })

        recyclable_items.append({
            "id": item_id,
            "name": display_name,
            "icon_url": get_wiki_icon_url(item_id),
            "is_raw": is_raw,
            "group": group,
            "recycling_outputs": recycling_outputs,
            "crafting_ingredients": crafting_ingredients,
        })

    # Sort items alphabetically by name
    recyclable_items.sort(key=lambda x: x["name"])
    return recyclable_items


def run_item_simulation(
    item_id: str,
    recipes_data: dict,
    items_data: dict,
    num_items: int,
    base_chance: float, # Crafting Quality Chance
    recycler_chance: Optional[float] = None, # Recycler Quality Chance
    productivity_bonus: float = 0.0, # Crafting Productivity (e.g. 0.40)
    yield_chance: float = 0.25,
    deterministic_yield: bool = False,
) -> dict:
    """Execute the recycling loop simulation for any selected item.

    Handles raw resources (yielding itself) and crafted items (yielding ingredients
    and crafting new ones at each iteration).
    """
    if productivity_bonus > 3.0:
        productivity_bonus = 3.0

    if recycler_chance is None:
        recycler_chance = base_chance

    recycling_recipe = None
    recycling_key = f"{item_id}-recycling"
    
    if recycling_key in recipes_data:
        recycling_recipe = recipes_data[recycling_key]
    else:
        for v in recipes_data.values():
            if isinstance(v, dict) and v.get("category") == "recycling":
                ings = v.get("ingredients", [])
                if ings and ings[0].get("name") == item_id:
                    recycling_recipe = v
                    break

    if not recycling_recipe:
        raise ValueError(f"No recycling recipe found for item: {item_id}")

    results = recycling_recipe.get("results", [])
    is_raw = any(r.get("name") == item_id for r in results)

    # Matrices for craft vs recycle
    matrix_craft = get_quality_chances(base_chance)
    matrix_recycle = get_quality_chances(recycler_chance)
    
    history = []
    total_legendary = 0

    # Keep only non-legendary items in active tracking
    current_items = {q: 0 for q in Quality if q != Quality.LEGENDARY}
    initial_legendary = 0

    # Initial build from normal inputs (runs in assembler, so uses matrix_craft)
    for _ in range(num_items):
        rolled = roll_quality(Quality.NORMAL, matrix_craft)
        if rolled == Quality.LEGENDARY:
            initial_legendary += 1
        else:
            current_items[rolled] += 1

    total_legendary += initial_legendary

    # Save initial state (iteration 0)
    initial_state = {q.name: current_items[q] for q in Quality if q != Quality.LEGENDARY}
    initial_state["LEGENDARY"] = initial_legendary
    history.append({
        "iteration": 0,
        "items": initial_state
    })

    # Set up crafting requirements
    crafting_requirements = {}
    if not is_raw:
        for r in results:
            ing_name = r["name"]
            ing_amount = r["amount"]
            crafting_requirements[ing_name] = int(round(ing_amount / 0.25))

    ingredient_pool = {q: {} for q in Quality}
    
    # Running productivity progress bar per quality tier
    prod_progress = {q: 0.0 for q in Quality}
    
    iteration = 0

    while True:
        iteration += 1

        if sum(current_items.values()) == 0:
            break

        legendary_this_iteration = 0
        new_items = {q: 0 for q in Quality if q != Quality.LEGENDARY}

        if is_raw:
            # Raw resource recycling loop (no crafting, no productivity)
            for q, count in current_items.items():
                if count == 0:
                    continue
                if deterministic_yield:
                    returned_units = int(count * yield_chance)
                else:
                    returned_units = int(random.binomial(count, yield_chance))

                for _ in range(returned_units):
                    rolled = roll_quality(q, matrix_recycle) # Recycler quality
                    if rolled == Quality.LEGENDARY:
                        legendary_this_iteration += 1
                    else:
                        new_items[rolled] += 1

            current_items = new_items.copy()
            total_legendary += legendary_this_iteration
        else:
            # Crafted item recycling loop (yields ingredients, then crafts)
            for q, count in current_items.items():
                if count == 0:
                    continue
                for ing_name, req_amount in crafting_requirements.items():
                    total_units = count * req_amount
                    if deterministic_yield:
                        returned_units = int(total_units * yield_chance)
                    else:
                        returned_units = int(random.binomial(total_units, yield_chance))

                    for _ in range(returned_units):
                        upgraded_q = roll_quality(q, matrix_recycle) # Recycler quality
                        pool_q = ingredient_pool[upgraded_q]
                        pool_q[ing_name] = pool_q.get(ing_name, 0) + 1

            # Reset current items count (they are in the recycler now)
            current_items = {q: 0 for q in Quality if q != Quality.LEGENDARY}

            # Craft new items from the ingredient pool
            for q in Quality:
                pool_q = ingredient_pool[q]
                if not crafting_requirements:
                    continue

                max_crafts = []
                for ing_name, req_amount in crafting_requirements.items():
                    avail = pool_q.get(ing_name, 0)
                    max_crafts.append(avail // req_amount)

                num_crafted = min(max_crafts) if max_crafts else 0
                if num_crafted > 0:
                    for ing_name, req_amount in crafting_requirements.items():
                        pool_q[ing_name] -= num_crafted * req_amount

                    # Apply productivity
                    prod_progress[q] += num_crafted * productivity_bonus
                    extra_items = int(prod_progress[q])
                    prod_progress[q] -= extra_items

                    total_produced = num_crafted + extra_items

                    for _ in range(total_produced):
                        rolled = roll_quality(q, matrix_craft) # Assembler quality
                        if rolled == Quality.LEGENDARY:
                            legendary_this_iteration += 1
                        else:
                            current_items[rolled] += 1

            total_legendary += legendary_this_iteration

        # Save iteration state
        iteration_state = {q.name: current_items[q] for q in Quality if q != Quality.LEGENDARY}
        iteration_state["LEGENDARY"] = legendary_this_iteration
        history.append({
            "iteration": iteration,
            "items": iteration_state
        })

        # Break if no active non-legendary items are left
        if sum(current_items.values()) == 0:
            break

    return {
        "item_id": item_id,
        "is_raw": is_raw,
        "total_legendary": total_legendary,
        "history": history
    }
