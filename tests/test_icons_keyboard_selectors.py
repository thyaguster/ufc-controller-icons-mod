import sys
import unittest
import tempfile
import shutil
import subprocess
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "installer"))
sys.path.insert(0, str(ROOT / "vendor" / "xbox-icons"))

import keyboard_art
import ufc_icons_webview as webview


class KeyboardSelectorsTests(unittest.TestCase):
    def test_16_colors_and_pack_id_aliases(self):
        self.assertEqual(len(keyboard_art.KB_COLORS), 16)
        self.assertEqual(keyboard_art.kb_pack_id("text", "white"), "keyboard-pc")
        self.assertEqual(keyboard_art.kb_pack_id("icons", "white"), "keyboard-icons")
        self.assertEqual(keyboard_art.kb_pack_id("text", "coral"), "keyboard-pc-coral")
        self.assertEqual(keyboard_art.kb_pack_id("icons", "crimson"), "keyboard-icons-crimson")

        self.assertEqual(keyboard_art.parse_kb_theme("kenney"), ("icons", "white"))
        self.assertEqual(keyboard_art.parse_kb_theme("letters"), ("text", "white"))
        self.assertEqual(keyboard_art.parse_kb_theme("keyboard-pc"), ("text", "white"))
        self.assertEqual(keyboard_art.parse_kb_theme("keyboard-icons"), ("icons", "white"))
        self.assertEqual(keyboard_art.parse_kb_theme("keyboard-pink"), ("icons", "pink"))
        self.assertEqual(keyboard_art.parse_kb_theme("keyboard-mint"), ("icons", "mint"))
        self.assertEqual(keyboard_art.parse_kb_theme("pink"), ("icons", "pink"))
        self.assertEqual(keyboard_art.parse_kb_theme("mint"), ("icons", "mint"))
        self.assertEqual(keyboard_art.parse_kb_theme("keyboard-pc-lavender"), ("text", "lavender"))
        self.assertEqual(keyboard_art.parse_kb_theme("keyboard-icons-indigo"), ("icons", "indigo"))
        self.assertEqual(keyboard_art.parse_kb_theme("icons:teal"), ("icons", "teal"))
        self.assertEqual(keyboard_art.parse_kb_theme("text:dark"), ("text", "dark"))

    def test_recolor_sprite_cutouts_and_mouse_highlight(self):
        # 5x5 sprite: outer ring alpha=0 (exterior), middle ring white keycap, center (2,2) alpha=0 (cutout)
        img = Image.new("RGBA", (5, 5), (0, 0, 0, 0))
        for y in range(1, 4):
            for x in range(1, 4):
                if (x, y) != (2, 2):
                    img.putpixel((x, y), (255, 255, 255, 255))
        cap_rgb, sym_rgb, _ = keyboard_art.resolve_color("pink")
        out = keyboard_art.recolor_sprite(img, cap_rgb, sym_rgb)
        self.assertEqual(out.getpixel((0, 0))[3], 0)  # exterior stays transparent
        self.assertEqual(out.getpixel((1, 1))[:3], cap_rgb)  # keycap body recolored
        self.assertEqual(out.getpixel((2, 2)), (*sym_rgb, 255))  # interior cutout gets symbol color

        # Mouse red highlight preservation vs coral/crimson override
        mouse = Image.new("RGBA", (3, 3), (0, 0, 0, 0))
        mouse.putpixel((1, 1), (220, 40, 40, 255))
        mouse.putpixel((1, 2), (240, 240, 240, 255))
        _, _, pink_hl = keyboard_art.resolve_color("pink")
        out_pink = keyboard_art.recolor_sprite(mouse, *keyboard_art.resolve_color("pink")[:2], is_mouse=True, mouse_highlight=pink_hl)
        self.assertEqual(out_pink.getpixel((1, 1)), (220, 40, 40, 255))
        coral_cap, coral_sym, coral_hl = keyboard_art.resolve_color("coral")
        out_coral = keyboard_art.recolor_sprite(mouse, coral_cap, coral_sym, is_mouse=True, mouse_highlight=coral_hl)
        self.assertEqual(out_coral.getpixel((1, 1))[:3], (24, 22, 32))

    def test_webview_api_all_colors_and_modes(self):
        api = webview.BridgeAPI()
        for mode in ("text", "icons"):
            for color_id, _, _, _, _ in keyboard_art.KB_COLORS:
                prev = api.preview_keyboard(mode, color_id)
                self.assertEqual(prev["mode"], mode)
                self.assertEqual(prev["color"], color_id)
                self.assertTrue(prev["m"].startswith("data:image/png;base64,"))
                self.assertTrue(prev["v"].startswith("data:image/png;base64,"))

        state = api.set_keyboard_preset("menus", "icons", "coral")
        self.assertEqual(state["presets"]["keyboard"]["menus"], "icons:coral")
        state2 = api.set_keyboard_preset("moves", "text", "mint")
        self.assertEqual(state2["presets"]["keyboard"], {"menus": "icons:coral", "moves": "text:mint"})

        # Legacy set_preset aliases still work
        state_pink = api.set_preset("keyboard", "menus", "pink")
        self.assertEqual(state_pink["presets"]["keyboard"]["menus"], "icons:pink")

    def test_webview_html_contains_custom_dropdown(self):
        html = webview.HTML
        self.assertIn("KB_COLORS", html)
        self.assertIn("kb-color-wrap", html)
        self.assertIn("kb-color-menu", html)
        self.assertIn("kbPreviewCache", html)
        self.assertIn("miniKeySvg", html)


