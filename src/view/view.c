/* The window, the buffers, and what the rules ask for. */
#include <stdint.h>
#include <arch/zxn.h>
#include <string.h>

#include "dma/dma.h"
#include "palette/palette.h"
#include "sprite/sprite.h"
#include "rules/rules.h"
#define CARPET_COLOURS
#include "view/view.h"

#define TITLE_FRAMES 150

slide_t cam_x, cam_y;
uint8_t hidden = 1, hidden_page = PAGE_L2_B, window;
const uint8_t room_pages[5] = { 26, 27, 44, 45, 46 };

/* --- places on their way ---------------------------------------------------*/

void slide_set(slide_t *s, uint8_t cell)
{
    s->at = s->to = (int16_t)cell << 7;
    s->step = 0;
}

static uint8_t slide_n, slide_step;     /* one cell in n frames */

void slide_to(slide_t *s, uint8_t cell, uint8_t n)
{
    int16_t d;

    s->to = (int16_t)cell << 7;
    d = s->to - s->at;
    s->step = 0;
    if (!d)
        return;
    if (d > 512 || d < -512) {
        s->at = s->to;
        return;
    }
    if (n != slide_n) {
        slide_n = n;
        slide_step = (uint8_t)(127 + n) / n;
    }
    /* most ways are one cell */
    if (d == 128)
        s->step = slide_step;
    else if (d == -128)
        s->step = -(int16_t)slide_step;
    else if (d > 0)
        s->step = (int16_t)((uint16_t)(d + n - 1) / n);
    else
        s->step = -(int16_t)((uint16_t)(n - 1 - d) / n);
}

void slide(slide_t *s)
{
    if (!s->step)
        return;
    s->at += s->step;
    if (s->step > 0 ? s->at >= s->to : s->at <= s->to) {
        s->at = s->to;
        s->step = 0;
    }
}

/* --- the window ------------------------------------------------------------*/

uint8_t *screen_row(uint8_t y)
{
    ZXN_WRITE_MMU0(hidden_page + (y >> 5));
    return AT(WIN_TO + ((uint16_t)(y & 0x1F) << 8));
}

static void window_copy(void)
{
    uint8_t to = WIN_Y, from = 0, left = WIN_SIZE, n, k;

    run_from_x = 0;
    if (window == SHOW_TOWN) {
        run_from_x = (uint8_t)(cam_x.at >> 4);
        from = (uint8_t)(cam_y.at >> 4);
    }
    k = (uint8_t)-run_from_x;           /* pixels to the end of the raster, 0 for 256 */
    if (!k || k >= WIN_SIZE) {
        run_first = WIN_SIZE;
        run_second = 0;
    } else {
        run_first = k;
        run_second = WIN_SIZE - k;
    }
    run_ready();
    do {
        run_to_y = to & 0x1F;
        run_from_y = from & 0x1F;
        ZXN_WRITE_MMU0(hidden_page + (to >> 5));
        ZXN_WRITE_MMU1(window == SHOW_TOWN ? PAGE_RING + (from >> 5) : room_pages[from >> 5]);
        n = 32 - (run_to_y > run_from_y ? run_to_y : run_from_y);
        if (n > left)
            n = left;
        run_rows = n;
        run_copy();
        to += n;
        from += n;
        left -= n;
    } while (left);
}

static void page_fill(uint8_t page, uint8_t v)
{
    ZXN_WRITE_MMU0(page);
    sp_dma_fill(AT(WIN_TO), 0x2000, v);
}

static void room_fill(void)
{
    uint8_t n;

    for (n = 0; n != 5; ++n)
        page_fill(room_pages[n], 0);
}

/* --- the room --------------------------------------------------------------*/

