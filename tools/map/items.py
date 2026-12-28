#!/usr/bin/env python3
"""Writes map.json and gfx/pictures.json from the original's own tables."""
import json
import os

from orig import ROOT, END, FIRST, mem, pieces, word

items = []


def item(id, kind, address, length, **more):
    d = {'id': id, 'kind': kind, 'pieces': [{'file': 1, 'offset': o, 'length': n} for o, n in pieces(address, length)],
         'address': '0x%04X' % address}
    d.update(more)
    items.append(d)


def cells(id, address, w, h, set_, used_by):
    """w x h characters of 8 bytes, row after row."""
    item(id, 'cells', address, 8 * w * h, width=w, height=h, set=set_, used_by=used_by)


def raw(id, offset, length, kind, **more):
    items.append(dict({'id': id, 'kind': kind, 'pieces': [{'file': 1, 'offset': offset, 'length': length}]}, **more))


# --- the tape
for n, (at, length) in enumerate([(3, 17), (24, 645), (673, 7020), (7697, 17500), (25201, 6912), (32117, 17000),
                                  (49121, 6912), (56037, 7704)]):
    raw('tape/frame%d' % n, at - 3, 3, 'frame')
    raw('tape/sum%d' % n, at + length, 1, 'frame')
raw('tape/header', 3, 17, 'header')
raw('tape/basic', 24, 645, 'basic')
raw('loading/screen', 673, 6912, 'screen')
raw('tape/loader', 7585, 108, 'code', address='0x7600')
raw('advert/screen', 25201, 6912, 'screen')
raw('panel/screen', 49121, 6912, 'screen')

# --- people and things
WHO = {0x5D09: 'martin', 0x5D49: 'mum', 0x5DA9: 'colin'}
ICONS = ['headlamp', 'tyres', 'snorkel', 'periscope', 'turbo']
HOUSE = ['pic_tl', 'pic_tr', 'pic_br', 'pic_bl', 'chair_tl', 'chair_bl', 'sofa', 'shelf_b', 'shelf_t',
         'arm_tr', 'arm_br', 'arm_tl', 'arm_bl', 'turbo', 'martin', 'mum', 'lamp', 'tyre', 'snorkel', 'periscope']
seen = {}
for n in range(20):
    a = 0x6626 + 7 * n
    p, w, h = word(a + 2), mem[a + 4], mem[a + 5]
    seen.setdefault(p, (('people/' + WHO[p]) if p in WHO else 'house/' + HOUSE[n], w, h, 'table at 0x6626'))
for n in range(7):
    a = 0xFB9C + 57 * n + 50
    p, w, h = word(a + 2), mem[a + 4], mem[a + 5]
    seen.setdefault(p, (('people/' + WHO[p]) if p in WHO else 'icons/' + ICONS[n], w, h, 'record at 0x%04X' % (a - 50)))
p, w, h = word(0xF8A1), mem[0xF8A3], mem[0xF8A4]
seen.setdefault(p, ('people/' + WHO[p], w, h, 'record at 0xF89F'))
for p, (id, w, h, by) in sorted(seen.items()):
    cells(id, p, w, h, 'common', by)

item('state/first', 'state', 0x5B00, 9)
SPRITES = [(0x5B09, 'dive'), (0x5C09, 'two'), (0x75C8, 'solo')]
WAYS = ['left', 'left_up', 'up', 'up_right', 'right', 'right_down', 'down', 'down_left']
for base, name in SPRITES:
    for n, way in enumerate(WAYS):
        cells('bike/%s_%s' % (name, way), base + 32 * n, 2, 2, 'sprites', '0xE7D9, base 0x%04X' % base)
cells('bike/park_left', 0x76C8, 2, 2, 'sprites', '0xF820')
cells('bike/park_right', 0x76E8, 2, 2, 'sprites', '0xF829')
item('state/panel_copy', 'state', 0x5DE9, 440, note='the dial and the motorbike are kept here during a game')
item('unused/a', 'unknown', 0x5FA1, 0x6056 - 0x5FA1, note='zeros')
item('house/table', 'table', 0x6626, 140, used_by='0xFA8E')
item('house/list', 'table', 0x66B2, 150, used_by='0xF225, 0xFA8E')
cells('room/a', 0x6748, 1, 128, 'common', '0xF8CC')
cells('room/b', 0x6B48, 1, 128, 'common', '0xF8CC')
cells('room/c', 0x6F48, 1, 68, 'common', '0xF8CC')
item('room/colours', 'colours', 0x7168, 324, used_by='0xF8FD')
for n in range(5):
    cells('door/step%d' % n, 0x72AC + 32 * n, 2, 2, 'common', '0xF920')
