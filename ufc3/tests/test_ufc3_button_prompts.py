"""Unit tests for ufc3_button_prompts.py using synthetic EB03 .big archives."""
from __future__ import annotations

import pathlib
import struct
import sys
import tempfile
import unittest
import zlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "ufc4" / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "ufc4" / "src" / "ufc4_keyboard"))

import ufc3_button_prompts as mod  # noqa: E402
from patcher_core import swf_symbols  # noqa: E402


def _tag(kind: int, body: bytes) -> bytes:
    if len(body) >= 63 or kind in (20, 36):
        return struct.pack("<HI", (kind << 6) | 63, len(body)) + body
    return struct.pack("<H", (kind << 6) | len(body)) + body


def _make_bitmap_tag(cid: int, w: int, h: int, fill: tuple[int, int, int, int]) -> bytes:
    a, r, g, b = fill
    raw = bytes((a, r, g, b)) * (w * h)
    body = struct.pack("<HBHH", cid, 5, w, h) + zlib.compress(raw, 9) + b"\x00" * 512
    return _tag(36, body)


def _make_shape_tag(cid: int, bitmap_cid: int) -> bytes:
    # Minimal RECT (nbits=1 -> 2 bytes), fill count=2 (dummy cid 3 + real bitmap_cid)
    rect = b"\x08\x00"
    fills = bytearray([2])
    for bid in (3, bitmap_cid):
        fills.append(0x41)
        fills += struct.pack("<H", bid)
        fills.append(0x00)  # empty MATRIX
    return _tag(2, struct.pack("<H", cid) + rect + bytes(fills))


def _make_sprite_tag(cid: int, shape_cid: int) -> bytes:
    place = _tag(26, struct.pack("<BHH", 0x02, 1, shape_cid))
    return _tag(39, struct.pack("<HH", cid, 1) + place + _tag(0, b""))


def _make_symbol_tag(symbols: list[tuple[int, str]]) -> bytes:
    buf = bytearray(struct.pack("<H", len(symbols)))
    for cid, name in symbols:
        buf += struct.pack("<H", cid) + name.encode("latin1") + b"\x00"
    return _tag(76, bytes(buf))


def _build_test_swf() -> bytes:
    tags = bytearray()
    syms = []
    cid = 10
    for suffix, color in (
        ("ue_digital_one_ps_mc", (255, 40, 80, 220)),
        ("ue_digital_one_xb_mc", (255, 60, 200, 60)),
        ("ue_digital_two_ps_mc", (255, 220, 60, 60)),
        ("ue_digital_two_xb_mc", (255, 220, 60, 60)),
        ("ue_digital_three_ps_mc", (255, 60, 200, 120)),
        ("ue_digital_three_xb_mc", (255, 220, 200, 60)),
        ("ue_digital_four_ps_mc", (255, 200, 80, 180)),
        ("ue_digital_four_xb_mc", (255, 60, 120, 220)),
        ("start_ps_mc", (255, 220, 220, 220)),
        ("start_xb_mc", (255, 220, 220, 220)),
        ("select_ps_mc", (255, 220, 220, 220)),
        ("select_xb_mc", (255, 220, 220, 220)),
    ):
        w, h = (79, 22) if suffix == "start_ps_mc" else (44, 28) if suffix == "select_ps_mc" else (26, 26)
        b_cid, s_cid, sp_cid = cid, cid + 1, cid + 2
        cid += 3
        tags += _make_bitmap_tag(b_cid, w, h, color)
        tags += _make_shape_tag(s_cid, b_cid)
        tags += _make_sprite_tag(sp_cid, s_cid)
        syms.append((sp_cid, f"parts.buttons.Btn_{suffix}"))
    tags += _make_symbol_tag(syms) + _tag(0, b"")
    body = b"\x08\x00\x00\x00\x00\x00" + bytes(tags)
    uncomp_len = 8 + len(body)
    comp = zlib.compress(body, 9)
    # Pad SWF allocation inside archive to allow recompression headroom.
    return b"CWS\x0e" + struct.pack("<I", uncomp_len) + comp + b"\x00" * 512


