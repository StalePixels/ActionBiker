#!/usr/bin/env python3
"""Paints the full screens: panel/screen, loading/screen, advert/screen."""
from canvas import COMMON as P, new, outside, regions, box, save_screen, screen
from palette import Palette


def edge(on, x, y, v):
    return (y == 0 or on[y - 1][x] != v) or (x == 0 or on[y][x - 1] != v)


# --- the panel -----------------------------------------------------------------
def panel():
    on, _ = screen('panel/screen')
    p = new(256, 192)
    for y in range(192):
        for x in range(256):
            v = on[y][x]
            if 8 <= x < 152 and 8 <= y < 152:                   # the title
                if not v:
                    p[y][x] = P.LINE[0]
                elif y < 78:
                    p[y][x] = P.LOGO_A[min(7, (y - 32) // 5)] if y >= 32 else P.LOGO_A[0]
                elif y < 122:
                    p[y][x] = P.LOGO_B[min(7, (y - 78) // 5)]
                else:
                    p[y][x] = P.MENU[2]
                continue
            if x >= 158 and y < 40:                             # the name
                if v and (y in (9, 38) or x in (161, 246) or not (164 <= x <= 244 and 11 <= y <= 36)):
                    p[y][x] = P.CHROME[4] if y <= 9 or x <= 161 else P.CHROME[2]
                elif v:
                    p[y][x] = P.RED[0] if y < 24 else P.BLUE[1]
                else:
                    p[y][x] = P.CREAM[3 if y < 14 else 2] if 159 <= x <= 248 and y >= 7 else leather(x, y)
            elif x >= 158 and y < 88:                           # scores
                if v and not (163 <= x <= 206 and 44 <= y <= 82):
                    p[y][x] = P.CHROME[4] if x < 164 or y < 44 else P.CHROME[2]
                elif v:
                    p[y][x] = P.LOGO_A[min(7, (y - 42) % 14 // 2)]
                else:
                    p[y][x] = P.SCORE[2 if (y // 2) % 2 else 1] if 159 <= x <= 248 else leather(x, y)
            elif x >= 158 and y < 112:                          # the dial: the original's paper is the face
                if 159 <= x <= 248:
                    p[y][x] = (P.CHROME[0] if y < 111 else P.CHROME[4]) if v else P.DIAL[3 if y > 98 else 2]
                    if not v and x > 226:
                        p[y][x] = P.RED[3]
                    if v and 165 < x < 243 and y > 93 and tick(on, x, y):
                        p[y][x] = P.CHROME[1]
                else:
                    p[y][x] = leather(x, y)
            elif x >= 158 and y < 156:                          # the motorbike
                frame = v and (x <= 161 or x >= 246 or y <= 113 or y >= 149)
                if frame:
                    p[y][x] = P.CHROME[4] if x <= 161 or y <= 113 else P.CHROME[2]
                elif 159 <= x <= 248 and y <= 151:
                    p[y][x] = motorbike(on, x, y)
                else:
                    p[y][x] = leather(x, y)
            elif y >= 158:                                      # the strip
                if x < 32 and 9 <= x and 160 <= y <= 183:
                    r = ((x - 19.5) ** 2 + (y - 172) ** 2) ** .5
                    if v:
                        p[y][x] = P.CLOCK[2 if x < 19 or y < 168 else 1]
                    else:
                        p[y][x] = P.WHITE[4] if r < 9 else P.STRIP[0]
                elif 32 <= x < 224 and 160 <= y <= 183:
                    p[y][x] = P.STRIP[1]
                elif 226 <= x <= 246 and 160 <= y <= 183:
                    lit = 7 if x < 230 else 5 if x > 243 else 6 - (x - 228) // 5
                    p[y][x] = P.FUEL[max(0, min(5, lit - 2))] if v else P.CREAM[4]
                    if not v and not (229 <= x <= 245 and 168 <= y <= 176):
                        p[y][x] = P.STRIP[0]
                elif v:
                    p[y][x] = P.CHROME[4] if y <= 160 or x <= 8 else P.CHROME[2]
                else:
                    p[y][x] = leather(x, y)
            elif v:
                p[y][x] = P.CHROME[4] if y <= 8 or x <= 8 else P.CHROME[2]
            else:
                p[y][x] = leather(x, y)
    save_screen('panel/screen', p)


def tick(on, x, y):
    return sum(1 for a in (-1, 0, 1) for b in (-1, 0, 1) if not on[y + b][x + a]) >= 5


def leather(x, y):
    """Red, stitched along the edges."""
    if (x + y) % 6 == 0 and (x - y) % 6 == 0:
        return P.FRAME[2]
    return P.FRAME[1] if y % 2 else P.FRAME[1]


def motorbike(on, x, y):
    if not on[y][x]:
        return P.CREAM[3 if y < 125 else 2 if y < 140 else 1]
    X, Y = x - 160, y - 112                                     # the bike is 60 x 34 pixels from (9, 4)
    wheel = min(((x - 178) ** 2 + (y - 139) ** 2) ** .5, ((x - 224) ** 2 + (y - 139) ** 2) ** .5)
    if wheel < 11:
        return P.BIKE[1] if wheel > 7 else P.BIKE[6]
    if Y < 11:
        return P.BIKE[6]
    if Y < 19:
        return P.BIKE[1] if X > 50 else P.BIKE[5 if edge(on, x, y, 1) else 4 if Y < 16 else 3]
    return P.BIKE[6 if edge(on, x, y, 1) else 2]


# --- the loading screen --------------------------------------------------------
LOADING = Palette([
    ('sky', 1, '013 024 025 036 147 257 367 477'),
    ('green', 9, '020 030 031 041 151 252 362 473'),
    ('red', 17, '200 300 400 500 611 722 733 755'),
    ('yellow', 25, '420 530 640 750 761 772 773 775'),
    ('blue', 33, '001 002 013 014 125 236 347 567'),
    ('pink', 41, '301 402 503 604 615 726 737 757'),
    ('grey', 49, '111 222 333 444 555 666 777'),
    ('skin', 57, '421 532 642 753 764 775'),
])


def ramp_y(ramp, y, y0, y1, up=0):
    return ramp[max(0, min(len(ramp) - 1, (y - y0) * len(ramp) // max(1, y1 - y0) + up))]


def loading():
    on, at = screen('loading/screen')
    q = LOADING
    p = new(256, 192)
    for y in range(192):
        for x in range(256):
            a = at[y // 8][x // 8]
            v = on[y][x]
            c, back = (a & 7, a >> 3 & 7) if v else (a >> 3 & 7, a & 7)
            lit = edge(on, x, y, v)
            if y < 16:                                          # the firm's name
                p[y][x] = q.GREY[6 if y < 8 else 4] if c == 7 else 0 if c == 0 else q.YELLOW[4]
            elif x < 112 and y < 88:                            # the crisps
                if c == 4:
                    p[y][x] = ramp_y(q.GREEN[1:6], y, 16, 88)
                elif c == 2:
                    p[y][x] = q.RED[6] if lit else ramp_y(q.RED[2:6][::-1], y, 24, 84)
                elif c == 0:
                    p[y][x] = 0
                else:
                    p[y][x] = colour(q, c, lit, y)
            else:
                p[y][x] = colour(q, c, lit, y, x)
    save_screen('loading/screen', p, q)


def colour(q, c, lit, y, x=0):
    if c == 0:
        return 0
    if c == 6:
        return ramp_y(q.YELLOW[2:7][::-1], y, 16, 192) if not lit else q.YELLOW[6]
    if c == 1:
        return q.BLUE[6] if lit else ramp_y(q.BLUE[2:6][::-1], y, 88, 180)
    if c == 3:
        return q.PINK[6] if lit else ramp_y(q.PINK[2:6][::-1], y, 16, 192)
    if c == 2:
        return q.RED[6] if lit else ramp_y(q.RED[2:6][::-1], y, 16, 192)
    if c == 7:
        return q.GREY[6] if lit else q.GREY[5]
    if c == 4:
        return q.GREEN[5 if lit else 3]
    return q.SKY[6 if lit else 4]


# --- the advertisement ---------------------------------------------------------
ADVERT = Palette([
    ('wall', 1, '530 540 640 650 751 761'),
    ('sea', 9, '023 034 045 146 256 367'),
    ('pink', 17, '402 503 604 615 726 737'),
    ('skin', 25, '431 542 653 764 775'),
    ('hair', 33, '100 210 321'),
    ('green', 41, '020 030 041 152 263'),
    ('paper', 49, '555 666 776 777'),
    ('red', 57, '300 500 711'),
    ('scarf', 65, '303 414 525'),
])


def advert():
    on, at = screen('advert/screen')
    q = ADVERT
    p = new(256, 192)
    code = [[(at[y // 8][x // 8] & 7) if on[y][x] else (at[y // 8][x // 8] >> 3 & 7) for x in range(256)] for y in range(192)]
    # the bubble with the words, and the man, are what the black lines close in
    out = outside([r[:] for r in code[:128]], lambda x, y: code[y][x] == 6)
    for y in range(192):
        for x in range(256):
            c = code[y][x]
            lit = y == 0 or x == 0 or code[y - 1][x] != c or code[y][x - 1] != c
            if y >= 128:
                p[y][x] = 0 if c == 0 else ramp_y(q.SEA[1:6][::-1], y, 128, 192)
            elif c == 0:
                p[y][x] = 0
            elif c == 3:
                p[y][x] = q.PINK[5] if lit and x > 90 else ramp_y(q.PINK[1:4][::-1], y, 40, 105) if x > 90 else q.SCARF[2 if lit else 1]
            elif c == 2:
                p[y][x] = q.RED[1]
            elif c == 4:
                p[y][x] = q.GREEN[4 if lit else 2]
            elif c == 6 and (x, y) in out:
                p[y][x] = ramp_y(q.WALL[1:6][::-1], y, 0, 128)
            elif c == 6 and x < 100:
                p[y][x] = q.SKIN[3 if lit else 2]
            else:
                p[y][x] = q.PAPER[2 if c == 6 else 3]
    save_screen('advert/screen', p, q)


if __name__ == '__main__':
    panel()
    loading()
    advert()
