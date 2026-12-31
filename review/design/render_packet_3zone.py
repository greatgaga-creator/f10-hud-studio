# -*- coding: utf-8 -*-
"""render_packet_3zone.py - NaviHUD F10 3-zone dynamic HUD packet renderer (v1.1).

v1.1: orange badge text (0x18 safety badge, 0x2C 비보호 / camera / tunnel badges) now uses the
kr14 glyph style instead of kr12 -> small Korean is ~17 % wider and 1-2 px taller (legibility),
kr14 covers every Hangul syllable + digits/Latin, zero missing glyphs on every badge label.
Budgets unchanged: 0x18 <= 6,144 B, 0x2C <= 10,240 B (worst 0x18 4,248 B, worst 0x2C 10,224 B).
The Bottom Aux 0x23 layer (208x32) is a 21D VECTOR gauge built by aux_gauge_21d.py (never 0xC05);
the 200x32 NBT_RLE32 bitmap below is kept only for the legacy --aux-id 0xC05 test path.

v1.0.18 (NaviHUD v2.1.3 arrow/roundabout integration, actual-v134-arrow-patch:v1):
  * `resolve_family(atlas, code, label, roundabout_exit=-1, roundabout=False, roundabout_angle=None)`:
    a VERIFIED roundabout bearing (`roundabout_angle` / `next_roundabout_angle`, 0=12 o'clock,
    clockwise degrees, exact 30-degree steps only, roundabout code only) selects the
    `roundabout_<cw|ccw>_clock_<01..12>` family from the 65-family atlas (41 original + 24 clock).
    `roundabout_exit` is an ordinal and is no longer turned into a direction; an unverified or
    non-30-degree bearing falls back to the label/generic roundabout family.
  * Unknown maneuver codes return None (no arrow) instead of guessing `straight`; a label that
    contradicts the code's direction (e.g. code 8 + 좌회전) is treated as unknown; code 20 with
    no/유턴 label -> uturn_right; label 하이패스 with code 0/36 -> tollgate_auto.
  * Everything else (3-zone layout, budgets, 0x23 aux, frozen nbt_rle32, original 41 families
    and sprites byte-identical) is unchanged.

v1.0.19 (2026-12-31, AllInOne v1.0.19; owner #20423/#20435):
  * 0x18 top bar: the ETA token and the duplicate km are dropped from `street`/destination
    (`00:13 264km` + remain_km 264 -> `3시간 19분 · 264km` in the new kr20 style, 20 px;
    with a safety badge on the right it auto-compresses to `199분 · 264km`).
  * 0x2C next-turn row 2x: `minibig_<family>` sprite (28x23..32) + Chakra c30/c20 distance
    (`69m` ink 21 px); falls back c30->c24->c17->n13 when the middle column is narrow, and the
    auto-simplify ladder retries the same level with the legacy small row before degrading.
  * 0x2C vertical spacing (#20435): the enlarged next row is dropped by up to 8 px while the
    rows above rise by up to 4 px (ink top >= 14, next row ink bottom <= 92, lane row untouched)
    so the main distance (`225m`) and the next turn (`↰ 69m`) never crowd each other.
  * Atlas v1.0.19: +65 `minibig_<family>` sprites (348->413 sprites) and +1 glyph style
    `kr20` (Pretendard-Bold 20 px, 95 ASCII + `시간분·…` = 100 glyphs, 8->9 styles); the previous 348
    sprites and 8 styles stay byte-identical (see host_build/augment_v1019_atlas.py).
  * Budgets unchanged: 0x18 <= 6,144 B, 0x2C <= 10,240 B (next_big falls back automatically).

Pure Python standard library only (Python 2.7 on the car `python -S` and Python 3 on the
host).  No Pillow, no numpy, no FreeType: every glyph and every 3D arrow is pre-baked in
`atlas/` (see atlas_manifest.json) and composed at runtime.

Input: one `HudDisplayPacket`-shaped dict (NaviHUD v2.0.9 `toJson()` schema
"navihud-hud-display-v1" - see HudDisplayPacket.kt) plus two optional host-side keys:
    "destination"          : destination / road label for 0x18 (falls back to road_name)
    "route_progress_pct"   : 0..100 route progress for the Bottom Aux gauge (default 0)

Output (per packet):
    0x18      286x42   centred pin + destination + remaining km + optional safety badge
    0x2C      286x115  3D arrow (atlas) + distance + turn badge + next mini arrow + speed ring
                       + camera / enforcement badge + lane row
    aux       200x32   bottom auxiliary 2-colour (#FFFFFF + #FF8A00 ONLY) route progress gauge
    each zone as raw NBT_RLE32 bytes (0x18 <= 6,144 B, 0x2C <= 10,240 B - auto-simplified).

CLI:
    python render_packet_3zone.py --json packet.json --out outdir/
    python render_packet_3zone.py - --out outdir/          (packet JSON on stdin)
    python render_packet_3zone.py --json packet.json --out outdir --preview-1x

Library:
    import render_packet_3zone as R
    res = R.render_packet(packet_dict)
    res["0x18"]["rle"], res["0x2C"]["rle"], res["aux"]["rle"]  -> raw NBT_RLE32 bytes
"""
from __future__ import division, print_function

import hashlib
import io
import json
import os
import re
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import f10_roundabout_angle_bridge as RB
import nbt_rle32  # noqa: E402  (frozen core, SHA-256 c072bb46...86d5)

ATLAS_DIR = os.path.join(HERE, "atlas")
MANIFEST_PATH = os.path.join(HERE, "atlas_manifest.json")

W18, H18 = 286, 42
W2C, H2C = 286, 115
WAUX, HAUX = 200, 32
# v1.0.19 next-turn row enlargement (tunable for the preview sweep)
NEXT_MINI_PREFIX = u"minibig_"
NEXT_DIST_STYLES = (u"c30", u"c24", u"c17")
# v1.0.19 (#20435) vertical spacing of the enlarged next-turn row:
# the main distance row may rise by up to NEXT_RAISE_PX (ink top >= NEXT_TOP_MIN) and the
# next row may drop by up to NEXT_DROP_PX while its ink bottom stays <= NEXT_BOTTOM_MAX
# (the lane row ink starts at ~94 on the 115 px 0x2C zone).
NEXT_TOP_MIN = 14.0
NEXT_BOTTOM_MAX = 92.0
NEXT_RAISE_PX = 4.0
NEXT_DROP_PX = 8.0
BUDGET_18 = 6144
BUDGET_2C = 10240

CYAN = 0xFF22E5FF
WHITE = 0xFFFFFFFF
AMBER = 0xFFFF8A00
RED = 0xFFFF2B30
LANE = 0xFFC9D8E8
DIV = 0xFF7E8FA6
PAL_MAIN = [0, 0xFFB8FCFF, 0xFF00C4E8, 0xFF5CF2FF, 0xFF007594]

# layout constants (approved v2 preview 3-zone metrics)
CX_MID = 155.0          # stable middle text column centre between arrow slot and speed ring
COL_L = 98
COL_R = 212
SPEED_CX, SPEED_CY = 238.0, 28.0
SPEED_R = 22            # ring sprite cell 46x46, centre 23,23 -> blit at (cx-23, cy-23)
AUX_X0, AUX_X1 = 4.0, 196.0

WARN_LABEL = {u"school": u"보호", u"child": u"보호", u"child_zone": u"보호", u"school_zone": u"보호",
              u"elderly": u"노인", u"elder": u"노인", u"slippery": u"미끄럼", u"slip": u"미끄럼"}
CAM_LABEL = {1: u"과속", 2: u"신호", 3: u"구간", 4: u"이동식", 5: u"경고"}
CAM_LABEL_FROM_TEXT = [(u"신호과속", u"신호"), (u"구간단속", u"구간"), (u"과속단속", u"과속"),
                       (u"이동식", u"이동식"), (u"어린이보호", u"보호"), (u"교통약자", u"노인"),
                       (u"과속방지턱", u"보호"), (u"공사", u"공사"), (u"사고", u"사고")]

