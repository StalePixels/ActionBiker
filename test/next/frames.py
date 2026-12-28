#!/usr/bin/env python3
"""The frame rate in the worst case: full speed, with all 20 vehicles in the
window at each tick, at 50 and at 60 Hz. A frame without a new picture is a
missed one. See next.py for the variables of the shell."""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import next as on_next                                                      # noqa: E402
import rules                                                                # noqa: E402

KEYS = rules.straight(2, 60) + rules.straight(8, 60) + rules.straight(1, 60) + rules.straight(4, 60)


def run(hz):
    more = {'BIKER_60': '1'} if hz == 60 else {}
    name = 'worst%d' % hz
    frames = os.path.join(on_next.OUT, name + '.frames')
    end = on_next.run(name, KEYS, 0x0123, {}, 110, BIKER_WORST='1', BIKER_FRAMES=frames, **more)[2]
    rows = [r.split() for r in open(frames)]
    play = [r for r in rows if int(r[0]) > 2]
    missed = int(play[-1][2]) - int(play[0][2])
    return missed * 20 <= len(play), '%d Hz: %d pictures, %d frames without one; %s' % (hz, len(play), missed, end)


if __name__ == '__main__':
    good = True
    with ThreadPoolExecutor(2) as pool:
        for ok, text in pool.map(run, (50, 60)):
            print(text)
            good &= ok
    sys.exit(not good)
