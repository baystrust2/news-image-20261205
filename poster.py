#!/usr/bin/env python3
"""Render the news-image-20261205 poster: one page summing up Saturday
5 December 2026. Drawn fresh with Pillow; no network, no outside files.

Layout (1024x1024): masthead, hero lead, five leads, world map + UTC
timeline, 30-story grid, Friday markets strip, footer.
"""
import hashlib
import os
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
PAPER = (248, 244, 236)
INK = (25, 23, 19)
RED = (168, 30, 35)
GREY = (107, 101, 92)
RULE = (196, 188, 172)
MAP_BG = (238, 242, 240)
LAND = (201, 212, 216)
COAST = (143, 160, 168)
DOT = (168, 30, 35)

SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(text, fnt, width):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if fnt.getlength(t) <= width:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_wrapped(d, text, fnt, x, y, width, fill, leading=None):
    if leading is None:
        leading = fnt.size + 3
    lines = wrap(text, fnt, width)
    for ln in lines:
        d.text((x, y), ln, font=fnt, fill=fill)
        y += leading
    return y


# --- stories -------------------------------------------------------------
HERO = {
    "kicker": "PAKISTAN  ·  LEAD",
    "headline": "Reko Diq siege ends: eight hostages executed",
    "summary": (
        "Militants stormed Barrick's copper-gold mine before dawn on Saturday and "
        "seized about 30 workers, including Australians and South Africans. "
        "Troops cleared the camp by nightfall \u2014 but not before the gunmen killed "
        "eight captives. All seven attackers are dead; more than 1,000 workers "
        "were brought to safety."
    ),
    "stats": ["8 HOSTAGES KILLED", "7 GUNMEN DEAD", "1,000+ RESCUED"],
}

LEADS = [
    ("HORMUZ",
     "US F-16 downed by friendly fire near strait; pilot rescued",
     "The jet crashed on Friday near the Strait of Hormuz. The pilot was "
     "picked up by a US Coast Guard cutter; Washington calls it friendly fire."),
    ("CHINA",
     "Truck fire in Fujian tunnel kills 26",
     "A lorry caught fire in a highway tunnel on Friday evening and the blaze "
     "spread to other vehicles. Most victims died from smoke inhalation."),
    ("SAUDI ARABIA",
     "Coalition intercepts Houthi missile aimed at Riyadh",
     "Air defences stopped the missile. Riyadh announced an escalated military "
     "response against the Houthis."),
    ("UKRAINE",
     "Russian strikes hit Kyiv and Kaniv; four killed",
     "An evening strike hit Kyiv's Oasis mall; a dam at Kaniv was also "
     "targeted. Zelenskyy put the toll at four."),
    ("RUSSIA",
     "Blast at Sarov nuclear centre kills five",
     "An explosion at the closed nuclear research city killed five. The "
     "Kremlin says there is no radiation threat."),
]

GRID = [
    ("GULF", "Tankers ablaze off Fujairah after Hormuz attacks"),
    ("GAZA", "Camps flood as meningitis rises; fuel nearly out"),
    ("LEBANON", "Hezbollah protests turn tense in Beirut"),
    ("DIPLOMACY", "Pakistan PM offers to host US\u2013Iran talks"),
    ("EUROPE", "Russia expands bases near Finland"),
    ("EUROPE", "France, UK push tougher action on shadow fleet"),
    ("EUROPE", "Russia summons UK, French envoys over fake tape"),
    ("GULF", "Iran holds firm on terms to reopen Hormuz"),
    ("ASIA", "Japan scrambles jets over Russian helicopter"),
    ("USA", "Bolton jailed six months over classified files"),
    ("USA", "Waltz named White House press secretary"),
    ("USA", "Trump pardons Billie Holiday, 79 years on"),
    ("MIGRATION", "Tunisia: 23 migrants drown, incl. four children"),
    ("USA", "Fort Hood gunman faces first US military execution since 1945"),
    ("VENEZUELA", "Stones thrown at Machado's convoy"),
    ("CUBA", "Leaflet plane over Havana calls for elections"),
    ("ECONOMY", "Lagarde chosen to lead World Economic Forum"),
    ("UK", "MI6 chief warns of AI risks"),
    ("USA", "Trump pushes $1.5 trillion defence budget"),
    ("TECH", "Nvidia chief \u201cdoesn't recall\u201d 138 times"),
    ("CRYPTO", "Bitcoin slides toward three-year low"),
    ("INDIA", "Central bank hikes rates 50bp"),
    ("GAMBIA", "Votes as Barrow seeks third term"),
    ("NIGERIA", "Gunmen kill 30+ in Plateau villages"),
    ("ARGENTINA", "OECD cuts 2026 growth forecast to 0.8%"),
    ("TECH", "Cognition raises $3bn+ at $78bn valuation"),
    ("TECH", "TSMC adds $100bn to Arizona buildout"),
    ("SPACE", "Tianwen-2 samples asteroid Kamo'oalewa"),
    ("HEALTH", "$40-a-year HIV drug lenacapavir reaches Zambia"),
    ("CLIMATE", "El Ni\u00f1o strongest on record since 1950, UN says"),
]

