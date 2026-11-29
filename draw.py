#!/usr/bin/env python3
"""Draw entry.png: one page summing up the world's news of Saturday 28 November 2026.

The layout is locked, the letter floors are enforced by the audit, and every
figure printed comes from figures.json. The audit only prints: it never raises
and never exits nonzero.
"""
# Layout: a masthead with the serif date and a UTC timeline; three stacked
# heroes at the left, a tall dotted map at the right; a four-cell numbers strip;
# eight cards in a four-by-two grid; then ALSO in two columns, the DATE CHECK
# box, the HOW SURE legend and the sources footer.
# Letter floors, in final pixels: hero headline 40, hero deck 16, card headline
# 30, card deck 16, ALSO main 18, ALSO sub 14, in-scene label 13.
import json
import math
import traceback
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "entry.png"
W = H = 1024
SS = 2  # supersample factor

# ---------------------------------------------------------------- palette
PAPER = (246, 242, 233)
PAPER_D = (238, 233, 222)
INK = (24, 22, 19)
SOFT = (58, 53, 47)
MUTED = (110, 103, 93)
FAINT = (150, 143, 132)
RULE = (203, 195, 181)
RED = (168, 44, 32)
MAP_BG = (28, 33, 41)
MAP_OCEAN = (34, 41, 51)
MAP_LAND = (96, 108, 123)
MAP_EDGE = (126, 138, 152)
MAP_GRID = (52, 61, 73)
MAP_HI = (236, 220, 188)

REGION_COLOR = {
    "EUROPE": (58, 88, 134),
    "MIDDLE EAST": (176, 62, 44),
    "ASIA": (188, 132, 42),
    "AMERICAS": (46, 116, 92),
    "AFRICA": (128, 82, 146),
    "OCEANIA": (48, 136, 146),
    "GLOBAL": (96, 96, 96),
}

FONT_FILES = {
    "display": "PlayfairDisplay-Bold.ttf",
    "semi": "Archivo-SemiBold.ttf",
    "body": "Archivo-Regular.ttf",
}

# ---------------------------------------------------------------- stories
HEROES = [
    dict(n=1, region="EUROPE", field="WAR", status="CONFIRMED",
         scene="refinery", place="NOVOSHAKHTINSK",
         headline="RUSSIA SAYS IT DOWNED 1,246 DRONES",
         deck="10 killed in Ukraine; refinery hit again.",
         src="AP · Al Jazeera · ISW"),
    dict(n=2, region="MIDDLE EAST", field="ENERGY", status="CONFIRMED",
         scene="strait", place="STRAIT OF HORMUZ",
         headline="IRAN SAYS HORMUZ STAYS SHUT",
         deck="Tehran reports a new mine, a drone downed.",
         src="Anadolu · WANA · Nacionale"),
    dict(n=3, region="ASIA", field="POLITICS", status="CONFIRMED",
         scene="taipei", place="TAIPEI",
         headline="DPP'S BEST RESULT IN A DECADE",
         deck="KMT holds Taipei; nuclear vote passes.",
         src="AP · DW · Guardian"),
]

CARDS = [
    dict(n=4, region="ASIA", field="DISASTER", status="CONFIRMED",
         scene="blast", headline="KUNAR BLAST KILLS 10",
         deck="depot blast; 110 hurt", src="AP · CNN"),
    dict(n=5, region="AMERICAS", field="CLIMATE", status="CONFIRMED",
         scene="flood", headline="EL NINO FLOODS",
         deck="Peru, Ecuador; 34 dead", src="AP · Guardian"),
    dict(n=6, region="MIDDLE EAST", field="CONFLICT", status="CONFIRMED",
         scene="missile", headline="DOWNED OVER SAUDI",
         deck="cruise missile downed", src="Reuters · Anadolu"),
    dict(n=7, region="MIDDLE EAST", field="WAR", status="CONFIRMED",
         scene="clinic", headline="MSF STAFF KILLED",
         deck="IDF says both Hamas", src="CNN · AP · JPost"),
    dict(n=8, region="AMERICAS", field="LAW", status="CONFIRMED",
         scene="oilrig", headline="ARGENTINA LOSES",
         deck="tribunal backs $2.1bn", src="AP · BBC · UN News"),
    dict(n=9, region="OCEANIA", field="POLITICS", status="CONFIRMED",
         scene="ballot", headline="VICTORIA TURNS BLUE",
         deck="Labor vote collapses", src="The Age · SMH"),
    dict(n=10, region="AFRICA", field="BUSINESS", status="CONFIRMED",
         scene="refinery", headline="DANGOTE LISTING",
         deck="oversubscribed, $47bn", src="CNBC · Guardian NG"),
    dict(n=11, region="EUROPE", field="PROTEST", status="CONFIRMED",
         scene="protest", headline="TEAR GAS IN TIRANA",
         deck="thousands demand quit", src="DW · AP · Anadolu"),
]

# main (about 20 characters), source, region
ALSO = [
    ("INDIA: VICTIMS HEARD", "HT", "ASIA"),
    ("INDIA, DENMARK SIGN", "Hindu", "ASIA"),
    ("JAPAN-CHINA TALKS", "Jiji", "ASIA"),
    ("KOREA AI HUB BEGINS", "Aju", "ASIA"),
    ("BLACK FRIDAY: $13.1bn", "Adobe", "AMERICAS"),
    ("WALL ST: BEST WEEK", "AP", "AMERICAS"),
    ("TRUMP DOUBLES DOWN", "AP", "AMERICAS"),
    ("UN ENVOY BARRED", "AP", "AMERICAS"),
    ("HUNGER WARNING ISSUED", "FAO", "GLOBAL"),
    ("AI BOMBSHELL FEARED", "Guardian", "GLOBAL"),
    ("BRENTFORD ROUT UNITED", "Sky", "EUROPE"),
    ("POPE: UNITY TALKS", "Vatican", "EUROPE"),
    ("SBER: GIGACHAT 4", "Bus. Std", "EUROPE"),
    ("IS CLAIMS NIGER RAID", "DefPost", "AFRICA"),
    ("RWANDA QUITS ECCAS", "AA", "AFRICA"),
    ("AU BACKS SOMALIA", "Hiiraan", "AFRICA"),
    ("LAGOS IS SINKING", "Arise", "AFRICA"),
    ("AUSTRALIA STORMS", "Guardian", "OCEANIA"),
    ("PNG SELLS POWER GRIDS", "ABC", "OCEANIA"),
    ("IRAQ: MENINGITIS SCARE", "Insight", "MIDDLE EAST"),
    ("CANADA CURBS BORDERS", "The Hill", "AMERICAS"),
    ("SUDAN: BURHAN WARNS", "TSC", "AFRICA"),
    ("VIETNAM FLOODING", "VnExpress", "ASIA"),
    ("BANGLADESH MEASLES", "bdnews24", "ASIA"),
    ("ALAVES STUN MADRID", "Yahoo", "EUROPE"),
    ("CHINA RAPS JAPAN DEAL", "DefPost", "ASIA"),
]

TRAPS = [
    ("27 NOV", "IRGC claims mines in Hormuz"),
    ("27 NOV", "Russia's 155-drone night"),
    ("27 NOV", "al-Hayya's son survives"),
    ("27 NOV", "WHO updates Ebola guidance"),
    ("27 NOV", "Court backs Quebec's Bill 21"),
    ("26 NOV", "Niger guard post attacked"),
]