CODE_DEFAULT = {
    0: u"straight", 1: u"straight", 2: u"straight", 29: u"straight", 30: u"straight", 31: u"straight",
    36: u"straight",
    7: u"left", 15: u"left", 8: u"right", 16: u"right",
    5: u"slight_left", 13: u"slight_left", 6: u"slight_right",
    9: u"sharp_left", 17: u"sharp_left", 10: u"sharp_right", 18: u"sharp_right",
    11: u"uturn", 19: u"uturn", 20: u"uturn_right",
    25: u"fork_left", 26: u"fork_right",
    21: u"exit_left", 23: u"exit_left", 22: u"exit_right", 24: u"exit_right",
    27: u"merge_left", 28: u"merge_right", 3: u"keep_left", 4: u"keep_right",
    14: u"highway_in",
    39: u"destination", 40: u"destination", 41: u"destination", 42: u"destination",
}
ROUNDABOUT_CCW = (34, 35, 45, 46)
ROUNDABOUT_CW = (32, 33, 43, 44)


# =========================================================================== atlas loading
class Atlas(object):
    def __init__(self, manifest_path=MANIFEST_PATH, atlas_dir=ATLAS_DIR):
        self.atlas_dir = atlas_dir
        with io.open(manifest_path, "r", encoding="utf-8") as fp:
            self.manifest = json.load(fp)
        raw = open(os.path.join(atlas_dir, "sprites.bin"), "rb").read()
        txt = zlib.decompress(raw)
        if not isinstance(txt, str) or (sys.version_info[0] == 3):
            try:
                txt = txt.decode("utf-8") if isinstance(txt, bytes) else txt
            except Exception:
                pass
        self.sprites = json.loads(txt)["sprites"]
        self.families = self.manifest["families"]
        self.label_map = self.manifest.get("label_map", {})
        self._rows = {}
        self._styles = {}
        self._load_glyphs()

    # ---- sprites
    def sprite(self, name):
        return self.sprites[name]

    def rows(self, name):
        r = self._rows.get(name)
        if r is None:
            r = self.sprites[name]["rows"].split("\n")
            self._rows[name] = r
        return r

    # ---- glyph atlas
    def _load_glyphs(self):
        # v1.0.1 (QNX Python 2.7 hotfix): bytearray, so blob[i] is an int on BOTH Python 2.7 and 3.
        # zlib returns `bytes` on Py3 but a `str` on Py2, and `str[i]` is a 1-char str there ->
        # `blob[..] >> (7 - (c & 7))` in draw_text died with "unsupported operand type(s) for >>: 'str' and 'int'"
        # on the car.  bytearray slicing / struct.unpack_from / == b"FHGL" / .decode("ascii") all work on both.
        raw = zlib.decompress(open(os.path.join(self.atlas_dir, "glyphs.bin"), "rb").read())
        blob = bytearray(raw)
        if blob[:4] != b"FHGL":
            raise ValueError("bad glyph atlas magic")
        off = 5
        n_styles = struct.unpack_from("<H", raw, off)[0]
        off += 2
        for _ in range(n_styles):
            nlen = struct.unpack_from("<B", raw, off)[0]
            off += 1
            name = blob[off:off + nlen].decode("ascii")
            off += nlen
            px = struct.unpack_from("<H", raw, off)[0]
            off += 2
            ng = struct.unpack_from("<I", raw, off)[0]
            off += 4
            glyphs = {}
            for _i in range(ng):
                cp, adv_q, xoff, yoff, w, h = struct.unpack_from("<IHbbBB", raw, off)
                off += 10
                rb = (w + 7) // 8
                glyphs[cp] = (adv_q, xoff, yoff, w, h, off)
                off += rb * h
            self._styles[name] = {"px": px, "glyphs": glyphs, "blob": blob}

    def text_metrics(self, style, text):
        st = self._styles[style]
        gl = st["glyphs"]
        pen = 0.0
        x0 = y0 = 1 << 20
        x1 = y1 = -(1 << 20)
        for ch in text:
            g = gl.get(ord(ch))
            if g is None:
                g = gl.get(0x3F)  # '?' fallback
                if g is None:
                    continue
            adv_q, xoff, yoff, w, h, _off = g
            if w > 0:
                px = int(round(pen + xoff))
                if px < x0:
                    x0 = px
                if px + w > x1:
                    x1 = px + w
                if yoff < y0:
                    y0 = yoff
                if yoff + h > y1:
                    y1 = yoff + h
            pen += adv_q / 4.0
        if x1 <= x0:
            return {"adv": pen, "ink": (0.0, 0.0, 0.0, 0.0), "empty": True}
        return {"adv": pen, "ink": (float(x0), float(y0), float(x1), float(y1)), "empty": False}

    def text_w(self, style, text):
        """Ink width (px) of `text`."""
        m = self.text_metrics(style, text)
        if m["empty"]:
            return 0.0
        return m["ink"][2] - m["ink"][0]

    def text_h(self, style, text):
        m = self.text_metrics(style, text)
        if m["empty"]:
            return 0.0
        return m["ink"][3] - m["ink"][1]

    def missing_glyphs(self, style, text):
        """List the characters of `text` that have no glyph in `style` (they draw as '?' 0x3F)."""
        gl = self._styles[style]["glyphs"]
        out = []
        for ch in text:
            if ord(ch) not in gl and ch != u" ":
                out.append(ch)
        return out


_ATLAS = None


def get_atlas():
    global _ATLAS
    if _ATLAS is None:
        _ATLAS = Atlas()
    return _ATLAS


# =========================================================================== zone + blitters
class Zone(object):
    def __init__(self, name, w, h):
        self.name = name
        self.w = w
        self.h = h
        self.buf = [0] * (w * h)
        self.elems = []

    def add(self, name, bbox):
        x0 = max(0, int(bbox[0]))
        y0 = max(0, int(bbox[1]))
        x1 = min(self.w, int(bbox[2]))
        y1 = min(self.h, int(bbox[3]))
        if x1 <= x0 or y1 <= y0:
            return None
        if bbox[0] < 0 or bbox[1] < 0 or bbox[2] > self.w or bbox[3] > self.h:
            raise ValueError("element %s clipped by zone %s: %r" % (name, self.name, (bbox,)))
        self.elems.append((name, (x0, y0, x1, y1)))
        return (x0, y0, x1, y1)

    def overlaps(self):
        bad = []
        n = len(self.elems)
        for i in range(n):
            n1, a = self.elems[i]
            for j in range(i + 1, n):
                n2, b = self.elems[j]
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                    bad.append((n1, a, n2, b))
        return bad


def blit_pal(zone, atlas, name, x=None, y=None):
    """Blit a palette-indexed main sprite. Default position = its manifest anchor (ox, oy)."""
    spr = atlas.sprite(name)
    if x is None:
        x = spr.get("ox", 0)
    if y is None:
        y = spr.get("oy", 0)
    rows = atlas.rows(name)
    buf = zone.buf
    w = zone.w
    h = zone.h
    bx0 = by0 = 1 << 20
    bx1 = by1 = -(1 << 20)
    for r, row in enumerate(rows):
        yy = y + r
        if yy < 0 or yy >= h:
            continue
        base = yy * w
        for c, ch in enumerate(row):
            if ch == ".":
                continue
            xx = x + c
            if xx < 0 or xx >= w:
                continue
            buf[base + xx] = PAL_MAIN[ord(ch) - 48]
            if xx < bx0:
                bx0 = xx
            if xx > bx1:
                bx1 = xx
            if yy < by0:
                by0 = yy
            if yy > by1:
                by1 = yy
    if bx1 < bx0:
        return None
    return (bx0, by0, bx1 + 1, by1 + 1)


