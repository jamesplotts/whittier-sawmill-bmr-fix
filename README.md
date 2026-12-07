# East Whittier Sawmill + BMR Yard Fix

Source: https://github.com/jamesplotts/whittier-sawmill-bmr-fix
Download: https://github.com/jamesplotts/whittier-sawmill-bmr-fix/releases
Mod Catalog: https://jamesplotts.github.io/railroader-mods/#mod=whittier-sawmill-bmr-fix

A lightweight compatibility and bugfix data mod for Railroader 0.6 (Maintenance of Way) that fixes the track alignment mismatch and waypoint errors between [BMR East Whittier Yard (MoW)](https://www.nexusmods.com/railroader/mods/1955) `0.2.16` and [Chilly's East Whittier Sawmill](https://www.nexusmods.com/railroader/mods/1967) `1.1.5`.

## What it fixes

1. **Sawmill bypass junction (`Nsc50mlco` / `N3dmxkn5p`):** BMR `0.2.16` shifted the yard track (`Nsc50mlco` and `Nsc50yge3`) ~4.1 m north-northeast into Chilly's hardcoded bypass node `N3dmxkn5p`. Both legs left the switch within `< 1°` of each other, so the inner rails never crossed to form a frog and caused track overlap and waypoint routing failures. This patch moves `N3dmxkn5p` to `[13030.2718, 563.602, 4443.1601]` at level heading `309.7331°`, restoring a clean monotonic turnout (`R ≈ 211 m`, frog at `23.2 m`, `0.00 cm` vertical delta) and smooth continuation (`R ≈ 1119 m`) into `N3dmxtc65` with `> 5 m` track-center clearance from the yard lead.
2. **Yard ladder switch rotation (`Nsc506r0l`):** BMR `0.2.16` moved `Nsc506r0l` and updated its yaw to `303.6649°`, which Chilly `1.1.5` overwrote with stale `298.7913°`. Restores `303.6649°`, removing the kink on the yard lead (`Ssc504673` improves from `R = 54.7 m` to `132.5 m`).
3. **Duplicate Pulpwood Yard segment (`S3dmxdy9e`):** Chilly's map defines two segments (`S3dmxdy9e` and `S3dmxoqvm`) between the exact same two nodes (`N3dmxn2t0` ↔ `N3dmx2rhy`), turning `N3dmxn2t0` into a broken degree-4 node and `N3dmx2rhy` into a frogless switch. Deletes `S3dmxdy9e` (keeping `S3dmxoqvm`), restoring a clean degree-3 switch at `N3dmxn2t0` (frog at `14.2 m`).
4. **Orphan nodes:** Removes Chilly's two 0-segment orphan nodes (`N3dmxsfhi` and `Nsc50l94t`).

## Requirements

- Railroader `0.6.0+`
- [BMR East Whittier Yard (MoW)](https://www.nexusmods.com/railroader/mods/1955) `==0.2.16`
- [Chilly's East Whittier Sawmill](https://www.nexusmods.com/railroader/mods/1967) `==1.1.5`

Version pins are strict on purpose: if either BMR or Chilly releases an update that addresses these issues, Railroader will flag the mismatch instead of silently applying stale coordinate overrides.

## Install

1. Unzip into `Documents\Railroader\Mods\` so you have `Mods\WhittierSawmillBmrFix\` containing `Info.json`, `Data/`, and `Scripts/`.
2. Open **Mods** on the main menu and enable **East Whittier Sawmill + BMR Yard Fix**. It's a data mod, so it doesn't need "Allow Unsafe DLL Mods".

**Existing saves:** No BMR yard tracks are moved, so yard cars aren't disturbed. Move any cars or engines off the eastern end of Chilly's sawmill bypass (`S3dmxv9zk` / `S3dmx434x`) before loading for the first time.

## How it works

`Info.json` loads this mod after both `bmr/east-whittier-yard` and `chilly/east-whitter-sawmill`, and `Scripts/Data.rl` merges `Data/Map.json` over the combined track graph. `tools/verify.py` audits every switch frog, node degree, curve radius, and track clearance across the Whittier area against the installed base map and both dependency mods.