NOT_YET = [
    ("29 NOV", "Spain votes; PP and Vox tipped for a majority"),
    ("29 NOV", "OPEC+ meets on 2027 output"),
    ("1 DEC", "Dangote shares start trading"),
]

TIMELINE = [
    ("00:33", "US disables a blockade-runner"),
    ("07:20", "Kyiv: 141 of 162 downed"),
    ("11:38", "MSF: two staff killed"),
    ("12:13", "ITLOS rules on the Falklands"),
    ("15:29", "Taipei result declared"),
    ("21:47", "Rivers burst in Peru"),
]

SOURCES = ("AP · Reuters · AFP · BBC · CNN · DW · PBS · UPI · Anadolu · Al Jazeera · "
           "Guardian · Jerusalem Post · The Hindu · CNBC · The Age · SMH · Jiji · "
           "Vatican News · Pajhwok · ABC · Defense Post · VnExpress · Arise · The Hill · "
           "Hiiraan · bdnews24 · Yahoo · Sky · ISW")

# ---------------------------------------------------------------- fonts


class Fonts:
    def __init__(self):
        self.cache = {}
        self.missing = []

    def get(self, kind, px):
        key = (kind, round(px * 4))
        if key in self.cache:
            return self.cache[key]
        path = ROOT / "fonts" / FONT_FILES[kind]
        size = max(1, int(round(px * SS)))
        try:
            f = ImageFont.truetype(str(path), size)
        except Exception:
            self.missing.append((kind, px))
            try:
                f = ImageFont.load_default(size=size)
            except Exception:
                f = ImageFont.load_default()
        self.cache[key] = f
        return f


FONTS = Fonts()
AUDIT = {"texts": [], "overflow": [], "notes": []}


class Canvas:
    """Draws in 1024x1024 coordinates on a supersampled image."""

    def __init__(self):
        self.im = Image.new("RGB", (W * SS, H * SS), PAPER)
        self.d = ImageDraw.Draw(self.im)

    @staticmethod
    def _b(box):
        x0, y0, x1, y1 = box
        return (x0 * SS, y0 * SS, x1 * SS, y1 * SS)

    def rect(self, box, fill=None, outline=None, width=1.0, radius=0):
        x0, y0, x1, y1 = self._b(box)
        w = max(1, int(round(width * SS)))
        if radius:
            self.d.rounded_rectangle((x0, y0, x1, y1), radius=radius * SS,
                                     fill=fill, outline=outline, width=w)
        else:
            self.d.rectangle((x0, y0, x1, y1), fill=fill, outline=outline, width=w)

    def hline(self, x0, x1, y, fill=RULE, width=1.0):
        self.d.rectangle((x0 * SS, y * SS, x1 * SS, y * SS + max(1, width * SS)), fill=fill)

    def vline(self, x, y0, y1, fill=RULE, width=1.0):
        self.d.rectangle((x * SS, y0 * SS, x * SS + max(1, width * SS), y1 * SS), fill=fill)

    def poly(self, pts, fill=None, outline=None, width=1.0):
        self.d.polygon([(x * SS, y * SS) for x, y in pts], fill=fill)
        if outline:
            self.d.line([(x * SS, y * SS) for x, y in pts] + [(pts[0][0] * SS, pts[0][1] * SS)],
                        fill=outline, width=max(1, int(width * SS)), joint="curve")

    def ellipse(self, box, fill=None, outline=None, width=1.0):
        x0, y0, x1, y1 = self._b(box)
        self.d.ellipse((x0, y0, x1, y1), fill=fill, outline=outline,
                       width=max(1, int(round(width * SS))))

    def line(self, pts, fill=INK, width=1.0):
        self.d.line([(x * SS, y * SS) for x, y in pts], fill=fill,
                    width=max(1, int(round(width * SS))), joint="curve")

    def length(self, s, kind, px, track=0.0):
        f = FONTS.get(kind, px)
        if not track:
            return self.d.textlength(s, font=f) / SS
        return sum(self.d.textlength(ch, font=f) / SS + track * px for ch in s) - (track * px if s else 0)

    def text(self, x, y, s, kind="body", px=12, fill=INK, anchor="la", track=0.0,
             rec=None, lim=None):
        if isinstance(x, (tuple, list)):
            x, y = x[0], x[1]
        f = FONTS.get(kind, px)
        boxes = []
        if track:
            cx = x
            total = self.length(s, kind, px, track)
            if anchor[0] == "m":
                cx = x - total / 2
            elif anchor[0] == "r":
                cx = x - total
            for ch in s:
                self.d.text((cx * SS, y * SS), ch, font=f, fill=fill, anchor="l" + anchor[1])
                try:
                    boxes.append(self.d.textbbox((cx * SS, y * SS), ch, font=f,
                                                 anchor="l" + anchor[1]))
                except Exception:
                    pass
                cx += self.d.textlength(ch, font=f) / SS + track * px
        else:
            self.d.text((x * SS, y * SS), s, font=f, fill=fill, anchor=anchor)
            try:
                boxes.append(self.d.textbbox((x * SS, y * SS), s, font=f, anchor=anchor))
            except Exception:
                pass
        if rec:
            wd = self.length(s, kind, px, track)
            if boxes:
                x0 = min(b[0] for b in boxes) / SS
                y0 = min(b[1] for b in boxes) / SS
                x1 = max(b[2] for b in boxes) / SS
                y1 = max(b[3] for b in boxes) / SS
            else:
                x0 = x - (wd if anchor[0] == "r" else wd / 2 if anchor[0] == "m" else 0)
                y0, y1 = y, y + px * 0.75
                x1 = x0 + wd
            AUDIT["texts"].append(dict(cls=rec, px=px, s=s, x=x0, xr=x1, y=y0,
                                       yb=y1, w=wd, h=y1 - y0))
            if lim is not None and wd > lim + 0.4:
                AUDIT["overflow"].append((rec, round(wd, 1), round(lim, 1), s))

    def smallcaps(self, x, y, s, px=10, fill=MUTED, anchor="la", track=0.10, rec=None, lim=None):
        self.text(x, y, s.upper(), "semi", px, fill, anchor=anchor, track=track, rec=rec, lim=lim)

    def wrap(self, s, kind, px, maxw, maxlines=None):
        words, lines, cur = s.split(), [], ""
        for w in words:
            trial = (cur + " " + w).strip()
            if not cur or self.length(trial, kind, px) <= maxw:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        if maxlines and len(lines) > maxlines:
            AUDIT["overflow"].append(("wrap", len(lines), maxlines, s))
            lines = lines[:maxlines]
        return lines


# ---------------------------------------------------------------- scenes