TIMELINE = [
    ("00:30", "Fujian tunnel toll confirmed: 26 dead"),
    ("07:00", "Gambia polls open; Barrow seeks third term"),
    ("09:00", "Reko Diq: ~30 workers seized at mine camp"),
    ("13:00", "Russian strikes hit Kyiv mall and Kaniv dam; 4 killed"),
    ("15:00", "US says F-16 downed by friendly fire at Hormuz"),
    ("17:00", "Saudi intercepts Houthi missile aimed at Riyadh"),
    ("19:00", "Doha Forum: al-Sharaa on Syria's displaced"),
    ("21:00", "Reko Diq siege ends: 8 hostages dead, gunmen killed"),
]

# Rough continent outlines (lon, lat), equirectangular.
CONTINENTS = [
    [(-168, 66), (-140, 70), (-125, 71), (-110, 68), (-95, 69), (-85, 66),
     (-80, 73), (-70, 62), (-60, 55), (-55, 47), (-65, 44), (-75, 35),
     (-80, 26), (-84, 30), (-90, 21), (-97, 16), (-105, 20), (-115, 28),
     (-125, 40), (-125, 48), (-140, 60), (-155, 58), (-165, 60)],
    [(-55, 60), (-45, 60), (-40, 64), (-30, 68), (-22, 70), (-30, 76),
     (-45, 80), (-58, 76), (-60, 70)],
    [(-80, 9), (-72, 12), (-62, 10), (-52, 5), (-40, -5), (-35, -8),
     (-40, -20), (-48, -28), (-58, -38), (-65, -45), (-70, -52),
     (-73, -40), (-72, -20), (-78, -5)],
    [(-17, 15), (-10, 5), (0, 6), (10, 4), (15, -5), (12, -18),
     (18, -30), (28, -33), (35, -20), (40, -10), (42, 0), (48, 10),
     (43, 12), (38, 18), (35, 28), (30, 32), (20, 32), (10, 34),
     (0, 36), (-6, 35), (-10, 30), (-15, 25), (-17, 20)],
    [(-10, 36), (-9, 43), (-2, 48), (0, 50), (5, 53), (8, 57), (10, 59),
     (18, 56), (21, 55), (24, 59), (28, 60), (30, 62), (35, 65),
     (45, 68), (55, 69), (65, 69), (75, 72), (90, 75), (110, 76),
     (130, 72), (150, 70), (170, 67), (178, 65), (170, 60), (162, 56),
     (158, 52), (150, 59), (142, 55), (140, 50), (135, 43), (130, 42),
     (127, 40), (122, 38), (120, 32), (110, 22), (105, 10), (100, 8),
     (95, 15), (90, 22), (85, 20), (80, 15), (76, 8), (72, 20),
     (65, 25), (58, 26), (55, 28), (50, 29), (48, 30), (44, 29),
     (40, 31), (36, 36), (30, 36), (26, 38), (22, 37), (18, 40),
     (12, 44), (8, 44), (3, 43), (-2, 37), (-6, 36), (-9, 37)],
    [(-5, 50), (-3, 53), (-5, 56), (-2, 58), (0, 53), (1, 51)],
    [(130, 31), (132, 33), (135, 34), (138, 35), (140, 36), (141, 39),
     (142, 42), (144, 44), (141, 45), (140, 42), (139, 38), (137, 35),
     (133, 34), (130, 32)],
    [(113, -22), (114, -30), (115, -35), (120, -34), (129, -32),
     (137, -35), (142, -38), (147, -39), (150, -37), (153, -32),
     (153, -27), (146, -19), (142, -11), (137, -12), (132, -11),
     (126, -14), (122, -17), (118, -20)],
    [(131, -1), (136, -2), (141, -3), (146, -6), (150, -8), (146, -8),
     (141, -8), (136, -7), (131, -4)],
]