/* A picture of w x h characters, in the room at a column and a row. */
static void room_draw(uint16_t pic_no, uint8_t column, uint8_t row, uint8_t w, uint8_t h)
{
    pic_t pic;
    const uint8_t *from;
    uint8_t *to, *line;
    uint8_t c, r, x, y, v;

    pic_get(pic_no, &pic);
    ZXN_WRITE_MMU1(pic.page);
    from = AT(WIN_FROM + pic.off);
    for (r = 0; r != h; ++r) {
        y = (row + r) << 3;
        ZXN_WRITE_MMU0(room_pages[y >> 5]);
        to = AT(WIN_TO + ((uint16_t)(y & 0x1F) << 8 | (uint8_t)(column << 3)));
        for (c = 0; c != w; ++c, to += 8) {
            line = to;
            for (y = 8; y; --y, line += 256)
                for (x = 0; x != 8; ++x) {
                    v = *from++;
                    if (v != PIC_TRANSPARENT)
                        line[x] = v;
                }
        }
    }
}

/* The number of the picture whose bytes are at an address of the original. */
static uint16_t pic_find(uint16_t address)
{
    pic_t pic;
    uint16_t n = PIC_PEOPLE_MARTIN;

    address -= ORIG_FIRST;
    for (;; ++n) {
        pic_get(n, &pic);
        if (pic.src == address)
            return n;
    }
}

/* A record: column, row from the bottom, address, width, height, colour. The
 * places are those of the screen. */
static void record_draw(uint16_t record)
{
    uint8_t column = orig_byte(record), row = 24 - orig_byte(record + 1);
    uint16_t address = orig_word(record + 2);
    uint8_t w = orig_byte(record + 4), h = orig_byte(record + 5);

    if (column < 20)
        room_draw(pic_find(address), column - 1, row - 1, w, h);
    else
        icon_new(record, pic_find(address));
}

static void room_show(uint8_t *h)
{
    static const uint8_t from[4] = { 0, 8, 16, 20 };
    uint8_t bits, n, k, mask;
    uint16_t record = ORIG_FIRST + DAT_SHOW;

    /* 18 x 18 characters, 128 of them in a picture */
    for (n = 0; n != 18; ++n)
        for (k = 0; k != 18; ++k) {
            uint16_t i = (uint16_t)n * 18 + k;
            pic_t pic;
            pic_get(PIC_ROOM_A + (i >> 7), &pic);
            ZXN_WRITE_MMU1(pic.page);
            ZXN_WRITE_MMU0(room_pages[n >> 2]);
            ring_copy(AT(WIN_TO + ((uint16_t)(n & 3) << 11 | k << 3)), AT(WIN_FROM + pic.off + ((i & 0x7F) << 6)));
        }
    /* the carpet */
    for (n = 0; n != CARPETS; ++n)
        sp_pal_9bit_set(RPC_SELECT_LAYER_2_PALETTE_0, RAMP_CARPET + n, carpet_colours[h[2] & 7][n]);
    record_draw(ORIG_FIRST + DAT_COLIN);
    for (n = 0; n != 3; ++n) {
        bits = h[n];
        mask = n == 2 ? 0x10 : 0x01;
        for (k = from[n]; k != from[n + 1]; ++k, mask <<= 1, record += 7)
            if (bits & mask)
                record_draw(record);
    }
}

/* --- the start -------------------------------------------------------------*/

static void view_start(void)
{
    uint8_t n;
    static uint8_t colour[2];

    /* the second palette has the colours of the window inverted, for the shock */
    for (n = 0;; ++n) {
        sp_pal_9bit_save(RPC_SELECT_LAYER_2_PALETTE_0, n, colour, 1);
        if (n <= WORLD_LAST) {
            colour[0] = ~colour[0];
            colour[1] ^= 1;
            if (colour[0] == PIC_TRANSPARENT)   /* it would be a hole */
                colour[0] = 0xE2;
        }
        sp_pal_9bit_set(RPC_SELECT_LAYER_2_PALETTE_1, n, colour[1] << 8 | colour[0]);
        if (n == 255)
            break;
    }
    ZXN_NEXTREG(REG_PALETTE_CONTROL, 0x00);
    ZXN_NEXTREG(REG_FALLBACK_COLOR, BORDER);
    for (n = 0; n != 6; ++n) {
        page_fill(PAGE_L2_A + n, 0);
        page_fill(PAGE_L2_B + n, 0);
    }
    for (n = 0; n != 8; ++n)
        page_fill(PAGE_RING + n, 0);
    panel_start();
    sprites_start();
}

