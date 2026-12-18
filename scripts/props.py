"""Wordless inserts. Render one shot in place with a local clock in [0, 1]."""

from math import cos, isfinite, pi, radians, sin

from PIL import Image, ImageDraw

KINDS = ("clock", "watch", "punch", "train")


def _ease(t, start, end):
    u = min(1.0, max(0.0, (t - start) / (end - start)))
    return u * u * (3 - 2 * u)


class _Ink:
    """Design space is 1920 × 1080. Use a two-sample grid for fine rules."""

    def __init__(self, canvas, palette):
        self.paper, self.ink, self.red, self.tint = (
            palette[key] for key in ("bg", "fg", "accent", "muted")
        )
        w, h = canvas.size
        self.layer = Image.new("RGB", (w * 2, h * 2), self.paper)
        self.pen = ImageDraw.Draw(self.layer)
        self.scale = max(w / 960, h / 540)
        self.left = w - 960 * self.scale
        self.top = h - 540 * self.scale

    def xy(self, x, y):
        return (round(x * self.scale + self.left), round(y * self.scale + self.top))

    def stroke(self, pts, col, width):
        self.pen.line([self.xy(*v) for v in pts], fill=col,
                      width=max(1, round(width * self.scale)), joint="curve")

    def line(self, x, y, u, v, col, width=2):
        self.stroke(((x, y), (u, v)), col, width)

    def poly(self, pts, col):
        self.pen.polygon([self.xy(*v) for v in pts], fill=col)

    def box(self, x, y, w, h, col, radius=0):
        rect = [self.xy(x, y), self.xy(x + w, y + h)]
        if radius:
            self.pen.rounded_rectangle(rect, round(radius * self.scale), col)
        else:
            self.pen.rectangle(rect, col)

    def oval(self, x, y, a, b, col, width=0):
        rect = [self.xy(x - a, y - b), self.xy(x + a, y + b)]
        if width:
            self.pen.ellipse(rect, outline=col, width=max(1, round(width * self.scale)))
        else:
            self.pen.ellipse(rect, fill=col)

    def disk(self, x, y, radius, col, width=0):
        self.oval(x, y, radius, radius, col, width)


