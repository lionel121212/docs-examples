# Kick Zoo ⚽🐾

> **Roblox version:** see [`roblox/`](roblox/README.md). Open `roblox/KickZoo.rbxlx` in Roblox Studio.
> The rest of this page describes the browser (three.js) version.

A 3D browser game: time the power meter, kick the ball as far as you can, and
whatever animal catches it joins your zoo and earns you money every second.
Spend the money on upgrades to kick further, into new zones with rarer animals.

- **Zones:** Meadow (0–80 m), Desert (80–200 m), Snow (200–360 m), Lava (360–560 m), Cosmic (560 m+)
- **Animals (10):** chick, bunny, piglet, turtle, fox, penguin, polar bear, lion, dragon, unicorn, each with its own odds ("1:N")
- **Upgrades:** kick power (range), luck (better odds for rare animals), control (slower meter)
- Hitting the top of the meter is a "perfect" kick: +15% distance

## Blender

Every model and every animation was built in Blender by
[`blender/build_assets.py`](blender/build_assets.py) and exported to `assets/*.glb`:

| File | Animations |
|---|---|
| `player.glb` | Idle, Run, Kick (ball contact on frame 12), Cheer |
| `ball.glb` | Spin |
| `animals/*.glb` | Idle, Happy (jump + spin), Eat |
| `props.glb` | trees, cacti, pines, rocks, crystals, StarSpin |

Rebuild the assets:

```bash
blender --background --python blender/build_assets.py
# or: pip install bpy && python blender/build_assets.py
```

## Running

The game is static files (three.js is in `vendor/`). Serve the folder and open `index.html`:

```bash
python3 -m http.server 8000   # then open http://localhost:8000
```

Controls: tap **בעט!** (or the screen, or Space) to kick. Progress is saved in the browser.
