#!/usr/bin/env python3
"""The game on the Next beside the rules on this computer.

    next.py [CASE[:TICKS[:CONTROL]] ...]    the names of test/rules/rules.py

CONTROL is the choice in the menu, 5 when it is not there.

The program starts from NextZXOS in Pinesy and gets the keys and changes of the
case. Its state must be that of the rules on this computer in each tick, which
rules.py compares with the original. It also gives the time beside the
original's, and the frames without a new picture.

PINESY_HARNESS is the folder of pinesy-harness, PINESY_HARNESS_IMAGES a folder
for the copies of the SD card. BIKER_BUILD is `release` or `debug`."""
import os
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'test', 'rules'))
import rules                                                                # noqa: E402

HARNESS = os.environ.get('PINESY_HARNESS') or sys.exit('PINESY_HARNESS: the folder of pinesy-harness')
IMAGES = os.environ.get('PINESY_HARNESS_IMAGES') or sys.exit('PINESY_HARNESS_IMAGES: a folder for the copies of the SD card')
OUT = os.path.join(ROOT, 'build', 'test', 'next')
BUILD = os.path.join(ROOT, 'build', os.environ.get('BIKER_BUILD', 'release'))
START = 45                      # seconds from the power to the first tick, at most


def run(name, keys, seed=1, pokes=None, seconds=60, more='', **env):
    """One run. Returns the folder that it wrote in, and the log."""
    os.makedirs(OUT, exist_ok=True)
    base = os.path.join(OUT, name)
    with open(base + '.keys', 'wb') as f:
        f.write(keys)
    with open(base + '.scn', 'w') as f:
        f.write('put %s/ActionBiker.nex /biker/ActionBiker.nex\nput %s/original/ACTBIKER.TAP /biker/ACTBIKER.TAP\n'
                'autostart .cd "/biker"\nautostart .nexload ActionBiker.nex\nno-network\nmame -nothrottle\nseconds %d\n'
                'timeout 150\n%s' % (BUILD, ROOT, seconds, more))
    e = dict(os.environ, PINESY_HARNESS_PROBE=os.path.join(HERE, 'next.lua'), PINESY_HARNESS_RUNS=OUT,
             BIKER_MAP=os.path.join(BUILD, 'tmp', 'ActionBiker.map'), BIKER_LOG=base + '.log', BIKER_KEYS=base + '.keys',
             BIKER_SEED=str(seed),
             BIKER_POKES=' '.join('%d:%s=%d' % (t, n, v) for t, d in (pokes or {}).items() for n, v in d.items()), **env)
    r = subprocess.run([sys.executable, os.path.join(HARNESS, 'run.py'), base + '.scn'], env=e, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True)
    folder = os.path.realpath(os.path.join(OUT, name, 'latest'))
    log = open(os.path.join(folder, 'mame.log'), errors='replace').read()
    end = [x[9:] for x in log.splitlines() if x.startswith('harness: END')]
    image = os.path.join(folder, 'sd.img')
    if os.path.islink(image) and os.path.exists(image):
        os.remove(os.path.realpath(image))
    return folder, base + '.log', end[0] if end else 'no end: ' + r.stdout[-300:]


def compare(arg):
    name, n, control = (arg.split(':') + ['', ''])[:3]
    seed, keys, pokes = rules.CASES[name]
    keys = keys[:int(n or 900)]
    label = name + control
    pokes = {t: d for t, d in pokes.items() if t < len(keys)}
    ours = rules.host(label + '.next', seed, keys, pokes)
    frames = os.path.join(OUT, label + '.frames')
    folder, log, end = run(label, keys, seed, pokes, START + len(keys) // 5, BIKER_FRAMES=frames,
                           BIKER_CONTROL=control or '5')
    data = open(log, 'rb').read()
    size = rules.STATE + 8
    got = len(data) // size
    for i in range(got):
        a, b = data[i * size:i * size + rules.STATE], ours[i * rules.RECORD:i * rules.RECORD + rules.STATE]
        if a != b:
            return False, '%s: DIFFERENT at tick %d: %s' % (label, i, rules.show(a, b))
    if got < len(keys) - 1:
        return False, '%s: only %d ticks of %d; %s' % (label, got, len(keys), end)
    t = [struct.unpack_from('<d', data, i * size + rules.STATE)[0] for i in range(got)]
    o = rules.Original(seed)
    o.start()
    first = 0
    for i in range(got):
        o.to(0xD8A2)
        first = first or o.t
        if i in pokes:
            o.poke(pokes[i])
        o.keys(keys[i])
        o.sim.trace(0xD8A2, 0xD8A3, 1, 0, True, None, None, o.rows, None, None)
    return True, '%s: %d ticks are the same, in %.2f s, the original in %.2f s; %s' % (
        label, got, t[-1] - t[0], (o.t - first) / 3.5e6, end)


if __name__ == '__main__':
    rules.build()
    good = True
    names = sys.argv[1:] or ['wander1', 'wander2', 'all', 'dive', 'dark', 'won']
    with ThreadPoolExecutor(6) as pool:
        for ok, text in pool.map(compare, names):
            print(text, flush=True)
            good &= ok
    sys.exit(not good)