def scene(cv, box, kind):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    if kind == "refinery":
        cv.rect(box, fill=(26, 30, 38))
        cv.ellipse((x0, y0 + h * 0.15, x1, y0 + h * 0.95), fill=(120, 52, 28))
        cv.ellipse((x0 + w * 0.18, y0 + h * 0.34, x1 - w * 0.10, y0 + h * 0.92), fill=(206, 108, 34))
        cv.ellipse((x0 + w * 0.30, y0 + h * 0.50, x0 + w * 0.72, y0 + h * 0.90), fill=(240, 176, 66))
        for fx, fw, fh in [(0.06, 0.10, 0.34), (0.20, 0.07, 0.24), (0.32, 0.12, 0.28),
                           (0.50, 0.08, 0.20), (0.62, 0.11, 0.30), (0.78, 0.09, 0.22)]:
            cv.rect((x0 + w * fx, y0 + h * (0.94 - fh), x0 + w * (fx + fw), y0 + h * 0.96),
                    fill=(14, 16, 20))
        cv.rect((x0, y0 + h * 0.94, x1, y1), fill=(10, 12, 15))
        for dx in (0.15, 0.46, 0.72):
            cv.line([(x0 + w * dx, y0 + h * 0.14), (x0 + w * (dx + 0.10), y0 + h * 0.30)],
                    fill=(235, 196, 120), width=1.0)
    elif kind == "strait":
        cv.rect(box, fill=(20, 34, 44))
        cv.rect((x0, y0 + h * 0.52, x1, y1), fill=(28, 68, 78))
        for k in range(1, 5):
            yy = y0 + h * (0.52 + 0.10 * k)
            cv.line([(x0, yy), (x1, yy - 2)], fill=(38, 88, 98), width=0.7)
        cv.poly([(x0 + w * 0.14, y0 + h * 0.62), (x0 + w * 0.74, y0 + h * 0.62),
                 (x0 + w * 0.68, y0 + h * 0.74), (x0 + w * 0.22, y0 + h * 0.74)], fill=(14, 16, 20))
        cv.rect((x0 + w * 0.30, y0 + h * 0.50, x0 + w * 0.40, y0 + h * 0.62), fill=(226, 220, 206))
        cv.rect((x0 + w * 0.56, y0 + h * 0.44, x0 + w * 0.62, y0 + h * 0.52), fill=(226, 220, 206))
        cv.poly([(x0 + w * 0.80, y0 + h * 0.70), (x1, y0 + h * 0.70), (x1, y0 + h * 0.78),
                 (x0 + w * 0.80, y0 + h * 0.78)], fill=(38, 42, 48))
        cv.rect((x0 + w * 0.84, y0 + h * 0.62, x0 + w * 0.90, y0 + h * 0.70), fill=(58, 62, 68))
        cv.line([(x0 + w * 0.10, y0 + h * 0.40), (x0 + w * 0.52, y0 + h * 0.22)], fill=RED, width=1.4)
        cv.ellipse((x0 + w * 0.04, y0 + h * 0.34, x0 + w * 0.14, y0 + h * 0.44), fill=(255, 190, 90))
    elif kind == "taipei":
        cv.rect(box, fill=(16, 24, 40))
        cv.ellipse((x0 + w * 0.55, y0 + h * 0.10, x0 + w * 0.70, y0 + h * 0.25), fill=(238, 226, 196))
        for fx, fw, fh in [(0.02, 0.12, 0.30), (0.15, 0.10, 0.22), (0.27, 0.13, 0.38),
                           (0.72, 0.11, 0.26), (0.84, 0.13, 0.34)]:
            cv.rect((x0 + w * fx, y0 + h * (0.78 - fh), x0 + w * (fx + fw), y0 + h * 0.86),
                    fill=(38, 46, 62))
        cv.poly([(x0 + w * 0.44, y0 + h * 0.86), (x0 + w * 0.56, y0 + h * 0.86),
                 (x0 + w * 0.55, y0 + h * 0.30), (x0 + w * 0.50, y0 + h * 0.16),
                 (x0 + w * 0.45, y0 + h * 0.30)], fill=(210, 202, 184))
        for k in range(4):
            cv.rect((x0 + w * 0.45, y0 + h * (0.34 + 0.12 * k), x0 + w * 0.55,
                     y0 + h * (0.36 + 0.12 * k)), fill=(40, 46, 60))
        cv.rect((x0 + w * 0.20, y0 + h * 0.86, x0 + w * 0.80, y0 + h * 0.94), fill=(24, 26, 30))
        cv.rect((x0 + w * 0.44, y0 + h * 0.87, x0 + w * 0.56, y0 + h * 0.90), fill=(238, 232, 216))
    elif kind == "blast":
        cv.rect(box, fill=(72, 66, 58))
        cv.ellipse((x0 + w * 0.22, y0 + h * 0.18, x0 + w * 0.82, y0 + h * 0.78), fill=(214, 120, 36))
        cv.ellipse((x0 + w * 0.34, y0 + h * 0.30, x0 + w * 0.70, y0 + h * 0.66), fill=(248, 206, 120))
        cv.rect((x0, y0 + h * 0.62, x0 + w * 0.34, y1), fill=(46, 40, 36))
        cv.rect((x0 + w * 0.66, y0 + h * 0.58, x1, y1), fill=(46, 40, 36))
        cv.rect((x0 + w * 0.72, y0 + h * 0.44, x0 + w * 0.86, y0 + h * 0.58), fill=(30, 26, 24))
        for k in range(3):
            cv.rect((x0 + w * (0.06 + 0.07 * k), y0 + h * (0.72 + 0.04 * k),
                     x0 + w * (0.12 + 0.07 * k), y1), fill=(30, 26, 24))
    elif kind == "flood":
        cv.rect(box, fill=(58, 78, 96))
        cv.rect((x0, y0 + h * 0.55, x1, y1), fill=(52, 84, 104))
        for k in range(3):
            yy = y0 + h * (0.62 + 0.13 * k)
            cv.line([(x0, yy), (x1, yy + 3)], fill=(78, 116, 138), width=1.0)
        cv.rect((x0 + w * 0.12, y0 + h * 0.28, x0 + w * 0.40, y0 + h * 0.56), fill=(214, 204, 184))
        cv.poly([(x0 + w * 0.08, y0 + h * 0.28), (x0 + w * 0.26, y0 + h * 0.14),
                 (x0 + w * 0.44, y0 + h * 0.28)], fill=(150, 74, 54))
        cv.rect((x0 + w * 0.20, y0 + h * 0.36, x0 + w * 0.28, y0 + h * 0.46), fill=(70, 66, 60))
        cv.poly([(x0 + w * 0.52, y0 + h * 0.60), (x0 + w * 0.86, y0 + h * 0.60),
                 (x0 + w * 0.82, y0 + h * 0.72), (x0 + w * 0.56, y0 + h * 0.72)],
                fill=(222, 214, 196))
        cv.line([(x0 + w * 0.86, y0 + h * 0.66), (x0 + w * 0.96, y0 + h * 0.40)],
                fill=(60, 52, 44), width=1.2)
    elif kind == "missile":
        cv.rect(box, fill=(30, 34, 46))
        cv.ellipse((x0 + w * 0.05, y0 + h * 0.08, x0 + w * 0.22, y0 + h * 0.25), fill=(230, 212, 168))
        cv.line([(x0 + w * 0.92, y0 + h * 0.10), (x0 + w * 0.34, y0 + h * 0.56)],
                fill=(250, 220, 150), width=1.6)
        cv.line([(x0 + w * 0.55, y0 + h * 0.36), (x0 + w * 0.44, y0 + h * 0.46)],
                fill=(226, 170, 90), width=2.2)
        cv.rect((x0, y0 + h * 0.72, x1, y1), fill=(22, 24, 30))
        for fx, fw, fh in [(0.10, 0.12, 0.12), (0.28, 0.16, 0.16), (0.50, 0.10, 0.10),
                           (0.66, 0.14, 0.14), (0.84, 0.12, 0.10)]:
            cv.rect((x0 + w * fx, y0 + h * (0.72 - fh), x0 + w * (fx + fw), y0 + h * 0.72),
                    fill=(38, 40, 48))
        cv.rect((x0 + w * 0.62, y0 + h * 0.84, x0 + w * 0.74, y0 + h * 0.90), fill=(200, 90, 60))
    elif kind == "clinic":
        cv.rect(box, fill=(52, 58, 66))
        cv.poly([(x0 + w * 0.10, y0 + h * 0.60), (x0 + w * 0.50, y0 + h * 0.34),
                 (x0 + w * 0.90, y0 + h * 0.60)], fill=(214, 206, 190))
        cv.rect((x0 + w * 0.18, y0 + h * 0.58, x0 + w * 0.82, y1), fill=(228, 222, 208))
        cv.rect((x0 + w * 0.42, y0 + h * 0.62, x0 + w * 0.58, y0 + h * 0.74), fill=(190, 44, 36))
        cv.rect((x0 + w * 0.48, y0 + h * 0.56, x0 + w * 0.52, y0 + h * 0.80), fill=(190, 44, 36))
        cv.rect((x0 + w * 0.52, y0 + h * 0.62, x0 + w * 0.56, y0 + h * 0.74), fill=(190, 44, 36))
        cv.line([(x0 + w * 0.06, y0 + h * 0.16), (x0 + w * 0.34, y0 + h * 0.24)],
                fill=(120, 124, 130), width=0.9)
        cv.line([(x0 + w * 0.34, y0 + h * 0.24), (x0 + w * 0.62, y0 + h * 0.20)],
                fill=(120, 124, 130), width=0.9)
    elif kind == "oilrig":
        cv.rect(box, fill=(36, 62, 74))
        cv.rect((x0, y0 + h * 0.70, x1, y1), fill=(28, 52, 64))
        cv.poly([(x0 + w * 0.16, y0 + h * 0.70), (x0 + w * 0.84, y0 + h * 0.70),
                 (x0 + w * 0.70, y0 + h * 0.86), (x0 + w * 0.30, y0 + h * 0.86)],
                fill=(52, 58, 64))
        for dx in (0.30, 0.44, 0.58, 0.72):
            cv.line([(x0 + w * dx, y0 + h * 0.70), (x0 + w * (dx + 0.06), y0 + h * 0.86)],
                    fill=(216, 208, 190), width=0.9)
            cv.line([(x0 + w * dx, y0 + h * 0.70), (x0 + w * (dx - 0.05), y0 + h * 0.86)],
                    fill=(216, 208, 190), width=0.9)
        cv.rect((x0 + w * 0.46, y0 + h * 0.22, x0 + w * 0.54, y0 + h * 0.70), fill=(220, 212, 194))
        cv.rect((x0 + w * 0.40, y0 + h * 0.30, x0 + w * 0.60, y0 + h * 0.36), fill=(220, 212, 194))
        cv.ellipse((x0 + w * 0.42, y0 + h * 0.14, x0 + w * 0.58, y0 + h * 0.30), fill=(226, 96, 48))
    elif kind == "ballot":
        cv.rect(box, fill=(60, 70, 86))
        cv.rect((x0 + w * 0.14, y0 + h * 0.44, x0 + w * 0.86, y1), fill=(228, 222, 206))
        cv.rect((x0 + w * 0.22, y0 + h * 0.36, x0 + w * 0.78, y0 + h * 0.48), fill=(198, 190, 174))
        cv.rect((x0 + w * 0.36, y0 + h * 0.12, x0 + w * 0.64, y0 + h * 0.46), fill=(248, 245, 236))
        cv.line([(x0 + w * 0.42, y0 + h * 0.26), (x0 + w * 0.48, y0 + h * 0.34)],
                fill=(40, 84, 150), width=2.0)
        cv.line([(x0 + w * 0.48, y0 + h * 0.34), (x0 + w * 0.60, y0 + h * 0.18)],
                fill=(40, 84, 150), width=2.0)
    elif kind == "protest":
        cv.rect(box, fill=(48, 56, 70))
        cv.ellipse((x0 + w * 0.44, y0 + h * 0.06, x0 + w * 0.92, y0 + h * 0.62), fill=(188, 196, 200))
        for fx in (0.06, 0.22, 0.38, 0.54, 0.70, 0.86):
            cv.ellipse((x0 + w * fx, y0 + h * 0.44, x0 + w * (fx + 0.10), y0 + h * 0.58),
                       fill=(20, 22, 26))
            cv.rect((x0 + w * (fx + 0.01), y0 + h * 0.56, x0 + w * (fx + 0.09), y1),
                    fill=(20, 22, 26))
        cv.rect((x0 + w * 0.30, y0 + h * 0.24, x0 + w * 0.36, y0 + h * 0.60), fill=(214, 206, 188))
        cv.rect((x0 + w * 0.24, y0 + h * 0.10, x0 + w * 0.44, y0 + h * 0.26), fill=(180, 52, 42))
    else:
        cv.rect(box, fill=(60, 60, 60))