def blit_mask(zone, atlas, name, x, y, color, max_cols=None):
    """Blit a 1-bit mask sprite tinted with `color`; (x, y) is the sprite reference origin."""
    spr = atlas.sprite(name)
    x = int(round(x)) + spr.get("ax", 0)
    y = int(round(y)) + spr.get("ay", 0)
    rows = atlas.rows(name)
    buf = zone.buf
    w = zone.w
    h = zone.h
    bx0 = by0 = 1 << 20
    bx1 = by1 = -(1 << 20)
    for r, row in enumerate(rows):
        yy = y + r
        if yy < 0 or yy >= h:
            continue
        base = yy * w
        lim = len(row) if max_cols is None else min(len(row), max_cols)
        for c in range(lim):
            if row[c] != "#":
                continue
            xx = x + c
            if xx < 0 or xx >= w:
                continue
            buf[base + xx] = color
            if xx < bx0:
                bx0 = xx
            if xx > bx1:
                bx1 = xx
            if yy < by0:
                by0 = yy
            if yy > by1:
                by1 = yy
    if bx1 < bx0:
        return None
    return (bx0, by0, bx1 + 1, by1 + 1)


def blit_mask_centered(zone, atlas, name, cx, cy, color):
    """Blit a cell sprite whose manifest (ax, ay) is relative to its cell centre (0,0)."""
    return blit_mask(zone, atlas, name, cx, cy, color)


def draw_text(zone, atlas, style, text, x, y, color, anchor="lt"):
    """Draw `text` in `style`. Anchor: l/c/r + t/m/b relative to the string's INK bbox.

    Returns the placed ink bbox (x0, y0, x1, y1) or None when the text is empty/outside.
    """
    if not text:
        return None
    st = atlas._styles[style]
    gl = st["glyphs"]
    blob = st["blob"]
    m = atlas.text_metrics(style, text)
    if m["empty"]:
        return None
    ix0, iy0, ix1, iy1 = m["ink"]
    dx = 0.0
    dy = 0.0
    if anchor[0] == "c":
        dx = x - (ix0 + ix1) / 2.0
    elif anchor[0] == "r":
        dx = x - ix1
    else:
        dx = x - ix0
    if anchor[1] == "t":
        dy = y - iy0
    elif anchor[1] == "b":
        dy = y - iy1
    else:
        dy = y - (iy0 + iy1) / 2.0
    buf = zone.buf
    w = zone.w
    h = zone.h
    pen = 0.0
    bx0 = by0 = 1 << 20
    bx1 = by1 = -(1 << 20)
    for ch in text:
        g = gl.get(ord(ch))
        if g is None:
            g = gl.get(0x3F)
            if g is None:
                continue
        adv_q, xoff, yoff, gw, gh, off = g
        if gw > 0 and gh > 0:
            gx = int(round(dx + pen + xoff))
            gy = int(round(dy + yoff))
            rb = (gw + 7) // 8
            for r in range(gh):
                yy = gy + r
                if yy < 0 or yy >= h:
                    continue
                base = yy * w
                roff = off + r * rb
                for c in range(gw):
                    if (blob[roff + (c >> 3)] >> (7 - (c & 7))) & 1:
                        xx = gx + c
                        if xx < 0 or xx >= w:
                            continue
                        buf[base + xx] = color
                        if xx < bx0:
                            bx0 = xx
                        if xx > bx1:
                            bx1 = xx
                        if yy < by0:
                            by0 = yy
                        if yy > by1:
                            by1 = yy
        pen += adv_q / 4.0
    if bx1 < bx0:
        return None
    return (bx0, by0, bx1 + 1, by1 + 1)


def union_bb(a, b):
    if a is None:
        return b
    if b is None:
        return a
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


# =========================================================================== formatting / mapping
def fmt_dist(d):
    """-1 / None -> None; < 1000 m -> 'NNNm'; else 'N.Nkm'."""
    if d is None:
        return None
    try:
        d = float(d)
    except Exception:
        return None
    if d < 0:
        return None
    if d < 1000:
        return u"%dm" % int(round(d))
    if d < 100000:
        v = d / 1000.0
        return u"%.1fkm" % v
    return u"%dkm" % int(round(d / 1000.0))


def fmt_km(remain_km):
    if remain_km is None:
        return None
    try:
        v = float(remain_km)
    except Exception:
        return None
    if v < 0:
        return None
    if v >= 10.0:
        return u"%dkm" % int(round(v))
    return u"%.1fkm" % v


# ---- v1.0.19 top bar (0x18): remaining time + remaining distance only
_ETA_RE = re.compile(u"(?:^|\\s)(\\d{1,2}:\\d{2})(?=\\s|$)")
_KM_RE = re.compile(u"(\\d+(?:[.,]\\d+)?)\\s*km", re.IGNORECASE)


def split_street_text(raw):
    """Split the R0 `street` / destination summary into (eta, km_number, rest).

    NaviHUD HudStreetFormatter writes one line such as `00:13 264km` (arrival time + remain km)
    or a road name such as `산업로`.  v1.0.19: the ETA token and the km token are stripped from
    the text because the 0x18 bar renders remain_min + remain_km itself (the old code produced
    `00:13 264km 264km`).
    """
    if raw is None:
        return None, None, u""
    s = raw if isinstance(raw, type(u"")) else raw.decode("utf-8", "ignore")
    s = s.strip()
    eta = None
    m = _ETA_RE.search(s)
    if m:
        eta = m.group(1)
        s = (s[:m.start()] + u" " + s[m.end():]).strip()
    km = None
    m = _KM_RE.search(s)
    if m:
        km = m.group(1)
        s = (s[:m.start()] + u" " + s[m.end():]).strip()
    rest = u" ".join([p for p in s.split() if p])
    return eta, km, rest


def fmt_remain_min(remain_min, compact=False):
    """199 -> '3시간 19분' (or '199분' when compact); 45 -> '45분'; 180 -> '3시간'."""
    try:
        m = int(remain_min)
    except Exception:
        return None
    if m <= 0:
        return None
    if compact:
        return u"%d분" % m
    h, mm = divmod(m, 60)
    if h > 0 and mm > 0:
        return u"%d시간 %d분" % (h, mm)
    if h > 0:
        return u"%d시간" % h
    return u"%d분" % mm


def normalize_label(raw):
    if raw is None:
        return u""
    s = raw if isinstance(raw, type(u"")) else raw.decode("utf-8", "ignore")
    s = s.strip()
    # strip tooltip suffix " (code 8)"
    if u"(code" in s:
        s = s.split(u"(code")[0].strip()
    return s


def resolve_family(atlas, code, label, roundabout_exit=-1, roundabout=False, roundabout_angle=None):
    """Pick the atlas family key from AA maneuver code + Korean arrow_label."""
    try:
        code = int(code or 0)
    except Exception:
        code = 0
    lab = normalize_label(label)
    is_rb = roundabout or (code in ROUNDABOUT_CCW) or (code in ROUNDABOUT_CW) or (u"회전교차로" in lab)
    if is_rb:
        # The heading is authoritative only when its role and maneuver are verified.
        if roundabout_angle is not None:
            return RB.clock_family(code, roundabout_angle, set(f["key"] for f in atlas.families))
        cw = code in ROUNDABOUT_CW or (u"해제방향" in lab)
        dirn = None
        if u"좌회전" in lab or u"좌측" in lab:
            dirn = u"left"
        elif u"우회전" in lab or u"우측" in lab:
            dirn = u"right"
        elif u"직진" in lab:
            dirn = u"straight"
        elif u"유턴" in lab or u"되돌" in lab:
            dirn = u"back"
        # roundabout_exit is an ordinal, not a clock direction.
        if dirn is None:
            return u"roundabout_cw" if cw else u"roundabout_ccw"
        return (u"roundabout_cw_" if cw else u"roundabout_ccw_") + dirn
    if code == 20 and (not lab or u"유턴" in lab):
        return u"uturn_right"
    if u"하이패스" in lab and code in (0, 36):
        return u"tollgate_auto"
    code_family = CODE_DEFAULT.get(code)
    opposite = ((u"left",u"right"), (u"slight_left",u"slight_right"),
                (u"sharp_left",u"sharp_right"), (u"fork_left",u"fork_right"),
                (u"merge_left",u"merge_right"), (u"keep_left",u"keep_right"),
                (u"exit_left",u"exit_right"), (u"uturn",u"uturn_right"))
    def compatible(family):
        if any((code_family,family) in ((a,b),(b,a)) for a,b in opposite):
            return None
        return family
    if lab and lab in atlas.label_map:
        return compatible(atlas.label_map[lab])
    # substring fallbacks (labels like "우회전 (비보호)" etc.)
    for key in (u"지하차도 옆길", u"고속도로 진입", u"고속도로 직진", u"고가도로 진입", u"지하차도", u"터널 진입",
                u"톨게이트", u"하이패스", u"휴게소", u"목적지", u"분기 후 합류", u"연속 커브", u"완만한 좌회전",
                u"완만한 우회전", u"급좌회전", u"급우회전", u"유턴", u"좌회전", u"우회전", u"직진"):
        if key in lab and key in atlas.label_map:
            return compatible(atlas.label_map[key])
    if code == 0:
        return None
    return CODE_DEFAULT.get(code)