for t, name in enumerate(['car', 'biker', 'saloon']):
    for n, way in enumerate(['left', 'down', 'right', 'up']):
        cells('movers/%s_%s' % (name, way), 0x734C + 0xC0 * t + 0x30 * n, 3, 2, 'sprites', '0xF4B3')
item('state/movers', 'table', 0x758C, 60, used_by='0xF1CC')
cells('unused/bike', 0x7708, 2, 2, 'sprites', 'nothing')
item('unused/b', 'unknown', 0x7728, 1)
item('tiles/colours_small', 'colours', 0x7729, 224, used_by='0xEC3F')
item('tiles/colours_big', 'colours', 0x7809, 719, used_by='0xEC3F',
     note='the colour of the last cell of tile 20 is the first byte of the small tiles')
cells('small/a', 0x7AD8, 1, 128, 'common', '0xEB3C')
cells('small/b', 0x7ED8, 1, 96, 'common', '0xEB3C')
BIG = ['house_yellow', 'house_magenta', 'house_cyan', 'house_white', 'house_green', 'cottage', 'cafe', 'police',
       'bistro', 'baker', 'butcher', 'church', 'fire', 'school', 'house_blue', 'semi', 'airport', 'factory',
       'petrol', 'blank']
for n, name in enumerate(BIG):
    cells('big/' + name, 0x81D8 + 288 * n, 6, 6, 'common', '0xEB3C')
item('map/cells', 'map', 0x9858, 16384, width=128, height=128)

# --- tables, texts and code
item('state/speed', 'state', 0xD8C8, 2)
item('state/fuel_part', 'state', 0xD9E1, 2)
item('clock/state', 'state', 0xDB8A, 8)
item('dial/ends', 'table', 0xDB92, 64, used_by='0xDB3E')
item('clock/now', 'state', 0xDBD2, 20)
item('clock/ends', 'table', 0xDBE6, 30, used_by='0xDC64')
item('state/line', 'state', 0xDD48, 7)
item('text/menu', 'text', 0xDF20, 71)
item('state/keys', 'state', 0xDFA7, 1)
item('state/digits', 'state', 0xE04B, 5)
item('state/lists', 'state', 0xE271, 33)
item('text/ends', 'text', 0xE306, 144)
item('text/win', 'text', 0xE422, 48)
item('state/a', 'state', 0xE4E6, 2)
item('state/bike', 'state', 0xE516, 8)
item('state/look', 'state', 0xE731, 5)
item('state/b', 'state', 0xE8EF, 2)
item('state/window', 'state', 0xE90B, 2)
item('state/c', 'state', 0xEB36, 6)
item('text/skips', 'text', 0xEF08, 24)
item('text/oil', 'text', 0xEF6C, 48)
item('text/petrol', 'text', 0xEFBE, 24)
item('state/dark', 'state', 0xF005, 1)
item('text/dark', 'text', 0xF040, 48)
item('text/light', 'text', 0xF09A, 24)
item('state/d', 'state', 0xF0B2, 2)
item('unused/c', 'unknown', 0xF1A0, 44, note='zeros')
item('state/e', 'state', 0xF29B, 2)
item('state/chance', 'state', 0xF2B7, 1)
item('unused/d', 'unknown', 0xF42D, 2)
item('state/f', 'state', 0xF46D, 9)
item('state/g', 'state', 0xF6CF, 4)
item('unused/e', 'unknown', 0xF7CF, 61, note='zeros')
item('house/colin', 'table', 0xF89F, 7)
item('text/none', 'text', 0xF8A6, 24)
item('room/lines', 'table', 0xF9F8, 30, used_by='0xF9A6')
item('state/h', 'state', 0xFA63, 7)
item('state/i', 'state', 0xFB29, 8)
for n, name in enumerate(ICONS + ['martin', 'mum']):
    item('house/find_' + name, 'record', 0xFB9C + 57 * n, 57, used_by='0xFD2C')
item('house/score', 'state', 0xFD2B, 1)
for name, a, n in [('start', 0xFE2F, 5), ('lost', 0xFE43, 14), ('won', 0xFE7B, 28), ('house', 0xFEEB, 19)]:
    item('tune/' + name, 'tune', a, 4 * n, notes=n)
