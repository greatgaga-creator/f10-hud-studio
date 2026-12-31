# -*- coding: utf-8 -*-
"""parked_drive_renderer_v492.py — F10 HUD AllInOne v1.0.19 / hud_mode_auto.py v4.9.2
PURE RENDERING + LAYOUT EXCERPT (PARKED · DRIVE · 6WB).

Source: F10_HUD_AllInOne_Installer_v1.0.19.zip -> afternoon_kit_v4_7/hud_mode_auto.py
        (KIT_VERSION "4.9.2 (2026-12-31)") — verbatim line blocks, nothing rewritten.
Public copy for the design review: config/MOST/daemon/telemetry/CLI code is omitted;
every block below carries its original line range `# --- [hud_mode_auto.py Lxxx-Lyyy ...] ---`
so a reviewer can cite `hud_mode_auto.py:LINE` exactly as in the full file.

WHAT LIVES WHERE (original hud_mode_auto.py line numbers)
---------------------------------------------------------
  L231-437   imports, zone sizes (0x18 286x42 / 0x2C 286x115), the whole colour palette
             (HUD 3-zone + PARKED v3 + DRIVE B47 5-stage RPM + 6WB dual-zone cluster),
             PARKED oil-gauge arc stops (ARC_STOPS / ARC_* geometry)
  L957-1261  value formatters (_fmt_*), ITEM_DEFS, GAUGE_DEFS (PARKED gauge scales),
             gauge_zone_color, GEAR_MAP, format_gear_display (digit-only 1..8),
             format_rpm
  L1482-1534 write_preview_png (host preview compositor, bg #1C1F26 = DRIVE_PREVIEW_BG)
  L1536-2577 PARKED + DRIVE + 6WB renderers  <-- the design code
      L1564-1683  _fmt_gauge_num, _mix_white, _rect_fill, _icon_tight, _blit_icon_ink,
                  _blit_at_home, _draw_text_ink, _blit_string_ink
      L1684-1873  _lerp_hex, drive_zone_color, drive_off_color, drive_glow_color,
                  drive_gear_color, gear_badge_color, _gear_core, _draw_gear_tag
      L1874-1937  parked_number, oil_temp_frac, oil_tip_facet, oil_tip_color,
                  oil_needle_temp, _parked_avg, _parked_oil, _parked_grid_values
      L1812-1836  PARKED_W/H, PARKED_TOP_W/H, PARKED_SAFE_TOP=12 (real-car top margin)
      L1938-2151  render_parked_18 (0x18 연비 strip), _draw_gauge_numeral, _draw_oil_gauge,
                  _draw_grid_cell
      L2152-2215  render_parked_2c (0x2C oil gauge + 2x2 grid), render_parked
      L2169-2190  DRIVE_W/H, DRIVE_TOP_W/H, DRIVE_RPM_MAX, DRIVE_SEGMENTS=20 ...
      L2216-2305  b47_rpm_stage (B47 5-stage RPM colour), gear_fixed_color,
                  drive_lit_segments, drive_metrics, _drive_values
      L2306-2429  render_drive_18 (RPM digits + gear badge), render_drive_2c (tach bars),
                  render_drive
      L2431-2577  cluster_metrics, render_cluster (single bitmap), render_cluster_18_dual_gear
                  (6WB 0x18/0x19 bitmap: panel + ///M + gear), render_cluster_18_dual,
                  cluster_vector_speed (0x1F/0x20 21D vector large speed digits)

COMPANION MODULES (not included here — pre-baked sprite/glyph data, binary)
--------------------------------------------------------------------------
  m_hud_atlas.py   (ATL)  RLE32-FLAT pre-baked HUD sprite/glyph atlas used by PARKED/DRIVE/6WB
                          (kr/pn/un glyph styles, ico_fuel/avg/dpf/oil/cool/bat, pk2_* bars,
                          g_tick_40..140, g_needle_40..140, m_logo_pk, m_logo_6wb, gear frames ...)
  m_v46_gauge.py   (GAUGE) PARKED v3 oil-gauge arc band pixel table
  m_6wb_vector.py  (M6V)   v4.7 baked 0x1F/0x20 21D vector polygons (speed digits 124 px, ///M h=22)
  nbt_rle32.py             NBT_RLE32 encoder used by both HUD and cluster bitmaps

OMITTED IN THIS EXCERPT (line markers `# --- [omitted ...] ---` show where)
-------------------------------------------------------------------------
  module docstring, config loaders, JSON/telemetry readers, quantise/resample helpers,
  detect_nav/decide_mode, sport + F303 feed, MOST link (HudLink), daemon loop, CLI.

Note: the excerpt is for reading/design only — it imports the companion modules above
and is not meant to be executed standalone.  No credentials, no personal data, no local
absolute paths (only device-side paths appear in comments such as /fs/ram3).
"""


# --- [omitted hud_mode_auto.py L1-L230 — hud_mode_auto.py module docstring (change history) — see review/01_ALLINONE_v1.0.19_SUMMARY.md] ---


# --- [hud_mode_auto.py L231-L437 — imports + AllInOne v1.0.19 layout constants, zone sizes, colour palette, PARKED oil-gauge arc stops, 6WB cluster palette] ---

from __future__ import print_function, division

import os
import sys
import time
import signal
import math
import struct
import zlib

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import nbt_rle32
import m_hud_atlas as ATL
import m_v46_gauge as GAUGE
import m_6wb_vector as M6V

KIT_VERSION = "4.9.2 (2026-12-31)"

DEFAULT_WIDTH = 286
DEFAULT_HEIGHT = 115
DEFAULT_INST = 0x2C
HUD_TOP_INST = 0x18               # v4.6 3-zone: top bitmap 0x18 (286x42) under the same frame 0x26
HUD_TOP_WIDTH = 286
HUD_TOP_HEIGHT = 42
HUD_CONTAINER_INST = 0x17
DEFAULT_FRAME = 0x26
DEFAULT_ONCE_SECONDS = 15

# v4.8: daemon anti-blink gate (PARKED 3 s floor + temp hysteresis) and cluster pacing
PARKED_MIN_SEND_MS = 3000.0
DRIVE_MIN_SEND_MS = 1500.0          # v4.9.2: was 800 ms (owner #20423 flicker; 1.5 s recommended)
PARKED_TEMP_HYST_C = 2
PARKED_GATE_KEYS = ("oil", "cool", "soot", "fuel", "avg", "battery", "ext")
# v4.9.2: 0xC05 ResultAck wait cap (was answer_timeout 2.0 s) + DRIVE RPM deadband
ACK_TIMEOUT_SECONDS = 1.0
DRIVE_RPM_DEADBAND = 10.0           # rpm; wider jitter is held, 0 <-> positive always sends

CLUSTER_TERM_INST = 0x00
CLUSTER_CONTAINER_INST = 0x17
CLUSTER_BITMAP_A = 0x18
CLUSTER_BITMAP_B = 0x19
CLUSTER_WIDTH = 305
CLUSTER_HEIGHT = 44
# v4.7 Dual-Zone cluster: 0x1F/0x20 221x158 21D vector speed plane
CLUSTER_VEC_ENABLE = 1
CLUSTER_VEC_A = 0x1F
CLUSTER_VEC_B = 0x20
CLUSTER_WHITE_IDX = 0x04
CLUSTER_VEC_REFRESH_MS = 400.0
CLUSTER_DUAL_GEAR_GAP = 26      # gap between ///M ink and gear frame ink (approved preview)
CLUSTER_DUAL_GEAR_Y = 4         # gear frame top row in the 44 px strip (approved preview)
CLUSTER_DUAL_LOGO_H = 22        # ///M vector height in the dual top strip (approved preview)

# --------------------------------------------------------------------------- v4.4 neon palette (0xAARRGGBB, alpha 0 = transparent)
CLEAR = 0x00000000
WHITE = 0xFFFFFFFF
ICE = 0xFFF2F7FF
SKY = 0xFF38BDF8
CYAN = 0xFF22D3EE
CYAN_SOFT = 0xFF8FE3FF
ORANGE = 0xFFFF6B1A
AMBER = 0xFFFFB020
GREEN = 0xFF2CEB68
MINT = 0xFF22E0A8
RED = 0xFFFF2438
PINK = 0xFFF472B6
VIOLET = 0xFFA78BFA
MUTED = 0xFF8A93A6
DARK_INK = 0xFF05121F

# BMW ///M tricolor (brief IMG_1057 hexes)
M_LIGHT = 0xFF0099E5              # BMW M light blue
M_BLUE = 0xFF1D3F9E               # BMW M dark blue
M_RED = 0xFFE22718                # BMW M red

# ---- DRIVE (IMG_1057) palette
RPM_CORE = 0xFFFFF6E8             # big RPM digits: warm white core
RPM_LABEL = 0xFFFFE2C0            # small italic 'RPM' label
RPM_GLOW_LOW = 0xFFFF8A1E         # amber neon glow (below redline)
RPM_GLOW_HIGH = 0xFFFF2438        # crimson neon glow (at/above redline)
GEAR_GREEN = 0xFF2CEB68           # emerald neon gear frame + glow
GEAR_GREEN_CORE = 0xFFF2FFF2      # gear glyph core (green-white)
GEAR_RED = 0xFFFF2438             # crimson neon gear frame + glow
GEAR_RED_CORE = 0xFFFFF2F0        # gear glyph core (red-white)
GEAR_AMBER = 0xFFFFB020           # (kept: legacy alias, unused by v4.3 gear logic)
GEAR_MUTED = 0xFF9AA3B4
DEMO_CORE = 0xFFFFD9A6            # [ DEMO ] text
DEMO_LINE = 0xFFFFB454            # [ DEMO ] corner brackets
FADE_LINE = 0xFFFFC27A            # fading accent lines beside RPM
RAIL_DIM = 0xFF7E8899             # inactive (short) top rail
RULER_TICK = 0xFF6C7788           # micro ruler ticks
RULER_TICK_MAJOR = 0xFF9AA6B8     # ticks on the 1,000 rpm marks
MARK_LIT = 0xFFF4F7FF             # 1..6 label lit
MARK_DIM = 0xFF8D96A6             # 1..6 label unlit
X1000_COLOR = 0xFF8D96A6          # 'x1000 r/min'
DRIVE_OFF = 0xFF6F7787            # inactive segment outline (zones 0-4,999)
DRIVE_OFF_RED = 0xFF7A2B33        # inactive segment outline (redline zone)
DRIVE_OFF_FILL = 0xFF3A414D       # inactive segment faint fill
DRIVE_OFF_FILL_RED = 0xFF4A2026   # inactive segment faint fill (redline zone)
DRIVE_PREVIEW_BG = 0x1C1F26       # v4.5 preview composite bg (brief; v4.4 was 0x0B0D12)

# IMG_1057 gauge zone anchors (brief v4.3)
ZONE_ICE = 0xFFFFFFFF             # 0 rpm: crisp ice white
ZONE_SKY = 0xFF38BDF8             # 3,000 rpm: sky blue
ZONE_YELLOW = 0xFFFFD43B          # 3,000 rpm: vivid yellow-amber
ZONE_GOLD = 0xFFFFA818            # 4,000 rpm: deep amber
ZONE_ORANGE = 0xFFFF6B1A          # 5,000 rpm: intense orange
ZONE_CRIMSON = 0xFFFF1F3A         # 5,000 rpm: blazing neon crimson
ZONE_CRIMSON_HI = 0xFFFF3B55      # 6,000 rpm: hot crimson

