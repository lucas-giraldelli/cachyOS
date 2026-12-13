# Path of Exile 2

**Steam AppID**: 2694490  
**Proton**: Proton - Experimental

## Launch options

```
PROTON_USE_XALIA=0 __GL_SHADER_DISK_CACHE_SIZE=12000000000 __GL_SHADER_DISK_CACHE_SKIP_CLEANUP=1 game-performance %command% --nologo --waitforpreload
```

- `PROTON_USE_XALIA=0`: turns off xalia, Proton's controller UI helper. It took ~10% of a
  core while the game ran, and the game is played on keyboard and mouse.
- `__GL_SHADER_DISK_CACHE_SIZE` / `__GL_SHADER_DISK_CACHE_SKIP_CLEANUP`: raise NVIDIA's shader
  cache from the 1 GB default and stop the driver from pruning it. With these the in-game
  stutter spikes went away (2026-12-12).
- `game-performance`: CachyOS wrapper that switches to the performance power profile while
  the game runs.
- `--nologo` skips the intro videos; `--waitforpreload` finishes loading assets before the
  login screen instead of hitching in game.
- MangoHud is not used: spikes are watched with the game's own performance overlay.

## Keybinds (left-handed, IJKL)

Same setup as [Deadlock](deadlock.md#keybinds-left-handed-ijkl): mouse in the left hand,
keyboard in the right, so movement is on **IJKL**. Input mode is WASD (`user_input_mode=wasd`).

### Where the binds live

PoE2 keeps keybinds **only on disk**, not in the account or Steam Cloud. A fresh Proton prefix
starts with the defaults (this happened on the 1.0 launch, 2026-12-11).

| File | What |
|------|------|
| `~/.local/share/Steam/steamapps/compatdata/2694490/pfx/drive_c/users/steamuser/Documents/My Games/Path of Exile 2/poe2_production_Config.ini` | Live config. `[WASD_ACTION_KEYS]` is the one in use. |
| [`poe2/keys.ini`](poe2/keys.ini) | Saved copy of `[ACTION_KEYS]` and `[WASD_ACTION_KEYS]`. |
| [`poe2/restore-keys.py`](poe2/restore-keys.py) | Writes `keys.ini` back into the live config. |
| `.../Path of Exile 2/BuildPlanner/*.build` | Build Planner files (open the passive tree, blue icon top-left). |

The game rewrites its config on exit, so edit or restore it **with the game closed**:

```bash
python3 ~/projects/cachyOS/MD/games/poe2/restore-keys.py
```

It only overwrites keys present in both files and keeps a `.ini.bak` next to the config.

Values are Windows virtual-key codes; an optional second number is a modifier
(`2` = CTRL; `3` is unconfirmed).

### Other options a fresh prefix resets

Not keybinds, but they live in the same config and go back to defaults with it:

| Option (Options menu) | Config key | Want |
|---|---|---|
| UI → Output Dialogue To Chat | `output_all_dialogue_to_chat` | `true`: your character's and NPCs' lines also go to the Local chat |
| UI → Subtitles | `enable_subtitles` | `true` |
| Game → Hide Filtered Ground Items | `hide_all_filtered_ground_items` | `true`; turn off to see items the loot filter hides while holding ALT |
| Game → Item Filter | (online filter) | `Acts`, synced from FilterBlade to the PoE account |

### Current layout (WASD mode)

| Action | Key |
|--------|-----|
| Move | I J K L |
| Dodge roll | SPACE |
| Dodge roll (no sprint) | H. Native second dodge key; a Hyprland bind that forwarded H as SPACE made the game miss mouse button releases |
| Skills 1–3 | Left / middle / right mouse |
| Skills 4–8 | A S D Q W |
| Skills 9–13 | CTRL + A S D T F |
| Flasks 1–2 | U O |
| Temporary skills | 6, R |
| Weapon swap | X |
| Portal scroll | V |
| Overlay map | E |
| Inventory / character | ; / . |
| Skills panel | ] |
| Passive tree | [ + modifier 3 |
| Atlas passives | P + modifier 3 |
| Highlight (toggle) | G |
| Challenges / market / expedition | unbound / / / B |
| Skip encounter delay | T |

### Rules

- **Never bind anything to ALT.** See [Deadlock](deadlock.md#rules). The game's own
  defaults already use ALT for advanced item descriptions and pin popups.
- After a big patch, new actions come in unbound or on defaults that may clash with this
  layout; check Options → Input.