# (lon, lat, label, dx, dy) — label offset in px from the dot.
DOTS = [
    (62.5, 29.0, "Reko Diq", 7, -4),
    (118.0, 26.0, "Fujian", 7, -4),
    (46.7, 24.6, "Riyadh", -38, 9),
    (56.5, 26.5, "Hormuz", 7, -13),
    (30.5, 50.5, "Kyiv", 7, -4),
    (43.3, 54.9, "Sarov", 7, -13),
    (34.5, 31.5, "Gaza", -30, 8),
    (-16.6, 13.5, "Banjul", -36, -4),
    (-77.0, 38.9, "Washington", -64, -4),
    (-0.1, 51.5, "London", -40, -14),
    (-66.9, 10.5, "Caracas", -8, 10),
    (-82.4, 23.1, "Havana", -32, 10),
    (140.7, -2.5, "Jayapura", 7, -4),
    (10.2, 36.8, "Tunis", -12, -14),
    (51.5, 25.3, "Doha", 7, 1),
    (2.3, 48.9, "Paris", 8, 8),
]

MARKETS = (
    "MARKETS \u00b7 FRIDAY CLOSE \u2014 S&P 500  7,297  \u22121.47%   \u00b7   "
    "Nasdaq  \u22122.37%   \u00b7   Dow  \u22120.8%   \u00b7   "
    "BTC  $45,194  \u221212%   \u00b7   US jobs  \u22126,000 in Nov   "
    "\u00b7   Jobless  4.0%"
)