# ---- PARKED palette (shares the same design language)
PARK_TICK = 0xFF5F6979            # zone ticks above parked bars
TRACK_REF = 0xFFE8F2FF            # AVG reference mark

# ---- v4.5 FINAL PARKED — owner design #14076 (per-metric neon colours)
PK_C_FUEL = 0xFF00CFFF            # FUEL        cyan
PK_C_AVG = 0xFF22E568             # FUEL ECONOMY green
PK_C_DPF = 0xFFFFB020             # DPF         amber / gold
PK_C_OIL = 0xFFFF4D2D             # OIL         red-orange
PK_C_COOL = 0xFF2B8CFF            # COOLANT     blue
PK_C_BAT = 0xFFFFD426             # BATTERY     yellow
PK_DIM_CELL = 0xFF4B5464          # unlit bar cell (dark neutral)
PK_LINE_COLOR = 0xFFE9EEF5        # bottom white connector polyline
PK_NUM_CORE = 0xFFF7FBFF          # big numeral white core (thin neon ring behind)

# ---- v4.6 3-zone palette (PARKED v3 + 3-zone DRIVE + fixed gear colours)
RED_DPF = 0xFFFF3B30              # v4.6: DPF cell = RED (#FF3B30) - was amber #FFB020
PK_C_DPF = RED_DPF                # DPF icon / label / numeral / unit / lit bar cells
PK18_WHITE = 0xFFFFFFFF           # 0x18 ticks / needle
PK_ICE = 0xFFE8F2FF               # gauge major ticks
PK_TRACK = 0xFF2C3440             # v3 progressive-fill empty arc track (dark slate)
PK_DIVIDER = 0xFF5F6979           # 2x2 grid crosshair dividers
PK_TICK_MINOR = 0xFF8A94A6
PK_SCALE_LABEL = 0xFF9AA6B8       # gauge 40 / 140 labels
PK_C_NORMAL = 0xFF22E568          # 90 C emerald normal tick
# B47 daily-driving 5-stage RPM curve (DRIVE 0x18)
ST_IDLE = 0xFF7DD3FC
ST_SKY = 0xFF38BDF8
ST_GREEN = 0xFF22E568
ST_AMBER = 0xFFFF9F1C
ST_RED = 0xFFFF3B30
# fixed gear colours (NEVER follow the RPM colour)
GEAR_PN = 0xFF22E568              # P / N -> green
GEAR_R = 0xFFFF3B30               # R     -> red
GEAR_FWD = 0xFF2B9BFF             # forward digits 1..8 -> blue

# PARKED v3 oil gauge arc thermal stops (12 flat facets, 300 deg sweep 40..140 C)
ARC_STOPS = (
    (0.00, 0xFF22D3EE), (0.18, 0xFF38BDF8), (0.42, 0xFF22E568),
    (0.68, 0xFFFFD426), (0.86, 0xFFFF8A1E), (1.00, 0xFFFF3B30),
)
ARC_NDIR = 12
ARC_VMIN = 40.0
ARC_VMAX = 140.0
ARC_SWEEP_DEG = 300.0
ARC_A0_DEG = 120.0
ARC_CX = 59.0
ARC_CY = 62.0          # v4.9: 59 -> 62 (PARKED 0x2C safe top margin, see PARKED_SAFE_TOP)


def _arc_lerp(a, b, t):
    if t <= 0:
        return a
    if t >= 1:
        return b
    ar = (a >> 16) & 0xFF
    ag = (a >> 8) & 0xFF
    ab = a & 0xFF
    br = (b >> 16) & 0xFF
    bg = (b >> 8) & 0xFF
    bb = b & 0xFF
    r = int(round(ar + (br - ar) * t))
    g = int(round(ag + (bg - ag) * t))
    bl = int(round(ab + (bb - ab) * t))
    return 0xFF000000 | (r << 16) | (g << 8) | bl


def _make_arc_band_colors():
    out = []
    for i in range(ARC_NDIR):
        t = (i + 0.5) / float(ARC_NDIR)
        c = ARC_STOPS[-1][1]
        for k in range(len(ARC_STOPS) - 1):
            t0, c0 = ARC_STOPS[k]
            t1, c1 = ARC_STOPS[k + 1]
            if t <= t1:
                c = _arc_lerp(c0, c1, (t - t0) / (t1 - t0))
                break
        out.append(c)
    return out


ARC_BAND_COLORS = _make_arc_band_colors()

# ---- 6WB cluster palette
CLUSTER_BG = 0xFF070A10           # dark glass panel fill
CLUSTER_EDGE = 0xFF243040          # hairline panel edge
CLUSTER_GEAR = 0xFF2CEB68         # neon emerald gear frame
CLUSTER_GEAR_RED = 0xFFFF2438     # reverse gear = crimson
CLUSTER_GEAR_CORE = 0xFFF2FFF2
CLUSTER_SPEED_CORE = 0xFFFFFFFF   # big white speed digits
CLUSTER_SPEED_GLOW = 0xFF9FD8FF   # cool white-blue glow
CLUSTER_KMH = 0xFF8FE3FF          # ice-cyan italic km/h
CLUSTER_DIV = 0xFF34465A          # slanted divider


# --- [omitted hud_mode_auto.py L438-L453 — _log()] ---


# --- [hud_mode_auto.py L454-L459 — clamp() helper] ---

def clamp(v, lo, hi):
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


# --- [omitted hud_mode_auto.py L460-L647 — hex/size parsing, file read helpers, DEFAULT_CONF table, load_conf, cfg_float/cfg_int/cfg_hex] ---


# --- [hud_mode_auto.py L648-L660 — cfg_parked_items() — PARKED item key parsing] ---

def cfg_parked_items(cfg):
    raw = cfg.get("PARKED_ITEMS", DEFAULT_CONF["PARKED_ITEMS"])
    out = []
    if raw is None:
        return out
    for part in str(raw).split(","):
        k = part.strip().lower()
        if k:
            out.append(k)
    return out


# --------------------------------------------------------------------------- tiny JSON reader (no json import needed on QNX)


# --- [omitted hud_mode_auto.py L661-L956 — lenient JSON reader, SAMPLE_TRIP_TEXT, Telemetry class, load_telemetry, make_sample_telemetry] ---


# --- [hud_mode_auto.py L957-L1261 — value formatters, ITEM_DEFS / ITEM_ORDER / GAUGE_DEFS / GAUGE_REF / ITEM_UNITS, item_raw_value, format_item, gauge scale helpers, gauge_zone_color / parked_value_color, GEAR_MAP / gear_label / format_gear_display / gear_color, format_rpm] ---

_DEGREE = u"\u00b0"          # unicode on Py2 and Py3 (safe for the atlas key + UTF-8 output)


def _fmt_temp(v):
    return "%d%sC" % (int(round(v)), _DEGREE)


def _fmt_pct(v):
    return "%d%%" % int(round(v))


def _fmt_int(v):
    return "%d" % int(round(v))


def _fmt_dec1(v):
    return "%.1f" % float(v)


def _fmt_litre(v):
    return "%d L" % int(round(v))


def _fmt_fuel(v):
    """v4.5 FUEL value: compact litres, e.g. '51L'."""
    return "%dL" % int(round(v))


def _fmt_soot(v):
    """v4.5 SOOT value: DPF soot mass in grams, 1 decimal, e.g. '12.4g'."""
    return "%.1fg" % float(v)


def _fmt_km(v):
    return "%d km" % int(round(v))


def _fmt_avg(v):
    return "%.1f km/L" % float(v)


def _fmt_asp(v):
    return "%.1f km/h" % float(v)


# label, field (collapsed path style), formatter, accent colour
ITEM_DEFS = {
    # ---- v4.5 PARKED pages (owner final spec 2026-12-29)
    "oil": ("OIL", "engine.temperature.oil", _fmt_temp, AMBER),             # engine oil temp
    "cool": ("COOL", "engine.temperature.engine", _fmt_temp, CYAN),         # coolant / engine temp (DDE 461B)
    "battery": ("BAT", "sensors.battery", _fmt_pct, GREEN),                 # battery SoC %
    "fuel": ("FUEL", "sensors.fuel.tanklevel", _fmt_fuel, SKY),             # fuel in tank (L, 70 L tank)
    "avg": ("AVG", "driving.averageConsumption.averageConsumption1", _fmt_avg, CYAN),
    "soot": ("SOOT", "dpf.soot", _fmt_soot, GREEN),                          # DPF soot mass (DDE 44BE, g)
    # ---- v4.4 items kept as aliases / optional extras (not on the v4.5 default pages)
    "engine": ("ENG", "engine.temperature.engine", _fmt_temp, CYAN),        # v4.4 label for COOL
    "range": ("RNG", "sensors.fuel.range", _fmt_km, SKY),                  # remaining range (km)
    "tank": ("TNK", "sensors.fuel.tanklevel", _fmt_litre, SKY),             # v4.4 label for FUEL
    "ext": ("EXT", "sensors.temperatureExterior", _fmt_temp, CYAN_SOFT),    # exterior temp (header)
    "asp": ("ASP", "driving.averageSpeed.averageSpeed1", _fmt_asp, VIOLET),
}

ITEM_ORDER = ("oil", "cool", "battery", "fuel", "avg", "soot", "ext",
              "engine", "range", "tank", "asp")

# v4.1 PARKED gauge scales (user request 2026-12-29: internet-verified limits for F10 520d B47)
#   key -> (min, max, zone marks in same unit)
#   engine : coolant 0..120 C   cold <88 (blue; <70 cold) / normal 88..104 green /
#            105..109 amber / >=110 red            (B47 thermostat 88 C, target ~104 C)
#   oil    : engine oil 0..130 C cold <90 blue / 90..110 green /
#            111..119 amber / >=120 red            (B47 normal 90..110 C)
#   battery: SoC 0..100 %       <30 red / 30..59 amber / 60..100 green
#   range  : 0..1200 km         <100 red / 100..250 amber / >250 green
#   tank   : 0..70 L (official F10 520d tank) <10 red / 10..20 amber / >20 green
#   avg    : 0..25 km/L         <10 amber / 10..25 green, reference mark 16 km/L
#   cool   : coolant 0..120 C   (v4.5 label for engine)
#   fuel   : tank 0..70 L       (v4.5 label for tank)
#   soot   : DPF soot 0..45 g   green <20 / amber 20..38 / red >=38 (v4.5)
GAUGE_DEFS = {
    "engine": (0.0, 120.0, (70.0, 88.0, 105.0, 110.0)),
    "oil": (0.0, 130.0, (70.0, 90.0, 111.0, 120.0)),
    "battery": (0.0, 100.0, (30.0, 60.0)),
    "range": (0.0, 1200.0, (100.0, 250.0)),
    "tank": (0.0, 70.0, (10.0, 20.0)),
    "avg": (0.0, 25.0, (10.0,)),
    "asp": (0.0, 100.0, ()),
    "ext": (-30.0, 50.0, (0.0,)),
    # ---- v4.5
    "cool": (0.0, 120.0, (70.0, 88.0, 105.0, 110.0)),          # same scale as engine/coolant
    "fuel": (0.0, 70.0, (10.0, 20.0)),                         # same scale as tank
    # DPF soot mass (DDE 44BE = PFltLd_mSot, uint16 x 0.015259 g):
    #   0..45 g — 45 g = NBTmonitor DPF page "100 %" display reference (not an ECU limit);
    #   its 45 % (=20.25 g) / 85 % (=38.25 g) edges -> green <20 g, amber 20..38 g, red >=38 g.
    #   Basis: regen ends ~2.5-5 g; active-regen trigger ~24-30 g on B47 (26.4-30 g owner
    #   reports); >30-35 g suspect (Carly); 40-45 g hard-limit zone (regen can no longer start).
    "soot": (0.0, 45.0, (20.0, 38.0)),
}