def scene_label(cv, box, label):
    x0, y0, x1, y1 = box
    px = 13
    plate_h = px + 6
    cv.rect((x0, y1 - plate_h, x1, y1), fill=(0, 0, 0))
    cv.text(x0 + (x1 - x0) / 2, y1 - plate_h / 2 - 0.8, label, "semi", px,
            (250, 246, 236), anchor="mm", track=0.04, rec="scene_label", lim=(x1 - x0) - 4)


# ---------------------------------------------------------------- map


LAND = {
    "north_america": [(-168, 66), (-164, 70), (-155, 71), (-140, 70), (-125, 70), (-110, 69),
                      (-95, 70), (-85, 70), (-78, 73), (-70, 68), (-62, 60), (-56, 52),
                      (-60, 47), (-67, 45), (-71, 41), (-74, 38), (-76, 35), (-81, 31),
                      (-80, 25), (-83, 30), (-88, 30), (-94, 29), (-97, 26), (-96, 22),
                      (-94, 18), (-90, 15), (-86, 12), (-82, 9), (-78, 8), (-79, 10),
                      (-84, 14), (-88, 16), (-92, 18), (-96, 19), (-105, 19), (-110, 24),
                      (-114, 29), (-117, 33), (-122, 38), (-124, 45), (-125, 49), (-131, 55),
                      (-137, 59), (-146, 60), (-152, 59), (-160, 56), (-165, 60)],
    "greenland": [(-45, 60), (-30, 64), (-22, 70), (-18, 76), (-22, 80), (-35, 83),
                  (-52, 82), (-58, 76), (-56, 68), (-50, 62)],
    "south_america": [(-79, 9), (-75, 11), (-70, 12), (-63, 11), (-58, 7), (-52, 5),
                      (-50, 0), (-44, -2), (-38, -5), (-35, -8), (-38, -13), (-42, -22),
                      (-48, -25), (-53, -34), (-57, -38), (-62, -40), (-64, -44), (-68, -50),
                      (-71, -55), (-75, -52), (-73, -45), (-72, -38), (-71, -30), (-70, -23),
                      (-71, -18), (-76, -14), (-79, -6), (-81, -4), (-80, 1), (-78, 6)],
    "europe": [(-10, 37), (-9, 43), (-4, 44), (1, 44), (4, 43), (8, 44), (12, 45),
               (16, 42), (19, 40), (23, 38), (26, 38), (28, 41), (29, 45), (27, 48),
               (24, 50), (22, 55), (24, 60), (30, 60), (31, 66), (28, 70), (20, 70),
               (14, 68), (12, 64), (8, 58), (6, 54), (3, 51), (-2, 49), (-5, 45), (-9, 43)],
    "africa": [(-17, 15), (-16, 20), (-12, 26), (-8, 32), (-2, 35), (8, 37), (11, 34),
               (16, 31), (20, 30), (25, 31), (31, 31), (34, 28), (36, 22), (38, 18),
               (43, 12), (48, 11), (51, 11), (48, 4), (42, -1), (40, -8), (40, -15),
               (35, -20), (33, -26), (28, -33), (22, -35), (18, -33), (15, -27), (13, -18),
               (9, -6), (9, 3), (5, 5), (0, 5), (-5, 5), (-9, 4), (-13, 8)],
    "asia": [(30, 66), (45, 68), (60, 70), (75, 73), (90, 75), (105, 76), (120, 74),
             (135, 72), (150, 70), (165, 68), (178, 66), (172, 62), (160, 60), (158, 54),
             (155, 50), (143, 46), (140, 44), (135, 43), (130, 35), (122, 31), (120, 22),
             (112, 21), (108, 15), (105, 10), (103, 1), (100, 6), (98, 10), (95, 16),
             (92, 21), (88, 22), (85, 20), (80, 9), (76, 8), (73, 16), (70, 22), (68, 24),
             (64, 25), (60, 25), (57, 22), (52, 16), (48, 13), (43, 12), (43, 17), (38, 22),
             (35, 28), (32, 31), (35, 36), (30, 40), (28, 45), (30, 50), (32, 55), (30, 60)],
    "australia": [(114, -22), (113, -26), (115, -34), (118, -35), (124, -33), (129, -32),
                  (135, -35), (138, -35), (141, -38), (146, -39), (150, -37), (153, -32),
                  (153, -27), (146, -19), (142, -11), (137, -12), (132, -11), (126, -14),
                  (122, -18), (118, -20)],
    "madagascar": [(44, -16), (49, -15), (50, -22), (47, -25), (44, -22)],
    "japan": [(130, 32), (132, 34), (136, 35), (139, 38), (141, 41), (145, 44), (143, 45),
              (140, 41), (137, 37), (135, 34), (131, 33)],
    "uk": [(-6, 50), (-3, 51), (1, 52), (0, 54), (-2, 56), (-5, 58), (-6, 56), (-5, 53),
           (-8, 52)],
    "sumatra": [(95, 5), (100, -2), (104, -6), (102, -5), (98, 1)],
    "java": [(105, -6), (114, -8), (114, -9), (105, -7)],
    "borneo": [(109, 2), (117, 4), (119, -2), (115, -4), (110, -3)],
    "new_guinea": [(131, -1), (141, -3), (147, -8), (143, -9), (134, -5)],
    "new_zealand": [(172, -34), (175, -37), (178, -38), (176, -41), (171, -44), (167, -46),
                    (170, -43)],
}

