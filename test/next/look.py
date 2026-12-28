#!/usr/bin/env python3
"""Pictures of a case, for questions about the look of the game.

    look.py CASE TICK[+SECONDS] ...     saves build/test/next/look/CASE-n.png, and prints the names

A tick is the time when its state is written. The pictures are 720 x 288, as the
emulator makes them: each line is half as high as it should be."""
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import next as on_next                                                      # noqa: E402
import rules                                                                # noqa: E402


def look(case, ticks, data=None):
    seed, keys, pokes = data or rules.CASES[case]
    last = max(int(t.partition('+')[0]) for t in ticks) + 40
    keys = keys[:last]
    folder, log, end = on_next.run('look-' + case, keys, seed, {t: d for t, d in pokes.items() if t < last},
                                   on_next.START + last // 4, BIKER_SNAPS=' '.join(ticks))
    out = os.path.join(on_next.OUT, 'look')
    os.makedirs(out, exist_ok=True)
    names = []
    snaps = os.path.join(folder, 'snap')
    found = sorted(os.path.join(d, f) for d, _, fs in os.walk(snaps) for f in fs if f.endswith('.png'))
    for n, f in enumerate(found):
        name = os.path.join(out, '%s-%d.png' % (case, n))
        shutil.copy(f, name)
        names.append(name)
    return names, end


if __name__ == '__main__':
    names, end = look(sys.argv[1], sys.argv[2:])
    print('\n'.join(names), end, sep='\n')
