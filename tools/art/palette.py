"""The palettes, and the ramps that the art programs and the game share.

`python3 tools/art/palette.py` writes src/view/ramps.h. A colour is three digits,
the levels 0 to 7 of red, green and blue."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LEVEL = [0, 36, 73, 109, 146, 182, 219, 255]
CLEAR = 227


def rgb(c):
    return tuple(LEVEL[int(d)] for d in c)


class Palette:
    def __init__(self, ramps):
        self.colours = ['000'] * 256
        self.colours[CLEAR] = '706'                 # 0xE3
        self.ramps = {}
        for name, first, colours in ramps:
            colours = colours.split()
            self.ramps[name] = list(range(first, first + len(colours)))
            for n, c in enumerate(colours):
                assert first + n != CLEAR and self.colours[first + n] == '000', (name, first + n)
                self.colours[first + n] = c

    def __getattr__(self, name):
        try:
            return self.ramps[name.lower()]
        except KeyError:
            raise AttributeError(name)

    def flat(self):
        return [v for c in self.colours for v in rgb(c)]


# Layer 2 during the game. 0 to 127 are inverted for a moment when the bike hits
# something, so they are for the window only.
COMMON = Palette([
    ('road', 1, '111 112 222 001'),
    ('grass', 5, '020 030 130 140 250 461'),
    ('leaf', 11, '010 020 031 141 361'),
    ('trunk', 16, '210 310 421 531'),
    ('water', 20, '014 025 036 146 257 577'),
    ('sand', 26, '431 541 652 763 775'),
    ('roof', 31, '200 300 410 511 621 742'),
    ('thatch', 37, '320 430 541 652 763'),
    ('yellow', 42, '431 541 652 763 774'),
    ('purple', 47, '303 414 525 636 757'),
    ('cyan', 52, '023 034 145 266 577'),
    ('white', 57, '334 445 556 667 777'),
    ('green', 62, '020 131 241 362 573'),
    ('stone', 67, '222 333 444 555 666'),
    ('glass', 72, '002 013 135 467'),
    ('glow', 76, '420 640 761 774'),
    ('blue', 80, '003 015 126 347'),
    ('wood', 84, '210 320 531 642'),
    ('red', 88, '300 500 711 743'),
    ('pump', 92, '030 051 272 574'),
    ('line', 96, '000 100 001 010'),
    ('gold', 100, '530 750 771 775'),
    ('skin', 104, '421 632 753 765'),
    ('oil', 108, '001 102 214 436'),
    ('wall', 112, '322 433 543 654 765 211'),
    ('hair', 118, '210 420 631'),
    ('jeans', 121, '012 023 135'),
    ('frame', 128, '200 400 510 721'),
    ('cream', 132, '432 543 664 775 777'),
    ('score', 137, '102 203 304 415 637'),
    ('chrome', 142, '111 223 334 555 667 777'),
    ('dial', 148, '223 445 667 777'),
    ('needle', 152, '710'),
    ('hour', 153, '222'),
    ('minute', 154, '600'),
    ('clock', 155, '530 640 761 775'),
    ('fuel', 160, '300 400 500 611 722 743 775 777'),
    ('empty', 168, '111 111 222 222 333 333 444 444'),
    ('strip', 176, '002 003 013 124'),
    ('logo_a', 180, '774 773 762 751 740 630 520 410'),
    ('logo_b', 188, '577 467 357 247 136 025 014 003'),
    ('bike', 196, '000 111 222 400 600 721 443 665'),
    ('text', 228, '777 777 776 775 774 763 752 741'),
    ('digit', 236, '777 777 677 577 467 457 347 246'),
    ('menu', 244, '777 776 775 774 763 752 641 530'),
    ('carpet', 252, '333 444 555 222'),
])

# The colours of a carpet for each colour of the original: paper 0 to 7.
CARPETS = ['111 222 333 000', '013 024 135 002', '300 410 521 200', '303 414 525 202', '030 141 252 020', '023 134 245 012',
           '430 541 652 320', '444 555 666 333']


def car(body):
    """16 entries: 3 is transparent."""
    return ' '.join(['000', '111', '222', '706'] + body.split() + '024 146 577 753 632 777 771 600'.split())


BODIES = ['222 333 444 666', '013 025 136 357', '300 500 611 743', '303 414 525 747', '030 141 252 574', '023 145 266 577',
          '430 640 761 775']
# Hardware sprites: groups of 16. 0 is the bike, 1 to 6 the traffic by the colour of
# the original, 7 the bike under water.
SPRITES = Palette([])
for group, colours in enumerate(
        ['000 111 222 706 334 556 777 500 711 743 025 247 753 632 760 445']
        + [car(b) for b in BODIES[1:]] + ['001 002 003 706 012 023 034 145 356 577 777 111 222 334 445 556']):
    for n, c in enumerate(colours.split()):
        SPRITES.colours[16 * group + n] = c
SPRITES.colours[CLEAR] = '706'


def main():
    c = COMMON
    nine = lambda s: '0x%04X' % ((int(s[2]) & 1) << 8 | int(s[0]) << 5 | int(s[1]) << 2 | int(s[2]) >> 1)
    with open(os.path.join(ROOT, 'src/view/ramps.h'), 'w') as f:
        f.write('/* Palette indexes. Written by tools/art/palette.py. */\n#ifndef RAMPS_H\n#define RAMPS_H\n\n')
        for name, value in [('WORLD_LAST', 127), ('RAMP_TEXT', c.TEXT[0]), ('RAMP_DIGIT', c.DIGIT[0]), ('RAMP_MENU', c.MENU[0]),
                            ('RAMP_FUEL', c.FUEL[0]), ('RAMP_CARPET', c.CARPET[0]), ('CARPETS', 4), ('COLOUR_NEEDLE', c.NEEDLE[0]),
                            ('COLOUR_HOUR', c.HOUR[0]), ('COLOUR_MINUTE', c.MINUTE[0]), ('COLOUR_TEXT_BACK', c.STRIP[1]),
                            ('SPRITE_GROUP_BIKE', 0), ('SPRITE_GROUP_DIVE', 7), ('SPRITE_WHITE', 6)]:
            f.write('#define %-18s %d\n' % (name, value))
        f.write('#define %-18s 0x01                /* blue, as the original has it */\n' % 'BORDER')
        f.write('\n/* For each colour of the original. It is in one C file only. */\n#ifdef CARPET_COLOURS\n'
                'static const uint16_t carpet_colours[8][CARPETS] = {\n')
        for row in CARPETS:
            f.write('    { %s },\n' % ', '.join(nine(s) for s in row.split()))
        f.write('};\n#endif\n\n#endif\n')


if __name__ == '__main__':
    main()