# reference marks drawn brighter (avg: 16 km/L real-world F10 520d mixed)
GAUGE_REF = {"avg": 16.0}

# tiny unit captions shown under the value (items whose unit does not fit in 3 chars)
ITEM_UNITS = {
    "range": "km",
    "avg": "km/L",
    "asp": "km/h",
}


def sport_value(t, key):
    """Valid nbt_sport channel value (e.g. coolant 0x461B / oil 0x4517 / rpm 0x5955) or None."""
    s = getattr(t, "sport", None)
    if not isinstance(s, dict):
        return None
    v = s.get(key)
    if v is None:
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def item_raw_value(key, t):
    """Numeric value of a PARKED item: DDE nbt_sport (coolant/oil/soot) first, then CDS telemetry."""
    d = ITEM_DEFS.get(key)
    if d is None:
        return None
    v = None
    if key in ("engine", "cool"):
        v = sport_value(t, "coolant")
    elif key == "oil":
        v = sport_value(t, "oil")
    elif key == "soot":
        v = sport_value(t, "soot")          # DDE 44BE (F303 reader) — real-car test pending
    if v is None:
        v = t.num(d[1])
    return v


def format_item(key, t):
    """Return (label, value_text, accent_colour) or None when key is unknown."""
    d = ITEM_DEFS.get(key)
    if d is None:
        return None
    label, _field, fmt, col = d
    v = item_raw_value(key, t)
    if v is None:
        return (label, "--", col)
    return (label, fmt(v), col)


def gauge_def(key):
    """Return (min, max, zone_marks) for a PARKED gauge key or None."""
    return GAUGE_DEFS.get(key)


def gauge_fraction(key, v):
    """Clamped 0..1 position of value v on the key's gauge scale; None -> 0."""
    d = GAUGE_DEFS.get(key)
    if d is None or v is None:
        return 0.0
    lo, hi = d[0], d[1]
    if hi <= lo:
        return 0.0
    try:
        fv = float(v)
    except (TypeError, ValueError):
        return 0.0
    return clamp((fv - lo) / (hi - lo), 0.0, 1.0)


def gauge_value_at_fraction(key, frac):
    """Inverse of gauge_fraction (used for zone tick positions and tests)."""
    d = GAUGE_DEFS.get(key)
    if d is None:
        return 0.0
    lo, hi = d[0], d[1]
    return lo + (hi - lo) * clamp(float(frac), 0.0, 1.0)


def gauge_zone_color(key, v):
    """Zone colour (blue/green/amber/red) for the current gauge value. None -> MUTED."""
    if v is None:
        return MUTED
    if key in ("engine", "cool"):   # coolant C  (cold <88 blue, normal 88..104 green, 105..109 amber, >=110 red)
        if v < 88:
            return CYAN
        if v < 105:
            return GREEN
        if v < 110:
            return AMBER
        return RED
    if key == "oil":             # oil C      (cold <90 blue, normal 90..110 green, 111..119 amber, >=120 red)
        if v < 90:
            return CYAN
        if v < 111:
            return GREEN
        if v < 120:
            return AMBER
        return RED
    if key == "battery":         # SoC %      (red <30, amber 30..59, green 60..100)
        if v < 30:
            return RED
        if v < 60:
            return AMBER
        return GREEN
    if key == "range":           # km         (red <100, amber 100..250, green >250)
        if v < 100:
            return RED
        if v <= 250:
            return AMBER
        return GREEN
    if key in ("tank", "fuel"):  # litres     (red <10, amber 10..20, green >20)
        if v < 10:
            return RED
        if v <= 20:
            return AMBER
        return GREEN
    if key == "avg":             # km/L       (amber <10, green 10..25)
        if v < 10:
            return AMBER
        return GREEN
    if key == "soot":            # DPF soot g   (green <20, amber 20..38, red >=38 on 0..45 g)
        if v < 20:
            return GREEN
        if v < 38:
            return AMBER
        return RED
    if key == "asp":
        return VIOLET
    if key == "ext":
        return CYAN_SOFT
    return ICE


def parked_value_color(key, v):
    """Value / lit-gauge colour on the PARKED page (zone colour; None -> MUTED)."""
    return gauge_zone_color(key, v)


# --------------------------------------------------------------------------- gear

GEAR_MAP = {
    1: "N", 2: "R", 3: "P", 4: "D",
    5: "D1", 6: "D2", 7: "D3", 8: "D4", 9: "D5", 10: "D6", 11: "D7", 12: "D8",
}


def gear_label(gear_num):
    if gear_num is None:
        return "--"
    try:
        g = int(gear_num)
    except (TypeError, ValueError):
        return "--"
    if g in GEAR_MAP:
        return GEAR_MAP[g]
    if g == 0:
        return "--"
    return "G%d" % g            # e.g. 13+ is not mapped yet -> show raw number, never guess


def format_gear_display(g):
    """v4.5 FINAL gear-number-only rule (owner #14076, 2026-12-29).

    Forward gears show ONLY the step digit — NO D/M/S prefix:
        D1..D8 -> 1..8   M1..M8 -> 1..8   S1..S8 -> 1..8
    P, R, N stay P / R / N; plain D (no step) stays D; unknown stays as-is.
    Used by BOTH the HUD DRIVE card and the 6WB cluster.
    """
    if g is None:
        return "--"
    s = "%s" % (g,)
    s = s.strip().upper()
    if len(s) == 2 and s[0] in ("D", "M", "S") and s[1] in "12345678":
        return s[1]
    return s


def gear_color(g):
    """v4.3 legacy alias: neon emerald for everything but reverse (crimson) / unknown (muted)."""
    if not g:
        return MUTED
    if g == "R":
        return RED
    if g.startswith("--") or g.startswith("?"):
        return MUTED
    return GREEN


def format_rpm(v):
    """2450 -> '2,450' (thousands separator, bitmap font has a comma glyph)."""
    n = int(round(float(v)))
    if n < 0:
        n = 0
    s = "%d" % n
    out = ""
    while len(s) > 3:
        out = "," + s[-3:] + out
        s = s[:-3]
    return s + out


# --------------------------------------------------------------------------- pixel helpers (v4.3)


# --- [omitted hud_mode_auto.py L1262-L1262 — blank] ---


# --- [hud_mode_auto.py L1263-L1342 — pixel helpers: image_stats, blend_px, vline, hline, tint, lighten, blit_glow] ---

def image_stats(px):
    """(opaque-ish count, fully transparent count).  alpha > 0 counts as drawn."""
    drawn = 0
    clear = 0
    for c in px:
        if (c >> 24) & 0xFF:
            drawn += 1
        else:
            clear += 1
    return drawn, clear


def blend_px(px, idx, color, alpha=255):
    """Composite `color` (0xAARRGGBB) with extra `alpha` (0..255) over px[idx]."""
    ca = (color >> 24) & 0xFF
    sa = (ca * alpha) // 255
    if sa <= 0:
        return
    ATL._over_px(px, idx, sa, (color >> 16) & 0xFF, (color >> 8) & 0xFF, color & 0xFF)


def vline(px, w, h, x, y0, y1, color, alpha=255):
    """1 px vertical line [y0, y1) at x, alpha-blended."""
    x = int(x)
    if x < 0 or x >= w:
        return
    if y0 < 0:
        y0 = 0
    if y1 > h:
        y1 = h
    for y in range(int(y0), int(y1)):
        blend_px(px, y * w + x, color, alpha)


def hline(px, w, h, x0, x1, y, color, alpha=255):
    """1 px horizontal line [x0, x1) at y, alpha-blended."""
    y = int(y)
    if y < 0 or y >= h:
        return
    if x0 < 0:
        x0 = 0
    if x1 > w:
        x1 = w
    base = y * w
    for x in range(int(x0), int(x1)):
        blend_px(px, base + x, color, alpha)


def tint(color, num=55, den=100):
    """Scale RGB by num/den keeping alpha (dim twins for shadows / off states)."""
    r = (((color >> 16) & 0xFF) * num) // den
    g = (((color >> 8) & 0xFF) * num) // den
    b = ((color & 0xFF) * num) // den
    if r > 255:
        r = 255
    if g > 255:
        g = 255
    if b > 255:
        b = 255
    return (color & 0xFF000000) | (r << 16) | (g << 8) | b


def lighten(color, num=50, den=100):
    """Mix RGB toward white by num/den keeping alpha."""
    r = (color >> 16) & 0xFF
    g = (color >> 8) & 0xFF
    b = color & 0xFF
    r = r + ((255 - r) * num) // den
    g = g + ((255 - g) * num) // den
    b = b + ((255 - b) * num) // den
    return (color & 0xFF000000) | (r << 16) | (g << 8) | b


def blit_glow(px, w, h, name, x, y, color, alpha):
    """Blit a padded glow sprite whose base origin is (x, y) (uses its own ox/oy)."""
    m = ATL.entry_meta(name)
    if m is None:
        return
    ATL.blit(px, w, h, name, int(round(x)) + m[3], int(round(y)) + m[4], color, alpha)



# --- [omitted hud_mode_auto.py L1343-L1481 — NBT colour quantisation + resample_argb (payload size helpers)] ---


# --- [hud_mode_auto.py L1482-L1534 — write_preview_png() — host-only ARGB preview compositor onto #1C1F26] ---

def write_preview_png(path, width, height, px, scale=1, background=DRIVE_PREVIEW_BG):
    """Alpha-composite ARGB px over `background`, nearest upscale x `scale`, save RGB PNG.

    Host/dry-run only (pure stdlib; used instead of nbt_rle32.write_png_scaled so
    partial-alpha glow sprites blend over the dark windshield background correctly).
    """
    scale = int(scale)
    if scale < 1:
        scale = 1
    br = (background >> 16) & 0xFF
    bg = (background >> 8) & 0xFF
    bb = background & 0xFF
    raw = bytearray()
    for y in range(height):
        row = bytearray()
        base = y * width
        for x in range(width):
            c = px[base + x]
            a = (c >> 24) & 0xFF
            if a == 0:
                r, g, b = br, bg, bb
            else:
                r = (c >> 16) & 0xFF
                g = (c >> 8) & 0xFF
                b = c & 0xFF
                if a < 255:
                    inv = 255 - a
                    r = (r * a + br * inv + 127) // 255
                    g = (g * a + bg * inv + 127) // 255
                    b = (b * a + bb * inv + 127) // 255
            chunk = bytes(bytearray((r, g, b)))
            for _ in range(scale):
                row.extend(chunk)
        for _ in range(scale):
            raw.append(0)
            raw.extend(row)
    comp = zlib.compress(bytes(raw), 9)

    def _chunk(tag, payload):
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    out = bytearray(b"\x89PNG\r\n\x1a\n")
    out.extend(_chunk(b"IHDR", struct.pack(">IIBBBBB", width * scale, height * scale, 8, 2, 0, 0, 0)))
    out.extend(_chunk(b"IDAT", comp))
    out.extend(_chunk(b"IEND", b""))
    f = open(path, "wb")
    try:
        f.write(bytes(out))
    finally:
        f.close()




