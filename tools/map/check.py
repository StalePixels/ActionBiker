#!/usr/bin/env python3
"""Decodes every item of map.json into build/map/, and stops at an error.

It reads the file through map.json only, so it also tests tools/map/items.py.
At the end it lists the bytes of the file that are in no item."""
import json
import os
import struct
import sys
import wave
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, 'build', 'map', 'items')
tape = open(os.path.join(ROOT, 'original', 'ACTBIKER.TAP'), 'rb').read()
items = json.load(open(os.path.join(HERE, 'map.json')))


def stop(*text):
    sys.exit('check: ' + ' '.join(str(t) for t in text))


def png(path, w, h, pixels):
    """pixels: a list of (r, g, b)."""
    rows = b''.join(b'\0' + b''.join(bytes(p) for p in pixels[y * w:y * w + w]) for y in range(h))

    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))


def ink(n, bright):
    v = 255 if bright else 205
    return (v * (n >> 1 & 1), v * (n >> 2 & 1), v * (n & 1))


def cells(data, w, h):
    px = [(0, 0, 0)] * (w * h * 64)
    for i in range(w * h):
        for r in range(8):
            for c in range(8):
                if data[8 * i + r] >> (7 - c) & 1:
                    px[(i // w * 8 + r) * w * 8 + i % w * 8 + c] = (255, 255, 255)
    return px


by_id, by_address, covered = {}, {}, bytearray(len(tape))
for d in items:
    if d['id'] in by_id:
        stop('two items', d['id'])
    data = b''
    for p in d['pieces']:
        a, n = p['offset'], p['length']
        if a < 0 or a + n > len(tape):
            stop(d['id'], 'is outside the file')
        data += tape[a:a + n]
        for i in range(a, a + n):
            covered[i] += 1
    d['data'] = data
    by_id[d['id']] = d
    if 'address' in d:
        by_address[int(d['address'], 16)] = d

double = [i for i, n in enumerate(covered) if n > 1]
if double:
    stop('two items have offset', double[0])

# The blocks of the tape: lengths and checksums.
at = 0
n = 0
while at < len(tape):
    length = struct.unpack_from('<H', tape, at)[0]
    block = tape[at + 2:at + 2 + length]
    x = 0
    for b in block:
        x ^= b
    if x or by_id['tape/frame%d' % n]['pieces'][0]['offset'] != at:
        stop('block', n, 'is wrong')
    at += 2 + length
    n += 1

for d in items:
    path = os.path.join(OUT, d['id'])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = d['data']
    if d['kind'] == 'cells':
        if len(data) != 8 * d['width'] * d['height']:
            stop(d['id'], 'has a wrong size')
        w, h = d['width'], d['height']
        if w == 1 and h > 8:                    # a set of characters: 16 in a row
            data = data + bytes(8 * (-h % 16))
            w, h = 16, len(data) // 128
        png(path + '.png', w * 8, h * 8, cells(data, w, h))
    elif d['kind'] == 'screen':
        px = []
        for y in range(192):
            for x in range(256):
                b = data[(y & 192) << 5 | (y & 7) << 8 | (y & 56) << 2 | x >> 3]
                a = data[6144 + (y >> 3) * 32 + (x >> 3)]
                px.append(ink((a if b >> (7 - x % 8) & 1 else a >> 3) & 7, a & 64))
        png(path + '.png', 256, 192, px)
    elif d['kind'] in ('text', 'record'):
        with open(path + '.txt', 'w') as f:
            text = data if d['kind'] == 'text' else data[2:50]
            if any(not 32 <= c < 127 for c in text):
                stop(d['id'], 'has a byte that is no character')
            f.write(text.decode('ascii') + '\n')
    elif d['kind'] == 'tune':
        if len(data) != 4 * d['notes']:
            stop(d['id'], 'has a wrong size')
        samples = bytearray()
        for i in range(d['notes']):
            de, hl = struct.unpack_from('<HH', data, 4 * i)
            t, half = 0, 4 * hl + 118
            for edge in range(2 * (de + 1)):
                t += half
                want = t * 22050 // 3500000
                samples += bytes([200 if edge & 1 else 56]) * (want - (t - half) * 22050 // 3500000)
            samples += bytes([128]) * (40000 * 22050 // 3500000)
        with wave.open(path + '.wav', 'wb') as f:
            f.setnchannels(1)
            f.setsampwidth(1)
            f.setframerate(22050)
            f.writeframes(bytes(samples))


def pointer(a, size, who):
    d = by_address.get(a)
    if not d or d['kind'] != 'cells' or len(d['data']) != size:
        stop(who, 'points to 0x%04X, which is no picture of %d bytes' % (a, size))


table = by_id['house/table']['data']
for i in range(20):
    c, b, lo, hi, w, h, colour = table[7 * i:7 * i + 7]
    pointer(lo | hi << 8, 8 * w * h, 'house/table %d' % i)
for d in items:
    if d['kind'] == 'record':
        c, b, lo, hi, w, h, colour = d['data'][50:57]
        pointer(lo | hi << 8, 8 * w * h, d['id'])

# The map: every code has a picture, and every big tile is whole or cut by its neighbour.
cells_ = by_id['map/cells']['data']
small, big = by_id['tiles/colours_small']['data'], by_id['tiles/colours_big']['data'] + by_id['small/a']['data'][:1]
glyphs = by_id['small/a']['data'] + by_id['small/b']['data']
tiles = b''.join(d['data'] for d in items if d['id'].startswith('big/'))
px = [(0, 0, 0)] * (1024 * 1024)
for y in range(128):
    for x in range(128):
        i = y * 128 + x
        t = cells_[i]
        if t == 0:
            g, a = glyphs[:8], small[0]
        elif t < 32:
            u = i
            while cells_[u - 128] == t:
                u -= 128
            v = i
            while cells_[v - 1] == t:
                v -= 1
            pos = 6 * ((i - u) // 128) + i - v
            if pos > 35 or i - v > 5:           # a fault of the original
                print('cell %d, %d has code %d and shows character %d of it' % (x, y, t, pos))
            n = 36 * (t - 1) + pos              # so it runs on into the next tile
            g, a = tiles[8 * n:8 * n + 8], big[n]
        else:
            g, a = glyphs[8 * (t - 31):8 * (t - 31) + 8], small[t - 31]
        for r in range(8):
            for c in range(8):
                px[(y * 8 + r) * 1024 + x * 8 + c] = ink((a if g[r] >> (7 - c) & 1 else a >> 3) & 7, a & 64)
png(os.path.join(OUT, 'map.png'), 1024, 1024, px)

movers = by_id['state/movers']['data']
for i in range(20):
    x, y, f = movers[3 * i:3 * i + 3]
    if x > 127 or y > 127 or (f >> 4 & 3) > 2:
        stop('mover', i, 'is wrong')

print(len(items), 'items, no error')
a = 0
while a < len(tape):
    if covered[a]:
        a += 1
        continue
    b = a
    while b < len(tape) and not covered[b]:
        b += 1
    print('in no item: %d to %d' % (a, b - 1))
    a = b
for d in items:
    if d['kind'] == 'unknown':
        print('unused:', d['id'], d['pieces'], d.get('note', ''))
