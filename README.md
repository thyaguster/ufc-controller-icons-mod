# Parsectagon — UFC Controller Icons Mod

[![Parsectagon](https://img.shields.io/badge/Parsectagon-parsectagon.cc-e63946)](https://parsectagon.cc)
[![Discord](https://img.shields.io/badge/Discord-Join%20Community-5865F2?logo=discord&logoColor=white)](https://discord.gg/a84pBw2Ff)
[![Latest Release](https://img.shields.io/github/v/release/thyaguster/ufc-controller-icons-mod?color=e63946&label=Download)](https://github.com/thyaguster/ufc-controller-icons-mod/releases/latest)
[![Games](https://img.shields.io/badge/Supported-UFC%202%20%7C%203%20%7C%204%20%7C%205%20%7C%206-2e8b57)](#supported-games)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

A standalone, 100% reversible controller & keyboard button prompt installer for **EA Sports UFC 2, UFC 3, UFC 4, UFC 5, and UFC 6** on PC emulation (**SacredFire** & **Kyty**).

---

## Quick Installation

1. **Download** [`UFC_Controller_Icons_Mod.exe`](https://github.com/thyaguster/ufc-controller-icons-mod/releases/latest) from the Releases page (no Python or extra tools required).
2. **Close** any running UFC game or emulator.
3. **Run `UFC_Controller_Icons_Mod.exe`** and pick your game (`UFC 2`, `UFC 3`, `UFC 4`, `UFC 5`, or `UFC 6` — or click **Browse Folder...** to select a custom install path).
   - *Tip:* Check **Apply to all detected UFC games** to patch all of your installed UFC games in one click.
4. **Choose your `MENUS` and `MOVES` presets** on the **Xbox**, **PlayStation**, **Switch (Kenney)**, or **Keyboard (Kenney)** card and preview them live.
   - For **Keyboard**, expand **Customize Keyboard Mapping (Optional)** to rebind any key — bindings save automatically to `bbport.ini` (SacredFire) and `UFC6.ini` (Kyty).
5. **Click Install** and launch the game!
   - **Replacing another icon mod in UFC 5/6?** Enable **Replace existing modifications** and confirm. The installer backs up the current icons before replacing compatible modifications.
   - **To revert anytime:** Select **PlayStation** (`Stock` / `Stock`) and click **Restore PlayStation** (or **Restore Previous Icons**) — the saved icons are restored bit-for-bit. If you enabled replacement, this returns to the previous mod state rather than missing stock files.

---

## Screenshots

### Main Window & Live Preview (Default Presets — UFC 6)
![Parsectagon UFC Controller Icons Mod](docs/app-main.png)

### Mix-and-Match Presets (Colored Xbox, Classic PS4 & Switch Outline)
![Mix-and-Match Presets](docs/app-presets.png)

### Keyboard Mapping Drawer & Kenney Presets (SacredFire & Kyty)
![Keyboard Mapping Drawer](docs/app-keymap.png)

### All Bundled Icon Sets (`All Icons` Gallery — Expandable)
![All Available Button Icons](docs/all-icons.png)

### In-Game Examples (UFC 3 & UFC 4 — KLPS Xbox Icons)
| UFC 3 | UFC 4 |
| :---: | :---: |
| ![UFC 3 In-Game Controls](docs/ingame-ufc3.jpg) | ![UFC 4 In-Game Controls](docs/ingame-ufc4.jpg) |

---

## Supported Games

| Game | Title ID | Emulator | Icon Targets Patched |
| :--- | :--- | :--- | :--- |
| **UFC 2** | `CUSA01968` | SacredFire | `inxp_ui_40.big` (`chunkzip` BC7 GNFs, 144 textures) |
| **UFC 3** | `CUSA06534` | SacredFire | `tin.swf` & `samplefedata.swf` + `inxp_ui_40.big` BC7 GNFs |
| **UFC 4** | `CUSA14209` | SacredFire | `buttonart.swf` + `inxp_ui_40.big` BC7 GNFs |
| **UFC 5** | `PPSA03541` | Kyty | Frostbite CAS BC3 textures + Flash UI libraries (`869` verified ranges) |
| **UFC 6** | `PPSA23566` | Kyty | Frostbite CAS BC3 textures + Flash UI libraries (`696` verified ranges) |

## Features

- **Mix-and-Match `MENUS` & `MOVES` Presets:**
  - **Xbox:** Xbox One-style icons made by KLPS (`White`, `Outline`, `Color` menus × `Ring`, `Disc`, `White` moves) + **Kenney** flat vector Xbox icons.
  - **PlayStation:** `Stock` (restore saved icons), `PS4` (authentic colored EA PS4 buttons for UFC 5 & UFC 6), `Kenney White`, and `Kenney Color`.
  - **Nintendo Switch (Kenney):** Physical Switch layout (`B / A / Y / X`, `L / R / ZL / ZR`, `+ / -`, `Home`) in `Solid` or `Outline`.
  - **Keyboard + Mouse:** Choose **Text** or **Icons** independently for menus and moves, across **16 keycap colors**, including Mint and Pink. Previews update live as you remap keys.
- **Replace Existing Modifications (UFC 5/6):** Optional, off by default. Save the current icon state before replacing compatible mods, with rollback and Restore Previous Icons. Unsupported game layouts, incompatible source assets and corrupt backups still stop before archive writes.
- **100% Reversible & Safe:** Automatic verified backups before any write (`%LOCALAPPDATA%\UFCButtonIconsInstaller` for UFC 2/3/4, `.ufc6-input-icons-backup.zip` for UFC 5/6).

## Building from Source

Requires **Python 3.11+**, **Pillow**, **pywebview**, and **PyInstaller** (uses Windows' built-in Edge WebView2 runtime):

```powershell
pip install pillow pywebview pyinstaller
.\build-webview-installer.ps1
```

The standalone executable is written to `dist\UFC_Controller_Icons_Mod_WebView2.exe`.

## Credits & Licenses

- **KLPS** — Creator of the Xbox One-style button icon packs for UFC 2/3 & UFC 4.
- **Kenney ([kenney.nl](https://kenney.nl))** — Input Prompts v1.5 (Keyboard & Mouse, Xbox Series, PlayStation Series, Nintendo Switch), licensed under **CC0 1.0 Universal**.
- **Barlow Condensed** — SIL Open Font License.
- **Parsectagon / Portheon / SacredFire / Kyty Community** — [Join the Discord](https://discord.gg/a84pBw2Ff).
- All original game assets remain the property of EA Sports. This tool patches only the user's own local game installation with verified backups.
