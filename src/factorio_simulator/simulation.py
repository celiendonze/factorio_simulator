from enum import Enum
from typing import Callable, Optional
from numpy import random


class Quality(Enum):
    NORMAL = 0
    UNCOMMON = 1
    RARE = 2
    EPIC = 3
    LEGENDARY = 4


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
    """Simulates crafting an item from ingredients of a given quality.

    The crafted item's quality starts at the ingredients' quality and may upgrade
    based on the base quality chance.

    Args:
        ingredient_quality (Quality): The quality of the input ingredients.
        base_chance (float): The base quality upgrade chance of the craft machine.
        matrix (list[list[float]] | None): Optional precomputed transition matrix.

    Returns:
        Quality: The crafted item's quality.
    """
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
    """Simulates recycling a single item.

    Each input ingredient unit required for the item's recipe has an independent
    chance (default 25%) of being returned. For each successfully returned unit,
    its quality is rolled based on the input item's quality and the recycler's quality chance.

    Args:
        item_quality (Quality): Quality of the item being recycled.
        ingredient_count (int): Total number of ingredient units in the recipe.
        base_chance (float): The base quality upgrade chance of the recycler.
        yield_chance (float): The recycling yield rate (default 0.25).
        matrix (list[list[float]] | None): Optional precomputed transition matrix.
        deterministic_yield (bool): If True, yields exactly ingredient_count * yield_chance items.

    Returns:
        list[Quality]: The list of qualities of the returned ingredient units.
    """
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
    """Run a complete recycling and crafting loop simulation.

    Iterates crafting and recycling until no more items can be built.
    Returns the total number of Legendary items obtained.

    Args:
        num_items (int): Initial items to build.
        start_quality (Quality): Starting quality of items.
        base_chance (float): Base quality upgrade chance.
        ingredient_count (int): Ingredients required to craft one item.
        yield_chance (float): Recycler yield rate.
        deterministic_yield (bool): Use exact/deterministic recycling yields.
        on_iteration (Callable[[int, list[Quality]], None] | None): Callback for progress.

    Returns:
        int: Total number of Legendary items produced.
    """
    matrix = get_quality_chances(base_chance)

    # Initial build from normal inputs (assumes we have infinite start ingredients of start_quality)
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

        # Recycle non-legendary items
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

        # Merge with leftover ingredients from previous iteration
        all_ingredients = recycled_ingredients + old_recycled_ingredients

        # Group ingredients by quality to craft new items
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