def _dial(d, t, wrist):
    p, k, r, m = d.paper, d.ink, d.red, d.tint
    x, y, radius = 662, 724, 604
    if wrist:
        # The wristwatch repeats the station clock's centre and scale.
        d.poly([(0, 0), (1880, 0), (1380, 1080), (0, 1080)], m)
        d.line(1844, 0, 1344, 1080, p, 5)
        d.line(1904, 0, 1404, 1080, r, 16)
        d.box(x - 289, 0, 578, 288, k)
        for i in (-1, 1):
            u = x + 262 * i
            for j in range(8):
                d.line(u, 30 * j, u, 30 * j + 14, p, 4)
            d.poly([(u - 43, 331), (u - 28, 65), (u + 28, 65), (u + 43, 331)], k)
            d.line(u, 83, u, 232, p, 9)
        d.box(x + 576, y - 57, 118, 114, k, 14)
        d.box(x + 624, y - 92, 82, 184, k, 16)
        for j in range(15):
            d.line(x + 634, y - 70 + j * 10, x + 695, y - 70 + j * 10, p, 3)
    else:
        # The platform post holds the dial. Cable sag is fixed in world space.
        d.poly([(1469, 0), (1920, 0), (1920, 1080), (1132, 1080)], m)
        d.line(1434, 0, 1097, 1080, r, 14)
        d.box(604, 0, 115, 170, k)
        d.box(620, 0, 11, 170, p)
        for u in (1599, 1713):
            d.stroke([(u - 65 * j, 286 + 13 * j - .9 * j**2)
                      for j in range(17)], k, 4)
            d.stroke([(u + 42 * j, 286 - 6 * j - 1.1 * j**2)
                      for j in range(10)], k, 4)
        d.box(1637, 315, 40, 770, k)
        d.box(1642, 333, 4, 749, p)
        d.box(1586, 318, 144, 13, k)
        for u in (1599, 1713):
            d.box(u - 8, 286, 16, 34, k)
            for j in range(3):
                d.box(u - 15, 288 + j * 9, 30, 4, k)
        d.box(1531, 465, 252, 496, k, 117)
        d.box(1542, 476, 230, 474, p, 110)
        d.box(1547, 481, 220, 464, k, 105)
        for i in range(2):
            lamp_y = 591 + i * 245
            d.disk(1657, lamp_y, 87, p, 2)
            lit = (t >= .57) == (i == 1)
            d.disk(1657, lamp_y, 71, (r if i else p) if lit else m)
            if not lit:
                for j in range(-5, 6):
                    half = (71**2 - (12*j)**2)**.5
                    d.line(1657 - half, lamp_y + 12 * j, 1657 + half, lamp_y + 12 * j, k, 6)
    for size, color in [(radius, k), (588, p), (583, k), (548, p)]:
        d.disk(x, y, size, color)
    d.disk(x, y, 537, k, 2)

    def place(angle, u, v):
        a = radians(angle)
        return (x + u * cos(a) + v * sin(a), y + u * sin(a) - v * cos(a))

    for i in range(60):
        a = 6 * i
        d.line(*place(a, 0, 526), *place(a, 0, 454 if i % 5 == 0 else 499),
               k, 19 if i % 5 == 0 else 5)
        if i % 5 == 0:
            d.disk(*place(a, 0, 564), 6, p)
        if wrist and i % 5 == 0:
            d.disk(*place(a, 0, 427), 7, k)
    d.poly([(x - 29, y - 538), (x + 29, y - 538), (x, y - 501)], r)
    # Advance one minute mechanically. Both angles are in degrees from 12.
    step = 0 if wrist else _ease(t, .38, .57)
    if not wrist:
        step += .047 * sin(pi * _ease(t, .57, .67))
    hour, minute = -.5 * (1 - step), -6 * (1 - step)
    d.poly([place(hour, u, v) for u, v in
            [(-36, -67), (-32, 280), (0, 335), (32, 280), (36, -67)]], k)
    d.line(*place(hour, 0, 94), *place(hour, 0, 268), p, 8)
    d.poly([place(minute, u, v) for u, v in
            [(-12, -116), (-10, 430), (0, 486), (10, 430), (12, -116)]], r)
    d.disk(*place(minute, 0, -107), 24, r)
    d.disk(*place(minute, 0, -107), 12, p)
    for size, color in [(47, k), (39, p), (33, r), (10, k)]:
        d.disk(x, y, size, color)
    if wrist:
        # A near-static reflection on the flank of the watch crystal.
        offset = 65 * _ease(t, .13, .72)
        for gap, width in [(0, 6), (17, 2)]:
            d.stroke([place(52 + offset * .25 + j * .5, 0, 408 - gap)
                      for j in range(49)], m, width)


