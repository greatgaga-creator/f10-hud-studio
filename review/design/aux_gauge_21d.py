# -*- coding: utf-8 -*-
"""aux_gauge_21d.py - Bottom Aux 0x23 (208x32) 21D vector BMW-orange progress gauge (v1.4).

Real-car confirmed on the F10 520d NBT HUD terminal (inst 0x02), 2026-12-30:

  * Layer 0x23 / 0x24 is 208x32 and shows ONLY 21D vector polygons.  A 0xC05 bitmap
    sent to 0x23 gets `ResultAck OK` but draws nothing (IMG_1131: clientId=119 drew a
    21D filled rectangle x=10..190, y=4..28 and it showed cleanly, not clipped).
    -> this module NEVER builds a 0xC05 payload and the daemon never sends 0xC05 to 0x23.
  * 21B [inst u16][colour u8] sets the colour of the polygons that follow.  Real-car
    palette (IMG_1132, 4 cells left -> right):
        0x02 = BMW orange     0x04 = bright white     0x05 = orange     0x0B = dark orange
  * 21D [inst u16][item u16][type u8: 3=filled 2=line][n u8][n x (x i16, y i16)] big-endian.
    The car test sent `0x220 0x23` clear, then one `21B` + one `21D` per item (item 1..4)
    after `0x204 0x17/0x26/0x23 on`; that exact pair order is kept here.

History of the 0x23 destination TIME progress gauge (progress_pct = ELAPSED 0 -> 100):
  v1.1  white fill (0x04) + orange track/ticks, fill grows with elapsed pct
  v1.2  (AllInOne v1.0.14, note d8dedda68f4d) drain LEFT -> RIGHT, white anchored RIGHT
  v1.3  (AllInOne v1.0.15, note d374171cfeec) transparent drained cells: thin orange frame + ticks,
        right-anchored white remaining fill, no solid track
  v1.4  (AllInOne v1.0.16, 2026-12-31 10:10 KST - user final choice "Option B, 2nd, thickness 8px"):
        ORANGE ONLY (0x02) - ZERO white (0x04) anywhere.  No outer box/frame.
        * Main bar, 8 px tall (y=12..20, vertically centred), RIGHT-anchored at x1=190:
              fill_x = clamp(10 + round(elapsed_frac * 180), 10, 190)
              if fill_x < 190:  filled orange rect (fill_x, 12) - (190, 20)
              pct=0   start    full 10..190   (180 px wide)  6 rects / 12 cmds / 150 B
              pct=38  elapsed  bar  78..190   (112 px wide)  6 rects / 12 cmds / 150 B
              pct=62  elapsed  bar 122..190   ( 68 px wide)  6 rects / 12 cmds / 150 B
              pct=91  elapsed  bar 174..190   ( 16 px wide)  6 rects / 12 cmds / 150 B
              pct=100 arrival  NO main bar  (markers + dots only) 5 rects / 10 cmds / 125 B
        * Reference markers, also orange (0x02):
              start bar  (10, 6)-(12, 26)    end bar (188, 6)-(190, 26)    (2 px wide)
              bottom quarter dots at 25 / 50 / 75 %:
              (55, 23)-(57, 26)  (100, 23)-(102, 26)  (145, 23)-(147, 26)   (2 x 3 px each)
  Invalid values are clamped cleanly: < 0 -> 0 (full bar), > 100 -> 100 (no main bar).
  Missing / None / non-numeric progress is NOT clamped to anything - the daemon hides
  layer 0x23 instead (`0x220 0x23` clear + `0x204 0x23 00` hide; unchanged v1.1.1 rule).
  The gauge functions therefore reject invalid input with ValueError; see `is_valid_progress()`.

Pure Python 2.7 (QNX `python2.7 -S`) and Python 3 compatible, standard library only.
"""
import struct

AUX_INST = 0x23
AUX_W, AUX_H = 208, 32

COLOR_ORANGE = 0x02      # IMG_1132: BMW orange
COLOR_WHITE = 0x04       # IMG_1132: bright white (NOT used by v1.4 geometry)

