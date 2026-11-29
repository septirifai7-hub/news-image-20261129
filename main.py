#!/usr/bin/env python3
"""news-image-20261129 — "The World in One Page: Sunday, 29 November 2026".

Draws a 1024x1024 newspaper front page summing up the world news of
Sunday 29 November 2026 and writes it to $MAKEFUN_OUTPUT_DIR/entry.png
(default /output).

Pure Python 3.13 standard library: no network, no clock, no randomness,
no third-party packages. The picture is fully deterministic: the same
bytes every run. A 5x7 bitmap font (authored below) renders all text.

Run:  MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import hashlib
import os
import struct
import sys
import zlib

W, H = 1024, 1024

WHITE = (255, 255, 255)
INK = (20, 20, 20)
NAVY = (18, 32, 62)
GOLD = (198, 160, 60)
RED = (150, 40, 40)
GREY = (110, 110, 110)
LIGHT = (215, 215, 215)

# ---------------------------------------------------------------- font ----
# 5x7 bitmap font. Each glyph is 7 strings of 5 cells; '1' is ink, '0' is
# blank. Glyphs are drawn at integer scales (1 = 5x7 px, advance 6 px).
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10001", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "11110", "10001", "10001", "11110", "10000", "10000"),
    "q": ("00000", "01111", "10001", "10001", "01111", "00001", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11110", "01000", "01000", "01001", "00110"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ";": ("00000", "01100", "00000", "01100", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "*": ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "~": ("00000", "00000", "01001", "10110", "00000", "00000", "00000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "^": ("00100", "01010", "10001", "00000", "00000", "00000", "00000"),
    "`": ("01000", "00100", "00000", "00000", "00000", "00000", "00000"),
    "\u2022": ("00000", "00000", "01100", "01100", "00000", "00000", "00000"),
}

FALLBACK = FONT["?"]


def text_width(text, scale):
    """Pixel width of `text` at `scale` (6 px advance per glyph)."""
    return len(text) * 6 * scale


def wrap(text, width):
    """Greedy word wrap to at most `width` characters per line."""
    lines, cur = [], ""
    for word in text.split(" "):
        while len(word) > width:  # hard-split an over-long word
            if cur:
                lines.append(cur)
                cur = ""
            lines.append(word[:width])
            word = word[width:]
        if not cur:
            cur = word
        elif len(cur) + 1 + len(word) <= width:
            cur += " " + word
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# -------------------------------------------------------------- canvas ----
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def rect(self, x, y, w, h, color):
        r, g, b = color
        x0, x1 = max(0, x), min(self.w, x + w)
        for yy in range(max(0, y), min(self.h, y + h)):
            base = yy * self.w * 3
            for xx in range(x0, x1):
                i = base + xx * 3
                self.px[i] = r
                self.px[i + 1] = g
                self.px[i + 2] = b

    def text(self, x, y, s, scale, color):
        for n, ch in enumerate(s):
            glyph = FONT.get(ch, FALLBACK)
            ox = x + n * 6 * scale
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.rect(ox + col * scale, y + row * scale,
                                  scale, scale, color)

    def text_centered(self, y, s, scale, color):
        self.text((self.w - text_width(s, scale)) // 2, y, s, scale, color)


def png_bytes(canvas):
    """Encode an RGB canvas as a PNG (filter-0 rows, zlib level 9)."""
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)
        raw += canvas.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    return (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", struct.pack(">IIBBBBB", canvas.w, canvas.h,
                                       8, 2, 0, 0, 0)) +
            chunk(b"IDAT", comp) +
            chunk(b"IEND", b""))


# ------------------------------------------------------------- content ----
# All six stories were reported on 29 November 2026 (AP, Reuters, CNN,
# BBC, The Hindu, El Pais, OneTurn). Nothing invented.
STORIES = [
    ("EUROPE - POLITICS", "SPAIN VOTES IN SNAP ELECTION",
     "Spaniards vote today after parliament rejected Pedro Sanchez's "
     "housing decrees. Polls put the conservative People's Party ahead, "
     "with far-right Vox near a shared majority."),
    ("ASIA - DISASTER", "BLAST BESIDE AFGHAN SCHOOL KILLS 10",
     "Explosion at a mining explosives depot beside a school in Asadabad, "
     "Kunar, killed 10 people, most of them children, and wounded 110. "
     "Officials blame negligence at the depot."),
    ("ASIA - ELECTIONS", "TAIWAN'S OPPOSITION HOLDS TAIPEI",
     "The opposition Kuomintang held Taipei and New Taipei in local "
     "elections on Saturday, while the ruling party gained seats "
     "elsewhere; seen as a warm-up for 2028."),
    ("ASIA - CONFLICT", "AIRSTRIKE HITS MYANMAR WEDDING",
     "Military airstrike hit a wedding venue in Moe Bye, on the "
     "Shan-Karenni border, killing about 20 people, witnesses said."),
    ("MIDDLE EAST - GULF", "US DISABLES SHIP IN IRAN BLOCKADE",
     "US Central Command said an aircraft struck the Palau-flagged "
     "Pacific Archer with precision munitions after warnings, saying "
     "the ship tried to breach the blockade of Iran."),
    ("EUROPE - WAR IN UKRAINE", "RUSSIA CLAIMS 1,246 DRONES DOWNED",
     "Russia said its air defences downed 1,246 Ukrainian drones "
     "overnight, among the highest counts of the war. Ukraine reported "
     "at least nine civilians killed, seven in Nizhyn."),
]

ALSO_TODAY = [
    "Falklands oil - tribunal votes 18-3 to reject Argentina's bid to halt drilling",
    "Gaza - Israeli strike kills two guards outside a Doctors Without Borders clinic",
    "US Air Force - hackers breach the Cloud One platform (Reuters)",
    "Japan - 56.3 trillion yen defence spending over five years",
    "Chess - Gukesh and Sindarov draw Game 4, world title match level 2-2",
    "California - magnitude 5.0 earthquake rattles the Los Angeles area",
    "US East Coast - storm floods homes, 160,000 without power",
]

SOURCES = "Sources: AP, Reuters, CNN, BBC, The Hindu, El Pais, OneTurn"


# -------------------------------------------------------------- layout ----
def draw_page():
    c = Canvas(W, H, WHITE)

    # Masthead: navy band, gold rule, title + date.
    c.rect(0, 0, W, 116, NAVY)
    c.rect(0, 116, W, 4, GOLD)
    c.text_centered(28, "THE WORLD IN ONE PAGE", 4, WHITE)
    c.text_centered(76, "SUNDAY, 29 NOVEMBER 2026", 2, GOLD)

    # Six stories: 2 columns x 3 rows. Column width 468, row height 230.
    col_x = (28, 528)
    row_y = (150, 380, 610)
    for i, (kicker, headline, summary) in enumerate(STORIES):
        bx = col_x[i % 2]
        by = row_y[i // 2]
        # Number badge (navy square, white digit) + kicker beside it.
        c.rect(bx, by, 36, 36, NAVY)
        c.text(bx + 13, by + 11, str(i + 1), 2, WHITE)
        c.text(bx + 48, by + 13, kicker, 1, RED)
        # Headline, scale 3, wrapped at 23 chars: headlines start at
        # bx + 48 (beside the badge), so only 468 - 48 = 420 px fit,
        # i.e. 23 glyphs at 18 px advance. Wider wraps clip at the
        # column edge (caught on visual inspection).
        head_lines = wrap(headline, 23)
        for j, line in enumerate(head_lines):
            c.text(bx + 48, by + 48 + j * 25, line, 3, NAVY)
        # Summary, scale 2, wrapped at 37 chars (444 px, fits the column).
        sum_lines = wrap(summary, 37)
        assert len(sum_lines) <= 6, (headline, sum_lines)
        sy = by + 48 + len(head_lines) * 25 + 8
        for j, line in enumerate(sum_lines):
            c.text(bx, sy + j * 16, line, 2, INK)
        # Thin divider under each story block.
        c.rect(bx, by + 222, 468, 2, LIGHT)

    # Column divider between the two columns.
    c.rect(512, 150, 2, 680, LIGHT)

    # ALSO TODAY strip: header + 7 one-line items.
    c.text(28, 852, "ALSO TODAY", 2, NAVY)
    c.rect(28, 872, 968, 3, GOLD)
    for j, item in enumerate(ALSO_TODAY):
        c.text(28, 884 + j * 15, "\u2022 " + item, 1, INK)

    # Sources footer.
    c.text(28, 1000, SOURCES, 1, GREY)
    return c


def main():
    canvas = draw_page()
    data = png_bytes(canvas)
    if len(data) > 1048576:
        print("picture cap: entry.png is %d bytes (max 1048576)"
              % len(data), file=sys.stderr)
    # The grader runs this in a read-only checkout: always write to
    # $MAKEFUN_OUTPUT_DIR (default /output), never beside this script.
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes, %dx%d, sha256 %s)"
          % (path, len(data), W, H, hashlib.sha256(data).hexdigest()))


if __name__ == "__main__":
    main()