# --- [omitted hud_mode_auto.py L1535-L1535 — blank] ---


# --- [hud_mode_auto.py L1536-L2577 — ALL PARKED / DRIVE / 6WB RENDERING CODE — draw helpers (_icon_tight, _blit_icon_ink, _blit_at_home, _draw_text_ink, _blit_string_ink, _lerp_hex), drive_zone_color / drive_off_color / drive_glow_color / drive_gear_color, _draw_gear_tag, PARKED sizes + PARKED_SAFE_TOP, parked_number, oil gauge helpers, render_parked_18 / render_parked_2c / render_parked, DRIVE sizes + DRIVE_SEGMENTS, b47_rpm_stage, drive_lit_segments, drive_metrics, render_drive_18 / render_drive_2c / render_drive, cluster_metrics, render_cluster, render_cluster_18_dual_gear, render_cluster_18_dual, cluster_vector_speed] ---

PARKED_PAGE_COUNT = 1          # v4.6: ONE unified PARKED page (0x18 연비 + 0x2C 오일 gauge + 2x2 grid)


def parked_pages(cfg):
    """v4.6 single PAGE: returns (keys, [], show_ext) for API compatibility."""
    keys = cfg_parked_items(cfg)[:8]
    return (keys, [], "ext" in keys)


def parked_page_keys(cfg, page=1):
    """v4.6: all PARKED keys live on the single unified page."""
    keys = cfg_parked_items(cfg)[:8]
    if not keys:
        keys = [k for k in ITEM_ORDER if k != "ext"][:6]
    return keys


def parked_once_plan(total_seconds, page_seconds=None, forced_page=None):
    """v4.6: one unified page held for total_seconds -> [(1, total)]."""
    try:
        total = float(total_seconds)
    except (TypeError, ValueError):
        total = 0.0
    if total < 0:
        total = 0.0
    return [(1, total)]


def _fmt_gauge_num(v):
    try:
        fv = float(v)
    except (TypeError, ValueError):
        return "--"
    if abs(fv - round(fv)) < 1e-6:
        return "%d" % int(round(fv))
    return "%.1f" % fv


def _mix_white(color, pct):
    """v4.6 lighten toward white with ROUND (same maths as the approved previews)."""
    r = (color >> 16) & 0xFF
    g = (color >> 8) & 0xFF
    b = color & 0xFF
    r = int(round(r + (255 - r) * pct / 100.0))
    g = int(round(g + (255 - g) * pct / 100.0))
    b = int(round(b + (255 - b) * pct / 100.0))
    if r > 255:
        r = 255
    if g > 255:
        g = 255
    if b > 255:
        b = 255
    return (color & 0xFF000000) | (r << 16) | (g << 8) | b


def _rect_fill(px, W, H, x0, y0, x1, y1, color, alpha=255):
    """Flat opaque rectangle [x0,x1) x [y0,y1) (blended when alpha < 255)."""
    x0 = max(0, int(x0))
    y0 = max(0, int(y0))
    x1 = min(W, int(x1))
    y1 = min(H, int(y1))
    if x1 <= x0 or y1 <= y0:
        return
    if alpha >= 255:
        col = int(color) & 0xFFFFFFFF
        for yy in range(y0, y1):
            base = yy * W
            for xx in range(x0, x1):
                px[base + xx] = col
    else:
        for yy in range(y0, y1):
            base = yy * W
            for xx in range(x0, x1):
                blend_px(px, base + xx, color, alpha)


_ICON_TIGHT = {}


def _icon_tight(name):
    """(x0, y0, w, h) of the tight non-zero ink bbox inside a mask sprite (cached)."""
    v = _ICON_TIGHT.get(name)
    if v is None:
        e = ATL._load().get(name)
        if e is None or e[1] <= 0 or e[2] <= 0:
            return None
        _kind, w, h, _ox, _oy, _adv, data = e
        x0 = w
        y0 = h
        x1 = -1
        y1 = -1
        for j in range(h):
            row = j * w
            for i in range(w):
                if data[row + i]:
                    if i < x0:
                        x0 = i
                    if i > x1:
                        x1 = i
                    if j < y0:
                        y0 = j
                    if j > y1:
                        y1 = j
        if x1 < 0:
            return None
        v = (x0, y0, x1 - x0 + 1, y1 - y0 + 1)
        _ICON_TIGHT[name] = v
    return v


def _blit_icon_ink(px, W, H, name, ink_x, ink_y, color, alpha=255):
    """Blit a mask icon so its TIGHT ink bbox top-left lands at (ink_x, ink_y)."""
    t = _icon_tight(name)
    if t is None:
        return (0, 0)
    ATL.blit(px, W, H, name, int(ink_x) - t[0], int(ink_y) - t[1], color, alpha)
    return (t[2], t[3])


def _blit_at_home(px, W, H, name, color=None, alpha=255):
    """Blit a pre-positioned sprite (ox, oy = its absolute canvas top-left)."""
    e = ATL.entry_meta(name)
    if e is None:
        return
    ATL.blit(px, W, H, name, e[3], e[4], color, alpha)


def _draw_text_ink(px, W, H, text, style, color, ink_x, ink_y, alpha=255, glow=None, glow_alpha=0):
    """Draw text so its real ink bbox top-left lands exactly on (ink_x, ink_y)."""
    ink = ATL.text_ink(text, style)
    if ink is None:
        return (0, 0)
    ATL.draw_text(px, W, H, ink_x - ink[0], ink_y - ink[1], text, style, color,
                  align="left", alpha=alpha, glow=glow, glow_alpha=glow_alpha)
    return (ink[2] - ink[0], ink[3] - ink[1])


def _blit_string_ink(px, W, H, name, ink_x, ink_y, color, alpha=255):
    """Blit a pre-baked WHOLE-STRING sprite so its ink top-left lands on (ink_x, ink_y)."""
    e = ATL.entry_meta(name) if name else None
    if e is None or e[1] <= 0 or e[2] <= 0:
        return None
    ATL.blit(px, W, H, name, int(ink_x), int(ink_y), color, alpha)
    return (e[1], e[2])


# --------------------------------------------------------------------------- v4.4 zone colour helpers

def _lerp_hex(a, b, t):
    """Linear RGB interpolation between two 0xFFRRGGBB colours (t clamped 0..1)."""
    if t <= 0.0:
        return a
    if t >= 1.0:
        return b
    ar = (a >> 16) & 0xFF
    ag = (a >> 8) & 0xFF
    ab = a & 0xFF
    br = (b >> 16) & 0xFF
    bg = (b >> 8) & 0xFF
    bb = b & 0xFF
    r = int(round(ar + (br - ar) * t))
    g = int(round(ag + (bg - ag) * t))
    bl = int(round(ab + (bb - ab) * t))
    return 0xFF000000 | (r << 16) | (g << 8) | bl




def drive_zone_color(rpm_point, cfg):
    """IMG_1057 gradient colour at an rpm point (piecewise, hard zone edges).

    0..amber_from        : ice white -> sky blue  (#FFFFFF -> #38BDF8)
    amber_from..orange   : yellow-amber -> deep amber (#FFD43B -> #FFA818)
    orange_from..redline : deep amber -> intense orange (#FFA818 -> #FF6B1A)
    redline..RPM_MAX     : blazing crimson (#FF1F3A -> #FF3B55)
    """
    amber_from = cfg_float(cfg, "RPM_AMBER_FROM", 3000.0)
    orange_from = cfg_float(cfg, "RPM_ORANGE_FROM", 4000.0)
    red_from = cfg_float(cfg, "RPM_REDLINE", 5000.0)
    vmax = cfg_float(cfg, "RPM_MAX", 6000.0)
    if vmax <= 0:
        vmax = 6000.0
    p = float(rpm_point)
    if p >= red_from:
        span = vmax - red_from
        if span <= 0:
            span = 1.0
        return _lerp_hex(ZONE_CRIMSON, ZONE_CRIMSON_HI, clamp((p - red_from) / span, 0.0, 1.0))
    if p >= orange_from:
        span = red_from - orange_from
        if span <= 0:
            span = 1.0
        return _lerp_hex(ZONE_GOLD, ZONE_ORANGE, clamp((p - orange_from) / span, 0.0, 1.0))
    if p >= amber_from:
        span = orange_from - amber_from
        if span <= 0:
            span = 1.0
        return _lerp_hex(ZONE_YELLOW, ZONE_GOLD, clamp((p - amber_from) / span, 0.0, 1.0))
    if amber_from <= 0:
        amber_from = 1.0
    return _lerp_hex(ZONE_ICE, ZONE_SKY, clamp(p / amber_from, 0.0, 1.0))


def drive_off_color(rpm_point, cfg):
    """Inactive (short) segment outline tint: neutral dim, crimson-tinted in the redline zone."""
    red_from = cfg_float(cfg, "RPM_REDLINE", 5000.0)
    if rpm_point >= red_from:
        return DRIVE_OFF_RED
    return DRIVE_OFF


def drive_glow_color(rpm_v, cfg):
    """Neon glow behind the big RPM digits / gear: amber below redline, crimson at/above it."""
    red_from = cfg_float(cfg, "RPM_REDLINE", 5000.0)
    if rpm_v is not None and rpm_v >= red_from:
        return RPM_GLOW_HIGH
    return RPM_GLOW_LOW


def drive_gear_color(g, rpm_v, cfg):
    """Gear frame colour: neon emerald, crimson at/above RPM_REDLINE (or reverse gear), muted '--'."""
    if not g:
        return MUTED
    s = str(g).upper()
    if s.startswith("--") or s.startswith("?"):
        return MUTED
    red_from = cfg_float(cfg, "RPM_REDLINE", 5000.0)
    if rpm_v is not None and rpm_v >= red_from:
        return GEAR_RED
    if s.startswith("R"):
        return GEAR_RED
    return GEAR_GREEN


def gear_badge_color(g):
    """v4.6 fixed gear colour (no RPM): P/N green, R red, forward digits 1..8 blue, else muted."""
    return gear_fixed_color(g)


def _gear_core(color):
    if color == GEAR_RED or color == RPM_GLOW_HIGH or color == GEAR_R:
        return GEAR_RED_CORE
    if color == GEAR_GREEN or color == GEAR_PN:
        return GEAR_GREEN_CORE
    if color == MUTED or color == GEAR_MUTED:
        return MUTED
    return _mix_white(color, 86)


