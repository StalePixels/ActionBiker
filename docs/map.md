# The original

`original/ACTBIKER.TAP`, 63742 bytes. `tools/map/map.json` has the place of every item in it, and `tools/map/check.py` decodes them all. This page says what the items are and how the original plays. Addresses are those of the running game.

## The tape

| Block | Data in the file | Loads to | What it is |
|---|---|---|---|
| 0, 1 | 3:17, 24:645 | BASIC | puts a loader at 48000 and runs it |
| 2 | 673:7020 | 0x5B00 | the loading screen, then the second loader at 0x7600 |
| 3 | 7697:17500 | 0xBB80 to 0xFFDB | a part of the map, the code, the tables |
| 4 | 25201:6912 | the screen | an advertisement |
| 5 | 32117:17000 | 0x7918 to 0xBB7F | tiles and a part of the map |
| 6 | 49121:6912 | the screen | the panel of the game, with the title in the play window |
| 7 | 56037:7704 | 0x5B00 to 0x7917 | the state, sprites, pictures of the houses |

Blocks 2 to 7 have no headers. Nothing is packed or scrambled. After the last block the code starts at 0xE2AE. A 16-bit word on the stack, the high two bytes of FRAMES, is the first random number.

While block 6 is the only picture, its colours hide all of the panel but the title. The game then sets the colours of the panel by code (0xDEA9).

## Pictures

All pictures are rows of characters: 8 bytes for each cell of 8x8, left to right and then down. A set bit is ink.

| Address | What |
|---|---|
| 0x5B09, 0x5C09, 0x75C8 | the bike, 8 pictures of 2x2 cells in each set: under water, with a passenger, alone. 32 bytes for each eighth of a turn: left, up, right, down at 0x00, 0x40, 0x80, 0xC0 |
| 0x76C8, 0x76E8 | the parked bike, facing left and right |
| 0x72AC | the man at a door, 5 steps of 2x2 cells |
| 0x734C | the traffic: 3 kinds of 0xC0 bytes, each with left, down, right and up of 3x2 cells. Down and up use the right two columns |
| 0x7AD8 | small tiles, one cell each. The colours are at 0x7729 |
| 0x81D8 | 20 big tiles of 6x6 cells, 288 bytes each. The colours are at 0x7809, 36 bytes each |
| 0x6748 | the room, 18x18 cells, and its colours at 0x7168. The game swaps these with the play window, so they are a buffer too |
| 0x5D09, 0x5D49, 0x5DA9 | Martin, his mother, Colin |
| 0x6056 to 0x6195 | the things to find, in a room or as a part of the motorbike on the panel |
| 0x6196 to 0x6625 | the furniture |

The text is in the font of the ROM.

## The map

0x9858, 128 x 128 cells, a byte each, row by row from the top.

| Code | What |
|---|---|
| 0x00 | road, free |
| 0x01 to 0x14 | a big tile. The cell of it that shows is found by counting equal codes: `d` upwards and `e` to the left, then cell `6 * d + e`. Two stray cells give a number above 5 rows or columns and show a part of another tile: (119, 20) and (115, 24) |
| 0x20 and up | small tile `code - 0x1F` |
| 0x41 | water |
| 0x45 | a crossing: free for the player, and for traffic with a chance |
| 0xBE to 0xC1 | a packet, 2x2 cells. Only the first cell counts |
| 0xC2 to 0xC5 | oil, the same |
| 0xC6 to 0xC9 | petrol, the same |
| 0xCB, 0xCC | the border of the dark area: going in, coming out |
| 0xCD to 0xFE | the door of house `code - 0xCD`, on the road in front of it |

**The dark area** is x <= 0x29 and y >= 0x51. Without the headlamp its cells are drawn as code 0xCD, which is black. A cell that scrolls in takes x + 1 for this test, so the column x = 0x29 is not dark until the bike or traffic leaves a cell of it.

A change of the map does not draw anything. A cell on the screen is drawn when it scrolls in, when the bike leaves it, or when traffic leaves it.

## The screen

