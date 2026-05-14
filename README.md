# Zombie Survival Platformer (2D)

A 2D endless-round zombie survival platformer built with **Python + Pygame**.

## Features
- Endless waves with scaling zombie speed/health.
- Player movement + jump physics.
- Shooting combat and score/scrap rewards.
- Pause menu with upgrades (`P` to open, `X` key or on-screen `X` button to close).
- Upgrade types: **weapon damage**, **move speed**, **max health**, **fire rate**.
- Sprite-sheet pipeline that attempts to remove non-transparent flat backgrounds.

## Controls
- `A / D` or arrow keys: move
- `W / SPACE / UP`: jump
- `F` or left mouse: shoot
- `P`: pause / open upgrade menu
- `X`: close pause menu
- In pause menu use `1`,`2`,`3`,`4` to buy upgrades if you have enough scrap.

## Asset setup
Create an `assets/` folder and copy the images you attached into these names:

- `assets/background.png` (your level background)
- `assets/player_sheet.png` (hero sheet)
- `assets/zombie_sheet.png` (zombie sheet)
- `assets/weapon_sheet.png` (optional visual use later)

> The game auto-falls back to procedural placeholders if files are missing, so it still runs.

## Install & run
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python game.py
```
