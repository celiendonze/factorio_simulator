# Factorio Recycling & Quality Simulator

An interactive web application and simulation library designed to model, test, and optimize recycling loops and quality mechanics in **Factorio 2.0 (Space Age)**. 

Players can configure assembler types, module setups, and recycling variables to find the most efficient path to obtaining **Legendary** tier items.

![Factorio Simulator Dashboard](app/static/ui_screenshot.png)

---

## Features

### 1. Universal Item Catalog (279 Playable Items)
- Scans `recipes.json` and `items.json` directly from the game's actual dataset.
- Filters out non-playable debug tools, infinity chests, parameter items, and planning guides.
- Categorizes items into official game tabs: **Logistics, Production, Intermediate Products, Combat, Space, and Other**.
- Automatically pulls item icons from the official Factorio Wiki with clean text-initial fallbacks if the CDN is unavailable.

![Item Catalog & Search](app/static/screenshot_items.png)

### 2. Machine & Module Configurations
- **Machine Presets**: Configures slots and base productivity for Assembling Machine 2/3, Foundry, Electromagnetic Plant, Cryogenic Plant, Oil Refinery, Centrifuge, etc.
- **Assembler Module Slots**: Populated with **Quality 3 (Legendary)** modules by default. Supports choosing Quality (Q1/Q2/Q3) or Productivity (P1/P2/P3) modules of all tiers.
- **Recycler Module Slots**: 4 slots supporting Quality modules (Productivity is disabled, matching game rules).
- **Dynamic Stats**: Calculates Crafting Quality Chance (%), Recycler Quality Chance (%), and Crafting Productivity Bonus (%) in real-time as modules are swapped.

![Simulation Parameters Setup](app/static/screenshot_config.png)

### 3. Loop Simulation Mechanics
- **Dual Upgrade Matrices**: Tracks independent quality chances for crafting and recycling.
- **Productivity Accumulator**: Models the game's fractional productivity bar. Every time the bar fills, a free roll is made (running quality upgrade chance using the assembler's modules).
- **Yield Modes**:
  - **Stochastic (Binomial)**: Standard binomial distribution modeling single-item rolls (best for low batches or realistic variance).
  - **Deterministic**: Multiplies counts directly by yields, returning expected average values.
- **Capped Boundaries**:
  - **Recycler Yield**: Hardcoded to exactly **25%** (0.25), following standard base-game recycler yields.
  - **Productivity Capping**: Capped at **+300%** (3.0). Since recycling yields 25%, any productivity yield factor $\ge 300\%$ would equal or exceed 100% net loop returns, creating infinite items from nothing. Capping prevents loops from hanging the server.

![Simulation Results Output](app/static/screenshot_results.png)

---

## How to Run

### Setup Requirements
Make sure you have `uv` installed. You can install all dependencies into the virtual environment using:

```bash
uv sync
```

### 1. Start the Flask Web Server
To launch the server locally in debug mode on port 5000:

```bash
uv run python app/main.py
```

Then, open your web browser and navigate to:
```
http://127.0.0.1:5000
```

### 2. Run the Simulation Loop CLI
If you want to run a quick test simulation loop directly from the command line:

```bash
uv run python scripts/simple_loop.py
```

### 3. Run the Unit Tests
All simulation algorithms and loaders are fully covered by a `pytest` test suite:

```bash
uv run pytest
```
