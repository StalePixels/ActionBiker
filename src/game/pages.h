/* The game's 8K pages and 16K banks. src/spooge.h has those of the start-up, and
 * gfx/pictures.json gives out the original's data and the finished pictures:
 *
 * 48 to 53  region `game`: the original's memory from 0x5B00
 * 62        regions `panel` and `advert`, only while they load
 * 64 to 79  group `game`: tiles, sprites, people, things
 * 80 to 85  group `advert`, then group `panel`
 *
 * What is in neither list is free. */
#ifndef PAGES_H
#define PAGES_H

#define PAGE_MAP        24      /* 24, 25: the town, at 0x4000 to 0x7FFF during the game */
#define BANK_RULES      16      /* pages 32, 33 */
#define BANK_VIEW       17      /* pages 34, 35 */
#define PAGE_L2_A       18      /* 18 to 23: Layer 2 */
#define PAGE_L2_B       54      /* 54 to 59: the second buffer */
#define PAGE_TEXT       47      /* the text line, and the ROM's characters */
#define PAGE_RING       86      /* 86 to 93: the pixels of the town, 256 x 256 */
/* The room, 256 pixels wide and 144 high, is in the pages of room_pages[]:
 * 26, 27, 44, 45 and 46. */

/* In PAGE_TEXT. */
#define TEXT_ROWS       0x0000  /* 16 rows of 256 pixels */
#define TEXT_FONT       0x1000  /* 1K: characters 0 to 127, those of 32 and up are used */

/* The two places where other pages come in: 8K each, at 0x0000 and 0x2000. The
 * program needs no ROM during the game. */
#define WIN_TO          0x0000
#define WIN_FROM        0x2000

/* The original's data, from the region `game`. */
#define ORIG_FIRST      0x5B00

#endif