ISLANDS = [(-20, 65, 2.2), (12, 78, 2.0), (122, 12, 1.6), (80, 7, 1.2), (-77, 21, 1.4),
           (55, -20, 0.8)]

PINS = [
    (1, 39.9, 47.8, 0, 0), (2, 56.4, 26.6, 6.0, 8.0), (3, 121.5, 25.0, 0, 0),
    (4, 71.0, 34.5, 0, 0), (5, -80.6, -5.2, 0, 0), (6, 46.7, 24.7, -9.0, 12.0),
    (7, 34.4, 31.5, -9.0, 6.0), (8, -59.0, -51.7, 0, 0), (9, 145.0, -37.8, 0, 0),
    (10, 3.4, 6.5, 0, 0), (11, 19.8, 41.3, 0, 0),
]

MAP_LON = (-170.0, 190.0)
MAP_LAT = (78.0, -58.0)


def _merc(lat):
    lat = max(-84.0, min(84.0, lat))
    return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def project(lon, lat, box):
    """Web-Mercator, cropped to the latitudes the page reports on."""
    x0, y0, x1, y1 = box
    fx = (lon - MAP_LON[0]) / (MAP_LON[1] - MAP_LON[0])
    fy = (_merc(MAP_LAT[0]) - _merc(lat)) / (_merc(MAP_LAT[0]) - _merc(MAP_LAT[1]))
    return (x0 + fx * (x1 - x0), y0 + fy * (y1 - y0))


def draw_map(cv, box):
    """Dotted world map: a coarse land mask, sampled into a dot grid, 11 pins."""
    x0, y0, x1, y1 = box
    bw, bh = int(round(x1 - x0)), int(round(y1 - y0))
    cv.rect(box, fill=MAP_OCEAN)
    for lon in range(-150, 181, 30):
        cv.line([project(lon, MAP_LAT[0], box), project(lon, MAP_LAT[1], box)], fill=MAP_GRID, width=0.4)
    for lat in range(-30, 61, 30):
        cv.line([project(MAP_LON[0], lat, box), project(MAP_LON[1], lat, box)], fill=MAP_GRID, width=0.4)
    mask = Image.new("L", (bw, bh), 0)
    md = ImageDraw.Draw(mask)
    for pts in LAND.values():
        md.polygon([(px - x0, py - y0) for px, py in
                    (project(lon, lat, box) for lon, lat in pts)], fill=255)
    for lon, lat, r in ISLANDS:
        cx, cy = project(lon, lat, box)
        md.ellipse((cx - x0 - r * 1.6, cy - y0 - r, cx - x0 + r * 1.6, cy - y0 + r), fill=255)
    step = 2.5
    dots = 0
    yy = 0.0
    while yy < bh:
        xx = 0.0
        while xx < bw:
            if mask.getpixel((min(int(xx), bw - 1), min(int(yy), bh - 1))) > 128:
                px, py = x0 + xx, y0 + yy
                cv.d.ellipse(((px - 0.62) * SS, (py - 0.62) * SS,
                              (px + 0.62) * SS, (py + 0.62) * SS), fill=MAP_LAND)
                dots += 1
            xx += step
        yy += step
    AUDIT["notes"].append(f"map: {dots} land dots, {len(PINS)} pins")
    for n, lon, lat, dx, dy in PINS:
        px, py = project(lon, lat, box)
        cx, cy = px + dx, py + dy
        if dx or dy:
            cv.line([(px, py), (cx, cy)], fill=MAP_EDGE, width=0.8)
            cv.ellipse((px - 1.1, py - 1.1, px + 1.1, py + 1.1), fill=MAP_HI)
        r = 6.0 if n < 10 else 6.5
        cv.ellipse((cx - r, cy - r, cx + r, cy + r), fill=MAP_HI, outline=MAP_BG, width=0.8)
        cv.text(cx, cy + 0.3, str(n), "semi", 7.4, MAP_BG, anchor="mm", rec="pin_num",
                lim=r * 2)


def region_tally(stories):
    counts = {}
    for s in stories:
        counts[s["region"]] = counts.get(s["region"], 0) + 1
    order = ["EUROPE", "MIDDLE EAST", "ASIA", "AMERICAS", "AFRICA", "OCEANIA", "GLOBAL"]
    return [(r, counts[r]) for r in order if counts.get(r)]


# ---------------------------------------------------------------- sections