class ReplacementOptionTests(unittest.TestCase):
    def test_worker_forwards_explicit_override_and_preserves_keyboard_presets(self):
        api = webview.BridgeAPI()
        api._game, api._target, api._window = "UFC6", Path("synthetic-game"), None
        api._presets["keyboard"] = {"menus":"icons:coral", "moves":"text:mint"}
        with patch.object(webview, "_find_running_games", return_value=[]), \
             patch.object(webview.core_ui, "save_prefs"), \
             patch.object(webview.core_ui, "apply_game_icons", return_value="done") as apply, \
             patch.object(webview.threading, "Thread", side_effect=lambda target, daemon: SimpleNamespace(start=target)):
            self.assertTrue(api.install("xbox", False)["ok"])
            self.assertIs(apply.call_args.kwargs["replace_existing"], False)
            self.assertTrue(api.install("keyboard", False, replace_existing=True)["ok"])
            self.assertIs(apply.call_args.kwargs["replace_existing"], True)
            self.assertEqual(apply.call_args.kwargs["keyboard_menus_theme"], "icons:coral")
            self.assertEqual(apply.call_args.kwargs["keyboard_moves_theme"], "text:mint")
            self.assertFalse(api._busy)

    @unittest.skipUnless(shutil.which("node"), "Node is required for JavaScript interaction checks")
    def test_confirmation_cancel_and_restart_preserve_override(self):
        start = webview.HTML.index("async function doInstall(")
        end = webview.HTML.index("setInterval(", start)
        functions = webview.HTML[start:end]
        harness = r"""
const assert = require('node:assert/strict');
let _pendingInstall = null, calls = [], accept = false, prompts = 0;
const document = {getElementById: () => ({checked:true})};
function confirm() { prompts++; return accept; }
function setStatus() {}
function showModal() {}
async function closeModal() {}
function api() { return {install:async (...args) => {calls.push(args); return calls.length === 1 ? {needs_restart:true, running:{label:'UFC 6', game:'UFC6'}} : {ok:true};}}; }
""" + functions + r"""
(async () => {
  await doInstall('xbox');
  assert.equal(calls.length, 0);
  accept = true;
  await doInstall('xbox');
  await confirmRestartInstall();
  assert.deepEqual(calls, [['xbox',true,false,true], ['xbox',true,true,true]]);
  assert.equal(prompts, 2);
})().catch(err => {console.error(err); process.exitCode = 1;});
"""
        result = subprocess.run([shutil.which("node"), "-e", harness], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_previous_state_backup_label(self):
        import json
        import zipfile
        api = webview.BridgeAPI()
        with tempfile.TemporaryDirectory() as directory:
            api._game, api._target = "UFC6", Path(directory)
            self.assertFalse(api._backup_status()["ready"])
            with zipfile.ZipFile(api._target / ".ufc6-input-icons-backup.zip", "w") as z:
                z.writestr("manifest.json", json.dumps(dict(schema=2, restore_kind="previous-state")))
            status = api._backup_status()
            self.assertTrue(status["previous_state"])
            self.assertEqual(status["label"], "Backup: Previous state")


if __name__ == "__main__":
    unittest.main()