FKT_COLOUR = 0x21B
FKT_POLY = 0x21D
POLY_FILLED = 3
POLY_LINE = 2

BAR_X0, BAR_X1 = 10, 190   # car-verified visible rectangle (208x32 layer), 180 px span
BAR_Y0, BAR_Y1 = 12, 20    # v1.4 main bar: 8 px tall, vertically centred inside 208x32
BAR_H = BAR_Y1 - BAR_Y0    # 8
MARK_X_W = 2               # start / end vertical marker width
MARK_Y0, MARK_Y1 = 6, 26   # start / end vertical markers (20 px tall)
DOT_Y0, DOT_Y1 = 23, 26    # bottom quarter tick dots (3 px tall)
DOT_W = 2
TICK_FRACS = (0.25, 0.50, 0.75)
MIN_FRAC, MAX_FRAC = 0.0, 1.0  # elapsed fraction clamp: 0 = start (full bar), 1 = arrival (no bar)
MAX_POINTS = 100           # 21D point count is one byte; keep well inside (Stream(400) limit)


def is_valid_progress(pct):
    """True only when a real numeric progress value was received (0..100; 0 is valid).

    None / missing / empty / non-numeric / NaN / inf are NOT valid: the caller must hide
    0x23 (0x220 clear + 0x204 0), never draw a fake bar.
    """
    if pct is None or isinstance(pct, bool):
        return False
    try:
        v = float(pct)
    except (TypeError, ValueError):
        return False
    if v != v or v in (float("inf"), float("-inf")):
        return False
    return True


def progress_fraction(pct):
    """Valid elapsed pct 0..100 -> clamped 0.0..1.0 fraction.  Invalid / missing -> ValueError."""
    if not is_valid_progress(pct):
        raise ValueError("progress missing/invalid: %r (no gauge - hide 0x23)" % (pct,))
    v = float(pct)
    f = v / 100.0
    if f < MIN_FRAC:
        return MIN_FRAC
    if f > MAX_FRAC:
        return MAX_FRAC
    return f


def remaining_fraction(pct):
    """Fraction of the bar still filled: 1.0 at start (pct=0) -> 0.0 at arrival (pct=100)."""
    return 1.0 - progress_fraction(pct)


def fill_x(pct):
    """LEFT edge (inclusive) of the remaining orange main bar for ELAPSED pct 0..100.

    The bar shrinks LEFT -> RIGHT toward arrival and stays anchored on the RIGHT (x1 = 190).
    The boundary is mapped over the car-verified bar x=10..190 and clamped to 10..190:
        pct=0   -> 10   (bar 10..190  = 180 px)
        pct=38  -> 78   (bar 78..190  = 112 px)
        pct=62  -> 122  (bar 122..190 =  68 px)
        pct=91  -> 174  (bar 174..190 =  16 px)
        pct=100 -> 190  (width 0 -> no main bar rect; markers + dots only)
    """
    frac = progress_fraction(pct)
    x = int(round(BAR_X0 + frac * (BAR_X1 - BAR_X0)))
    if x < BAR_X0:
        x = BAR_X0
    if x > BAR_X1:
        x = BAR_X1
    return x


def remaining_px(pct):
    """Width in pixels of the remaining orange main bar: 180 at pct=0 down to 0 at pct=100."""
    return BAR_X1 - fill_x(pct)


def bar_rect(pct):
    """The 8 px orange main bar (0x02, fill_x, 12, 190, 20) or None at arrival (pct>=100)."""
    xf = fill_x(pct)
    if xf >= BAR_X1:
        return None
    return (COLOR_ORANGE, xf, BAR_Y0, BAR_X1, BAR_Y1)


def marker_rects():
    """Start / end vertical orange reference bars (2 px wide, y=6..26), x1 / y1 exclusive."""
    return [
        (COLOR_ORANGE, BAR_X0, MARK_Y0, BAR_X0 + MARK_X_W, MARK_Y1),          # start (10,6)-(12,26)
        (COLOR_ORANGE, BAR_X1 - MARK_X_W, MARK_Y0, BAR_X1, MARK_Y1),          # end  (188,6)-(190,26)
    ]