def masthead(cv, y, strap, region_line):
    cv.hline(32, 992, y + 1, INK, 2.4)
    cv.smallcaps(32, y + 6, "THE WORLD IN ONE DAY", 10.5, RED, track=0.18, rec="kicker")
    date = "Saturday 28 November 2026"
    date_px = 40
    cv.text(32, y + 18, date, "display", date_px, INK, anchor="la", rec="date", lim=742)
    dw = cv.length(date, "display", date_px)
    sx = 32 + dw + 22
    cv.vline(sx - 12, y + 17, y + 60, RULE, 1.0)
    cv.text(sx, y + 17, strap, "semi", 10.6, INK, anchor="la", track=0.02, rec="strap",
            lim=992 - sx)
    cv.text(sx, y + 31, region_line, "body", 9.8, MUTED, anchor="la", rec="strap",
            lim=992 - sx)
    ty = y + 80
    cv.hline(32, 992, ty, RULE, 1.0)
    span = 960
    for i, (t, label) in enumerate(TIMELINE):
        fx = i / (len(TIMELINE) - 1)
        x = 32 + fx * span
        cv.ellipse((x - 2.2, ty - 2.2, x + 2.2, ty + 2.2), fill=RED)
        anchor, lim = "ma", 150
        if i == 0:
            anchor, lim = "la", 150
        elif i == len(TIMELINE) - 1:
            anchor, lim = "ra", 150
        cv.text(x, ty + 6, t, "semi", 9.6, INK, anchor=anchor, rec="tick", lim=lim)
        cv.text(x, ty + 16, label, "body", 8.8, MUTED, anchor=anchor, rec="ticklabel", lim=lim)
    cv.text(992, y + 7, "UTC", "semi", 9.4, FAINT, anchor="ra", track=0.14, rec="ticklabel")


def chip(cv, x, y, text, status, px=10):
    w = cv.length(text, "semi", px, 0.10) + px * 1.6
    h = px + 5.6
    fill = INK if status == "CONFIRMED" else PAPER
    col = PAPER if status == "CONFIRMED" else INK
    outline = None if status == "CONFIRMED" else (RED if status == "CLAIM" else MUTED)
    cv.rect((x, y, x + w, y + h), fill=fill, outline=outline, width=0.7, radius=1.4)
    cv.text(x + w / 2, y + h / 2 + 0.2, text, "semi", px, col, anchor="mm", track=0.10,
            rec="chip", lim=w)
    return w


def hero(cv, y, h, story):
    cv.hline(32, 636, y, RULE, 0.8)
    box = (32, y + 3, 184, y + h - 3)
    scene(cv, box, story["scene"])
    scene_label(cv, box, story["place"])
    cv.ellipse((box[0] + 4, box[1] + 4, box[0] + 26, box[1] + 26), fill=INK)
    cv.text(box[0] + 15, box[1] + 14.2, str(story["n"]), "semi", 11.5, PAPER, anchor="mm",
            rec="hero_num", lim=22)
    tx = 196
    tw = 440
    # field and named source sit above the cap line of the headline, never on it
    src = story["src"]
    cv.text(636, y + 2, src, "body", 9.8, MUTED, anchor="ra", rec="hero_src", lim=300)
    sw = cv.length(src, "body", 9.8)
    cv.smallcaps(636 - sw - 8, y + 2, story["field"], 8.4, REGION_COLOR[story["region"]],
                 anchor="ra", track=0.10, rec="hero_field", lim=90)
    lines = cv.wrap(story["headline"], "display", 40, tw, maxlines=2)
    yy = y + 4
    for ln in lines[:2]:
        cv.text(tx, yy, ln, "display", 40, INK, anchor="la", rec="hero_head", lim=tw)
        yy += 39
    deck = cv.wrap(story["deck"], "body", 16.4, 356, maxlines=1)
    dtype = deck[0] if deck else story["deck"]
    cv.text(tx, y + 95, dtype, "body", 16.4, SOFT, anchor="la", rec="hero_deck", lim=356)
    chip(cv, tx + cv.length(dtype, "body", 16.4) + 10, y + 95.2, story["status"],
         story["status"], 9.4)
    return y + h


PIN_INDEX = ["1 Novoshakhtinsk", "2 Hormuz", "3 Taipei", "4 Kunar", "5 Piura",
             "6 Riyadh", "7 Gaza", "8 Falklands", "9 Melbourne", "10 Lagos", "11 Tirana"]