def warn_label(warning_zone_type, fallback_text=None):
    if fallback_text:
        return fallback_text if isinstance(fallback_text, type(u"")) else fallback_text.decode("utf-8", "ignore")
    t = (warning_zone_type or u"").strip()
    if not t:
        return None
    if t in WARN_LABEL:
        return WARN_LABEL[t]
    for k, v in WARN_LABEL.items():
        if k and k in t:
            return v
    return u"보호"


def cam_label(camera_type, camera_type_label):
    try:
        ct = int(camera_type or 0)
    except Exception:
        ct = 0
    if ct in CAM_LABEL:
        return CAM_LABEL[ct]
    lab = normalize_label(camera_type_label).replace(u" ", u"")
    if lab:
        for key, short in CAM_LABEL_FROM_TEXT:
            if key in lab:
                return short
        return lab[:2]
    return None


# =========================================================================== pills / badges
def pill_layout(atlas, text, icon_name, style=u"kr12", pad_l=5.0, pad_r=5.0, icon_gap=3.0, h=19):
    tw = atlas.text_w(style, text) if text else 0.0
    iw = 0.0
    if icon_name:
        iw = atlas.sprite(icon_name)["w"]
    w = pad_l + (iw + (icon_gap if text else 0.0) if icon_name else 0.0) + tw + pad_r
    return w


def draw_pill(zone, atlas, text, x0, y0, w, h=19, icon_name=None, pad_l=5.0, icon_gap=3.0,
              color=AMBER, style=u"kr12", border_color=None, border=True):
    """Amber 9-slice pill (outline pillNN_l/m/r) + optional icon + text. Returns bbox."""
    hh = 19 if h == 19 else 20
    x0 = int(round(x0))
    w = int(round(w))
    bb = None
    if border:
        l_name = u"pill%d_l" % hh
        m_name = u"pill%d_m" % hh
        r_name = u"pill%d_r" % hh
        cap = atlas.sprite(l_name)["w"]
        mid_w = max(0, w - 2 * cap)
        bb = union_bb(bb, blit_mask(zone, atlas, l_name, x0, y0, border_color or color))
        for i in range(mid_w):
            b = blit_mask(zone, atlas, m_name, x0 + cap + i, y0, border_color or color)
            bb = union_bb(bb, b)
        bb = union_bb(bb, blit_mask(zone, atlas, r_name, x0 + w - cap, y0, border_color or color))
    tx = x0 + pad_l
    if icon_name:
        spr = atlas.sprite(icon_name)
        iw, ih = spr["w"], spr["h"]
        iy = y0 + (h - ih) / 2.0
        bb = union_bb(bb, blit_mask(zone, atlas, icon_name, tx, iy, color))
        tx += iw + icon_gap
    if text:
        th = atlas.text_h(style, text)
        ty = y0 + (h - th) / 2.0
        bb = union_bb(bb, draw_text(zone, atlas, style, text, tx, ty, color, anchor=u"lt"))
    return bb, (x0, y0, x0 + w, y0 + h)


# =========================================================================== 0x18
def build_18(atlas, packet):
    z = Zone(u"0x18", W18, H18)
    dest = packet.get(u"destination") or packet.get(u"road_name") or u""
    if not isinstance(dest, type(u"")):
        dest = dest.decode("utf-8", "ignore")
    dest = dest.strip()
    km_txt = fmt_km(packet.get(u"remain_km"))
    _eta_txt, _street_km, _road_txt = split_street_text(dest)
    if not km_txt and _street_km:
        km_txt = _street_km.replace(u",", u".") + u"km"
    wz = packet.get(u"warning_zone_type") or u""
    wd = packet.get(u"warning_dist_m")
    badge_text = None
    if packet.get(u"safety_badge_text"):
        badge_text = packet.get(u"safety_badge_text")
    elif wz and (wz.strip() if isinstance(wz, str) else wz):
        lab = warn_label(wz)
        dd = fmt_dist(wd)
        badge_text = (lab + (u" " + dd if dd else u"")) if lab else None

    region_right = W18
    if badge_text:
        if not isinstance(badge_text, type(u"")):
            try:
                badge_text = badge_text.decode("utf-8", "ignore")
            except Exception:
                pass
        # v1.0.1: a bus-only lane badge (버스전용) uses the bus icon, every other safety badge the warning sign
        badge_icon = u"ico_bus" if badge_text.startswith(u"버스") else u"ico_warn"
        w = pill_layout(atlas, badge_text, badge_icon, style=u"kr14", pad_l=5.0, pad_r=5.0, icon_gap=3.0)
        x0 = 278.0 - w
        bb, rect = draw_pill(z, atlas, badge_text, x0, 11, w, h=20, icon_name=badge_icon,
                             pad_l=5.0, icon_gap=3.0, color=AMBER, style=u"kr14")
        z.add(u"protect_badge", rect)
        region_right = int(round(x0)) - 10

    # ---- v1.0.19: remaining time + remaining distance, large (kr20), no ETA / no duplicate km
    pin_w, pin_gap = 10.0, 5.0
    _big_style = u"kr20" if u"kr20" in atlas._styles else u"kr14"
    _cands = []
    _rm = fmt_remain_min(packet.get(u"remain_min"))
    _rm_c = fmt_remain_min(packet.get(u"remain_min"), compact=True)
    if _rm:
        if km_txt:
            _cands.append(_rm + u" \u00b7 " + km_txt)
            if _rm_c and _rm_c != _rm:
                _cands.append(_rm_c + u" \u00b7 " + km_txt)
        else:
            _cands.append(_rm)
    elif km_txt and not _road_txt:
        # no remaining-time value and the street line carried no road name (e.g. "00:13 264km")
        _cands.append(km_txt)
    # when remain_min is absent but a real road/destination name exists ("산업로", "세종시청") the
    # legacy road + km row below is kept (kr14) instead of dropping the name.
    _summary = None
    for _c in _cands:
        if atlas.text_w(_big_style, _c) <= region_right - 2.0 - (pin_w + pin_gap):
            _summary = _c
            break
    if _summary is not None:
        tw = atlas.text_w(_big_style, _summary)
        group_w = pin_w + pin_gap + tw
        x0 = int(round((region_right - group_w) / 2.0))
        if x0 < 2:
            x0 = 2
        pb = blit_mask(z, atlas, u"ico_pin", x0, 13, CYAN)
        z.add(u"pin_icon", pb)
        tb = draw_text(z, atlas, _big_style, _summary, x0 + pin_w + pin_gap, 21, CYAN, anchor=u"lm")
        if tb is not None:
            z.add(u"dest_text", tb)
        return z

    if _road_txt or km_txt:
        dest = _road_txt
        # truncate destination with ... so pin + gap + text fits region_right
        pin_w, pin_gap = 10.0, 4.0
        full = (dest + u" " + km_txt) if (dest and km_txt) else (dest or km_txt)
        max_ink = region_right - (pin_w + pin_gap if dest else 0.0) - 6.0
        while dest and atlas.text_w(u"kr14", full) > max_ink and len(dest) > 1:
            dest = dest[:-1]
            full = dest + u"\u2026" + ((u" " + km_txt) if km_txt else u"")
        if dest and atlas.text_w(u"kr14", full) > max_ink:
            dest = u""
            full = km_txt or u""
        if full:
            tw = atlas.text_w(u"kr14", full)
            group_w = (pin_w + pin_gap + tw) if dest else tw
            x0 = int(round((region_right - group_w) / 2.0))
            if x0 < 2:
                x0 = 2
            if dest:
                pb = blit_mask(z, atlas, u"ico_pin", x0, 10, CYAN)
                z.add(u"pin_icon", pb)
                tb = draw_text(z, atlas, u"kr14", full, x0 + pin_w + pin_gap, 14, CYAN, anchor=u"lt")
            else:
                tb = draw_text(z, atlas, u"kr14", full, region_right / 2.0, 21, CYAN, anchor=u"cm")
            if tb is not None:
                z.add(u"dest_text", tb)
    return z


