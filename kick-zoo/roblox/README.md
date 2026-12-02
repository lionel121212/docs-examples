# Kick Zoo for Roblox

Time the power meter, press **KICK!** and your avatar kicks the ball down a
long field. Wherever it lands, an animal pops up, catches it and joins your
zoo, earning you money every second. Upgrade your kick to reach new zones
with rarer animals.

- 5 zones: Meadow, Desert, Snow, Lava, Cosmic (0-815 m)
- 10 animals with odds from 1 in 2 to 1 in 150
- Upgrades: Kick Power, Luck, Control
- Multiplayer: everyone sees each other's kicks and animals
- Progress is saved with DataStores (money, upgrades, zoo, best distance)
- Leaderboard: Money and Best distance

## Open it in Roblox Studio

1. Download `KickZoo.rbxlx`.
2. Open it in **Roblox Studio** (on a computer): File > Open from File.
3. Press **Play** to test.
4. To put it on Roblox: File > Publish to Roblox, then in **Game Settings > Security**
   turn on **Enable Studio Access to API Services** (needed for saving progress).
5. Avatar type should be **R15** (Game Settings > Avatar). This is the default for new games.

Controls: the **KICK!** button (or **E** / **F** on keyboard, **X** on a gamepad).
You kick from the start area; walk back there if you wander off.

## Made in Blender

All models and animations come from Blender:

- `../blender/build_assets.py` builds the animals, props and their animations
  (Idle, Happy, Eat).
- `../blender/export_roblox.py` exports them for Roblox:
  - `src/shared/ModelData.lua`: every animal and prop as Parts, plus every animation clip
  - `src/shared/AnimData.lua`: the avatar **Kick** and **Cheer** animations (made on an
    R15 rig in Blender, played on your avatar's joints) and the ball **Spin**

The avatar animations are applied to the Motor6D joints in code, so you don't need to
upload any animation to Roblox.

## Rebuild

```bash
python blender/export_roblox.py      # with Blender's bpy module (or: blender -b -P ...)
python3 roblox/build_place.py        # -> roblox/KickZoo.rbxlx
lua5.1 roblox/tests/test_data.lua    # data and balance checks (run from roblox/)
```

Rojo users can use `default.project.json` instead of `build_place.py`.

## Code

| Script | Where | What it does |
|---|---|---|
| `KickZooServer` | ServerScriptService | builds the field, money, upgrades, rolls animals, saves |
| `KickZooClient` | StarterPlayerScripts | UI, power meter, ball flight, camera, animals, zoo pen |
| `Config` | ReplicatedStorage.KickZoo | zones, animals, upgrade prices |
| `BlockRig` | ReplicatedStorage.KickZoo | builds Blender models from Parts and plays their clips |
| `AvatarAnim` | ReplicatedStorage.KickZoo | plays the Blender Kick/Cheer on R15 avatars |
