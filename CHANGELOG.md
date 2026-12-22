# Changelog

## UFC Controller Icons Mod v1.1.2

- **Replace existing icon mods (UFC 5/6):** Enable **Replace existing modifications** and confirm to replace compatible icons even when a verified stock backup is missing. The installer saves the affected ranges first. **Restore Previous Icons** returns to that saved state, including the previous mod.
- **Matching controller presets:** Expanded Xbox and PlayStation menu/move presets, including fully colored Kenney buttons.
- **16 keyboard colors:** Choose text or icon keycaps independently for menus and moves, including Mint and Pink.
- **Installer fixes:** Corrected keyboard selectors, preserved selected presets in the installation worker, and retained replacement confirmation through the close-and-restart flow.
- **Backup and recovery checks:** Existing stock backups remain supported. Unsupported layouts, incompatible source assets and corrupt backups still stop before archive writes.

Download **UFC_Controller_Icons_Mod.exe**, select your game folder, choose the menu/move presets and install. The replacement option is off by default. Keep the local backup ZIP and state JSON for Restore.

Validation: 47 tests passed; 15 private game-fixture tests skipped. Additional archive tests cover rollback, interrupted-install recovery and exact previous-state restoration.

Shared sources built from [Parsectagon overlay d268379](https://github.com/thyaguster/ufc6-parsectagon-overlay/commit/d268379).
