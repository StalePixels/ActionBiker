/* Bank view: the picture. It reads the state of the rules and changes none.
 *
 * Layer 2 has two buffers. Each frame one of them is hidden: the window is
 * copied to it from the ring or the room, and each part of the panel that has
 * changed since this buffer was drawn last is drawn again. */
#ifndef VIEW_H
#define VIEW_H

#include <stdint.h>
#include "game/machine.h"
#include "game/pages.h"
#include "view/ramps.h"
#include "spooge.h"

#define WIN_X 8                 /* the window on the screen, 144 x 144 */
#define WIN_Y 8
#define WIN_SIZE 144

/* --- view.c ----------------------------------------------------------------*/

/* A place on its way: 16 units a pixel. */
typedef struct { int16_t at, to, step; } slide_t;
void slide_set(slide_t *s, uint8_t cell);
void slide_to(slide_t *s, uint8_t cell, uint8_t n);     /* n: frames */
void slide(slide_t *s);

extern slide_t cam_x, cam_y;    /* the corner of the window */
extern uint8_t hidden;          /* the buffer to draw in, 0 or 1 */
extern uint8_t hidden_page;     /* its first page */

#define SHOW_NOTHING 0          /* what is in the window */
#define SHOW_TOWN 1
#define SHOW_ROOM 2
extern uint8_t window;
extern const uint8_t room_pages[5];

/* Shows n pictures, with no time of the original. */
void rest_pictures(uint8_t n);

/* Maps the row y of the hidden buffer in WIN_TO, and gives its address. */
uint8_t *screen_row(uint8_t y);

/* --- panel.c ---------------------------------------------------------------*/

void panel_start(void);
void panel_make(void);          /* the hidden buffer */
void panel_begin(void);         /* all of the panel, in both buffers */
void text_new(uint16_t address);
void text_up(uint8_t n);
void room_text(uint16_t address, uint8_t n, uint8_t x, uint8_t y);
void icon_new(uint16_t record, uint16_t pic_no); /* a thing on the motorbike */

/* --- sprites.c -------------------------------------------------------------*/

void sprites_start(void);
void sprites_bike(uint8_t n);   /* the bike moved; frames for the way */
void sprites_traffic(void);
void sprites_place(void);       /* all are where the state has them */
void sprites_make(void);
void sprites_show(void);

/* --- window.asm ------------------------------------------------------------*/

/* Prepares the DMA for run_copy. */
void run_ready(void) __preserves_regs(d,e,iyl,iyh);

/* rows rows of WIN_SIZE pixels, from a raster of 256 a row that joins at its
 * sides. The rows are in one page each way. */
extern uint8_t run_from_x, run_from_y, run_to_y, run_rows, run_first, run_second;
void run_copy(void) __preserves_regs(iyl,iyh);

#endif