def _punch(d, t):
    p, k, r, m = d.paper, d.ink, d.red, d.tint
    d.box(0, 0, 1920, 1080, m)
    d.poly([(0, 0), (887, 0), (337, 1080), (0, 1080)], k)
    d.line(956, 0, 406, 1080, p, 5)
    # Lower die, slit and rail, all stationary.
    # A disc flips behind the die, visible only when it falls past the lip.
    if t >= .5:
        age = (t - .5) / .4
        a, b = 1282 + 136 * age, 777 + 440 * age**2
        d.oval(a, b, 71, 57.5 * abs(cos(5 * age)) + 2, p)
        d.line(a - 44, b, a + 44, b, k, 2)
    d.box(1014, 340, 980, 522, k, 62)
    d.box(1088, 383, 971, 404, p, 30)
    d.box(1097, 391, 960, 387, k, 24)
    d.box(1110, 820, 875, 7, p)
    d.box(1136, 841, 532, 31, k)
    d.box(1178, 859, 436, 19, r)
    d.box(1110, 850, 66, 44, k)
    d.box(1614, 850, 70, 44, k)
    x, y = 1282, 617
    slide = -665 * (1 - _ease(t, .02, .22)) - 345 * _ease(t, .65, .86)
    if t >= .46:
        # Restore the pixels behind the moving cutout as it clears the die.
        left, top = d.xy(x + slide - 71, y - 57.5)
        right, bottom = d.xy(x + slide + 71, y + 57.5)
        hole = d.layer.crop((left, top, right + 1, bottom + 1))
        mask = Image.new("L", hole.size, 0)
        ImageDraw.Draw(mask).ellipse((0, 0, right - left, bottom - top), 255)

    # A single affine projection shared by the stock, ink and perforation.
    def ticket(u, v):
        return (x + slide + u - .31 * v, y + .81 * v)

    def rule(u, v, a, b, color, width):
        d.line(*ticket(u, v), *ticket(a, b), color, width)

    outline = [ticket(u, v) for u, v in [(-1080, -287), (211, -287),
               (211, 181), (-1080, 181)]]
    d.poly([(a - 6, b + 19) for a, b in outline], k)
    d.poly(outline, p)
    for v in (-255, -244, 148):
        rule(-1047, v, 182, v, k, 3)
    for j in range(39):
        rule(-1080 + 33 * j, 165, -1069 + 33 * j, 165, k, 3)
    for j in range(17):
        rule(-173, -280 + 27 * j, -173, -268 + 27 * j, k, 4)
    for v in (-287, 181):
        d.oval(*ticket(-173, v), 20, 15, k)
    # Route diagram and magnetic stripe.
    rule(-978, -95, -304, -95, k, 10)
    for u in (-965, -681, -624, -482, -313):
        a, b = ticket(u, -95)
        end = u in (-965, -313)
        d.oval(a, b, 37 if end else 15, 30 if end else 12, r if end else k)
        d.oval(a, b, 24 if end else 9, 19 if end else 7, p)
    d.poly([ticket(u, v) for u, v in [(-793, -129), (-734, -95), (-814, -61)]], k)
    for j in range(57):
        rule(-983 + j * 8, 21, -983 + j * 8, 92, k, 2 + (11 * j) % 5)
    for u in (-432, -369, -306):
        rule(u, 52, u + 34, 52, r, 24)
    a, b = ticket(0, 0)
    d.oval(a, b, 100, 81, r, 4)
    d.oval(a, b, 89, 72, r, 2)
    if t >= .46:
        d.layer.paste(hole, (left, top), mask)

    # Vertical piston. Contact at .46, lifted clear before the ticket moves.
    fall = min(1.0, max(0.0, (t - .25) / .21)) ** 2
    displacement = 348 * (fall - _ease(t, .5, .635))
    h = y - 348 + displacement
    d.box(x - 71, -33, 142, h + 33, k)
    d.box(x - 52, -33, 11, h + 33, p)
    d.oval(x, h, 71, 57.5, k)
    d.oval(x, h - 18, 71, 57.5, r)
    d.box(x - 71, h - 163, 142, 149, k)
    for j in range(3):
        d.line(x - 41, h - 112 + j * 14, x + 38, h - 112 + j * 14, p, 4)
    d.box(x - 136, -36, 272, h - 115, k)
    d.oval(x, h - 151, 136, 58, k)
    d.box(x - 103, -36, 23, h - 104, p)
    d.box(x + 30, -36, 75, h - 124, r)
    d.box(1050, -25, 905, 211, k, 38)
    d.box(1050, 127, 915, 37, r)
    for u in (1105, 1604, 1832):
        d.disk(u, 65, 24, p)
        d.line(u - 12, 74, u + 12, 56, k, 4)
    for j in range(15):
        d.box(1250 + j * 13, 37, 5, 52, p)


