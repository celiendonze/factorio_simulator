from __future__ import annotations

import os
from flask import Flask, jsonify, render_template, request, send_from_directory
from factorio_simulator import (
    load_simulation_data,
    get_recyclable_items,
    run_item_simulation,
)

app = Flask(
    __name__,
    static_folder="static",
    static_url_path="/static",
)

# Load data at startup
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
try:
    recipes_data, items_data = load_simulation_data(DATA_DIR)
    recyclable_items = get_recyclable_items(recipes_data, items_data)
except Exception as e:
    import sys
    print(f"Error loading simulation data: {e}", file=sys.stderr)
    recipes_data, items_data = {}, {}
    recyclable_items = []


@app.get("/")
def root():
    return render_template("index.html")


@app.get("/favicon.ico")
def favicon():
    return send_from_directory(
        os.path.join(app.root_path, "static"),
        "favicon.png",
        mimetype="image/png",
    )


@app.get("/api/ping")
def ping():
    return jsonify({"pong": True})


@app.get("/api/items")
def get_items():
    return jsonify(recyclable_items)


@app.post("/api/simulate")
def simulate():
    params = request.get_json() or {}
    item_id = params.get("item_id")
    num_items = params.get("num_items", 10000)
    base_chance = params.get("base_chance", 0.248)
    recycler_chance = params.get("recycler_chance") # Can be float or None
    productivity_bonus = params.get("productivity_bonus", 0.0)
    yield_chance = params.get("yield_chance", 0.25)
    deterministic_yield = params.get("deterministic_yield", True)

    if not item_id:
        return jsonify({"error": "item_id is required"}), 400

    try:
        # Convert values appropriately
        parsed_recycler_chance = float(recycler_chance) if recycler_chance is not None else None
        
        results = run_item_simulation(
            item_id=item_id,
            recipes_data=recipes_data,
            items_data=items_data,
            num_items=int(num_items),
            base_chance=float(base_chance),
            recycler_chance=parsed_recycler_chance,
            productivity_bonus=float(productivity_bonus),
            yield_chance=float(yield_chance),
            deterministic_yield=bool(deterministic_yield),
        )
        return jsonify(results)
    except Exception as e:
        app.logger.exception("Simulation error")
        return jsonify({"error": str(e)}), 500


@app.errorhandler(404)
def not_found(_):
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(500)
def server_error(e):
    app.logger.exception("Unhandled error: %s", e)
    return jsonify({"error": "Internal server error"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
