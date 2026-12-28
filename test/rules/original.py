"""The original in SkoolKit's Z80 simulator. `pip install skoolkit` first."""
import os
import sys

import skoolkit
from skoolkit import CCMIOSimulator
from skoolkit.simutils import PC, T, from_memory

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../tools/map'))
from orig import mem                                                        # noqa: E402

with open(os.path.join(os.path.dirname(skoolkit.__file__), 'resources/48.rom'), 'rb') as f:
    ROM = f.read()
# KEY_* of rules.h with the keys of choice 5: 5, 8, 7, 6, SPACE
BITS = [(0x01, 3, 0x10), (0x02, 4, 0x04), (0x04, 4, 0x08), (0x08, 4, 0x10), (0x10, 7, 0x01)]


class Tracer:
    border = outfe = 0
    speaker = None

    def __init__(self, rows):
        self.rows = rows

    def read_port(self, r, port):
        if port & 1:
            return 0xFF
        v = 0
        for i in range(8):
            if not port >> (8 + i) & 1:
                v |= self.rows[i]
        return 0xBF ^ v

    def write_port(self, r, port, v, offset=0):
        if self.speaker is not None and not port & 1:
            self.speaker.append((r[T], v >> 4 & 1))


class Original:
    def __init__(self, seed):
        m = bytearray(mem)
        m[:0x4000] = ROM
        m[0xFFFD] = seed & 255
        m[0xFFFE] = seed >> 8
        self.sim = from_memory(CCMIOSimulator, list(m), {'PC': 0xE2AE, 'SP': 0xFFFD, 'IY': 0x5C3A},
                               {'iff': 0, 'im': 1})
        self.rows = [0] * 8
        self.tracer = Tracer(self.rows)
        self.sim.set_tracer(self.tracer)
        self.m, self.r = self.sim.memory, self.sim.registers

    @property
    def t(self):
        return self.r[T]

    def keys(self, k):
        for i in range(8):
            self.rows[i] = 0
        for bit, row, mask in BITS:
            if k & bit:
                self.rows[row] |= mask

    def to(self, address, limit=2_000_000_000):
        cond, n = self.sim.trace(self.r[PC], address, 0, self.t + limit, True, None, None, self.rows, None, None)
        return cond == 3

    def start(self):
        self.to(0xDDC2)
        self.keys(1)                            # key 5
        self.to(0xDEA4)
        self.keys(0)

    def fuel(self):
        """Lines of the can that are full. The bar's row, line and way are in memory."""
        line, row, up = self.m[0xE28F], self.m[0xE290], self.m[0xE291]
        y = 8 * (24 - row) + (7 - line if up else 9 - line)
        return 19 - (y - 163)

    def state(self):
        m = self.m
        s = 0
        for v in m[0x9858:0xD858]:
            s = (s * 31 + v) & 0xFFFFFFFF
        out = [m[0x5B00], m[0x5B01], m[0x5B05], m[0x5B06], m[0x5B02], m[0x5B03], m[0xE734], m[0xE735], m[0xE732],
               m[0xE733], m[0xF2B7], m[0x5B04], m[0x5B07], m[0xE51A], m[0xE51B], m[0xE90B], m[0xE90C], m[0xE519],
               int(m[0xE731] == 0x28), m[0xE517], m[0xD8C8], m[0xF005], self.fuel(), int(m[0xE291] != 0), m[0xD9E2],
               m[0xDBD2], m[0xDBD3], m[0xDBD4], m[0xDBD5]]
        out += [s >> 8 * i & 255 for i in range(4)]
        return bytes(out) + bytes(m[0x758C:0x75C8]) + bytes(m[0x66B2:0x6748])

    def poke(self, values):
        """values: {name: value}, names as in VARS."""
        m = self.m
        for name, v in values.items():
            m[VARS[name]] = v
        m[0xE51C] = m[0xE51A] - m[0xE90B] + 1               # the bike's place on the screen
        m[0xE51D] = 24 - (m[0xE51B] - m[0xE90C] + 1)


VARS = {'x': 0xE51A, 'y': 0xE51B, 'win_x': 0xE90B, 'win_y': 0xE90C, 'found': 0x5B07, 'sleep': 0x5B04,
        'facing': 0xE519, 'slow': 0xE517}