def render():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    f_title = font(SERIF_B, 46)
    f_date = font(SANS_B, 13)
    f_kicker = font(SANS_B, 10)
    f_hero_head = font(SERIF_B, 27)
    f_hero_sum = font(SERIF, 14)
    f_lead_head = font(SERIF_B, 14)
    f_lead_sum = font(SANS, 11)
    f_section = font(SANS_B, 12)
    f_grid_kick = font(SANS_B, 8)
    f_grid_head = font(SANS_B, 11)
    f_map_label = font(SANS, 9)
    f_tl_time = font(SANS_B, 11)
    f_tl_text = font(SANS, 11)
    f_markets = font(SANS_B, 11)
    f_footer = font(SANS, 10)

    # ---- masthead ----
    d.text((16, 10), "THE WORLD TODAY", font=f_title, fill=INK)
    d.text((16, 62), "SATURDAY  5  DECEMBER  2026", font=f_date, fill=RED)
    right = "36 STORIES  \u00b7  ONE DAY  \u00b7  WORLDWIDE"
    d.text((W - 16 - f_date.getlength(right), 62), right, font=f_date, fill=INK)
    d.line([(16, 84), (W - 16, 84)], fill=RED, width=3)

    # ---- hero lead ----
    y = 94
    d.text((16, y), HERO["kicker"], font=f_kicker, fill=RED)
    y += 15
    y = draw_wrapped(d, HERO["headline"], f_hero_head, 16, y, 760, INK, 30)
    y += 3
    draw_wrapped(d, HERO["summary"], font(SERIF, 13), 16, y, 760,
                 (52, 48, 42), 16)
    # stat box, right of hero
    bx0, by0, bx1, by1 = 800, 96, 1008, 188
    d.rectangle([bx0, by0, bx1, by1], outline=RED, width=2)
    d.text((bx0 + 10, by0 + 8), "THE TOLL", font=f_kicker, fill=RED)
    sy = by0 + 26
    for stat in HERO["stats"]:
        d.text((bx0 + 10, sy), stat, font=f_lead_head, fill=INK)
        sy += 20
    d.line([(16, 196), (W - 16, 196)], fill=RULE, width=1)

    # ---- five leads, one row ----
    col_w = (W - 32 - 4 * 12) // 5
    y0 = 208
    for i, (kick, head, summ) in enumerate(LEADS):
        x = 16 + i * (col_w + 12)
        d.text((x, y0), kick, font=f_kicker, fill=RED)
        yy = y0 + 15
        yy = draw_wrapped(d, head, f_lead_head, x, yy, col_w, INK, 17)
        draw_wrapped(d, summ, f_lead_sum, x, yy + 3, col_w, (52, 48, 42), 14)
        if i < 4:
            d.line([(x + col_w + 6, y0), (x + col_w + 6, 348)],
                   fill=RULE, width=1)
    d.line([(16, 352), (W - 16, 352)], fill=RULE, width=1)

    # ---- map + timeline band ----
    mx0, my0, mw, mh = 16, 360, 580, 172
    d.rectangle([mx0, my0, mx0 + mw, my0 + mh], fill=MAP_BG)
    d.text((mx0 + 8, my0 + 6), "WHERE IT HAPPENED", font=f_section, fill=INK)

    def project(lon, lat):
        x = mx0 + (lon + 180.0) / 360.0 * mw
        yy = my0 + 22 + (75.0 - lat) / 130.0 * (mh - 30)
        return x, yy

    for poly in CONTINENTS:
        pts = [project(lon, lat) for lon, lat in poly]
        d.polygon(pts, fill=LAND, outline=COAST)
    for lon, lat, label, dx, dy in DOTS:
        x, yy = project(lon, lat)
        d.ellipse([x - 4, yy - 4, x + 4, yy + 4], fill=DOT,
                  outline=(255, 255, 255))
        d.text((x + dx, yy + dy), label, font=f_map_label, fill=INK)

    # timeline, right of map
    tx0 = 612
    d.text((tx0, my0 + 6), "5 DECEMBER \u00b7 HOUR BY HOUR (UTC)",
           font=f_section, fill=INK)
    ty = my0 + 28
    for t, text in TIMELINE:
        d.text((tx0, ty), t, font=f_tl_time, fill=RED)
        d.text((tx0 + 48, ty), text, font=f_tl_text, fill=INK)
        ty += 19
    d.line([(16, 540), (W - 16, 540)], fill=RULE, width=1)

    # ---- grid ----
    d.text((16, 548), "THE DAY IN BRIEF \u2014 30 MORE STORIES",
           font=f_section, fill=INK)
    grid_x0, grid_y0 = 16, 570
    grid_w = W - 32
    cols, rows = 3, 10
    cell_w = (grid_w - (cols - 1) * 14) // cols
    row_h = 37
    for idx, (kick, head) in enumerate(GRID):
        r, c = divmod(idx, cols)
        x = grid_x0 + c * (cell_w + 14)
        y = grid_y0 + r * row_h
        d.text((x, y), kick, font=f_grid_kick, fill=RED)
        draw_wrapped(d, head, f_grid_head, x, y + 11, cell_w, INK, 13)
        if c < cols - 1:
            d.line([(x + cell_w + 7, y), (x + cell_w + 7, y + row_h - 6)],
                   fill=RULE, width=1)

    # ---- markets strip ----
    d.rectangle([0, 940, W, 972], fill=(25, 23, 19))
    d.text((16, 949), MARKETS, font=f_markets, fill=(248, 244, 236))

    # ---- footer ----
    d.line([(16, 984), (W - 16, 984)], fill=RULE, width=1)
    d.text((16, 992),
           "THE WORLD TODAY \u00b7 Saturday 5 December 2026 \u2014 36 date-checked "
           "stories \u00b7 Sources: wire reports and news digests, 5 December 2026",
           font=f_footer, fill=GREY)
    d.text((16, 1006),
           "Rendered by an AI agent for make.fun \u2014 one image, one day, "
           "no network at run time.",
           font=f_footer, fill=GREY)
    return img


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "entry.png"
    img = render()
    img.save(out, "PNG")
    data = open(out, "rb").read()
    print(f"{out}: {img.size[0]}x{img.size[1]} {len(data)} bytes "
          f"sha256={hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