The play window is 18x18 cells, at column 1 and row 1. The window's place in the map is (wx, wy), 0 to 0x6E each. The panel is to the right, and the strip with the clock, the text line and the fuel can is below.

- High score, score and sleep: digits at (208, 44), (208, 60) and (208, 76), 4, 4 and 2 of them, in the font of the ROM.
- Speed: a line from (0xCB, 0x51), y from the bottom of the screen. Its end is entry `v` of the table at 0xDB92, as an offset.
- Clock: two lines from (0x13, 0x13), y from the bottom of the screen. See "The clock".
- Fuel: lines of 18 pixels that are XORed on the can, from x = 228. See "Fuel".

## Start

1. The controls, once after loading: keys 1 to 5.
2. A list of 12 different houses, from the 50 (`Random numbers`). First the bits 5 to 7 of the second byte and 4 to 7 of the third are cleared in each house.
3. All packets and all oil that are in the map go, then 30 packets and 20 pools of oil are put on random places. A place is free when it and the cells to the right, below and below right are 0.
4. Petrol goes to its three places: 0xBE6F, 0xA247, 0xB23F.
5. The clock is at 8:00, sleep is 50, score is 0, nothing is found, the tank is full.
6. The bike is at (0x3B, 0x64), facing up. The window goes from wy = 0x6F up to 0x5C in 19 scrolls, over the empty window.
7. One round, with no test for an end after it. Then the start tune, then the main loop.

Not set at a new game: the speed, the direction of the last move, the 8-bit random number, the traffic, the colours of the bike, and the petrol that is left.

### What is where

A house has 3 bytes at 0x66B2. Bits 0 to 7 of byte 0, 0 to 7 of byte 1 and 4 to 7 of byte 2 are 20 pictures, in the order of the table at 0x6626. Each entry there has column, row from the bottom, address, width, height and colour. Bits 0 to 2 of byte 2 are the colour of the carpet.

| House of the list | Gets | Rule |
|---|---|---|
| 0 | Martin | byte 1 bit 6. It is house 37 when the first random number is below 0xAA, else a random one |
| 1 | the snorkel | byte 2 bit 6. Never house 37 |
| 2 | the headlamp | byte 2 bit 4. Only houses 0 to 37 (address below 0x6724) |
| 3 | the tyres | byte 2 bit 5 |
| 4 | the periscope | byte 2 bit 7 |
| 5 | the turbo kit | byte 1 bit 5 |
| 6 to 11 | somebody's mother | byte 1 bit 7 |

When house 1 or 2 breaks its rule, only that one is drawn again.

## The main loop

A **round** is: all 20 vehicles move one cell, all are drawn, then 2 **ticks**. After the round come the ends of the game.

A tick:

1. If the wait counter is not 0, it goes down by 1, the bike is drawn, and the traffic is tested. If a door is noted and fire is down, the player goes in.
2. If it is 0: read the keys and move (below). If a door is noted and fire is down, go in. Test the traffic. The wait counter gets the value of `slow`.
3. The dial, the fuel, the clock. The note of the door is cleared.

`slow` is 0 at full speed and 10 at rest.

- A direction key: `slow` goes down by 1, to 0 at least, and the bike goes on in the direction of the keys.
- No direction key: at 10 nothing moves. Below 10 it goes up by 1, and the bike goes on in the last direction.
- When more than one is down, the first of left, up, right, down counts.

### To move

The bike has a direction, a bit for "between two directions", and the picture that shows. For a direction key:

- The bike faces that way: the two cells before it are tested, the first and then the second. When one stops it, that is the end of the move. Else the bike moves one cell.
- It faces that way, but is between two: its picture snaps to that direction.
- Else it turns by an eighth, by the shorter way. For the opposite direction, right to left, left to right and so on turns forwards through the pictures: +0x20. An odd eighth sets the bit, an even one sets the direction.

Turns by key: to the left from right +, from down +, from up -. To up from left +, from down +, from right -. To the right from up +, from left +, from down -. To down from right +, from up +, from left -.

The bike moves on the screen until it is in the middle, then the window scrolls:

| Way | The window scrolls when | but not at |
|---|---|---|
| left | screen column <= 8 | wx = 0 |
| right | screen column > 8 | wx = 0x6E |
| up | screen row < 8 | wy = 0 |
| down | screen row >= 9 | wy = 0x6E |

The screen column is x - wx + 1 and the row is y - wy + 1. At the edges of the map the bike moves on the screen.

### The cells before the bike

| Code | What happens | Goes on? |
|---|---|---|
| 0x00, 0x45 | the bike gets its normal look | yes |
| door | the door is noted | yes |
| packet, first cell | a short sound; the packet goes and a new one is put somewhere; score +2; normal look. The message shows only while the player is in the dark without the headlamp | yes |
| oil, first cell | with the tyres, or when `slow` is not 0: normal look. Else: message, two turns on the spot, second message, sleep -1, normal look. The oil stays | yes |
| water | without the snorkel: the shock (below) and stop. With the snorkel and without the periscope: stop. With both: the look under water | see left |
| petrol, first cell | it goes; message; the tank fills with a click for each step | yes |
| 0xCB | with the headlamp nothing. Else, the first time since the player was outside: two messages | yes |
| 0xCC | with the headlamp nothing. Else, when the player was in the dark: a message | yes |
| other cells of packets, oil, petrol | nothing | yes |
| all else | | no |

Normal look: white, alone, or with a passenger when Martin is there. Under water: colour 0x28, black on cyan. Each time the picture snaps to the direction.

**The shock**: a sound (DE 0x105, HL 0x10), the colours of the window inverted, the sound again, the colours back, sleep -1.

**Traffic**: when a cell of a vehicle is a cell of the bike, the shock, once in a tick.

### The traffic

20 vehicles at 0x758C: x, y, flags. Flags bits 7 and 6 are the direction: 00 left, 11 up, 10 right, 01 down. Bits 5 and 4 are the kind, 0 to 2, and bits 2 to 0 the colour. A vehicle is 3x2 cells going left or right, and 2x2 up or down.

In each round a vehicle tests the two cells before it. A cell is free when it is 0 or above 0xBD. At 0x45, a random number of 0x80 or more is free. When both are free, it moves one cell. Else it draws a random number `r` and tries to turn:

| Going | first when | second when | else |
|---|---|---|---|
| left | A: up | B: right | down |
| right | A: down | B: left | up |
| down | A: right | B: up | left |
| up | A: left | B: down | right |

A is: (r - 0x55) & 0x80 is 0. B is: (r - 0xAA) & 0x80 is not 0.

- To left, from up or down: the cell (x - 1, y) must be free, and x goes down by 1. From right it only turns.
- To right: (x + 3, y) and (x + 3, y + 1) must be free.
- To down: from right or down x goes up by 1.
- To up: from right or up x goes up by 1.

These tests use the same rule for 0x45, and so can draw more random numbers.

### Fuel

At each tick with `slow` below 10, (10 - slow) / 2 is added to a byte. When it overflows, the bar goes down one step.

The bar is at character row 24 - b and at a line of it that c gives. A step down draws line 8 - c of the new c, and a step up line 7 - c. In one direction c changes by 1 for each step: down from 8 to 1 and then row b - 1, up from 0 to 7 and then row b + 1. When the direction changes, c changes by 1 the other way, because the same line is drawn again. Full is b = 4, c = 4 after a step up, and the game ends at b = 2, c = 3. So the tank has 19 lines.

The test for a full tank does not look at the direction. So two lines below the top, after a step down, the original takes the tank for full.

### The clock

Every 5 ticks the minute hand moves by 1 of 60, and every 12 of these the hour hand moves by 1 of 60. The first step moves both. The game starts at 8:00 and ends when the hour hand is at 40 and the minute hand at 0, 12 hours later.

At each full hour: petrol is put at its three places again, and sleep goes up by 5, to 50 at most.

The end of a hand is an entry of the table at 0xDBE6: 15 pairs for a quarter of the circle, with the signs of the quarter. The hour hand is 3/4 of it, rounded.

### A house

Fire with a door noted:

