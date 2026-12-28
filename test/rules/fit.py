"""Finds the time of each part of the original's work, by least squares over the
ticks of the test, and writes src/rules/cost.h. It needs numpy."""
import os

import numpy

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
UNIT = 8


def write(names, rows):
    a, b, keep = [], [], []
    for name, n, t, counts in rows:
        rest, sound = counts[-2:]
        a.append(counts[:-2])
        b.append(t - 1024 * rest - sound)
        keep.append((name, n, rest))
    a, b = numpy.array(a, float), numpy.array(b, float)
    rests = numpy.array([k[2] for k in keep])
    plain = (rests == 0) & (a[:, names.index('TEXT')] == 0)     # ticks with no message
    weight = numpy.where(plain, 1.0, 0.02)
    used = [i for i in range(len(names)) if a[:, i].any()]
    x = numpy.zeros(len(names))
    free = list(used)
    while True:                                                 # no part takes less than nothing
        s = numpy.linalg.lstsq(a[:, free] * weight[:, None], b * weight, rcond=None)[0]
        x[:] = 0
        x[free] = s
        bad = [i for i, v in zip(free, s) if v < 0]
        if not bad:
            break
        free.remove(min(bad, key=lambda i: x[i]))
    units = [max(0, int(round(v / UNIT))) for v in x]
    e = a @ (numpy.array(units) * UNIT) - b
    p = e[plain]
    print('plain ticks: %d, mean error %.0f, 95%% within %.0f of %.0f T-states; all: %.3f%% in total' % (
        len(p), p.mean(), numpy.percentile(abs(p), 95), b[plain].mean(), 100 * e.sum() / b.sum()))
    for i in numpy.argsort(-abs(numpy.where(plain, e, 0)))[:4]:
        print('  worst:', keep[i][:2], '%.0f for %.0f' % (e[i], b[i]), {n: int(v) for n, v in zip(names, a[i]) if v})
    with open(os.path.join(ROOT, 'src/rules/cost.h'), 'w') as f:
        f.write('/* The time that each part of the original\'s work takes, in units of 8 T-states.\n'
                ' * Written by test/rules/rules.py --fit. docs/map.md, "Time". */\n#ifndef COST_H\n#define COST_H\n\n')
        for n, u in zip(names, units):
            if n == 'TEXT':
                n, u = 'TEXT_STEP', u // 8              # it moves in 8 steps
            f.write('#define C_%-13s %d\n' % (n, u))
        f.write('\n#endif\n')
    print(', '.join('%s %d' % (n, u) for n, u in zip(names, units)))