# =========================================================================== 0x2C
def _lane_items(atlas, packet):
    """Return list of item kinds for the lane row (or None)."""
    try:
        n = int(packet.get(u"lane_count") or -1)
    except Exception:
        n = -1
    if n < 2 or n > 8:
        return None
    rec = []
    raw_rec = packet.get(u"recommended_lanes") or []
    for v in raw_rec:
        try:
            iv = int(v)
        except Exception:
            continue
        if 1 <= iv <= n:
            rec.append(iv)
    if not rec:
        flags = packet.get(u"lane_active_flags") or u""
        if isinstance(flags, bytes):
            flags = flags.decode("utf-8", "ignore")
        parts = [p for p in flags.split(",")]
        if len(parts) == n:
            rec = [i + 1 for i, p in enumerate(parts) if p.strip() == "1"]
    recs = set(rec)
    has_ell = bool(packet.get(u"lane_has_ellipsis"))
    try:
        sep = int(packet.get(u"lane_separator_after") if packet.get(u"lane_separator_after") is not None else -1)
    except Exception:
        sep = -1
    if sep < 1 or sep >= n:
        sep = -1
    kinds = [(u"box" if (i + 1) in recs else u"arrow") for i in range(n)]
    if has_ell and n >= 3:
        # one slot is the nav ellipsis: replace a plain slot nearest the middle (never the recommended, never at the separator)
        cand = [i for i in range(n) if kinds[i] == u"arrow" and (i + 1) != sep and (i + 2) != sep]
        if cand:
            mid = (n - 1) / 2.0
            cand.sort(key=lambda i: abs(i - mid))
            kinds[cand[0]] = u"ell"
    if sep > 0:
        kinds = kinds[:sep] + [u"div"] + kinds[sep:]
    hp = bool(packet.get(u"lane_has_hipass"))
    if hp:
        kinds.append(u"hp")
    return kinds


def _lane_measure(atlas, kinds, gap, boxgap, hp_w, use_div=True, use_ell=True, use_hp=True):
    items = []
    for k in kinds:
        if k == u"div" and not use_div:
            continue
        if k == u"ell" and not use_ell:
            continue
        if k == u"hp" and not use_hp:
            continue
        items.append(k)
    if not items:
        return [], 0.0
    widths = {u"arrow": 9.0, u"box": 17.0, u"div": 2.0, u"ell": 11.0, u"hp": hp_w}
    total = 0.0
    for i, k in enumerate(items):
        total += widths[k]
        if i > 0:
            prev = items[i - 1]
            if prev == u"box" and k == u"box":
                total += boxgap
            elif k == u"hp":
                total += 5.0
            else:
                total += gap
    return items, total


LADDER = [
    dict(lite=False, flat=False, gap=15.0, boxgap=5.0, div=True, ell=True, hp=True, pad_turn=7.0, pad_cam=5.0,
         cam_icon=True, pill_border=True, big_cap=u"c38"),
    dict(lite=False, flat=False, gap=10.0, boxgap=4.0, div=False, ell=True, hp=True, pad_turn=6.0, pad_cam=4.0,
         cam_icon=True, pill_border=True, big_cap=u"c38"),
    dict(lite=True, flat=False, gap=10.0, boxgap=4.0, div=False, ell=True, hp=True, pad_turn=6.0, pad_cam=4.0,
         cam_icon=True, pill_border=True, big_cap=u"c38"),
    dict(lite=True, flat=False, gap=6.0, boxgap=2.0, div=False, ell=False, hp=True, pad_turn=5.0, pad_cam=3.0,
         cam_icon=False, pill_border=True, big_cap=u"c38"),
    dict(lite=True, flat=True, gap=5.0, boxgap=2.0, div=False, ell=False, hp=True, pad_turn=3.0, pad_cam=2.0,
         cam_icon=False, pill_border=False, big_cap=u"c30"),
    dict(lite=True, flat=True, solo=True, gap=4.0, boxgap=2.0, div=False, ell=False, hp=False, pad_turn=3.0,
         pad_cam=2.0, cam_icon=False, pill_border=False, big_cap=u"c30"),
]