def _train(d, t):
    p, k, r, m = d.paper, d.ink, d.red, d.tint
    # Far bank. The view through the open doorway is the same as after departure.
    d.disk(1382, 353, 122, r)
    d.disk(1342, 306, 116, p)
    for x, y, a in [(169, 225, 5), (445, 343, 3), (884, 372, 6), (1051, 332, 3),
                    (926, 50, 4), (1331, 135, 5), (1587, 415, 4), (1783, 307, 3)]:
        d.poly([(x, y - 2*a), (x + 2, y - 2), (x + a, y), (x + 2, y + 2),
                (x, y + 2*a), (x - 2, y + 2), (x - a, y), (x - 2, y - 2)], m)
    for j in range(31):
        u, v = j * 68 - 40, 460 + (91 * j) % 151
        d.box(u, v, 69, 386, m)
        if j % 3 == 0:
            d.box(u + 18, v - 25, 28, 28, m)
            d.line(u + 31, v, u + 31, v - 82, m, 4)
            d.line(u + 14, v - 66, u + 49, v - 66, m, 3)
        for a in range(3):
            for b in range(6):
                if (j * 7 + a * 17 + b * 9) % 13 < 3:
                    d.box(u + 7 + 17 * a, v + 20 + 26 * b, 10, 8, p)
    for v in (686, 706, 781):
        d.box(0, v, 1920, 9, k)
    for j in range(33):
        d.box(j * 62, 686, 7, 180, k)
    for u, v in [(292, 46), (1660, 139)]:
        d.box(u - 13, v, 26, 846 - v, k)
        for b in (30, 130):
            d.box(u - 101, v + b, 202, 9, k)
            for a in (-77, 0, 77):
                d.box(u + a - 7, v + b - 22, 14, 23, k)
                for j in range(3):
                    d.box(u + a - 14, v + b - 24 + j * 8, 28, 3, k)
    for a in (-77, 0, 77):
        for b in (6, 106):
            start = 292 + a
            pts = [(start - 530, b - 99), (start, 46 + b)]
            for j in range(1, 51):
                f = j / 50
                pts.append((start + 1368 * f, 46 + b + 93 * f + 399 * f * (1 - f)))
            pts.append((start + 1980, b - 44))
            d.stroke(pts, k, 3 if a else 5)

    # Both leaves slide under the carriage skin, then the car accelerates.
    x = -65 + 2090 * (max(0, (t - .37) / .48))**2
    gap = 222 * (1 - _ease(t, .08, .28))
    centre = x + 1001
    if x < 1921:
        d.box(x, 130, 2340, 141, k, 60)
        d.box(x + 5, 218, 2345, 30, p)
        d.box(x + 81, 147, 2250, 12, m)
        d.box(x + 446, 96, 555, 36, k, 10)
        for i in range(22):
            d.box(x + 475 + 22 * i, 105, 12, 17, p)

        def glass(u, w, v, h):
            d.box(u, v, w, h, k, 26)
            d.box(u + 6, v + 6, w - 12, h - 12, p, 21)
            d.box(u + 10, v + 10, w - 20, h - 20, k, 18)
            for a, width in [(37, 12), (65, 43)]:
                d.poly([(u + a + z, v + h - 16 - y)
                        for z, y in [(0, 0), (width, 0), (width + 65, h - 32), (65, h - 32)]], m)

        for u in (centre - gap - 240, centre + gap):
            d.box(u, 258, 240, 606, k)
            d.box(u + 6, 269, 228, 581, p)
            d.box(u + 6, 567, 228, 76, r)
            glass(u + 24, 192, 314, 220)
            d.box(u + 92, 663, 56, 9, k)
        for u, w in [(x, 762), (centre + 239, 1180)]:
            d.box(u, 230, w, 631, k)
            d.box(u + 7, 235, w - 14, 614, p)
            d.box(u + 6, 567, w - 12, 76, r)
            d.box(u + 6, 648, w - 12, 9, r)
            for i in range(4):
                d.box(u + 18, 755 + 19 * i, w - 36, 3, k)
            glass(u + 95, 574, 305, 230)
            d.box(u + 379, 306, 14, 227, p)
            d.box(u + 101, 506, 559, 5, p)
            d.box(u + 253, 249, 231, 41, k, 4)
            d.box(u + 269, 264, 143, 8, r)
        d.box(centre - 249, 226, 498, 43, k)
        d.disk(centre, 245, 13, r if t < .3 else p)
        d.box(centre - 243, 839, 486, 27, k)
        d.box(x + 4, 850, 2152, 31, k)
        d.disk(x + 40, 604, 26, k)
        d.disk(x + 40, 604, 17, r)
    # Fixed platform lip and tactile paving.
    d.box(0, 856, 1920, 225, k)
    d.box(0, 868, 1920, 6, p)
    d.box(0, 910, 1920, 65, r)
    for j in range(69):
        for y in (927, 955):
            d.oval(j * 29, y, 6, 4, k)
    for i in range(11):
        d.poly([(178 * i, 981), (178 * i + 58, 981), (178 * i - 24, 1080),
                (178 * i - 82, 1080)], m)


def draw(kind, image, t, palette):
    """Paint one fresh RGB frame; no captions, assets, fonts or shared state."""
    if kind not in KINDS:
        raise ValueError(f"Unknown insert {kind!r}; choose from {KINDS}")
    if not isfinite(t) or not 0 <= t <= 1:
        raise ValueError("Local time must be in [0, 1]")
    d = _Ink(image, palette)
    if kind in ("clock", "watch"):
        _dial(d, t, kind == "watch")
    elif kind == "punch":
        _punch(d, t)
    else:
        _train(d, t)
    image.paste(d.layer.resize(image.size, Image.Resampling.BOX))