item('unused/f', 'unknown', 0xFF37, END - 0xFF37, note='rest of the author\'s memory, with a part of a font')

# --- what is left between the items is code
have = sorted((int(d['address'], 16), sum(p['length'] for p in d['pieces'])) for d in items
              if 'address' in d and d['id'] != 'tape/loader')
code = []
at = FIRST
for a, n in have + [(END, 0)]:
    if a > at:
        code.append((at, a - at))
    at = max(at, a + n)
for a, n in code:
    item('code/%04x' % a, 'code', a, n)

out = os.path.join(ROOT, 'tools/map/map.json')
with open(out, 'w') as f:
    f.write('[\n' + ',\n'.join(' ' + json.dumps(d) for d in items) + '\n]\n')

# --- gfx/pictures.json
REGION = 'game'
pics = []
for d in items:
    if d['kind'] != 'cells' or d['id'].startswith('unused/'):
        continue
    pics.append({'id': d['id'], 'region': REGION, 'address': d['address'], 'kind': 'font', 'width_bytes': 1,
                 'height': 8, 'count': d['width'] * d['height'], 'sets': [d['set']]})
pics.append({'id': 'panel/screen', 'region': 'panel', 'address': '0x4000', 'kind': 'screen', 'sets': ['common']})
pics.append({'id': 'advert/screen', 'region': 'advert', 'address': '0x4000', 'kind': 'screen', 'sets': ['advert']})
data = [('texts_menu', 'text/menu'), ('texts_ends', 'text/ends'), ('texts_win', 'text/win'), ('text_skips', 'text/skips'),
        ('texts_oil', 'text/oil'), ('text_petrol', 'text/petrol'), ('texts_dark', 'text/dark'),
        ('text_light', 'text/light'), ('text_none', 'text/none'), ('map', 'map/cells'), ('houses', 'house/list'),
        ('show', 'house/table'), ('movers', 'state/movers'), ('dial', 'dial/ends'), ('clock', 'clock/ends'),
        ('finds', 'house/find_headlamp'), ('tunes', 'tune/start'), ('small_colours', 'tiles/colours_small'),
        ('colin', 'house/colin')]
by_id = {d['id']: d for d in items}
rows = []
for name, id in data:
    d = by_id[id]
    n = sum(p['length'] for p in d['pieces'])
    n = {'finds': 7 * 57, 'tunes': 4 * 66}.get(name, n)
    rows.append({'id': name, 'region': REGION, 'address': d['address'], 'length': n})
rows.append({'id': 'glitch', 'region': REGION, 'address': '0xDD4E', 'length': 32})
tables = {
    'regions': [
        {'name': REGION, 'page': 48, 'first': '0x5B00',
         'pieces': [{'file': 1, 'offset': o, 'length': n} for o, n, _ in
                    [(56037, 7704, 0), (32117, 17000, 0), (7697, 17500, 0)]]},
        {'name': 'panel', 'page': 62, 'first': '0x4000', 'pieces': [{'file': 1, 'offset': 49121, 'length': 6912}]},
        {'name': 'advert', 'page': 62, 'first': '0x4000', 'pieces': [{'file': 1, 'offset': 25201, 'length': 6912}]},
    ],
    'groups': [
        {'name': 'game', 'region': REGION, 'page': 64, 'pages': 16,
         'pictures': ['small', 'big', 'room', 'door', 'house', 'people', 'icons', 'bike', 'movers']},
        {'name': 'panel', 'region': 'panel', 'page': 80, 'pages': 6, 'pictures': ['panel']},
        {'name': 'advert', 'region': 'advert', 'page': 80, 'pages': 6, 'pictures': ['advert']},
    ],
    'sets': [{'name': 'common', 'first': 0, 'count': 256}, {'name': 'sprites', 'first': 0, 'count': 256},
             {'name': 'advert', 'first': 0, 'count': 256}],
    'pictures': pics,
    'data': rows,
}
with open(os.path.join(ROOT, 'gfx/pictures.json'), 'w') as f:
    f.write('{\n')
    for i, (k, v) in enumerate(tables.items()):
        f.write(' "%s": [\n' % k + ',\n'.join('  ' + json.dumps(d) for d in v) + '\n ]' + (',\n' if i < 4 else '\n'))
    f.write('}\n')
print(len(items), 'items,', len(pics), 'pictures')