1. `slow` = 10, and the dial shows it. Facing left, the bike shows as parked (0x76C8). Facing right it first makes one more move to the right, and then shows as parked (0x76E8). Facing up or down, the picture comes from 0xDD4E, which is code: a fault.
2. The man goes through the door: 5 pictures, on the two rows above the bike.
3. The window shows the room. Colin is at column 14, row 16 from the bottom. The carpet, 12x12 cells from (4, 4), gets the colour of the house, and then the things of the house are drawn.
4. For each thing found, in the order headlamp, tyres, snorkel, periscope, turbo kit, Martin, mother: a wait, its first message, a wait, its second message, a wait, the message goes, its score is added, its picture is drawn. It is taken from the house. The mother stays in her house, and makes the clock go on by 600 ticks.
5. When nothing new was found, a message says so.
6. The tune of the house. The window shows the town again. The bike faces left when its direction is left, else right, whatever its direction is.
7. Score +3, but only when the bike faces left.

A record at 0xFB9C has 57 bytes: score (bit 7: the mask is for byte 2 of the house, else byte 1), the mask, two texts of 24, and a picture as in the table of the furniture. The scores are 10 for the five things, 100 for Martin, 0 for the mother.

Found things, as bits: 0 headlamp, 1 tyres, 2 snorkel, 3 periscope, 4 turbo kit, 5 Martin, 6 mother. The turbo kit changes nothing but the panel. The bit of the mother goes off when the clock goes on, so she can be met again.

### The ends

Tested after each round, in this order:

1. Martin is there and the bike is at (0x69, 0x1B): won. Score +50, the text at 0xE422, the long tune.
2. Sleep is 0: the text at 0xE336.
3. The clock is at 8:00: the text at 0xE306.
4. The fuel is at b = 2, c = 3: the text at 0xE366.

Then two messages with waits, the tune, the window is cleared, the tank fills, and a new game starts with no question about the controls. The high score stays.

## Messages

A text of 24 characters is put on the row under the text line, where its colour hides it. It then moves up 8 lines, one at a time, with a wait of 0x28 x 256 loops for each. Moving again with no new text clears the line.

## Random numbers

16 bits at 0x5B00, for the places and houses: `s = (75 * (s + 1)) mod 65537 - 1`. The low byte is used. A house is drawn again until the byte is below 50.

A place: high byte `(r >> 2) + 0x98`, or 0x99 when that is 0x98, then a second number for the low byte. When the cell there is not 0, both are drawn again. When the next cell is not 0, the place is one to the left. When the cell below is not 0, the place is one row up. Then all 4 cells must be 0, or it starts again.

8 bits at 0xF2B7, for the traffic: `r = (254 * (r + 1)) mod 257 - 1`.

## Controls

| Choice | Left, right, up, down, fire |
|---|---|
| 1 | N, M, A, Z, SPACE |
| 2 | Kempston, port 0x1F |
| 3 | 6, 7, 9, 8, 0 |
| 4 | Fuller, port 0x7F, 0 is on: bits 2, 3, 0, 1, 7 |
| 5 | 5, 8, 7, 6, SPACE |

## Time

Nothing but its own work slows the original. A tick at rest takes about 105000 T-states, a tick with a scroll to the side about 300000, up or down about 400000. The traffic adds 110000 to 180000 in each round. `src/rules/cost.h` has the parts.

Waits, in T-states: the long wait of a message (0xF12C) 520000, the wait in a house (0xFDC9) 8.4 million, a step of a message 170000, a step at a door 1 million.

## Sound

Only the ROM's beeper routine, with interrupts off. It gives DE + 1 periods of 2 x (4 x HL + 118) T-states.

| When | DE, HL |
|---|---|
| the bike is drawn | 1, 1 |
| the shock, twice | 0x105, 0x10 |
| a packet | 0x10, 0x96 |
| a click of the tank | 0x0A, 0x4B |

A tune is a list of DE and HL, with a pause of 40000 T-states after each note and a longer one at the end: 0xFE2F start, 5 notes; 0xFE43 lost, 14; 0xFE7B won, 28; 0xFEEB house, 19.