def build_2c(atlas, packet, level=0, next_big=True):
    z = Zone(u"0x2C", W2C, H2C)
    cfg = LADDER[min(level, len(LADDER) - 1)]
    code = packet.get(u"arrow_code")
    label = packet.get(u"arrow_label")
    rb_exit = packet.get(u"roundabout_exit")
    try:
        rb_exit = int(rb_exit) if rb_exit is not None else -1
    except Exception:
        rb_exit = -1
    fam = resolve_family(atlas, code, label, rb_exit, bool(packet.get(u"roundabout")), packet.get(u"roundabout_angle"))
    fam_entry = None
    if fam is not None:
        for f in atlas.families:
            if f["key"] == fam:
                fam_entry = f
                break
    if fam_entry is not None:
        if cfg.get("solo"):
            main_id = u"main_" + fam + u"__solo"
        elif cfg.get("flat"):
            main_id = u"main_" + fam + u"__flat"
        elif cfg["lite"]:
            main_id = u"main_" + fam + u"__lite"
        else:
            main_id = u"main_" + fam
        bb = blit_pal(z, atlas, main_id)
        if bb is not None:
            z.add(u"turn_arrow_3d", bb)

    # ---- elements to stack in the middle column
    stack = []   # list of dicts describing draw callables

    # 1) distance
    d_txt = fmt_dist(packet.get(u"distance_m"))
    dist_block = None
    if d_txt:
        num, unit = _split_dist(d_txt)
        big_style = cfg.get("big_cap", u"c38")
        w_num = atlas.text_w(big_style, num)
        w_unit = atlas.text_w(u"c20", unit) if unit else 0.0
        if w_num + (4.0 + w_unit if unit else 0.0) > (COL_R - COL_L) - 2:
            big_style = u"c30"
            w_num = atlas.text_w(big_style, num)
        dist_block = {"num": num, "unit": unit, "style": big_style, "w_num": w_num, "w_unit": w_unit}

    # 2) turn badge
    turn_badge = None
    if packet.get(u"unprotected_turn"):
        turn_badge = u"비보호"

    # 3) next turn (v1.0.19: enlarged - 2x mini sprite + c30/c20 distance; next_big=False = legacy row)
    next_row = None
    n_code = packet.get(u"next_arrow_code")
    n_label = packet.get(u"next_arrow_label")
    n_dist = fmt_dist(packet.get(u"next_distance_m"))
    n_fam = resolve_family(atlas, n_code, n_label, roundabout_angle=packet.get(u"next_roundabout_angle"))
    mid_avail = (COL_R - COL_L)
    if next_big:
        _mini_prefix = NEXT_MINI_PREFIX
        _dist_styles = NEXT_DIST_STYLES
        _gap_big, _gap_lite = 6.0, 4.0
    else:
        _mini_prefix = u"mini_"
        _dist_styles = (u"n13",)
        _gap_big, _gap_lite = 4.0, 2.0
    if (n_code not in (None, 0) or n_label) and n_fam is not None:
        mini_name = _mini_prefix + n_fam
        if mini_name not in atlas.sprites:
            mini_name = u"mini_" + n_fam
        if mini_name in atlas.sprites:
            ms = atlas.sprite(mini_name)
            gap_n = _gap_big if not cfg["lite"] else _gap_lite
            nblk = _next_dist_block(atlas, n_dist, mid_avail - ms["w"] - gap_n, _dist_styles)
            ntw = nblk["tw"] if nblk else 0.0
            next_row = {"mini": mini_name, "mw": ms["w"], "mh": ms["h"], "blk": nblk,
                        "text": n_dist or u"", "tw": ntw, "gap": gap_n}
    elif n_dist:
        nblk = _next_dist_block(atlas, n_dist, mid_avail, _dist_styles)
        ntw = nblk["tw"] if nblk else 0.0
        next_row = {"mini": None, "mw": 0.0, "mh": 0.0, "blk": nblk, "text": n_dist, "tw": ntw, "gap": 0.0}

    # ---- vertical stack metrics
    gap_v = 6 if level == 0 else 5
    h_dist = 0.0
    if dist_block is not None:
        h_dist = max(atlas.text_h(dist_block["style"], dist_block["num"]),
                     atlas.text_h(u"c20", dist_block["unit"]) if dist_block["unit"] else 0.0)
    h_badge = 19.0 if turn_badge else 0.0
    h_next = 0.0
    if next_row is not None:
        h_next = max(next_row["mh"], next_row["blk"]["h"] if next_row["blk"] else 0.0, 16.0)
    n_rows = (1 if dist_block is not None else 0) + (1 if turn_badge else 0) + (1 if next_row is not None else 0)
    total_h = h_dist + h_badge + h_next + gap_v * max(0, n_rows - 1)
    area_top, area_bot = 4.0, 88.0
    y = area_top + max(0.0, (area_bot - area_top - total_h) / 2.0)
    # v1.0.19 (#20435): widen the vertical gap between the main distance row (e.g. 225m) and
    # the enlarged next-turn row: shift the rows above up by <= NEXT_RAISE_PX and the next
    # row down by <= NEXT_DROP_PX, bounded so neither the top edge nor the lane row is touched.
    raise_top = 0.0
    drop_next = 0.0
    if next_big and next_row is not None and (dist_block is not None or turn_badge):
        raise_top = min(NEXT_RAISE_PX, max(0.0, y - NEXT_TOP_MIN))
        drop_next = min(NEXT_DROP_PX, max(0.0, NEXT_BOTTOM_MAX - (y + total_h)))
        y -= raise_top

    # draw distance
    if dist_block is not None:
        num = dist_block["num"]
        unit = dist_block["unit"]
        style = dist_block["style"]
        w_num = dist_block["w_num"]
        w_unit = dist_block["w_unit"]
        total_w = w_num + (4.0 + w_unit if unit else 0.0)
        x1 = int(round(CX_MID - total_w / 2.0))
        bb1 = draw_text(z, atlas, style, num, x1, y, WHITE, anchor=u"lt")
        bb = bb1
        if unit and bb1 is not None:
            bb2 = draw_text(z, atlas, u"c20", unit, x1 + w_num + 4.0, bb1[3], CYAN, anchor=u"lb")
            bb = union_bb(bb, bb2)
        z.add(u"dist", bb)
        y += h_dist + gap_v
    # draw turn badge
    if turn_badge:
        pad = cfg["pad_turn"]
        w = pill_layout(atlas, turn_badge, None, style=u"kr14", pad_l=pad, pad_r=pad)
        if not cfg.get("pill_border", True):
            w = atlas.text_w(u"kr14", turn_badge) + pad * 2
        bb, rect = draw_pill(z, atlas, turn_badge, CX_MID - w / 2.0, y, w, h=19, icon_name=None,
                             pad_l=pad, color=AMBER, style=u"kr14", border=cfg.get("pill_border", True))
        z.add(u"badge_unprotected", rect)
        y += h_badge + gap_v
    # draw next row
    if next_row is not None:
        y += raise_top + drop_next
        mw = next_row["mw"]
        blk = next_row["blk"]
        tw = blk["tw"] if blk else 0.0
        gap = next_row["gap"] if mw else 0.0
        total_w = (mw + gap if mw else 0.0) + tw
        sx = int(round(CX_MID - total_w / 2.0))
        row_h = h_next
        if next_row["mini"]:
            ms = atlas.sprite(next_row["mini"])
            my = int(round(y + (row_h - ms["h"]) / 2.0))
            bb = blit_mask(z, atlas, next_row["mini"], sx, my, CYAN)
            z.add(u"next_turn_arrow", bb)
        if blk is not None:
            tx = sx + (mw + gap if mw else 0.0)
            if blk["style"] == u"n13":
                tb = draw_text(z, atlas, u"n13", blk["num"], tx, y + (row_h - blk["h"]) / 2.0, CYAN, anchor=u"lt")
                z.add(u"next_turn_dist", tb)
            else:
                ty = y + (row_h - blk["h_num"]) / 2.0
                bb1 = draw_text(z, atlas, blk["style"], blk["num"], tx, ty, CYAN, anchor=u"lt")
                bb = bb1
                if blk["unit"] and bb1 is not None:
                    bb2 = draw_text(z, atlas, u"c20", blk["unit"], tx + blk["w_num"] + 3.0, bb1[3], CYAN, anchor=u"lb")
                    bb = union_bb(bb, bb2)
                z.add(u"next_turn_dist", bb)
        y += h_next + gap_v

    # ---- speed limit ring (fixed spot 238, 28)
    speed = packet.get(u"speed_limit_kmh")
    try:
        speed = int(speed or 0)
    except Exception:
        speed = 0
    if speed > 0:
        s_txt = u"%d" % speed
        sbb = blit_mask_centered(z, atlas, u"speed_disc", SPEED_CX, SPEED_CY, WHITE)
        style = u"c24" if len(s_txt) <= 2 else u"c17"
        draw_text(z, atlas, style, s_txt, SPEED_CX, SPEED_CY, 0, anchor=u"cm")  # punch out digits (transparent)
        sbb = union_bb(sbb, blit_mask_centered(z, atlas, u"speed_ring", SPEED_CX, SPEED_CY, RED))
        z.add(u"speed_circle_%s" % s_txt, sbb)

    # ---- camera / enforcement badge (bottom right)
    cam_badge_text = None
    cam_icon = None
    if packet.get(u"camera_present") or (packet.get(u"camera_dist_m") not in (None, -1)) or (packet.get(u"camera_type") not in (None, 0)):
        lab = cam_label(packet.get(u"camera_type"), packet.get(u"camera_type_label"))
        dd = fmt_dist(packet.get(u"camera_dist_m"))
        if lab or dd:
            cam_badge_text = (lab + (u" " + dd if dd else u"")) if lab else dd
            cam_icon = u"ico_camera"
    if cam_badge_text is None and (packet.get(u"sub_badge_type") or u"") == u"tunnel":
        dd = fmt_dist(packet.get(u"sub_badge_dist_m"))
        cam_badge_text = u"터널" + ((u" " + dd) if dd else u"")
        cam_icon = u"ico_tunnel"
    if cam_badge_text:
        _place_side_badge(z, atlas, cam_badge_text, cam_icon if cfg["cam_icon"] else None, cfg["pad_cam"],
                          border=cfg.get("pill_border", True))

    # ---- lane row
    kinds = _lane_items(atlas, packet)
    if kinds:
        hp_w = float(atlas.sprite(u"lane_hp")["w"])
        avail = 276.0 - COL_L
        g0, b0 = cfg["gap"], cfg["boxgap"]
        configs = [(g0, b0, cfg["div"], cfg["ell"], cfg["hp"]),
                   (max(6.0, g0 * 0.75), max(3.0, b0 - 1.0), cfg["div"], cfg["ell"], cfg["hp"]),
                   (6.0, 2.0, False, True, True), (6.0, 2.0, False, False, True),
                   (5.0, 2.0, False, False, False)]
        chosen = None
        for lcfg in configs:
            items, total = _lane_measure(atlas, kinds, lcfg[0], lcfg[1], hp_w, lcfg[2], lcfg[3], lcfg[4])
            if total <= avail:
                chosen = (items, total, lcfg)
                break
        if chosen is None:
            items, total = _lane_measure(atlas, kinds, 5.0, 2.0, hp_w, False, False, False)
            chosen = (items, total, (5.0, 2.0, False, False, False))
        items, total, lcfg = chosen
        widths = {u"arrow": 9.0, u"box": 17.0, u"div": 2.0, u"ell": 11.0, u"hp": hp_w}
        x = 276.0 - total
        lane_cy = 101.5
        for i, k in enumerate(items):
            wv = widths[k]
            if k == u"arrow":
                mh = atlas.sprite(u"lane_arrow")["h"]
                bb = blit_mask(z, atlas, u"lane_arrow", x, lane_cy - mh / 2.0 + 0.5, LANE)
                z.add(u"lane_arrow_%d" % i, bb)
            elif k == u"box":
                mh = atlas.sprite(u"lane_box")["h"]
                bb = blit_mask(z, atlas, u"lane_box", x, lane_cy - mh / 2.0, CYAN)
                z.add(u"lane_box_%d" % i, bb)
            elif k == u"div":
                mh = atlas.sprite(u"lane_div")["h"]
                bb = blit_mask(z, atlas, u"lane_div", x, lane_cy - mh / 2.0, DIV)
                z.add(u"lane_div_%d" % i, bb)
            elif k == u"ell":
                mh = atlas.sprite(u"lane_ell")["h"]
                bb = blit_mask(z, atlas, u"lane_ell", x, lane_cy - mh / 2.0, LANE)
                z.add(u"lane_ell_%d" % i, bb)
            elif k == u"hp":
                mh = atlas.sprite(u"lane_hp")["h"]
                bb = blit_mask(z, atlas, u"lane_hp", x, lane_cy - mh / 2.0, LANE)
                z.add(u"lane_hp", bb)
            x += wv
            if i + 1 < len(items):
                nxt = items[i + 1]
                if k == u"box" and nxt == u"box":
                    x += lcfg[1]
                elif nxt == u"hp":
                    x += 5.0
                else:
                    x += lcfg[0]
    return z


