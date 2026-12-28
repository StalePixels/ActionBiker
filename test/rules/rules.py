#!/usr/bin/env python3
"""Runs the rules in C beside the original with the same keys, and compares the
state at the start of each tick.

    rules.py [CASE ...]         the cases below; no name means all
    rules.py --fit              also writes src/rules/cost.h from the original's time

It needs SkoolKit (pip install skoolkit), a C compiler and original/ACTBIKER.TAP."""
import multiprocessing
import os
import random
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from original import Original, mem                                          # noqa: E402

BUILD = os.path.join(ROOT, 'build', 'test')
NAMES = ['seed', 'seed+', 'score', 'score+', 'high', 'high+', 'pic', 'pic+', 'set', 'set+', 'chance', 'sleep', 'found',
         'x', 'y', 'win_x', 'win_y', 'facing', 'diving', 'slow', 'waiting', 'outside', 'fuel',
         'fuel_up', 'fuel_part', 'minute', 'hour', 'ticks_left', 'minutes_left'] + ['map'] * 4 \
    + ['vehicle%d.%s' % (i, n) for i in range(20) for n in ('x', 'y', 'flags')] \
    + ['house%d.%d' % (i, n) for i in range(50) for n in range(3)]
STATE = len(NAMES)
COSTS = open(os.path.join(ROOT, 'src/rules/cost_names.h')).read()
COSTS = [w.strip()[2:] for w in COSTS[COSTS.index('{') + 1:COSTS.index('}')].split(',') if w.strip()][:-1]
RECORD = STATE + 4 * len(COSTS) + 8


def wander(seed, n, fire=0.3):
    """Somebody who drives about, and tries every door."""
    r = random.Random(seed)
    out = bytearray()
    while len(out) < n:
        k = r.choice([1, 2, 4, 8, 1, 2, 4, 8, 0, 5, 10])
        for _ in range(r.randrange(4, 60)):
            out.append(k | (0x10 if r.random() < fire else 0))
    return bytes(out[:n])


def place(x, y, **more):
    """The bike in the middle of the window at (x, y)."""
    d = {'x': x, 'y': y, 'win_x': min(max(x - 8, 0), 0x6E), 'win_y': min(max(y - 8, 0), 0x6E)}
    d.update(more)
    return d


def straight(k, n=400, fire=0):
    return bytes([k | fire]) * n


CASES = {
    # name: seed, keys, {tick: values that change in both programs}
    'still': (1, bytes(3000), {}),
    'wander1': (0x0123, wander(1, 6000), {}),
    'wander2': (0x0042, wander(2, 6000), {}),
    'wander3': (0x0777, wander(3, 6000), {}),
    'wander4': (0x0003, wander(4, 6000), {}),
    'wander5': (0x0105, wander(5, 6000), {}),
    # everything found: over the water, through the dark, with oil and a passenger
    'all': (0x0200, wander(6, 6000), {0: {'found': 0x7F}, 2500: place(28, 16, found=0x7F, sleep=50)}),
    'dive': (0x0201, wander(7, 4000), {0: place(20, 14, found=0x0C), 1500: place(28, 62, found=0x2C)}),
    'dry': (0x0202, wander(8, 4000), {0: place(20, 14), 1500: place(28, 62, found=0x04)}),
    'dark': (0x0203, wander(9, 6000), {0: place(46, 92), 2000: place(50, 104), 4000: place(20, 100, found=1)}),
    'lost_oil': (0x0204, straight(1, 150) + straight(4, 150) + straight(2, 300) + straight(8, 300) + wander(10, 5000, 0), {}),
    'won': (0x0205, straight(4, 30) + straight(8, 30) + straight(4, 30) + straight(8, 31) + wander(12, 1500),
            {0: place(0x69, 0x1B, found=0x20, facing=0x80)}),
    'visit': (0x0207, straight(1, 40, 0x10) + straight(2, 40) + straight(8, 60) + wander(13, 1500),
              {0: place(0x42, 0x0B, facing=0)}),
    'petrol': (0x0209, straight(1, 400) + wander(15, 400), {300: place(28, 0x4C, facing=0)}),
    'empty': (0x020A, straight(1, 1400), {t: {'sleep': 50} for t in range(100, 1000, 100)}),
    'edges': (0x0206, wander(11, 5000), {0: place(4, 4), 1000: place(120, 4), 2000: place(120, 118), 3000: place(4, 100),
                                         4000: place(116, 80)}),
}


def build():
    os.makedirs(BUILD, exist_ok=True)
    exe = os.path.join(BUILD, 'host')
    src = [os.path.join(ROOT, 'src/rules', f) for f in ('rules.c', 'flow.c', 'state.c')]
    subprocess.check_call(['cc', '-O1', '-w', '-fsanitize=address,undefined', '-fno-sanitize-recover', '-DHOST', '-I',
                           os.path.join(ROOT, 'src'), '-o', exe, os.path.join(HERE, 'host.c')] + src)
    open(os.path.join(BUILD, 'mem.bin'), 'wb').write(bytes(mem))


def host(name, seed, keys, pokes):
    order = ['x', 'y', 'win_x', 'win_y', 'found', 'sleep', 'facing', 'slow']
    exe = os.path.join(BUILD, 'host')
    a, b = os.path.join(BUILD, 'mem.bin'), os.path.join(BUILD, name + '.keys')
    open(b, 'wb').write(keys)
    more = [str(v) for t, d in pokes.items() for k, value in d.items() for v in (t, order.index(k), value)]
    return subprocess.run([exe, a, b, str(seed)] + more, stdout=subprocess.PIPE, check=True).stdout


def show(ours, theirs):
    return ', '.join('%s %d, not %d' % (NAMES[i], ours[i], theirs[i]) for i in range(STATE) if ours[i] != theirs[i])


def run(name):
    """(it is the same, what to print, rows for the fit)"""
    seed, keys, pokes = CASES[name]
    ours = host(name, seed, keys, pokes)
    o = Original(seed)
    o.start()
    before, rows, seen, looks = None, [], set(), set()
    for n in range(len(keys)):
        if not o.to(0xD8A2):
            return False, '%s: the original does not come to tick %d' % (name, n), rows
        t = o.t
        if n in pokes:
            o.poke(pokes[n])
        theirs = o.state()
        rec = ours[n * RECORD:(n + 1) * RECORD]
        if rec[:STATE] != theirs:
            return False, '%s: tick %d: %s' % (name, n, show(rec, theirs)), rows
        if before is not None:
            rows.append((name, n, t - before, struct.unpack('<%dI' % (len(COSTS) + 2), rec[STATE:])))
        before = t
        o.keys(keys[n])
        seen.add(theirs[12])
        looks.add(theirs[18])
        o.sim.trace(0xD8A2, 0xD8A3, 1, 0, True, None, None, o.rows, None, None)
    return True, '%s: %d ticks are the same, %.0f s; found %s; dived %s; high score %d' % (
        name, len(keys), o.t / 3.5e6, sorted(seen), 1 in looks, theirs[4] | theirs[5] << 8), rows


if __name__ == '__main__':
    names = [a for a in sys.argv[1:] if a != '--fit'] or list(CASES)
    build()
    ok, rows = True, []
    with multiprocessing.Pool(min(len(names), max(1, (os.cpu_count() or 2) - 2))) as pool:
        for good, text, more in pool.imap(run, names):
            print(text)
            ok &= good
            rows += more
    if '--fit' in sys.argv:
        import fit
        fit.write(COSTS, rows)
    sys.exit(not ok)
