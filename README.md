# Action Biker

Action Biker, Mastertronic, 1985, on the ZX Spectrum Next. This is an enhancer: an engine that plays your own copy of the game, with 256-colour pictures, smooth scrolling, hardware sprites and a new picture in each video frame. The rules, the speed, the texts and the tunes are those of the original.

Its start-up is that of [SPO/OGE](https://github.com/StalePixels/SPOOGE).

<img src="docs/screenshots/town.png" width="256" height="192" alt="Colin rides through the town, behind a red car"> <img src="docs/screenshots/lake.png" width="256" height="192" alt="The bike under water, with only its periscope above the lake"> <img src="docs/screenshots/house.png" width="256" height="192" alt="Colin finds a periscope in a house">

You need the original game as `ACTBIKER.TAP`. The program reads its map, pictures, texts and tunes from that file, and has none of them itself.

## Get the game

The game is on SPUN, the Next's package manager: [Action Biker Enhancer](https://spun.nextbestnetwork.com/catalogue/b8ll18). On a Next with SPUN:

```
.spun get b8ll18
```

Or download the [zip](https://spun.nextbestnetwork.com/catalogue/b8ll18/download) and copy its files to a folder on the SD card. The game's page is [www.stalepixels.com/dev/spooge/action_biker](https://www.stalepixels.com/dev/spooge/action_biker/).

## Play

Put `ActionBiker.nex` in a folder on the SD card and start it from the NextZXOS Browser. If `ACTBIKER.TAP` is not in the same folder, the program downloads it once, over WiFi.

It is night, and Colin dreams. Find Martin in one of the 50 houses, and ride with him to the plane in the north east before eight o'clock.

- Hold fire while you ride past a door, on the road in front of it, to go in.
- Some houses have something for the bike. Water, oil and the dark part of the town need it.
- Traffic and water cost sleep. At 0, Colin wakes up.
- The tank gets empty. Petrol is at the petrol stations, and comes back each hour.
- Packets on the road are 2 points each.

At the start, choose the controls:

| Key | Left | Right | Up | Down | Fire |
|---|---|---|---|---|---|
| 1 | N | M | A | Z | SPACE |
| 2, 4 | joystick, as Kempston | | | | button |
| 3 | 6 | 7 | 9 | 8 | 0 |
| 5 | 5 | 8 | 7 | 6 | SPACE |

The bike turns before it goes another way. Without a key it slows down.

## Build

You need Docker, git, make and Python 3.9 or later. After a clone, get the framework:

```
git submodule update --init
```

```
make            build/debug/ActionBiker.nex
make release    build/release/ActionBiker.nex
```

The build does not need the original. The tools for the pictures and the tests do: put `ACTBIKER.TAP` in `original/`.

- [AGENTS.md](AGENTS.md): how the program works.
- [docs/map.md](docs/map.md): where everything is in the original, and its rules.
- [gfx/README.md](gfx/README.md): the pictures and their masks.
- [test/README.md](test/README.md): the tests.

## Licence

The framework in the program, Git Init to Games Hit, is Copyright (c) 2026 Xalior/Stale Pixels, under the [MIT licence](https://github.com/StalePixels/gitinit2gameshit/blob/main/LICENSE).