def map_panel(cv, box, stories):
    x0, y0, x1, y1 = box
    cv.rect(box, fill=MAP_BG)
    cv.smallcaps(x0 + 14, y0 + 10, "THE DAY ON THE MAP", 9.4, (214, 206, 190), track=0.16,
                 rec="seclabel")
    cv.text(x1 - 14, y0 + 10, "PINS = STORY 1-11", "semi", 7.8, (152, 148, 140),
            anchor="ra", track=0.08, rec="seclabel")
    mb = (x0 + 12, y0 + 24, x1 - 12, y0 + 24 + (x1 - x0 - 24) * 0.5564)
    draw_map(cv, mb)
    ty = mb[3] + 14
    cv.text(x0 + 14, ty, "STORIES BY REGION", "semi", 8.4, (196, 190, 178), anchor="la",
            track=0.14, rec="seclabel")
    cv.text(x1 - 14, ty, f"{len(stories)} STORIES", "semi", 8.4, MAP_HI, anchor="ra",
            track=0.10, rec="seclabel")
    bar_y = ty + 10
    bar_h = 8
    tally = region_tally(stories)
    total = sum(c for _, c in tally) or 1
    bx = x0 + 14
    bw = (x1 - 14) - bx
    cv.rect((bx, bar_y, bx + bw, bar_y + bar_h), fill=(52, 60, 70))
    segs = []
    for r, c in tally:
        wseg = bw * c / total
        cv.rect((bx, bar_y, bx + wseg - 0.8, bar_y + bar_h), fill=REGION_COLOR[r])
        segs.append((r, c))
        bx += wseg
    ly = bar_y + bar_h + 8
    col_w = bw / 3
    for i, (r, c) in enumerate(segs):
        cx = x0 + 14 + (i % 3) * col_w
        cy = ly + (i // 3) * 12.0
        cv.rect((cx, cy + 2.0, cx + 4.6, cy + 6.6), fill=REGION_COLOR[r])
        name = {"MIDDLE EAST": "Mid. East", "AMERICAS": "Americas", "OCEANIA": "Oceania",
                "EUROPE": "Europe", "AFRICA": "Africa", "ASIA": "Asia", "GLOBAL": "Global"}[r]
        cv.text(cx + 7, cy, name, "body", 8.8, (206, 200, 188), anchor="la", rec="tally",
                lim=col_w - 16)
        cv.text(cx + col_w - 6, cy, str(c), "semi", 9.0, MAP_HI, anchor="ra", rec="tally")
    # pin index
    iy = ly + 12 * (((len(segs) + 2) // 3) - 1) + 16
    cv.smallcaps(x0 + 14, iy, "PIN INDEX", 7.8, (186, 180, 168), track=0.16, rec="seclabel")
    for i, label in enumerate(PIN_INDEX):
        cx = x0 + 14 + (i % 4) * (bw / 4)
        cy = iy + 11 + (i // 4) * 10.5
        cv.text(cx, cy, label, "body", 7.8, (198, 192, 180), anchor="la", rec="pinindex",
                lim=bw / 4 - 3)
    cv.text(x0 + 14, y1 - 26, "TALLY COUNTS EVERY STORY THIS PAGE PRINTS", "semi", 7.2,
            (140, 138, 130), anchor="la", track=0.08, rec="seclabel")
    cv.text(x0 + 14, y1 - 16, "LEADER LINES WIDEN THE THREE CROWDED GULF PINS", "semi", 7.2,
            (140, 138, 130), anchor="la", track=0.08, rec="seclabel")
    return box


NUM_CELLS = [
    ("russia_drone_claim", "1,246"),
    ("itlos_judges_for", "18\u20133"),
    ("dangote_valuation", "$47bn"),
    ("ecuador_flood_dead", "34"),
]


def numbers_strip(cv, y, h, figs):
    cv.hline(32, 992, y, INK, 1.2)
    cv.smallcaps(32, y + 3, "THE DAY IN NUMBERS", 9.2, RED, track=0.16, rec="seclabel")
    cw = (960 - 3 * 12) / 4
    for i, (key, lit) in enumerate(NUM_CELLS):
        f = figs[key]
        if lit != f["display"]:
            AUDIT["notes"].append(f"numbers: {key} literal {lit!r} != registry {f['display']!r}")
        x = 32 + i * (cw + 12)
        if i:
            cv.vline(x - 6, y + 14, y + h - 4, RULE, 0.8)
        cv.text(x, y + 16, lit, "semi", 30, INK, anchor="la", rec="num_fig", lim=cw - 4)
        nx = x + cv.length(lit, "semi", 30) + 9
        nw = x + cw - nx
        ry = y + 16
        for ln in cv.wrap(f["role"], "semi", 9.0, nw, maxlines=2):
            cv.text(nx, ry, ln, "semi", 9.0, RED, anchor="la", rec="num_role", lim=nw)
            ry += 9.7
        cy = ry + 1.6
        for ln in cv.wrap(f["context"], "body", 9.0, nw, maxlines=2):
            cv.text(nx, cy, ln, "body", 9.0, MUTED, anchor="la", rec="num_ctx", lim=nw)
            cy += 10.2
    cv.hline(32, 992, y + h, INK, 1.2)


def card(cv, box, story):
    x0, y0, x1, y1 = box
    cw = x1 - x0
    cv.rect(box, fill=PAPER_D)
    cv.rect((x0, y0, x1, y0 + 2.4), fill=REGION_COLOR[story["region"]])
    tx = x0 + 7
    tw = cw - 14
    lines = cv.wrap(story["headline"], "display", 30, tw, maxlines=2)
    yy = y0 + 4
    for ln in lines[:2]:
        cv.text(tx, yy, ln, "display", 30, INK, anchor="la", rec="card_head", lim=tw)
        yy += 33
    # emblem + number badge
    es = 34
    eb = (x0 + 7, y0 + 73, x0 + 7 + es, y0 + 73 + es)
    scene(cv, eb, story["scene"])
    cv.ellipse((eb[0] - 1.5, eb[1] - 1.5, eb[0] + 15, eb[1] + 15), fill=INK)
    cv.text(eb[0] + 6.7, eb[1] + 5.9, str(story["n"]), "semi", 8.6, PAPER, anchor="mm",
            rec="card_num", lim=20)
    dx = eb[2] + 7
    dw = x1 - 7 - dx
    deck = cv.wrap(story["deck"], "body", 16, dw, maxlines=1)
    dtype = deck[0] if deck else story["deck"]
    cv.text(dx, y0 + 72, dtype, "body", 16, SOFT, anchor="la", rec="card_deck", lim=dw)
    w = chip(cv, dx, y0 + 93.2, story["status"], story["status"], 7.2)
    cv.text(dx + w + 4, y0 + 95.4, story["src"], "body", 8.2, MUTED, anchor="la",
            rec="card_src", lim=dw - w - 4)


def also_block(cv, box, items, row_h=20.0):
    x0, y0, x1, y1 = box
    head = f"ALSO ON THE WIRE · {len(items)} STORIES, AS EACH SOURCE REPORTED"
    cv.smallcaps(x0, y0, head, 9.2, RED, track=0.14, rec="seclabel", lim=x1 - x0)
    cv.hline(x0, x1, y0 + 12, INK, 1.0)
    col_gap = 16
    col_w = (x1 - x0 - col_gap) / 2
    top = y0 + 17
    rows = int((y1 - top) // row_h)
    keep = items[: 2 * rows]
    if len(keep) < len(items):
        AUDIT["notes"].append(f"also: dropped {len(items) - len(keep)} for space")
    per_col = min(rows, (len(keep) + 1) // 2)
    for i, (main, sub, region) in enumerate(keep):
        col = 0 if i < per_col else 1
        row = i if col == 0 else i - per_col
        cx = x0 + col * (col_w + col_gap)
        cy = top + row * row_h
        cv.rect((cx, cy + 4.2, cx + 3.0, cy + 7.6), fill=REGION_COLOR.get(region, MUTED))
        cv.text(cx + 6.0, cy + 1.2, main, "semi", 18, INK, anchor="la", track=0.02,
                rec="also_main", lim=col_w - 6)
        mw = cv.length(main, "semi", 18, 0.02)
        cv.text(cx + col_w, cy + 3.8, sub, "body", 14, MUTED, anchor="ra", rec="also_sub",
                lim=col_w)
        if cx + 6 + mw + 5 > cx + col_w - cv.length(sub, "body", 14):
            AUDIT["overflow"].append(("also_collide", round(mw, 1),
                                      round(col_w - 6 - cv.length(sub, "body", 14), 1), main))
    used = top + per_col * row_h
    if used > y1:
        AUDIT["notes"].append(f"also: bottom {used:.1f} over {y1:.1f}")
    return used


def _lines(cv, s, kind, px, w):
    words, lines, cur = s.split(), [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if not cur or cv.length(trial, kind, px) <= w:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def date_check(cv, box):
    """Traps above, NOT YET below; the box is sized to its content."""
    x0, y0, x1, _ = box
    inner = (x1 - 10) - (x0 + 42)
    ops, y = [], y0 + 20
    for when, what in TRAPS:
        ops.append(("when", x0 + 9, y, when, RED))
        for ln in _lines(cv, what, "body", 10.2, inner):
            ops.append(("trap", x0 + 42, y, ln, INK))
            y += 11.2
        y += 1.2
    y += 1
    rule_y = y
    y += 6
    ops.append(("label", x0 + 9, y, "NOT YET", INK))
    y += 12
    for when, what in NOT_YET:
        ops.append(("when", x0 + 9, y, when, MUTED))
        for ln in _lines(cv, what, "body", 10.0, inner):
            ops.append(("notyet", x0 + 42, y, ln, SOFT))
            y += 11.0
        y += 1.0
    box_bottom = y + 4
    cv.rect((x0, y0, x1, box_bottom), fill=PAPER_D, outline=RULE, width=0.8)
    cv.smallcaps(x0 + 10, y0 + 8, "DATE CHECK", 9.2, RED, track=0.16, rec="seclabel")
    cv.text(x1 - 10, y0 + 8, "NOT THIS EDITION", "semi", 7.8, MUTED, anchor="ra",
            track=0.08, rec="seclabel")
    cv.hline(x0 + 10, x1 - 10, rule_y, RULE, 0.8)
    for kind, x, yy, txt, col in ops:
        if kind == "when":
            cv.text(x, yy, txt, "semi", 8.2, col, anchor="la", rec="trap", lim=32)
        elif kind == "label":
            cv.smallcaps(x, yy, txt, 8.8, col, track=0.14, rec="seclabel")
        else:
            cv.text(x, yy, txt, "body", 10.2 if kind == "trap" else 10.0, col,
                    anchor="la", rec=kind, lim=inner)
    return box_bottom


def how_sure(cv, y, x0, x1, bottom):
    cv.hline(x0, x1, y, RULE, 0.8)
    cv.smallcaps(x0, y + 5, "HOW SURE", 8.8, MUTED, track=0.14, rec="seclabel")
    cx = x0
    cy = y + 18
    for st in ("CONFIRMED", "REPORTED", "CLAIM"):
        w = chip(cv, cx, cy, st, st, 7.0)
        cx += w + 5
    cv.text(x0, cy + 16, "2+ outlets = CONFIRMED · one outlet = REPORTED · a side's account = CLAIM",
            "body", 8.0, SOFT, anchor="la", rec="legend", lim=x1 - x0)
    end = cy + 27
    if end > bottom:
        AUDIT["overflow"].append(("how_sure_bottom", round(end, 1), bottom, "box"))
    return end


def footer(cv, y):
    cv.hline(32, 992, y, INK, 1.0)
    cv.smallcaps(32, y + 4, "SOURCES", 7.6, FAINT, track=0.14, rec="footer")
    lines = cv.wrap(SOURCES, "body", 7.0, 690, maxlines=2)
    for i, ln in enumerate(lines):
        cv.text(82, y + 4 + i * 8.2, ln, "body", 7.0, MUTED, anchor="la", rec="footer", lim=690)
    cv.text(992, y + 4, "ALL TIMES UTC", "semi", 7.4, FAINT, anchor="ra", track=0.06,
            rec="footer", lim=200)
    cv.text(992, y + 13, "EVERY STORY FROM NAMED REPORTS", "semi", 7.0, FAINT, anchor="ra",
            track=0.04, rec="footer", lim=200)


# ---------------------------------------------------------------- build


def build():
    figs = {f["key"]: f for f in json.loads(
        (ROOT / "figures.json").read_text(encoding="utf-8"))["figures"]}
    cv = Canvas()

    MH = 107
    UPPER_Y = MH + 4
    HERO_H = 116
    HERO_GAP = 6
    upper_b = UPPER_Y + HERO_H * 3 + HERO_GAP * 2
    NUM_Y = upper_b + 6
    NUM_H = 56
    CARD_Y = NUM_Y + NUM_H + 6
    CARD_H = 111
    CARD_GAP = 6
    BOT_Y = CARD_Y + 2 * CARD_H + CARD_GAP + 6
    FOOT_Y = 992
    also_bottom = FOOT_Y - 6
    ALSO_ROW = 19.0

    rows_fit = int((also_bottom - (BOT_Y + 17)) // ALSO_ROW)
    printed_also = min(len(ALSO), 2 * rows_fit)
    also_printed = ALSO[:printed_also]
    illustrated = HEROES + CARDS
    regions = region_tally(illustrated + [dict(region=a[2]) for a in also_printed])
    total = len(illustrated) + len(also_printed)

    strap = f"{total} STORIES · {len(regions)} REGIONS"
    region_line = "SATURDAY 28 NOVEMBER 2026 · ALL TIMES UTC"

    masthead(cv, 0, strap, region_line)
    for i, story in enumerate(HEROES):
        hero(cv, UPPER_Y + i * (HERO_H + HERO_GAP), HERO_H, story)
    map_panel(cv, (652, UPPER_Y, 992, upper_b),
              illustrated + [dict(region=a[2]) for a in also_printed])
    numbers_strip(cv, NUM_Y, NUM_H, figs)
    for i, story in enumerate(CARDS):
        cx = 32 + (i % 4) * 242
        cy = CARD_Y + (i // 4) * (CARD_H + CARD_GAP)
        card(cv, (cx, cy, cx + 234, cy + CARD_H), story)
    also_block(cv, (32, BOT_Y, 628, also_bottom), also_printed, ALSO_ROW)
    dc_bottom = date_check(cv, (640, BOT_Y, 992, also_bottom))
    how_sure(cv, dc_bottom + 9, 640, 992, also_bottom)
    footer(cv, FOOT_Y)

    cv.im.resize((W, H), Image.LANCZOS).save(OUT, optimize=True)
    audit(cv, figs, total, regions, printed_also)
    return OUT


def audit(cv, figs, total, regions, printed_also):
    floors = {"hero_head": 40, "hero_deck": 16, "card_head": 30, "card_deck": 16,
              "also_main": 18, "also_sub": 14, "scene_label": 13, "date": 36}
    bad = []
    for t in AUDIT["texts"]:
        fl = floors.get(t["cls"])
        if fl and t["px"] < fl - 0.01:
            bad.append((t["cls"], t["px"], fl, t["s"]))
    drawn = "\n".join(t["s"] for t in AUDIT["texts"])
    missing = [k for k, f in figs.items() if f["display"] not in drawn]
    oob = [t for t in AUDIT["texts"]
           if t["x"] < 20 or t["xr"] > 1004 or t["y"] < 0 or t["yb"] > 1024]
    print(f"draw: {total} stories on the page "
          f"({len(HEROES)} heroes + {len(CARDS)} cards + {printed_also} also)")
    print(f"draw: region tally {regions}")
    print(f"draw: texts {len(AUDIT['texts'])}  canvas {W}x{H}")
    print("draw: font floors", "OK" if not bad else f"BROKEN {bad[:5]}")
    print("draw: figures on page", "all present" if not missing else f"MISSING {missing}")
    print("draw: overflow", "none" if not AUDIT["overflow"] else AUDIT["overflow"][:8])
    cols = []
    texts = AUDIT["texts"]
    for i in range(len(texts)):
        a = texts[i]
        for j in range(i + 1, len(texts)):
            b = texts[j]
            ox = min(a["xr"], b["xr"]) - max(a["x"], b["x"])
            oy = min(a["yb"], b["yb"]) - max(a["y"], b["y"])
            if ox > 0.3 and oy > 0.3:
                cols.append((a["cls"], a["s"][:18], b["cls"], b["s"][:18],
                             round(ox, 1), round(oy, 1)))
    print("draw: collisions", "none" if not cols else cols[:6])
    print("draw: out of bounds", "none" if not oob else
          [(t["cls"], round(t["x"], 1), round(t["xr"], 1), t["s"][:22]) for t in oob[:6]])
    for n in AUDIT["notes"][:8]:
        print("draw: note", n)
    names = {"Kyiv": ["Kiev"], "El Nino": ["El Niño"], "Taipei": ["Taipeh"],
             "Hormuz": ["Ormuz"], "Novoshakhtinsk": ["Novoshahtinsk"], "Vox": ["Vod"]}
    for good, bads in names.items():
        for b in bads:
            if b in drawn:
                print(f"draw: spelling — '{b}' present, keep one spelling for '{good}'")
    print("draw: entry.png", OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    try:
        build()
    except Exception as exc:  # never fail the run
        print("draw: build error:", type(exc).__name__, exc)
        traceback.print_exc(limit=3)