def _make_bc7_gnf(w: int, h: int) -> bytes:
    hdr = bytearray(256)
    hdr[:4] = b"GNF "
    struct.pack_into("<I", hdr, 20, 41 << 20)
    struct.pack_into("<I", hdr, 24, (w - 1) | ((h - 1) << 14))
    pitch = max(8, ((w + 3) // 4 + 7) // 8 * 8)
    rows = max(8, ((h + 3) // 4 + 7) // 8 * 8)
    return bytes(hdr) + b"\x00" * (pitch * rows * 16)


def _build_eb03(files: list[tuple[str, str, bytes]]) -> bytes:
    dirs = sorted({d for d, _, _ in files})
    dir_idx = {d: i for i, d in enumerate(dirs)}
    stride = 57
    count = len(files)
    name_off = 0x30 + count * 16
    dir_off = name_off + count * stride
    data_off = ((dir_off + len(dirs) * 0x6C + 15) // 16) * 16

    buf = bytearray(data_off)
    struct.pack_into(">4sIIII", buf, 0, b"EB\x00\x03", count, 0x100400, name_off, dir_off)
    for i, d in enumerate(dirs):
        enc = d.encode("ascii")
        buf[dir_off + i * 0x6C:dir_off + i * 0x6C + len(enc)] = enc

    cur = data_off
    for i, (d, fn, payload) in enumerate(files):
        struct.pack_into(">IIII", buf, 0x30 + i * 16, cur // 16, 0, len(payload), 0)
        p = name_off + i * stride
        struct.pack_into(">H", buf, p, dir_idx[d])
        enc = fn.encode("ascii")
        buf[p + 2:p + 2 + len(enc)] = enc
        buf += payload
        pad = (16 - (len(payload) % 16)) % 16
        buf += b"\x00" * pad
        cur += len(payload) + pad
    return bytes(buf)


class TestUfc3ButtonPrompts(unittest.TestCase):
    def test_prepare_and_switch_styles(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            databigs = root / "databigs"
            out = root / "dist"
            databigs.mkdir()

            swf = _build_test_swf() + b"\x00" * (1024 * 1024)
            gnf = _make_bc7_gnf(28, 32)
            patch_big = databigs / "patch_inxp900.big"
            ui_big = databigs / "inxp_ui_40.big"
            patch_big.write_bytes(_build_eb03([("samplegame/ui/lib/external", "tin.swf", swf)]))
            ui_big.write_bytes(_build_eb03([
                ("samplegame/ui/kettle_assets/skins/buttons/ps3", "ue_digital_one.gnf", gnf),
                ("samplegame/ui/kettle_assets/skins/buttons/ps3/white", "left_bumper.gnf", _make_bc7_gnf(40, 32)),
            ]))

            info = mod.prepare(databigs, out)
            self.assertEqual(info["gnf_count"], 2)

            ps_patch = patch_big.read_bytes()
            ps_ui = ui_big.read_bytes()

            mod.set_style(databigs, out, "xbox")
            xb_patch = patch_big.read_bytes()
            self.assertNotEqual(xb_patch, ps_patch)
            self.assertNotEqual(ui_big.read_bytes(), ps_ui)

            # Verify Xbox symbol swap happened on ue_digital_one_ps_mc
            meta = mod.json.loads((out / "ufc3_buttonart_meta.json").read_text(encoding="utf-8"))["swfs"][0]
            xb_swf = mod._decompress_cws(xb_patch[meta["offset"]:meta["offset"] + meta["size"]])
            xb_syms = {n: c for n, c, _ in swf_symbols(xb_swf)}
            ps_swf = mod._decompress_cws(ps_patch[meta["offset"]:meta["offset"] + meta["size"]])
            ps_syms = {n: c for n, c, _ in swf_symbols(ps_swf)}
            self.assertEqual(xb_syms["parts.buttons.Btn_ue_digital_one_ps_mc"],
                             ps_syms["parts.buttons.Btn_ue_digital_one_xb_mc"])

            mod.set_style(databigs, out, "keyboard")
            self.assertNotEqual(patch_big.read_bytes(), xb_patch)

            # Re-prepare while keyboard is active should migrate cleanly and preserve PS baseline
            mod.prepare(databigs, out)
            mod.set_style(databigs, out, "ps")
            self.assertEqual(patch_big.read_bytes(), ps_patch)
            self.assertEqual(ui_big.read_bytes(), ps_ui)


if __name__ == "__main__":
    unittest.main()