def _draw_gear_tag(px, W, H, frame, x, y, gear, style, cx, top_y, color, halo=False):
    """Slanted chamfered gear tag: crisp flat frame outline + core glyphs.

    `halo=True` adds the flat solid 1-step halo twin (big RPM digits / cluster);
    the HUD DRIVE gear tag keeps the core-only frame to stay inside the 10 KB budget.
    """
    if halo:
        blit_glow(px, W, H, frame + "_g", x, y, color, 112)
    ATL.blit(px, W, H, frame, x, y, color, 255)
    ATL.draw_text(px, W, H, cx, top_y, gear if gear else "--", style, _gear_core(color),
                  align="center", glow=(color if (halo and color != MUTED) else None),
                  glow_alpha=(144 if (halo and color != MUTED) else 0))


# --------------------------------------------------------------------------- v4.6 3-zone PARKED renderer (0x18 286x42 + 0x2C 286x115, alpha=0)
# Owner-approved PARKED v3 (work_v46_preview/parked_v3_design.py) + the v4.6 DPF red change:
#   0x18 (286x42): ico_avg + '연비' | giant '16.0' km/L | ///M | wide 16-cell slanted bar
#   0x2C (286x115): LEFT  circular 오일 open-arc gauge (40..140 C, 300 deg sweep)
#                         - progressive fill: 12 flat thermal facets up to the current
#                           temperature, dark slate empty track #2C3440 above it
#                         - colour-synced centre text (ico_oil + 오일 + numeral halo + °C)
#                         - emerald 90 C normal tick + crisp white needle
#                   RIGHT 2x2 crosshair grid: 연료(cyan) 수온(blue) / 배터리(yellow) DPF(RED)
#   v4.6 change vs the v3 preview: the DPF cell (bottom-right of the 2x2 grid: icon, DPF
#   label, numeral, 'g' unit, lit bar cells) is RED #FF3B30 (was amber #FFB020) and its
#   30 g regen-caution tick is crisp WHITE #FFFFFF.

PARKED_W = 286
PARKED_H = 115
PARKED_TOP_W = 286
PARKED_TOP_H = 42

# ---- 0x18 연비 strip geometry (parked_v3_design.build_parked_18)
P18_ICON_X, P18_ICON_Y = 4, 7
P18_LABEL_X, P18_LABEL_Y = 20, 7
P18_NUM_INK_X, P18_NUM_INK_Y = 93, 1
P18_UNIT_INK_X, P18_UNIT_INK_Y = 159, 14
P18_LOGO_X, P18_LOGO_Y = 242, 5
P18_BAR_N = 16                 # 16 slanted cells, full scale 0..25 km/L (GAUGE_DEFS["avg"])
P18_STALE_X, P18_STALE_Y = 236, 2

# ---- 0x2C 2x2 grid geometry (parked_v3_design GRID_*)
# ---- v4.9 (AllInOne v1.0.13) REAL-CAR TOP MARGIN --------------------------------------
# On the F10 HUD the 0x2C layer is drawn starting at about row 30 of the 0x18 top strip
# (0x18 rows 30..41 and 0x2C rows 0..11 share the same windscreen rows; measured on the
# real car, IMG_1115 2026-12-31 01:00 KST: the 0x2C labels 연료/수온 sat across the 0x18
# bottom bar and the oil-gauge arc top was hidden behind it).  The whole PARKED 0x2C
# design is therefore kept inside rows PARKED_SAFE_TOP (12) .. 114: nothing is drawn in
# rows 0..11, so the 0x18 strip can never cover or collide with 0x2C content.
PARKED_CAR_0X2C_ROW = 30       # 0x2C row 0 sits at 0x18 row 30 on the real HUD (12-row overlap)
PARKED_SAFE_TOP = 12           # 0x2C rows 0..11 are behind the 0x18 strip -> keep empty
PK2_GRID_COL_X = (125, 208)
PK2_GRID_ROW_Y = (12, 64)      # v4.9: (2, 61) -> (12, 64); pitch 61 -> 52 rows to fit the safe area
PK2_CELL_W = 74
PK2_BAR_W = 72
PK2_BAR_SKEW = 3
PK2_BAR_ROWS = 8
PK2_BAR_N = 6
PK2_LABEL_INK_Y = 1            # label/icon ink top = y0+1 (icon rows y0..y0+14)
PK2_NUM_INK_Y = 15             # v4.9: 17 -> 15  numeral ink rows y0+15..y0+33 (19 rows)
PK2_NUM_ROWS = 19              # g28 ink height (y0+15..y0+33)
PK2_TICK_TOP = 35              # v4.9: 38 -> 35  ▼ rows y0+35..y0+38
PK2_BAR_TOP = 40               # v4.9: 44 -> 40  bar ink rows y0+40..y0+47 (g_cell blit y0+39)
PK2_ICON_GAP = 3
PK2_DIV_V = (202, 12, 204, 114)     # v4.9: (202,1,204,114) -> x 202..203, rows 12..113 (inside safe area)
PK2_DIV_H = (122, 61, 285, 63)      # v4.9: (122,57,285,59) -> rows 61..62 cols 122..284

# (cell key, col, row, label, icon, unit, colour, gauge key, tick target, tick colour)
PK2_CELLS = (
    ("fuel", 0, 0, u"연료", "ico_fuel", "L", PK_C_FUEL, "fuel", None, None),
    ("cool", 1, 0, u"수온", "ico_cool", u"°C", PK_C_COOL, "cool", 90.0, PK18_WHITE),
    ("battery", 0, 1, u"배터리", "ico_bat", "%", PK_C_BAT, "battery", 80.0, PK18_WHITE),
    ("dpf", 1, 1, "DPF", "ico_dpf", "g", PK_C_DPF, "soot", 30.0, PK18_WHITE),
)
PK2_LABEL_STYLE = "kr14"
PK2_NUM_STYLE = "g28"
PK2_UNIT_STYLE = "g12"

# gauge text geometry (parked_v3_design.build_gauge)
G_ICON_X, G_ICON_Y = 36, 36     # v4.9: +3 rows (gauge centre y 59 -> 62, r_out 54 -> 50)
G_LABEL_X, G_LABEL_Y = 57, 34    # v4.9: 31 -> 34
G_NUM_INK_Y = 51                 # v4.9: 48 -> 51
G_UNIT_X, G_UNIT_Y = 53, 80      # v4.9: 77 -> 80
G_SCALE40_X, G_SCALE40_Y = 29, 108
G_SCALE140_X, G_SCALE140_Y = 78, 108
G_TICK_STEP = 10
G_NORMAL_TEMP = 90.0


def parked_number(key, v):
    """Grid numeral text: '%d' for fuel/cool/battery, '%.1f' for soot (>=100 -> '%d')."""
    if v is None:
        return "--"
    if key in ("soot",):
        fv = float(v)
        if fv >= 100.0 or fv <= -100.0:
            return "%d" % int(round(fv))
        return "%.1f" % fv
    return "%d" % int(round(float(v)))


def oil_temp_frac(temp):
    """Clamped 0..1 fill fraction of the oil gauge (40..140 C); None -> 0."""
    if temp is None:
        return 0.0
    try:
        return clamp((float(temp) - ARC_VMIN) / (ARC_VMAX - ARC_VMIN), 0.0, 1.0)
    except (TypeError, ValueError):
        return 0.0


def oil_tip_facet(temp):
    """Index of the thermal facet that holds the fill boundary (0..11)."""
    t = oil_temp_frac(temp)
    if t >= 1.0:
        return ARC_NDIR - 1
    return min(ARC_NDIR - 1, int(math.floor(t * ARC_NDIR)))


def oil_tip_color(temp):
    """EXACT colour of the arc facet at the current fill tip (drives the centre text)."""
    return ARC_BAND_COLORS[oil_tip_facet(temp)]


def oil_needle_temp(temp):
    """Integer 40..140 C for the pre-baked needle sprite (None -> 40)."""
    if temp is None:
        return 40
    v = int(round(float(temp)))
    if v < 40:
        v = 40
    if v > 140:
        v = 140
    return v


def _parked_avg(t):
    return item_raw_value("avg", t)


def _parked_oil(t):
    return item_raw_value("oil", t)


def _parked_grid_values(t):
    return {
        "fuel": item_raw_value("fuel", t),
        "cool": item_raw_value("cool", t),
        "battery": item_raw_value("battery", t),
        "soot": item_raw_value("soot", t),
    }


def render_parked_18(t, cfg, width=PARKED_TOP_W, height=PARKED_TOP_H):
    """v4.6 PARKED top zone 0x18 (286x42, alpha=0): 연비 16.0 km/L + ///M + 16-cell bar."""
    W, H = PARKED_TOP_W, PARKED_TOP_H
    px = [CLEAR] * (W * H)
    avg = _parked_avg(t)
    has = avg is not None

    # 1) emerald label: ico_avg (tight 13x13) + '연비'
    _blit_icon_ink(px, W, H, "ico_avg", P18_ICON_X, P18_ICON_Y, PK_C_AVG)
    _draw_text_ink(px, W, H, u"연비", "kr15", PK_C_AVG, P18_LABEL_X, P18_LABEL_Y)

    # 2) giant '16.0' (white core + emerald halo ring) + 'km/L'
    num_txt = ("%.1f" % float(avg)) if has else "--"
    _draw_text_ink(px, W, H, num_txt, "p34", PK_NUM_CORE if has else MUTED,
                   P18_NUM_INK_X, P18_NUM_INK_Y,
                   glow=(PK_C_AVG if has else None), glow_alpha=(255 if has else 0))
    _draw_text_ink(px, W, H, "km/L", "p15", PK_C_AVG if has else MUTED,
                   P18_UNIT_INK_X, P18_UNIT_INK_Y)

    # 3) authentic ///M logo (tight 40x15)
    ATL.blit(px, W, H, "m_logo_t", P18_LOGO_X, P18_LOGO_Y)

    # 4) wide slanted 16-cell bar (0..25 km/L) -> 16.0 km/L = 10 / 16 lit
    lit = int(gauge_fraction("avg", avg) * P18_BAR_N + 0.5) if has else 0
    for i in range(P18_BAR_N):
        _blit_at_home(px, W, H, "p18_c%d" % i, PK_C_AVG if i < lit else PK_DIM_CELL)

    # stale marker (only while telemetry is old)
    if t.is_stale(cfg):
        ATL.draw_text(px, W, H, P18_STALE_X, P18_STALE_Y, "STALE", "xs", ORANGE, align="right")

    return resample_argb(quantize_px(px), W, H, int(width), int(height))


def _draw_gauge_numeral(px, W, H, num_str, ink_y, cx, tip_color):
    """Gauge numeral: pre-baked WHOLE-STRING sprite (pixel-identical to the approved
    preview: 'gn40'..'gn140' + '--', halo twin '...h') with a per-glyph fallback."""
    nm = "gn" + num_str
    e = ATL.entry_meta(nm)
    if e is not None and e[1] > 0:
        nw = e[1]
        num_x = int(math.floor(cx - nw / 2.0 + 0.5))
        pen_x = num_x - e[3]
        cap_y = ink_y - e[4]
        he = ATL.entry_meta(nm + "h")
        if he is not None and he[1] > 0:
            ATL.blit(px, W, H, nm + "h", pen_x + he[3], cap_y + he[4], tip_color, 255)
        ATL.blit(px, W, H, nm, pen_x + e[3], cap_y + e[4], PK_NUM_CORE, 255)
        return
    ink = ATL.text_ink(num_str, "g36")
    if ink is not None:
        nw = ink[2] - ink[0]
        num_x = int(math.floor(cx - nw / 2.0 + 0.5))
        _draw_text_ink(px, W, H, num_str, "g36", PK_NUM_CORE, num_x, ink_y,
                       glow=tip_color, glow_alpha=255)


