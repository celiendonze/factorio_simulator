#!/usr/bin/env python3
"""Explore Factorio data files without loading them entirely into memory."""

import json
import os
from collections import Counter

DATA_DIR = "data"

def explore_raw_dump(path):
    """Extract top-level keys from the raw dump using streaming."""
    print("=" * 60)
    print(f"Exploring: {path}")
    print(f"Size: {os.path.getsize(path) / 1024 / 1024:.1f} MB")
    print("=" * 60)

    top_keys = []
    key_sizes = {}

    with open(path, "r", encoding="utf-8") as f:
        content = f.read().lstrip().lstrip("{").lstrip()

    # Parse top-level keys and estimate their value sizes
    decoder = json.JSONDecoder()
    pos = 0
    length = len(content)

    while pos < length and content[pos] == '"':
        # Read key
        end = content.index('"', pos + 1)
        key = content[pos + 1:end]
        top_keys.append(key)

        # Skip to colon
        value_start = content.index(":", end) + 1
        while value_start < length and content[value_start] in " \t\n\r":
            value_start += 1

        # Skip the value by tracking depth
        if content[value_start] == '"':
            # String
            i = value_start + 1
            while i < length:
                if content[i] == '\\' and i + 1 < length:
                    i += 2
                elif content[i] == '"':
                    break
                else:
                    i += 1
            key_sizes[key] = i - value_start
            pos = i + 1
        elif content[value_start] in "{}[]":
            # Object or array
            depth = 1
            open_ch = content[value_start]
            close_ch = "}" if open_ch == "{" else "]"
            i = value_start + 1
            in_str = False
            while i < length and depth > 0:
                if content[i] == '\\' and in_str and i + 1 < length:
                    i += 2
                    continue
                if content[i] == '"':
                    in_str = not in_str
                elif not in_str:
                    if content[i] == open_ch:
                        depth += 1
                    elif content[i] == close_ch:
                        depth -= 1
                i += 1
            key_sizes[key] = i - value_start
            pos = i
        else:
            # Number, bool, null
            i = value_start
            while i < length and content[i] not in ",}\n":
                i += 1
            key_sizes[key] = i - value_start
            pos = i

        # Skip whitespace and comma
        while pos < length and content[pos] in " \t\n\r,":
            pos += 1

    print(f"\nTop-level keys found: {len(top_keys)}")
    print(f"\n{'Key':<30} {'Est. Size':>12}")
    print("-" * 45)
    for key, size in sorted(key_sizes.items(), key=lambda x: -x[1]):
        if size > 1_000_000:
            size_str = f"{size / 1_000_000:.1f} MB"
        elif size > 1_000:
            size_str = f"{size / 1_000:.0f} KB"
        else:
            size_str = f"{size} B"
        print(f"  {key:<28} {size_str:>12}")

    return top_keys, key_sizes


def explore_items(path):
    """Explore items.json (fits in memory)."""
    print("\n" + "=" * 60)
    print(f"Exploring: {path}")
    print(f"Size: {os.path.getsize(path) / 1024:.0f} KB")
    print("=" * 60)

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    print(f"\nType: {type(data).__name__}, Count: {len(data)}")

    if isinstance(data, dict):
        # Analyze types
        type_counter = Counter()
        for val in data.values():
            if isinstance(val, dict) and "type" in val:
                type_counter[val["type"]] += 1

        print(f"\nItem types distribution:")
        for t, count in type_counter.most_common(20):
            print(f"  {t:<30} {count:>5}")

        # Show sample item
        real_items = {k: v for k, v in data.items() if not k.startswith("parameter-") and not k.endswith("-unknown")}
        if real_items:
            sample_key = list(real_items.keys())[0]
            sample = real_items[sample_key]
            print(f"\nSample item ('{sample_key}'):")
            print(json.dumps(sample, indent=2))

        # Analyze fields
        all_fields = Counter()
        for val in list(data.values())[:50]:
            if isinstance(val, dict):
                all_fields.update(val.keys())
        print(f"\nCommon fields (from first 50 items):")
        for field, count in all_fields.most_common():
            print(f"  {field:<30} {count:>5}/50")


def explore_recipes(path):
    """Explore recipes.json (fits in memory)."""
    print("\n" + "=" * 60)
    print(f"Exploring: {path}")
    print(f"Size: {os.path.getsize(path) / 1024:.0f} KB")
    print("=" * 60)

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    print(f"\nType: {type(data).__name__}, Count: {len(data)}")

    if isinstance(data, dict):
        # Analyze types
        type_counter = Counter()
        has_ingredients = 0
        has_results = 0
        max_ingredients = 0
        max_results = 0

        for val in data.values():
            if isinstance(val, dict):
                if "type" in val:
                    type_counter[val["type"]] += 1
                if "ingredients" in val:
                    has_ingredients += 1
                    ings = val["ingredients"]
                    if isinstance(ings, list):
                        max_ingredients = max(max_ingredients, len(ings))
                if "results" in val:
                    has_results += 1
                    res = val["results"]
                    if isinstance(res, list):
                        max_results = max(max_results, len(res))

        print(f"\nRecipe types distribution:")
        for t, count in type_counter.most_common(20):
            print(f"  {t:<30} {count:>5}")

        print(f"\nHas 'ingredients': {has_ingredients}")
        print(f"Has 'results': {has_results}")
        print(f"Max ingredients count: {max_ingredients}")
        print(f"Max results count: {max_results}")

        # Show sample recipe
        real = {k: v for k, v in data.items() if not k.startswith("parameter-") and not k.endswith("-unknown")}
        if real:
            sample_key = list(real.keys())[0]
            sample = real[sample_key]
            print(f"\nSample recipe ('{sample_key}'):")
            print(json.dumps(sample, indent=2))

        # Analyze fields
        all_fields = Counter()
        for val in list(data.values())[:50]:
            if isinstance(val, dict):
                all_fields.update(val.keys())
        print(f"\nCommon fields (from first 50 recipes):")
        for field, count in all_fields.most_common():
            print(f"  {field:<30} {count:>5}/50")


def list_recycling_recipes(path):
    """List all recycling recipes with ingredients and results."""
    print("\n" + "=" * 60)
    print("Recycling Recipes")
    print("=" * 60)

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    recycle = []
    for k, v in data.items():
        if isinstance(v, dict) and v.get("category") == "recycling":
            recycle.append((k, v))

    print(f"\nTotal recycling recipes: {len(recycle)}")
    print()
    for name, recipe in sorted(recycle, key=lambda x: x[0]):
        ings = recipe.get("ingredients", [])
        results = recipe.get("results", [])
        energy = recipe.get("energy_required", "?")

        ing_str = " + ".join(
            f"{item.get('amount', 1)} {item.get('name', '?')}" for item in ings
        )
        res_str = " + ".join(
            f"{item.get('amount', 1)} {item.get('name', '?')}"
            for item in results
        )

        print(f"  {ing_str} ->[{energy}s] {res_str}")
        print(f"    ({name})")


if __name__ == "__main__":
    list_recycling_recipes(os.path.join(DATA_DIR, "recipes.json"))
