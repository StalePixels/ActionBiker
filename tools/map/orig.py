"""The original's memory as the running game has it, from the tape file."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TAPE = os.path.join(ROOT, 'original', 'ACTBIKER.TAP')

# (offset in the file, length, address)
BLOCKS = [(56037, 7704, 0x5B00), (32117, 17000, 0x7918), (7697, 17500, 0xBB80)]
FIRST, END = 0x5B00, 0xFFDC

with open(TAPE, 'rb') as f:
    tape = f.read()

mem = bytearray(65536)
for offset, length, address in BLOCKS:
    mem[address:address + length] = tape[offset:offset + length]


def pieces(address, length):
    """The places in the file of `length` bytes at `address`."""
    out = []
    while length:
        for offset, size, first in BLOCKS:
            if first <= address < first + size:
                n = min(length, first + size - address)
                out.append([offset + address - first, n])
                address += n
                length -= n
                break
        else:
            raise ValueError('0x%04X is not in the file' % address)
    return out


def word(a):
    return mem[a] | mem[a + 1] << 8
