from factorio_simulator import (
    Quality,
    get_quality_chances,
    roll_quality,
    simulate_recycle_item,
)


def build_item(quality: Quality, matrix: list[list[float]]) -> Quality:
    return roll_quality(quality, matrix)


def build_items(
    num_items: int, start_rarity: Quality, matrix: list[list[float]]
) -> list[Quality]:
    return [roll_quality(start_rarity, matrix) for _ in range(num_items)]


def build_items_from_ingredients(
    ingredients: list[Quality], matrix: list[list[float]]
) -> tuple[list[Quality], list[Quality]]:
    items_built = []
    remainder_ingredients = []
    for r in Quality:
        d, remainder = divmod(ingredients.count(r), 4)
        for _ in range(d):  # 4 ingredients make a new item
            new_item = roll_quality(r, matrix)
            items_built.append(new_item)
        for _ in range(remainder):  # leftover ingredients to build later
            remainder_ingredients.append(r)
    return items_built, remainder_ingredients


def print_rarity_distribution(items: list[Quality], title: str) -> None:
    counts = {r: items.count(r) for r in Quality}
    print(title)
    for r in Quality:
        print(f"{r.name}: {counts[r]} ({counts[r] / len(items):.2%})")


if __name__ == "__main__":
    NUM_ITEMS = 10_000
    START_RARITY = Quality.NORMAL
    BASE_CHANCE = 0.248
    final_legendary_items_count = 0

    matrix = get_quality_chances(BASE_CHANCE)

    items_built = build_items(
        num_items=NUM_ITEMS,
        start_rarity=START_RARITY,
        matrix=matrix,
    )

    print_rarity_distribution(
        items=items_built,
        title="First built items rarities:",
    )

    # Recycle loop (until all items are legendary)
    old_recycled_ingredients = []
    i = 0
    while True:
        i += 1
        print(f"\n--- Recycling loop iteration {i} ---")
        non_legendary_items_built = [
            item for item in items_built if item != Quality.LEGENDARY
        ]
        final_legendary_items_count += items_built.count(Quality.LEGENDARY)

        # Recycle non-legendary items to extract ingredients
        recycled_ingredients = []
        for item in non_legendary_items_built:
            recycled_ingredients.extend(
                simulate_recycle_item(
                    item,
                    ingredient_count=4,
                    base_chance=BASE_CHANCE,
                    yield_chance=0.25,
                    matrix=matrix,
                    deterministic_yield=True,  # Match original simple_loop behavior
                )
            )

        recycled_ingredients += old_recycled_ingredients
        new_items, remainder_ingredients = build_items_from_ingredients(
            ingredients=recycled_ingredients,
            matrix=matrix,
        )
        if not new_items:
            print("No new items could be built from recycled ingredients. Stopping.")
            break
        print_rarity_distribution(
            items=new_items,
            title="New items built from recycled ingredients rarities:",
        )
        old_recycled_ingredients = remainder_ingredients.copy()
        items_built = new_items.copy()

    print(
        f"Final legendary items obtained: {final_legendary_items_count} from {NUM_ITEMS} initial items."
    )