def cfg_gap(level):
    return (15.0, 12.0, 9.0, 6.0)[min(level, 3)]


def cfg_boxgap(level):
    return 5.0 if level == 0 else (4.0 if level == 1 else (3.0 if level == 2 else 2.0))


def _split_dist(txt):
    """'180m' -> ('180','m'); '1.2km' -> ('1.2','km')"""
    if txt.endswith(u"km"):
        return txt[:-2], u"km"
    if txt.endswith(u"m"):
        return txt[:-1], u"m"
    return txt, u""


def _next_dist_block(atlas, txt, max_w, styles=None):
    """v1.0.19 next-row distance block: Chakra digits (c30 -> c24 -> c17) + c20 unit.

    Old row: n13 13 px (ink 9 px, 26 px wide for '69m').  New: c30 ink 21 px + c20 unit
    ('69m' = 36 + 3 + 16 = 55 px), falling back to c24 / c17 / n13 when the middle column
    (COL_L..COL_R = 114 px) is too narrow for the mini arrow + text.
    """
    if not txt:
        return None
    num, unit = _split_dist(txt)
    for big in (styles or NEXT_DIST_STYLES):
        if big == u"n13":
            continue
        if atlas.missing_glyphs(big, num):
            continue
        if unit and atlas.missing_glyphs(u"c20", unit):
            continue
        w_num = atlas.text_w(big, num)
        w_unit = atlas.text_w(u"c20", unit) if unit else 0.0
        tw = w_num + (3.0 + w_unit if unit else 0.0)
        h_num = atlas.text_h(big, num)
        h_unit = atlas.text_h(u"c20", unit) if unit else 0.0
        if tw <= max_w:
            return {"style": big, "num": num, "unit": unit, "w_num": w_num, "w_unit": w_unit,
                    "tw": tw, "h_num": h_num, "h": max(h_num, h_unit)}
    tw = atlas.text_w(u"n13", txt)
    return {"style": u"n13", "num": txt, "unit": u"", "w_num": tw, "w_unit": 0.0,
            "tw": tw, "h_num": atlas.text_h(u"n13", txt), "h": atlas.text_h(u"n13", txt)}


def _place_side_badge(z, atlas, text, icon_name, pad=5.0, border=True):
    """Bottom-right amber badge; tries y = 54 then 74, then narrower variants; never overlaps."""
    def try_place(txt, icon, pads, y_candidates):
        w = pill_layout(atlas, txt, icon, style=u"kr14", pad_l=pads, pad_r=pads, icon_gap=3.0)
        if not border:
            w = (atlas.text_w(u"kr14", txt) if txt else 0.0) + pads * 2
        x0 = 278.0 - w
        if x0 < COL_L:
            return None
        for y in y_candidates:
            rect = (x0, y, 278.0, y + 19.0)
            if _rect_free(z, rect):
                return (txt, icon, pads, x0, y, w)
        return None

    attempts = [(text, icon_name, pad)]
    if icon_name:
        attempts.append((text, None, pad))
    if u" " in text:
        head, tail = text.rsplit(u" ", 1)
        attempts.append((tail, icon_name, pad))
        attempts.append((tail, None, 4.0))
    for txt, ic, pd in attempts:
        res = try_place(txt, ic, pd, (54.0, 74.0))
        if res is not None:
            txt, ic, pd, x0, y0, w = res
            bb, rect = draw_pill(z, atlas, txt, x0, y0, w, h=19, icon_name=ic, pad_l=pd,
                                 icon_gap=3.0, color=AMBER, style=u"kr14", border=border)
            z.add(u"badge_cam", rect)
            return rect
    raise RuntimeError("no free slot for side badge: %r" % (text,))


def _rect_free(z, rect):
    x0, y0, x1, y1 = rect
    if y0 < 0 or y1 > z.h or x0 < 0 or x1 > z.w:
        return False
    for _n, b in z.elems:
        if b[0] < x1 and x0 < b[2] and b[1] < y1 and y0 < b[3]:
            return False
    return True


# =========================================================================== Bottom Aux (200 x 32, exact 2 colours)
def build_aux(atlas, packet):
    z = Zone(u"aux", WAUX, HAUX)
    pct = packet.get(u"route_progress_pct")
    if pct is None:
        pct = packet.get(u"progress_pct")
    if pct is None:
        pct = packet.get(u"progress")
    try:
        pct = float(pct) if pct is not None else 0.0
    except Exception:
        pct = 0.0
    frac = max(0.02, min(0.98, pct / 100.0))

    # 1) white frame + quarter ticks (full 200x32 mask)
    blit_mask(z, atlas, u"aux_frame", 0, 0, WHITE)
    # 2) orange progress fill x 4 .. px_i-1
    px_i = int(round(AUX_X0 + frac * (AUX_X1 - AUX_X0)))
    end_x = px_i - 1
    w_fill = end_x - int(AUX_X0)
    if w_fill >= 8:
        blit_mask(z, atlas, u"aux_fill_l", AUX_X0, 11, AMBER)
        for i in range(4, w_fill - 4):
            blit_mask(z, atlas, u"aux_fill_m", AUX_X0 + i, 11, AMBER)
        blit_mask(z, atlas, u"aux_fill_r", end_x - 4, 11, AMBER)
    else:
        for i in range(max(2, w_fill)):
            blit_mask(z, atlas, u"aux_fill_m", AUX_X0 + i, 11, AMBER)
    # 3) white position marker (clamped inside frame)
    mx = max(1, min(196, px_i - 1))
    blit_mask(z, atlas, u"aux_marker", mx, 2, WHITE)
    z.add(u"aux_route_gauge", (1, 2, 199, 30))
    return z


