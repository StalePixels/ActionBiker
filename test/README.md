# Tests

They need Python 3 and `original/ACTBIKER.TAP`.

| Test | What it does | What it needs |
|---|---|---|
| `rules/rules.py` | runs the rules on this computer beside the original in a simulated Spectrum, with the same keys and the same random numbers. The state must be the same in each tick. `--fit` finds the original's times again and writes `src/rules/cost.h` | SkoolKit, a C compiler; `--fit` also numpy |
| `next/next.py` | runs the program on the Next beside the same rules, and gives its time beside the original's | all of the above, Pinesy |
| `next/frames.py` | the frame rate with all 20 vehicles in the window, at 50 and 60 Hz | the same |
| `next/sprites.py` | what goes to sprite memory: each vehicle, its pattern, colour and place, and the patterns against `art/` | the same, Pillow, and `art/` from `tools/art/all.sh` |
| `next/sound.py` | each change of the speaker beside the original's | the same |
| `next/look.py` | saves pictures of a case, for questions about the look | the same |
| `leaks.py` | looks for texts and pictures of the original in the NEX and in the files that git takes | the release |

The tests of `next/` run `build/release`, or what `BIKER_BUILD` names. They need two variables of the shell: `PINESY_HARNESS`, the folder of pinesy-harness, and `PINESY_HARNESS_IMAGES`, a folder for the copies of the SD card.

The cases are in `rules/rules.py`. `next/next.lua` is the script inside the emulator, and its first lines list what it can do.