def _draw_oil_gauge(px, W, H, temp):
    """Left circular 오일 gauge: progressive fill arc + ticks + needle + colour-synced text."""
    has = temp is not None
    tval = float(temp) if has else ARC_VMIN
    frac = oil_temp_frac(tval)
    fill_q = frac * ARC_SWEEP_DEG * 100.0

    # 1) arc band: thermal facet colour while rel <= fill angle, else the dark empty track
    band = ARC_BAND_COLORS
    for (x, y, rq) in GAUGE.arc_pixels():
        if rq <= fill_q:
            fac = int((rq * ARC_NDIR) // 30000)
            if fac >= ARC_NDIR:
                fac = ARC_NDIR - 1
            px[y * W + x] = band[fac]
        else:
            px[y * W + x] = PK_TRACK

    # 2) ticks every 10 C (40..140); 90 C = emerald normal tick
    for k in range(11):
        tt = int(ARC_VMIN + G_TICK_STEP * k)
        if abs(tt - G_NORMAL_TEMP) < 1e-6:
            col = PK_C_NORMAL
        elif k % 2 == 0:
            col = PK_ICE
        else:
            col = PK_TICK_MINOR
        _blit_at_home(px, W, H, "g_tick_%d" % tt, col)

    # 3) crisp white needle at the current temperature (outer arc band)
    _blit_at_home(px, W, H, "g_needle_%d" % oil_needle_temp(tval), PK18_WHITE)

    # 4) scale endpoint labels 40 / 140
    if _blit_string_ink(px, W, H, "gs_40", G_SCALE40_X, G_SCALE40_Y, PK_SCALE_LABEL) is None:
        _draw_text_ink(px, W, H, "40", "g9", PK_SCALE_LABEL, G_SCALE40_X, G_SCALE40_Y)
    if _blit_string_ink(px, W, H, "gs_140", G_SCALE140_X, G_SCALE140_Y, PK_SCALE_LABEL) is None:
        _draw_text_ink(px, W, H, "140", "g9", PK_SCALE_LABEL, G_SCALE140_X, G_SCALE140_Y)

    # 5) dead-centred text rows, colour-synced to the EXACT arc-tip facet colour
    tip = oil_tip_color(tval)
    _blit_icon_ink(px, W, H, "ico_oil", G_ICON_X, G_ICON_Y, tip)
    if _blit_string_ink(px, W, H, "gs_oil", G_LABEL_X, G_LABEL_Y, tip) is None:
        _draw_text_ink(px, W, H, u"오일", "kr15", tip, G_LABEL_X, G_LABEL_Y)

    num_str = ("%d" % int(round(tval))) if has else "--"
    _draw_gauge_numeral(px, W, H, num_str, G_NUM_INK_Y, ARC_CX, tip)
    if _blit_string_ink(px, W, H, "gs_degc13", G_UNIT_X, G_UNIT_Y, tip) is None:
        _draw_text_ink(px, W, H, u"°C", "g13", tip, G_UNIT_X, G_UNIT_Y)


def _draw_grid_cell(px, W, H, spec, val):
    """One 2x2 grid cell: icon + label / numeral + unit / 6-cell slanted bar + target tick."""
    key, col_i, row_i, label, icon, unit, color, gkey, tick_target, tick_color = spec
    x0 = PK2_GRID_COL_X[col_i]
    y0 = PK2_GRID_ROW_Y[row_i]
    has = val is not None

    # 1) icon (tight ink) centred on the label band + Korean label
    it = _icon_tight(icon)
    iw = it[2] if it is not None else 0
    ih = it[3] if it is not None else 12
    ico_top = y0 + int(math.floor(7.0 - ih / 2.0 + 0.5))
    _blit_icon_ink(px, W, H, icon, x0, ico_top, color if has else MUTED)
    tx = x0 + iw + PK2_ICON_GAP
    lname = {"fuel": "gl_fuel", "cool": "gl_cool", "battery": "gl_battery",
             "dpf": "gl_dpf"}.get(key)
    le = ATL.entry_meta(lname) if lname else None
    if le is not None and le[1] > 0 and le[2] > 0:
        lh = le[2]
        ly = y0 + PK2_LABEL_INK_Y + (((12 - lh) // 2) if lh < 12 else 0)
        ATL.blit(px, W, H, lname, tx, ly, color if has else MUTED, 255)
    else:
        lk = ATL.text_ink(label, PK2_LABEL_STYLE)
        lh = (lk[3] - lk[1]) if lk is not None else 12
        ly = y0 + PK2_LABEL_INK_Y
        if lh < 12:
            ly += (12 - lh) // 2
        _draw_text_ink(px, W, H, label, PK2_LABEL_STYLE, color if has else MUTED, tx, ly)

    # 2) big numeral (g28, ink left x0, ink top y0+17, 19 rows) + unit right aligned (ink)
    num_key = "soot" if key == "dpf" else key
    num_name = None
    if has:
        fv = float(val)
        if key in ("fuel", "cool", "battery"):
            iv = int(round(fv))
            lim = {"fuel": 70, "cool": 120, "battery": 100}[key]
            if 0 <= iv <= lim:
                num_name = {"fuel": "gnf%d", "cool": "gnc%d", "battery": "gnb%d"}[key] % iv
        else:
            if -0.04 <= fv <= 45.04:
                q = int(round(fv * 10.0))
                if q < 0:
                    q = 0
                if q > 450:
                    q = 450
                num_name = "gns%d" % q
    ne = ATL.entry_meta(num_name) if num_name else None
    if ne is not None and ne[1] > 0 and ne[2] > 0:
        ATL.blit(px, W, H, num_name, x0, y0 + PK2_NUM_INK_Y, color if has else MUTED, 255)
    else:
        _draw_text_ink(px, W, H, parked_number(num_key, val), PK2_NUM_STYLE,
                       color if has else MUTED, x0, y0 + PK2_NUM_INK_Y)
    uname = {"L": "gu_L", u"°C": "gu_degC", "%": "gu_pct", "g": "gu_g"}.get(unit)
    ue = ATL.entry_meta(uname) if uname else None
    if ue is not None and ue[1] > 0 and ue[2] > 0:
        uw, uh = ue[1], ue[2]
        unit_x = x0 + PK2_CELL_W - uw            # right edge = content right (x0+73)
        unit_y = y0 + PK2_NUM_INK_Y + PK2_NUM_ROWS - uh   # bottom aligned with numeral ink
        ATL.blit(px, W, H, uname, unit_x, unit_y, color if has else MUTED, 255)
    else:
        uk = ATL.text_ink(unit, PK2_UNIT_STYLE)
        uw = (uk[2] - uk[0]) if uk is not None else 0
        uh = (uk[3] - uk[1]) if uk is not None else 8
        unit_x = x0 + PK2_CELL_W - uw
        unit_y = y0 + PK2_NUM_INK_Y + PK2_NUM_ROWS - uh
        _draw_text_ink(px, W, H, unit, PK2_UNIT_STYLE, color if has else MUTED, unit_x, unit_y)

    # 3) slanted 6-cell bar (72 px, skew 3): lit cells coloured, the rest dark neutral
    lit = int(gauge_fraction(gkey, val) * PK2_BAR_N + 0.5) if has else 0
    if lit < 0:
        lit = 0
    if lit > PK2_BAR_N:
        lit = PK2_BAR_N
    for i in range(PK2_BAR_N):
        cc = color if i < lit else PK_DIM_CELL
        ATL.blit(px, W, H, "g_cell", x0 + i * 12, y0 + PK2_BAR_TOP - 1, cc, 255)

    # 4) target tick (▼) sitting on the bar top edge (rows y0+38..y0+41), WHITE
    if tick_target is not None and tick_color is not None:
        g = GAUGE_DEFS.get(gkey)
        if g is not None and g[1] > g[0]:
            frac_t = clamp((float(tick_target) - g[0]) / (g[1] - g[0]), 0.0, 1.0)
            tx_tick = int(math.floor(x0 + PK2_BAR_SKEW + frac_t * (PK2_BAR_W - PK2_BAR_SKEW) + 1e-9))
            ATL.blit(px, W, H, "g_tick", tx_tick - 3, y0 + PK2_TICK_TOP, tick_color, 255)


def render_parked_2c(t, cfg, width=PARKED_W, height=PARKED_H):
    """v4.6 PARKED main zone 0x2C (286x115, alpha=0): oil gauge + 2x2 grid (DPF RED)."""
    W, H = PARKED_W, PARKED_H
    px = [CLEAR] * (W * H)

    # crosshair dividers
    _rect_fill(px, W, H, PK2_DIV_V[0], PK2_DIV_V[1], PK2_DIV_V[2], PK2_DIV_V[3], PK_DIVIDER)
    _rect_fill(px, W, H, PK2_DIV_H[0], PK2_DIV_H[1], PK2_DIV_H[2], PK2_DIV_H[3], PK_DIVIDER)

    # left circular oil gauge
    _draw_oil_gauge(px, W, H, _parked_oil(t))

    # right 2x2 grid
    vals = _parked_grid_values(t)
    for spec in PK2_CELLS:
        _draw_grid_cell(px, W, H, spec, vals.get(spec[7]))

    return resample_argb(quantize_px(px), W, H, int(width), int(height))


def render_parked(t, cfg, width=DEFAULT_WIDTH, height=DEFAULT_HEIGHT, page=1):
    """v4.6 PARKED main zone 0x2C (286x115) - single unified page (page kept for compat)."""
    return render_parked_2c(t, cfg, width, height)


# --------------------------------------------------------------------------- v4.6 3-zone DRIVE renderer (0x18 286x42 + 0x2C 286x115)
# Approved 3-zone DRIVE (work_v46_preview/drive_design.py):
#   0x18 (286x42): B47 daily-driving 5-stage RPM colour curve tinting the numeral halo/core,
#                  the RPM label and underline ONLY
#                  (<1100 Ice #7DD3FC, 1100-1599 Sky #38BDF8, 1600-1999 Emerald #22E568,
#                   2000-2599 Amber #FF9F1C, >=2600 Crimson #FF3B30)
#                  + right-side chamfered gear badge + border with FIXED gear colours
#                  (P/N Green #22E568, R Red #FF3B30, forward digits 1..8 Blue #2B9BFF)
#   0x2C (286x115): GIANT flat_tall horizontal tachometer - lit bars 50 px vs unlit 8 px,
#                   flat 1..6 ruler, 500 rpm ticks, ///M logo, 20 x 300 rpm segments,
#                   flat lit top rail + 45-degree diagonal step-down.

DRIVE_W = 286
DRIVE_H = 115
DRIVE_TOP_W = 286
DRIVE_TOP_H = 42

# ---- 0x18 geometry (drive_design.render_drive_18)
DRV18_RPM_CX = 112
DRV18_NUM_CAP_Y = 2
DRV18_LABEL_CAP_Y = 31
DRV18_UNDER_Y0, DRV18_UNDER_Y1 = 35, 37
DRV18_UNDER_DX0, DRV18_UNDER_DX1 = 22, 58
DRV18_FRAME_X, DRV18_FRAME_Y = 226, 5
DRV18_GEAR_CX = 258.5
DRV18_GEAR_CAP_Y = 12

# ---- 0x2C tachometer geometry (drive_design.render_drive_2c)
DRV_X0 = 5                       # first bar left edge base (5 + round(...))
DRV_X1 = 277                     # 6,000 rpm mark
DRV_SPAN = DRV_X1 - DRV_X0       # 272
DRIVE_SEGMENTS = 20              # 20 x 300 rpm across 0..6,000 rpm
DRV_STEP = DRV_SPAN / float(DRIVE_SEGMENTS)   # 13.6
DRV_BAR_W = 8
DRV_BAR_BOT = 108                # flat baseline (exclusive; last row 107)
DRV_LIT_H = 50                   # lit bar height (rows 58..107)
DRV_LIT_TOP = DRV_BAR_BOT - DRV_LIT_H         # 58
DRV_UNLIT_H = 8                  # unlit base block (rows 100..107)
DRV_UNLIT_TOP = DRV_BAR_BOT - DRV_UNLIT_H     # 100
DRV_LIT_RAIL_Y = DRV_LIT_TOP - 2              # 56 (rows 56..57)
DRV_UNLIT_RAIL_Y = DRV_UNLIT_TOP - 2          # 98 (rows 98..99)
DRV_DIAG_DROP = DRV_UNLIT_RAIL_Y - DRV_LIT_RAIL_Y   # 42
DRV_RULER_CAP_Y = 5
DRV_RULER_STYLE = "d27"
DRV_RULER_SUB = 12               # ticks every 500 rpm
DRV_TICK_MAJOR_Y0, DRV_TICK_MAJOR_Y1 = 44, 54
DRV_TICK_MINOR_Y0, DRV_TICK_MINOR_Y1 = 49, 54
DRV_LOGO_X, DRV_LOGO_Y = 5, 7

# B47 daily-driving 5-stage RPM colour curve: (lo, hi, colour)
B47_RPM_STAGES = (
    (0.0, 1100.0, ST_IDLE),
    (1100.0, 1600.0, ST_SKY),
    (1600.0, 2000.0, ST_GREEN),
    (2000.0, 2600.0, ST_AMBER),
    (2600.0, None, ST_RED),
)


def b47_rpm_stage(rpm_v):
    """Return (stage_index, accent_colour) for the 5-stage B47 RPM curve; None -> (None, None)."""
    if rpm_v is None:
        return (None, None)
    try:
        rv = float(rpm_v)
    except (TypeError, ValueError):
        return (None, None)
    for i, (lo, hi, col) in enumerate(B47_RPM_STAGES):
        if rv >= lo and (hi is None or rv < hi):
            return (i, col)
    return (None, None)


def gear_fixed_color(g):
    """v4.6 FIXED gear colour (never follows the RPM colour): P/N green, R red, 1..8 blue."""
    if not g:
        return GEAR_MUTED
    s = ("%s" % (g,)).strip().upper()
    if s.startswith("--") or s.startswith("?"):
        return GEAR_MUTED
    if s in ("P", "N"):
        return GEAR_PN
    if s == "R":
        return GEAR_R
    if s.isdigit() and 1 <= int(s) <= 8:
        return GEAR_FWD
    return GEAR_MUTED


def drive_lit_segments(rpm, vmax, nseg=DRIVE_SEGMENTS):
    """Segments lit on the 0..vmax scale: segment i is lit when its START rpm < rpm. None -> 0."""
    if rpm is None:
        return 0
    try:
        rv = float(rpm)
        vm = float(vmax)
    except (TypeError, ValueError):
        return 0
    if vm <= 0:
        return 0
    step = vm / float(nseg)
    lit = 0
    for i in range(nseg):
        if i * step < rv:
            lit += 1
        else:
            break
    if lit > nseg:
        lit = nseg
    return lit


def drive_metrics(t, cfg, demo_rpm=None, demo_gear=None):
    """dict(gear=text, rpm=(value, source) or None, demo=bool, demo_gear=bool).

    v4.6: NO speed / km-h on the HUD DRIVE widget.  Gear + RPM only.
    """
    rpm = None
    demo = False
    if demo_rpm is not None:
        rpm = (float(demo_rpm), "demo")
        demo = True
    else:
        sv = sport_value(t, "rpm")
        if sv is not None:
            rpm = (sv, "nbt_sport:5955")
        else:
            found = t.find_rpm()
            if found is not None:
                rpm = (found[0], found[1])
    if demo_gear is not None:
        gear = format_gear_display(str(demo_gear))
        demo = True
    else:
        gear = format_gear_display(gear_label(t.gear_num()))
    return {
        "gear": gear,
        "rpm": rpm,
        "demo": demo,
        "demo_gear": demo_gear is not None,
    }


def _drive_values(t, cfg, demo_rpm=None, demo_gear=None):
    m = drive_metrics(t, cfg, demo_rpm, demo_gear)
    rpm = m["rpm"]
    return m, (None if rpm is None else rpm[0])


def render_drive_18(t, cfg, width=DRIVE_TOP_W, height=DRIVE_TOP_H, demo_rpm=None, demo_gear=None):
    """v4.6 DRIVE top zone 0x18 (286x42, alpha=0): 5-stage RPM numeral + fixed-colour gear badge."""
    W, H = DRIVE_TOP_W, DRIVE_TOP_H
    px = [CLEAR] * (W * H)
    m, rpm_v = _drive_values(t, cfg, demo_rpm, demo_gear)
    gt = m["gear"]
    _idx, accent = b47_rpm_stage(rpm_v)
    has = accent is not None
    if has:
        core = _mix_white(accent, 45)
        label_col = _mix_white(accent, 55)
    else:
        accent = MUTED
        core = MUTED
        label_col = MUTED

    # big italic RPM numeral + 5-stage halo ring
    if has:
        ATL.draw_text(px, W, H, DRV18_RPM_CX, DRV18_NUM_CAP_Y, format_rpm(rpm_v), "d35",
                      core, align="center", glow=accent, glow_alpha=255)
    else:
        ATL.draw_text(px, W, H, DRV18_RPM_CX, DRV18_NUM_CAP_Y, "--", "d35", MUTED, align="center")
    # RPM label on the underline
    ATL.draw_text(px, W, H, DRV18_RPM_CX, DRV18_LABEL_CAP_Y, "RPM", "d10", label_col, align="center")
    # subtle underline: two flat strokes flanking the RPM label
    _rect_fill(px, W, H, DRV18_RPM_CX - DRV18_UNDER_DX1, DRV18_UNDER_Y0,
               DRV18_RPM_CX - DRV18_UNDER_DX0, DRV18_UNDER_Y1, accent)
    _rect_fill(px, W, H, DRV18_RPM_CX + DRV18_UNDER_DX0, DRV18_UNDER_Y0,
               DRV18_RPM_CX + DRV18_UNDER_DX1, DRV18_UNDER_Y1, accent)

    # right-side chamfered gear badge: frame + glyph keep the FIXED gear colour
    gcol = gear_fixed_color(gt)
    ATL.blit(px, W, H, "frame_gear", DRV18_FRAME_X, DRV18_FRAME_Y, gcol, 255)
    ATL.draw_text(px, W, H, DRV18_GEAR_CX, DRV18_GEAR_CAP_Y, gt, "d26", gcol, align="center")

    # [ DEMO ] corner-bracket badge (demo data only) - free left slot of 0x18
    if m["demo"]:
        bx, by = 8, 4
        ATL.blit(px, W, H, "frame_demo", bx, by, DEMO_LINE, 255)
        ATL.draw_text(px, W, H, bx + 21.0, by + (18 - 7) / 2.0, "DEMO", "xs", DEMO_CORE,
                      align="center")

    return resample_argb(quantize_px(px), W, H, int(width), int(height))


def render_drive_2c(t, cfg, width=DRIVE_W, height=DRIVE_H, demo_rpm=None, demo_gear=None):
    """v4.6 DRIVE main zone 0x2C (286x115, alpha=0): giant 50px flat_tall tachometer + ///M + 1..6."""
    W, H = DRIVE_W, DRIVE_H
    px = [CLEAR] * (W * H)
    _m, rpm_v = _drive_values(t, cfg, demo_rpm, demo_gear)
    vmax = cfg_float(cfg, "RPM_MAX", 6000.0)
    if vmax <= 0:
        vmax = 6000.0
    red_from = cfg_float(cfg, "RPM_REDLINE", 5000.0)
    lit = drive_lit_segments(rpm_v, vmax, DRIVE_SEGMENTS)
    step_rpm = vmax / float(DRIVE_SEGMENTS)

    # ---- authentic ///M logo (top-left, above the bars)
    ATL.blit(px, W, H, "m_logo_pk", DRV_LOGO_X, DRV_LOGO_Y)

    # ---- ruler numbers 1..6 (centred on the 1,000 rpm marks)
    for k in range(1, 7):
        mx = DRV_X0 + int(round(DRV_SPAN * k / 6.0))
        col = MARK_LIT if (rpm_v is not None and rpm_v >= k * 1000.0) else MARK_DIM
        ATL.draw_text(px, W, H, mx, DRV_RULER_CAP_Y, "%d" % k, DRV_RULER_STYLE, col,
                      align="center")

    # ---- ruler ticks every 500 rpm (long on 1,000 rpm marks)
    for j in range(1, DRV_RULER_SUB + 1):
        tx = DRV_X0 + int(round(DRV_SPAN * j / float(DRV_RULER_SUB)))
        if j % 2 == 0:
            _rect_fill(px, W, H, tx - 1, DRV_TICK_MAJOR_Y0, tx + 2, DRV_TICK_MAJOR_Y1,
                       RULER_TICK_MAJOR)
        else:
            _rect_fill(px, W, H, tx - 1, DRV_TICK_MINOR_Y0, tx + 1, DRV_TICK_MINOR_Y1,
                       RULER_TICK)

    # ---- giant flat_tall bars: lit 50 px vs unlit 8 px base block
    for i in range(DRIVE_SEGMENTS):
        xa = DRV_X0 + int(round(i * DRV_STEP + (DRV_STEP - DRV_BAR_W) * 0.5))
        mid = (i + 0.5) * step_rpm
        if i < lit:
            _rect_fill(px, W, H, xa, DRV_LIT_TOP, xa + DRV_BAR_W, DRV_BAR_BOT,
                       drive_zone_color(mid, cfg))
        else:
            if mid >= red_from:
                edge, fill = DRIVE_OFF_RED, DRIVE_OFF_FILL_RED
            else:
                edge, fill = DRIVE_OFF, DRIVE_OFF_FILL
            _rect_fill(px, W, H, xa, DRV_UNLIT_TOP, xa + DRV_BAR_W, DRV_UNLIT_TOP + 1, edge)
            _rect_fill(px, W, H, xa, DRV_UNLIT_TOP + 1, xa + DRV_BAR_W, DRV_BAR_BOT, fill)

    # ---- lit top rail (2 px) across the lit span, 45-degree diagonal step-down, dim unlit rail
    edge_x = DRV_X0 + int(round(lit * DRV_STEP))
    if lit > 0:
        for i in range(lit):
            bx0 = DRV_X0 + int(round(i * DRV_STEP))
            bx1 = DRV_X0 + int(round((i + 1) * DRV_STEP))
            band_rpm = int(round(((i + 0.5) * step_rpm) / 500.0)) * 500.0
            rc = _mix_white(drive_zone_color(band_rpm, cfg), 55)
            _rect_fill(px, W, H, bx0, DRV_LIT_RAIL_Y, bx1, DRV_LIT_RAIL_Y + 2, rc)
    if lit < DRIVE_SEGMENTS:
        sx0 = edge_x if lit > 0 else DRV_X0
        _rect_fill(px, W, H, sx0, DRV_UNLIT_RAIL_Y, DRV_X1 + 1, DRV_UNLIT_RAIL_Y + 2, RAIL_DIM)
        if lit > 0:
            band_e = int(round((lit * step_rpm) / 500.0)) * 500.0
            ec = _mix_white(drive_zone_color(band_e, cfg), 55)
            for tt in range(0, DRV_DIAG_DROP + 1):
                yy = DRV_LIT_RAIL_Y + tt
                _rect_fill(px, W, H, edge_x + tt, yy, edge_x + tt + 2, yy + 1, ec)

    return resample_argb(quantize_px(px), W, H, int(width), int(height))


def render_drive(t, cfg, width=DEFAULT_WIDTH, height=DEFAULT_HEIGHT, demo_rpm=None, demo_gear=None):
    """v4.6 DRIVE main zone 0x2C (286x115) - kept signature for compatibility."""
    return render_drive_2c(t, cfg, width, height, demo_rpm=demo_rpm, demo_gear=demo_gear)


# --------------------------------------------------------------------------- v4.4 6WB cluster renderer (305x44)

CLUSTER_W = 305
CLUSTER_H = 44


def cluster_metrics(t, cfg, demo_gear=None, demo_speed=None):
    """6WB cluster values. v4.5 FINAL: forward gears show ONLY the digit (D4->4, M3->3, S2->2)."""
    gt = format_gear_display(demo_gear) if demo_gear is not None else format_gear_display(gear_label(t.gear_num()))
    sp = demo_speed if demo_speed is not None else t.num("driving.speedActual")
    return {"gear": gt, "speed": sp}


def render_cluster(t, cfg, width=CLUSTER_WIDTH, height=CLUSTER_HEIGHT, demo_gear=None, demo_speed=None):
    """v4.4 6WB cluster 0101 82/00 (0x18/0x19, 305x44): FLAT dark glass panel + ///M gear & speed.

    ONLY gear + speed: ///M logo, slanted chamfered neon gear tag, slanted divider,
    huge crisp italic white speed digits (3-digit safe) + ice-cyan italic km/h.
    Every pixel is flat -> <= 5 KB RLE32 even at 188 km/h.
    """
    W, H = CLUSTER_W, CLUSTER_H
    px = [CLEAR] * (W * H)
    m = cluster_metrics(t, cfg, demo_gear, demo_speed)
    gt = m["gear"]
    speed = m["speed"]

    # dark-glass panel + 1 px hairline edge (flat opaque fills)
    ATL.blit(px, W, H, "panel_cl", 2, 2, CLUSTER_BG, 255)
    ATL.blit(px, W, H, "panel_cl_edge", 2, 2, CLUSTER_EDGE, 255)

    # ///M tricolor logo
    ATL.blit(px, W, H, "m_logo_cl", 10, 11)

    # slanted chamfered gear tag (60x36 at 76,4)
    gx, gy = 76, 4
    gcol = gear_badge_color(gt)
    _draw_gear_tag(px, W, H, "frame_gear_cl", gx, gy, gt, "lg",
                   gx + 12.5 + (60 - 12.5 - 3) / 2.0, gy + (36 - 15) // 2, gcol)

    # slanted divider
    ATL.blit(px, W, H, "div_slant", 146, 8, CLUSTER_DIV, 240)

    # ice-cyan italic km/h (baseline aligned with the big digits)
    unit = "km/h"
    uw = ATL.text_width(unit, "sm")
    ux = 294
    ATL.draw_text(px, W, H, ux, 27, unit, "sm", CLUSTER_KMH, align="right")

    # huge italic white speed digits with flat halo
    dx = ux - uw - 6
    if speed is None:
        ATL.draw_text(px, W, H, dx, 6, "--", "cs", MUTED, align="right")
    else:
        ATL.draw_text(px, W, H, dx, 6, "%d" % int(round(speed)), "cs", CLUSTER_SPEED_CORE,
                      align="right")

    return resample_argb(quantize_px(px), W, H, int(width), int(height))


# --------------------------------------------------------------------------- v4.7 6WB Dual-Zone cluster

def _cluster_vec_cfg(cfg):
    """v4.7: (enabled, vec_a, vec_b, white_idx, refresh_s) of the 6WB vector speed plane."""
    enabled = (cfg.get("CLUSTER_VEC_ENABLE", "1") or "1").strip().lower() not in ("0", "off", "false", "no")
    try:
        va = cfg_hex(cfg, "CLUSTER_VEC_A", CLUSTER_VEC_A)
    except Exception:
        va = CLUSTER_VEC_A
    try:
        vb = cfg_hex(cfg, "CLUSTER_VEC_B", CLUSTER_VEC_B)
    except Exception:
        vb = CLUSTER_VEC_B
    try:
        wi = cfg_hex(cfg, "CLUSTER_WHITE_IDX", CLUSTER_WHITE_IDX)
    except Exception:
        wi = CLUSTER_WHITE_IDX
    if wi < 0 or wi > M6V.MAX_COLOR_IDX:
        wi = CLUSTER_WHITE_IDX
    ref = cfg_float(cfg, "CLUSTER_VEC_REFRESH_MS", CLUSTER_VEC_REFRESH_MS) / 1000.0
    if ref < 0.1:
        ref = 0.1
    return (enabled, va, vb, wi, ref)


def _gear_frame_ink_box():
    """frame_gear_cl ink columns (l, r, w) from the v4.6 atlas mask (preview-identical)."""
    e = ATL._load()["frame_gear_cl"]
    fw, fh, fdata = e[1], e[2], e[6]
    ink_l = fw
    ink_r = -1
    for yy in range(fh):
        row = yy * fw
        for xx in range(fw):
            if fdata[row + xx]:
                if xx < ink_l:
                    ink_l = xx
                if xx > ink_r:
                    ink_r = xx
    return ink_l, ink_r + 1, ink_r + 1 - ink_l


def render_cluster_18_dual_gear(gear, width=CLUSTER_WIDTH, height=CLUSTER_HEIGHT):
    """v4.7 6WB Dual-Zone top strip 0x18/0x19 (305x44, 0xC05): dark-glass panel + ///M tricolor
    logo + chamfered fixed-colour gear tag (P/N green, R red, 1..8 blue, digit only).

    Pixel-identical to the owner-approved v4_6_6wb_dual_preview top strip
    (render_dual_preview.render_top): RLE32 = 2,784 (P) / 2,792 (4) / 2,840 (R) / 2,832 (8) B.
    No speed digits here in v4.7 (the speed is the 0x1F/0x20 21D vector plane).
    """
    W, H = CLUSTER_WIDTH, CLUSTER_HEIGHT
    g = format_gear_display(gear)
    gcol = gear_fixed_color(g)
    px = [CLEAR] * (W * H)
    ATL.blit(px, W, H, "panel_cl", 2, 2, CLUSTER_BG, 255)
    ATL.blit(px, W, H, "panel_cl_edge", 2, 2, CLUSTER_EDGE, 255)

    f_ink_l, _f_ink_r, f_ink_w = _gear_frame_ink_box()
    _lw, _lh, l_ink, _rgba = M6V.logo_art()
    l_ink_l, l_ink_t, l_ink_r, l_ink_b = l_ink
    l_ink_w, l_ink_h = l_ink_r - l_ink_l, l_ink_b - l_ink_t

    total_ink_w = l_ink_w + CLUSTER_DUAL_GEAR_GAP + f_ink_w
    start_ink_x = (W - total_ink_w) // 2
    logo_x = start_ink_x - l_ink_l
    logo_y = M6V._round_half_even((H - l_ink_h) / 2.0) - l_ink_t
    gx = start_ink_x + l_ink_w + CLUSTER_DUAL_GEAR_GAP - f_ink_l
    gy = CLUSTER_DUAL_GEAR_Y

    M6V.blit_logo(px, W, H, logo_x, logo_y)
    ATL.blit(px, W, H, "frame_gear_cl", gx, gy, gcol, 255)
    cap_h = ATL.STYLE_CAP["d26"]
    cx = gx + 12.5 + (60 - 12.5 - 3) / 2.0
    top_y = gy + (36 - cap_h) // 2
    ATL.draw_text(px, W, H, cx, top_y, g, "d26", gcol, align="center")
    return resample_argb(px, W, H, int(width), int(height))


def render_cluster_18_dual(t, cfg, width=CLUSTER_WIDTH, height=CLUSTER_HEIGHT,
                           demo_gear=None, demo_speed=None):
    """v4.7 dual top strip for telemetry `t` (gear digit only, fixed gear colours)."""
    m = cluster_metrics(t, cfg, demo_gear=demo_gear, demo_speed=demo_speed)
    return render_cluster_18_dual_gear(m["gear"], width, height)


def cluster_vector_speed(t, cfg, demo_speed=None):
    """v4.7: integer km/h 0..999 for the 0x1F/0x20 vector speedometer (None -> 0)."""
    if demo_speed is not None:
        return M6V.normalize_speed(demo_speed)
    return M6V.normalize_speed(t.num("driving.speedActual"))


# --------------------------------------------------------------------------- navigation detection



# --- [omitted hud_mode_auto.py L2578-L4674 — navigation detection (detect_nav / decide_mode), sport + F303 feed, MOST link (HudLink), daemon loop, CLI commands (--once/--daemon/--dry-run/--size-report/--test-overwrite)] ---


# --- [hud_mode_auto.py L4675-L4692 — compose_zones_px() / write_3zone_preview_png() — 3-zone stack preview] ---

def compose_zones_px(zones, gap=7):
    """Stack same-width (w, h, px) zones vertically with `gap` transparent rows between."""
    W = zones[0][0]
    total = sum(z[1] for z in zones) + gap * (len(zones) - 1)
    out = [CLEAR] * (W * total)
    y = 0
    for (w, h, px) in zones:
        out[y * W:(y + h) * W] = px[:w * h]
        y += h + gap
    return W, total, out


def write_3zone_preview_png(path, zones, scale=1, background=DRIVE_PREVIEW_BG, gap=7):
    """Composite the 3-zone stack (0x18 + gap + 0x2C) over `background`, nearest x `scale`."""
    W, H, px = compose_zones_px(zones, gap)
    write_preview_png(path, W, H, px, scale, background)




# --- [omitted hud_mode_auto.py L4693-L5064 — cmd_dry_run and the CLI parser/main] ---
