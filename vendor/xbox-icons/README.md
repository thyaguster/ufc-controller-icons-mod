# Vendored UFC 6 input icons patcher

Source: https://github.com/thyaguster/ufc6-xbox-icons (v1.1.0), MIT licensed.

The core, Xbox and keyboard profiles, keyboard artwork generator, mapping editor, tests, and runtime notices are retained. The standalone installer exposes matching menu/move presets for Xbox and PlayStation (including Kenney color), plus keyboard Kenney, letter, mint, and pink keycaps. The overlay's controller/restart wrapper lives in `src/game_icons_helper.py`. It saves edited mappings beside the installed helper and imports nearby PORTHEON bindings when no edited map exists. All replacement bytes are generated from the user's game; no game assets or backups belong in this directory or a release.

The controller icons installer offers **Replace existing modifications (UFC 5/6)**, off by default. Enable it and confirm when another icon mod is installed without a verified stock backup. The game version, source assets, archive allocations and Flash structure must still be compatible. Before writing, the installer saves the exact affected ranges in a checked previous-state backup. **Restore Previous Icons** returns those ranges to their pre-install state, including the previous mod; it does not reconstruct missing stock assets. Keep the backup ZIP and state JSON beside the game. Existing stock backups are never replaced.
