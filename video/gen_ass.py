#!/usr/bin/env python3
"""Emit the .ass subtitle layers for the nine-seconds video.

Two files:
  body.ass  — countdown, chyron, leaderboard rows (0 -> 22s)
  code.ass  — the referral code typed into the end card field (19.7 -> 22s)

Every glyph in the video comes through these files: this ffmpeg build has no
drawtext filter, so libass does all the type. Placement is explicit: each
Dialogue carries {\\an<num>\\pos(x,y)} so no style default can shift it.
"""

W, H = 1080, 1920

WHITE = "&H00F2EAED"
MUTED = "&H0095868E"
LIME = "&H006AF8C7"
MAGENTA = "&H007F21D6"
INK = "&H00191419"

HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Mono,Source Code Pro,40,{white},{white},&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: MonoDim,Source Code Pro,40,{muted},{muted},&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: Kara,DejaVu Sans,34,{muted},{muted},&H00000000,&H00000000,0,0,0,0,100,100,6,0,1,0,0,5,0,0,0,1
Style: Big,DejaVu Sans Bold,430,{white},{white},&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: BigHot,DejaVu Sans Bold,430,{lime},{lime},&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: Chyron,Source Code Pro,36,{lime},{lime},&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,0,0,5,0,0,0,1
Style: Stamp,DejaVu Sans Bold,104,{magenta},{magenta},&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: Small,Source Code Pro,34,{white},{white},&H00000000,&H00000000,-1,0,0,0,100,100,1,0,1,0,0,5,0,0,0,1
Style: Code,Source Code Pro,74,{ink},{ink},&H00000000,&H00000000,-1,0,0,0,100,100,1,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""".format(w=W, h=H, white=WHITE, muted=MUTED, lime=LIME, magenta=MAGENTA, ink=INK)


def ts(sec):
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return "%d:%02d:%05.2f" % (h, m, s)


def ev(start, end, style, an, x, y, extra, text, layer=0):
    tag = "{\\an%d\\pos(%d,%d)%s}" % (an, x, y, extra)
    return "Dialogue: %d,%s,%s,%s,,0,0,0,,%s%s" % (
        layer, ts(start), ts(end), style, tag, text)


ROWS = [
    ("0xsardine.eth", 9822),
    ("kur0mi.ghost", 9701),
    ("bee.mov", 9588),
    ("n0va.vhs", 9402),
    ("pilcrow", 9310),
    ("dusk.exe", 9255),
    ("m1ntcake", 9180),
    ("slab.city", 9047),
    ("tapehiss", 8971),
]

ROW_TOP = 1128
ROW_H = 76
ROW_GAP = 12
LOCK = 9.62


def body():
    out = []
    a = out.append

    # ---- standing chrome ------------------------------------------------
    a(ev(0, 22, "Kara", 5, 540, 150, "\\fad(120,0)",
         "MAKE.FUN BOUNTY  ·  CLOSES IN", 2))
    a(ev(0, 22, "Small", 5, 540, 1032, "\\fad(160,0)",
         "$100  ·  TOP 50 PAID  ·  48H WINDOW", 2))

    # ---- countdown 9 -> 0, one hard punch per second --------------------
    # cold open: already at 9 on the first frame, no intro, no logo
    for i, digit in enumerate("9876543210"):
        t0 = float(i)
        style = "BigHot" if digit == "0" else "Big"
        # slam in at 175% then settle, quick fade out
        extra = ("\\fscx175\\fscy175\\t(0,110,\\fscx100\\fscy100)"
                 "\\fad(40,120)")
        a(ev(t0, t0 + 1.0, style, 5, 540, 700, extra, digit, 3))

    a(ev(0, 9.45, "Kara", 5, 540, 950, "\\fad(120,0)",
         "SECONDS  LEFT", 2))

    # ---- rows: stamp in one by one, scores ticking ----------------------
    for i, (name, score) in enumerate(ROWS):
        y = ROW_TOP + i * (ROW_H + ROW_GAP)
        appear = 0.32 + i * 0.40

        # three score values per row: the tick, the tick, the settle
        steps = [(appear, score - 61 - i * 7),
                 (appear + 0.52, score - 23 - i * 3),
                 (appear + 1.04, score)]
        for k, (t0, val) in enumerate(steps):
            t1 = steps[k + 1][0] if k + 1 < len(steps) else LOCK
            if t1 <= t0:
                continue
            if k == 0:
                extra = "\\fscx118\\fscy118\\t(0,90,\\fscx100\\fscy100)\\fad(60,0)"
            else:
                extra = ""
            a(ev(t0, t1, "Mono", 4, 168, y, extra,
                 "#%02d  %s" % (i + 1, name), 4 + i))
            a(ev(t0, t1, "Mono", 6, 916, y, extra, str(val), 5 + i))

        # the board freezes and dims once it locks
        a(ev(LOCK, 22, "MonoDim", 4, 168, y, "", "#%02d  %s" % (i + 1, name), 4 + i))
        a(ev(LOCK, 22, "MonoDim", 6, 916, y, "", str(score), 5 + i))

    # ---- the lock -------------------------------------------------------
    a(ev(10.05, 13.4, "Stamp", 5, 540, 700,
         "\\fscx220\\fscy220\\t(0,120,\\fscx100\\fscy100)\\fad(60,280)", "LOCKED", 6))
    a(ev(10.7, 12.7, "Small", 5, 540, 812, "\\fad(180,150)",
         "BOARD SEALED  ·  NO MORE ROWS", 6))

    # ---- what was at stake, then the last entry -------------------------
    a(ev(12.75, 19.6, "Stamp", 5, 540, 646,
         "\\fscx240\\fscy240\\t(0,130,\\fscx100\\fscy100)\\fad(50,0)", "#114", 7))
    a(ev(12.95, 19.6, "Chyron", 5, 540, 766, "\\fad(140,0)",
         "LAST ENTRY LANDED", 7))
    a(ev(13.45, 19.6, "Small", 5, 540, 840, "\\fad(160,0)",
         "00.4s LEFT ON THE CLOCK", 7))
    a(ev(14.1, 19.6, "Kara", 5, 540, 906, "\\fad(160,0)",
         "IT COUNTED.  BARELY.", 7))

    return "\n".join(out) + "\n"


CARD_DUR = 2.5


def code():
    out = []
    a = out.append
    # card field interior is x160..919, y1181..1360 at 1080x1920; left inset
    # 42px, vertically centred on the field, ink #191419 as the brief specifies
    a(ev(0.25, CARD_DUR, "Code", 4, 202, 1272, "\\fad(90,0)", "emrdb9kb", 9))
    return "\n".join(out) + "\n"


with open("body.ass", "w") as f:
    f.write(HEADER + body())
with open("code.ass", "w") as f:
    f.write(HEADER + code())

print("wrote body.ass code.ass")
