#!/usr/bin/env python3
"""The sound of the Next beside the original's, change by change of the speaker.

    sound.py [CASE[:TICKS] ...]

The time from each change to the next is compared: half waves are the pitch, and
the longer times are the pauses. See next.py for the variables of the shell."""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import next as on_next                                                      # noqa: E402
import rules                                                                # noqa: E402

LONG = 5000                     # T-states: more is no half wave of the game


def original(seed, keys, pokes):
    o = rules.Original(seed)
    o.start()
    o.tracer.speaker = out = []
    for i, k in enumerate(keys):
        o.to(0xD8A2)
        if i in pokes:
            o.poke(pokes[i])
        o.keys(k)
        o.sim.trace(0xD8A2, 0xD8A3, 1, 0, True, None, None, o.rows, None, None)
    o.to(0xD8A2)
    level, times = 0, []
    for t, v in out:
        if v != level:
            level = v
            times.append(t)
    return times


def compare(arg):
    name, _, n = arg.partition(':')
    seed, keys, pokes = rules.CASES[name]
    keys = keys[:int(n or 200)]
    path = os.path.join(on_next.OUT, name + '.sound')
    on_next.run('sound-' + name, keys, seed, {t: d for t, d in pokes.items() if t < len(keys)}, on_next.START + len(keys) // 4,
                BIKER_SOUND=path)
    b = [float(r.split()[1]) * 3.5e6 for r in open(path) if r.endswith('\n')]
    a = original(seed, keys, pokes)
    a, b = ([y - x for x, y in zip(t, t[1:])] for t in (a, b))
    m = min(len(a), len(b))
    tone = [i for i in range(m) if a[i] <= LONG]
    off = sorted(abs(b[i] / a[i] - 1) for i in tone)
    late = sorted(abs(b[i] - a[i]) / 3500 for i in range(m) if a[i] > LONG)
    return abs(len(a) - len(b)) < 40 and off[len(off) // 2] < .02, \
        '%s: %d and %d changes; half waves off by %.2f%% (median), %.2f%% (95 of 100); pauses by %.1f ms (median), %.1f ms (90 of 100)' % (
            name, len(a), len(b), 100 * off[len(off) // 2], 100 * off[len(off) * 95 // 100], late[len(late) // 2],
            late[len(late) * 9 // 10])


if __name__ == '__main__':
    good = True
    with ThreadPoolExecutor(3) as pool:
        for ok, text in pool.map(compare, sys.argv[1:] or ['wander1', 'visit:60', 'lost_oil:200']):
            print(text)
            good &= ok
    sys.exit(not good)