def dot_xs():
    """Left x of the three 2 px bottom quarter tick dots: 55, 100, 145."""
    out = []
    for f in TICK_FRACS:
        out.append(int(round(BAR_X0 + f * (BAR_X1 - BAR_X0))))
    return out


def dot_rects():
    """Three 2x3 px orange quarter tick dots at the bottom: (55/100/145, 23)-(57/102/147, 26)."""
    return [(COLOR_ORANGE, tx, DOT_Y0, tx + DOT_W, DOT_Y1) for tx in dot_xs()]


def gauge_rects(pct):
    """Ordered filled rectangles [(colour_idx, x0, y0, x1, y1), ...] (x1 / y1 exclusive).

    v1.4 Option B (orange only, 0x02, ZERO white):
      1) start + end vertical orange markers (2 px wide, y=6..26)
      2) three bottom quarter tick dots (2 x 3 px, y=23..26) at x=55 / 100 / 145
      3) 8 px orange main bar (fill_x..190, y=12..20) - omitted at pct >= 100 (arrival)

    pct is ELAPSED progress 0..100 (0 = full 180 px bar, 100 = markers + dots only).
    """
    rects = list(marker_rects())
    rects.extend(dot_rects())
    bar = bar_rect(pct)
    if bar is not None:
        rects.append(bar)
    return rects


def rect_points(x0, y0, x1, y1):
    """4 corners of a filled rectangle, same winding as the car test:
    (x0,y0) (x1,y0) (x1,y1) (x0,y1)."""
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def colour_payload(inst, colour):
    """21B [inst u16][colour u8]."""
    return struct.pack(">HB", int(inst) & 0xFFFF, int(colour) & 0xFF)


def polygon_payload(inst, item, pts, filled=True):
    """21D [inst u16][item u16][type u8][n u8][n x (x i16, y i16) big-endian]."""
    if len(pts) < 3 or len(pts) > MAX_POINTS:
        raise ValueError("21D polygon point count out of range: %d" % len(pts))
    head = struct.pack(">HHBB", int(inst) & 0xFFFF, int(item) & 0xFFFF,
                       POLY_FILLED if filled else POLY_LINE, len(pts))
    body = bytearray()
    for p in pts:
        if len(p) != 2:
            raise ValueError("21D point must be (x, y): %r" % (p,))
        body += struct.pack(">hh", int(p[0]), int(p[1]))
    # bytes(bytearray) -> str on Py2.7, bytes on Py3; `head + ...` works on both.
    return head + bytes(body)


def build_aux_commands(pct, inst=AUX_INST):
    """Commands to send AFTER `0x220 inst` clear + `0x204 inst 1` show, in exact order:

        for every rect:  (0x21B, colour payload)  then  (0x21D, filled polygon payload)

    Returns [(fkt, payload_bytes, label), ...].  Item ids are 1..N (unique per frame).
    No 0xC05 is ever produced.
    """
    cmds = []
    item = 0
    for (col, x0, y0, x1, y1) in gauge_rects(pct):
        item += 1
        cmds.append((FKT_COLOUR, colour_payload(inst, col),
                     "21B 0x%02X 색 0x%02X" % (inst, col)))
        cmds.append((FKT_POLY, polygon_payload(inst, item, rect_points(x0, y0, x1, y1), True),
                     "21D 0x%02X item %d %dx%d" % (inst, item, x1 - x0, y1 - y0)))
    return cmds


def commands_summary(cmds):
    """{'commands', 'polygons', 'bytes'} for logs and tests."""
    return {
        "commands": len(cmds),
        "polygons": sum(1 for c in cmds if c[0] == FKT_POLY),
        "bytes": sum(len(c[1]) for c in cmds),
        "fkts": sorted(set(c[0] for c in cmds)),
    }