/* The title is in the window of the last screen of the tape. */
static void title_show(void)
{
    uint8_t y;

    for (y = 0; y != WIN_SIZE; ++y) {
        ZXN_WRITE_MMU0(room_pages[y >> 5]);
        ZXN_WRITE_MMU1(80 + ((uint8_t)(y + WIN_Y) >> 5));
        memcpy(AT(WIN_TO + ((uint16_t)(y & 0x1F) << 8)),
               AT(WIN_FROM + ((uint16_t)((y + WIN_Y) & 0x1F) << 8 | WIN_X)), WIN_SIZE);
    }
}

static void menu_show(void)
{
    static const uint8_t lengths[6] = { 15, 12, 12, 12, 10, 10 };
    uint8_t n, y = 24;
    uint16_t text = ORIG_FIRST + DAT_TEXTS_MENU;

    title_show();
    rest_pictures(TITLE_FRAMES);
    room_fill();
    for (n = 0; n != 6; ++n) {
        room_text(text, lengths[n], 24, y);
        text += lengths[n];
        y += n ? 16 : 24;
    }
}

/* --- a picture -------------------------------------------------------------*/

static uint8_t last_move, gap = 8;

static void bike_moved(void)
{
    uint8_t n = frame_no - last_move, most = 7 + 2 * slow;

    /* the time of a cell, from the last ones. Some more than that keeps the way
     * even: the place is then always a little behind. */
    last_move = frame_no;
    if (n > most)
        n = most;
    gap = (gap + n + 1) >> 1;
    n = gap + 1;
    slide_to(&cam_x, win_x, n);
    slide_to(&cam_y, win_y, n);
    sprites_bike(n);
}

static void make(void)
{
    slide(&cam_x);
    slide(&cam_y);
    window_copy();
    panel_make();
    sprites_make();
}

static void show(void)
{
    ZXN_NEXTREGA(REG_LAYER_2_RAM_PAGE, hidden_page >> 1);
    sprites_show();
    hidden ^= 1;
    hidden_page = hidden ? PAGE_L2_B : PAGE_L2_A;
}

void rest_pictures(uint8_t n)
{
    for (; n; --n) {
        uint8_t f = frames;
        make();
        while (frames == f)
            ;
        show();
    }
    seen = frames;
}

void *view_entry(void *v)
{
    uint16_t n = ((view_t *)v)->n;
    uint8_t k;

    switch (((view_t *)v)->what) {
    case V_START:
        view_start();
        break;
    case V_MAKE:
        make();
        break;
    case V_SHOW:
        show();
        break;
    case V_BIKE:
        bike_moved();
        break;
    case V_TRAFFIC:
        sprites_traffic();
        break;
    case V_INVERT:
        ZXN_NEXTREGA(REG_PALETTE_CONTROL, n ? 0x04 : 0x00);
        break;
    case V_TEXT:
        text_new(n);
        break;
    case V_TEXT_UP:
        text_up((uint8_t)n);
        break;
    case V_DOOR: {
        /* on the two rows above the bike */
        pic_t pic;
        pic_get(PIC_DOOR_STEP0 + n, &pic);
        for (k = 0; k != 4; ++k) {
            ZXN_WRITE_MMU1(pic.page);
            ring_cell((bike_x + (k & 1)) << 3, (uint8_t)(bike_y - 2 + (k >> 1)) << 3,
                      AT(WIN_FROM + pic.off + ((uint16_t)k << 6)));
        }
        break;
    }
    case V_ROOM:
        room_show((uint8_t *)n);
        window = SHOW_ROOM;
        break;
    case V_RECORD:
        record_draw(n);
        break;
    case V_ROOM_CLOSE:
        window = SHOW_TOWN;
        break;
    case V_CLEAR:
        room_fill();
        window = SHOW_NOTHING;
        break;
    case V_PANEL:
        room_fill();
        window = SHOW_NOTHING;
        rest_pictures(2);
        for (k = 0; k != 8; ++k)
            page_fill(PAGE_RING + k, 0);
        panel_begin();
        slide_set(&cam_x, 0x33);
        slide_set(&cam_y, 0x6F);
        sprites_place();
        window = SHOW_TOWN;
        break;
    case V_MENU:
        menu_show();
    }
    return 0;
}
