/* Main memory: the clock, the keys, the sound, the cells of the town, and the
 * way into the bank of the drawing. */
#ifndef MACHINE_H
#define MACHINE_H

#include <stdint.h>

/* An address as a pointer. sdcc knows a constant one as null, and warns. */
#define AT(address) ((uint8_t *)(uint16_t)(address))

/* --- start.c ---------------------------------------------------------------*/

/* From the end of the start-up to the start of the game. */
void game_load(void);

/* --- machine.c -------------------------------------------------------------*/

/* The interrupts. Slots 2 and 3 have the town by then. */
void machine_on(void);

extern volatile uint8_t frames;         /* counts in the interrupt */
extern uint8_t seen;                    /* the frames that the game has let go by. Set it
                                         * to `frames` after a wait of another kind. */
extern uint8_t frame_no;                /* counts the frames of the original's time */
extern uint8_t sixty;                   /* the video runs at 60 Hz */

/* What a test reads: pictures shown, and frames that had none. */
extern uint16_t shown, missed;

/* The ring of the notes: 256 low bytes of ticks, 256 high, then edges. Until the
 * sound starts it is free. */
extern uint8_t notes[1024];

uint8_t orig_byte(uint16_t address);

/* What the drawing does. n is its argument. */
enum {
    V_START,                            /* once */
    V_MAKE,                             /* the next picture, in the hidden buffer */
    V_SHOW,                             /* show it; the beam is above the window */
    V_BIKE, V_TRAFFIC,                  /* the rules moved them */
    V_INVERT,                           /* n: on or off */
    V_TEXT,                             /* n: the address of a text for the line below */
    V_TEXT_UP,                          /* n: lines, 1 to 8 */
    V_DOOR,                             /* n: the step */
    V_ROOM,                             /* n: the house, as an address */
    V_RECORD,                           /* n: the address of a picture's record */
    V_ROOM_CLOSE, V_CLEAR, V_PANEL, V_MENU
};
typedef struct { uint8_t what; uint16_t n; } view_t;
void view(uint8_t what, uint16_t n);
void *view_entry(void *v);              /* in bank view */

/* --- town.c ----------------------------------------------------------------*/

/* Where the pictures of the tiles are: 0 and 21 for the small ones, 1 to 20 for
 * the big ones. */
#define TILES 22
extern uint8_t tile_page[TILES];
extern uint16_t tile_at[TILES];

/* 8 rows of 8 pixels, to a raster of 256 pixels a row (ring.asm). */
void ring_copy(uint8_t *to, const uint8_t *from) __z88dk_callee __preserves_regs(iyl,iyh);

/* A character of 8 x 8 pixels, at `from` in WIN_FROM, to pixel (x, y) of the
 * ring. x and y are multiples of 8. */
void ring_cell(uint8_t x, uint8_t y, const uint8_t *from);

#endif
