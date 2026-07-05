import json
from pathlib import Path

from loguru import logger

data_path = Path(__file__).parent.parent / "data" / "data-raw-dump.json"


def load_data() -> dict:
    with open(data_path, "r", encoding="utf-8") as file:
        data = json.load(file)
    return data


if __name__ == "__main__":
    data = load_data()
    logger.info(f"Loaded {len(data)} records from the data file.")
    logger.info("available keys: " + ", ".join(data.keys()))
    logger.info(data["recipe"]["iron-gear-wheel"])
    logger.info(data["item"]["iron-gear-wheel"])
    with open(data_path.parent / "items.json", "w", encoding="utf-8") as file:
        json.dump(data["item"], file, indent=2)
    with open(data_path.parent / "recipes.json", "w", encoding="utf-8") as file:
        json.dump(data["recipe"], file, indent=2)
    logger.info("Wrote items.json and recipes.json")