# =========================================================================== encode / verify / budget loop
def encode_zone(zone):
    px = zone.buf
    rle = nbt_rle32.rle32_encode(px)
    # v1.0.1 (QNX Python 2.7 hotfix): the frozen nbt_rle32.rle32_decode indexes its stream argument
    # (stream[i] & 0x80).  On Py2 `bytes` is `str` and str[i] is a 1-char str -> TypeError; bytearray
    # indexes to int on both Py2.7 and Py3 and is accepted as-is by the frozen core, so nbt_rle32.py
    # stays byte-identical (SHA-256 c072bb46...86d5).
    dec = nbt_rle32.rle32_decode(bytearray(rle), max_pixels=len(px))
    if len(dec) != len(px):
        raise AssertionError("decode length mismatch %d != %d (%s)" % (len(dec), len(px), zone.name))
    for i in range(len(px)):
        if (dec[i] & 0xFFFFFFFF) != (px[i] & 0xFFFFFFFF):
            raise AssertionError("rle32 round-trip mismatch at %d (%s)" % (i, zone.name))
    alphas = set()
    colors = set()
    for c in px:
        if c != 0:
            alphas.add((c >> 24) & 0xFF)
            colors.add(c)
            if c >> 24 != 0xFF:
                raise AssertionError("non-binary alpha in %s: %08X" % (zone.name, c))
    info = {
        "inst": zone.name,
        "size_px": [zone.w, zone.h],
        "rle_bytes": len(rle),
        "c05_payload_bytes": len(rle) + 10,
        "opaque_pixels": sum(1 for c in px if c != 0),
        "n_colors": len(colors),
        "colors": ["0x%08X" % c for c in sorted(colors)],
        "elements": [{"name": n, "bbox": list(b)} for n, b in zone.elems],
        "overlaps": [list(map(str, o)) for o in zone.overlaps()],
        "rle_sha256": hashlib.sha256(rle).hexdigest(),
    }
    return rle, info


def render_packet(packet, atlas=None, max_level=5):
    """Render one HudDisplayPacket dict -> dict of 3 zones with pixels + NBT_RLE32 bytes."""
    atlas = atlas or get_atlas()
    res = {}
    # ---- 0x18 (with trimming loop if over budget - practically never needed)
    z18 = build_18(atlas, packet)
    rle18, info18 = encode_zone(z18)
    if len(rle18) > BUDGET_18:
        raise AssertionError("0x18 over budget: %d > %d" % (len(rle18), BUDGET_18))
    res[u"0x18"] = {"w": W18, "h": H18, "px": z18.buf, "rle": rle18, "info": info18, "level": 0}

    # ---- 0x2C with auto-simplify ladder (L0 full -> L5 minimal ornament)
    # v1.0.19: at each level the enlarged next-turn row is tried first; if it does not fit, the
    # legacy small next row is tried at the SAME level before degrading the main arrow further.
    last = None
    _done = False
    for lv in range(0, max_level + 1):
        for _big in (True, False):
            z2c = build_2c(atlas, packet, level=lv, next_big=_big)
            rle2c, info2c = encode_zone(z2c)
            last = (z2c, rle2c, info2c, lv)
            if len(rle2c) <= BUDGET_2C:
                _done = True
                break
        if _done:
            break
    z2c, rle2c, info2c, lv = last
    if len(rle2c) > BUDGET_2C:
        raise AssertionError("0x2C over budget after auto-simplify: %d > %d" % (len(rle2c), BUDGET_2C))
    if info2c["overlaps"]:
        raise AssertionError("0x2C bbox overlap: %r" % (info2c["overlaps"],))
    info2c["simplify_level"] = lv
    res[u"0x2C"] = {"w": W2C, "h": H2C, "px": z2c.buf, "rle": rle2c, "info": info2c, "level": lv}

    # ---- Bottom Aux (exact 2 colours #FFFFFF / #FF8A00 only)
    zaux = build_aux(atlas, packet)
    rleaux, infoaux = encode_zone(zaux)
    cols = set(infoaux["colors"])
    if cols != {"0xFFFFFFFF", "0xFFFF8A00"}:
        raise AssertionError("aux must be exact 2 colours (#FFFFFF, #FF8A00): %r" % (cols,))
    if infoaux["overlaps"]:
        raise AssertionError("aux overlap")
    res[u"aux"] = {"w": WAUX, "h": HAUX, "px": zaux.buf, "rle": rleaux, "info": infoaux, "level": 0}
    return res


# =========================================================================== CLI
def _write_outputs(res, out_dir, preview=False):
    if not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    names = {u"0x18": "nav_0x18.rle32", u"0x2C": "nav_0x2C.rle32", u"aux": "nav_aux.rle32"}
    manifest = {"schema": "f10-hud-3zone-render-v1", "zones": {}}
    for k, fn in names.items():
        z = res[k]
        with open(os.path.join(out_dir, fn), "wb") as fp:
            fp.write(z["rle"])
        info = dict(z["info"])
        info["file"] = fn
        manifest["zones"][k] = info
        if preview:
            png = os.path.join(out_dir, fn.replace(".rle32", "_1x.png"))
            nbt_rle32.write_preview_png(png, z["w"], z["h"], z["px"], 0x000000)
    manifest["budget"] = {
        "0x18_ok": res[u"0x18"]["info"]["rle_bytes"] <= BUDGET_18,
        "0x2C_ok": res[u"0x2C"]["info"]["rle_bytes"] <= BUDGET_2C,
        "0x18_bytes": res[u"0x18"]["info"]["rle_bytes"],
        "0x2C_bytes": res[u"0x2C"]["info"]["rle_bytes"],
        "aux_bytes": res[u"aux"]["info"]["rle_bytes"],
        "simplify_level": res[u"0x2C"]["level"],
    }
    manifest["total_overlaps"] = sum(len(res[k]["info"]["overlaps"]) for k in names)
    with io.open(os.path.join(out_dir, "render_manifest.json"), "w", encoding="utf-8") as fp:
        fp.write(json.dumps(manifest, ensure_ascii=False, indent=1))
    return manifest


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    json_path = None
    out_dir = None
    preview = False
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--json":
            i += 1
            json_path = argv[i]
        elif a == "--out":
            i += 1
            out_dir = argv[i]
        elif a == "--preview-1x":
            preview = True
        elif a in ("-h", "--help"):
            print(__doc__)
            return 0
        elif json_path is None and a != "-":
            json_path = a
        i += 1
    if json_path is None:
        print("usage: render_packet_3zone.py --json packet.json --out outdir/", file=sys.stderr)
        return 2
    if json_path == "-":
        raw = sys.stdin.buffer.read() if hasattr(sys.stdin, "buffer") else sys.stdin.read()
    else:
        raw = open(json_path, "rb").read()
    text = raw.decode("utf-8") if isinstance(raw, bytes) else raw
    packet = json.loads(text)
    # allow {"packet": {...}} wrapper too
    if isinstance(packet, dict) and "packet" in packet and isinstance(packet["packet"], dict) \
            and "arrow_code" not in packet:
        packet = packet["packet"]
    res = render_packet(packet)
    if out_dir is None:
        out_dir = os.path.join(os.getcwd(), "nav_out")
    man = _write_outputs(res, out_dir, preview=preview)
    print("0x18: %5d B (budget %d) | 0x2C: %5d B (budget %d, simplify L%d) | aux: %4d B | overlaps: %d -> %s" % (
        man["budget"]["0x18_bytes"], BUDGET_18, man["budget"]["0x2C_bytes"], BUDGET_2C,
        man["budget"]["simplify_level"], man["budget"]["aux_bytes"], man["total_overlaps"], out_dir))
    return 0


if __name__ == "__main__":
    sys.exit(main())
