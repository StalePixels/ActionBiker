/* The panel: digits, dial, clock, fuel, the things found, and the text line.
 *
 * `drawn` has what each buffer shows. A part that differs from the state is
 * taken from the picture of the panel again, and then drawn. */
#include <stdint.h>
#include <arch/zxn.h>
#include <string.h>

#include "dma/dma.h"
#include "rules/rules.h"
#include "view/view.h"

#define PANEL_PAGE 80           /* of group `panel` */

typedef struct {
    uint16_t score, high;
    uint8_t sleep, needle, minute, hour, fuel, icons, text;
} drawn_t;
static drawn_t drawn[2], *d;

static uint8_t on;              /* the panel shows */
static uint8_t needle;          /* 0 at rest to 100, even */

#define DIAL_BYTES 64
static uint8_t dial[DIAL_BYTES], clock_ends[30];

/* --- pieces ----------------------------------------------------------------*/

/* A part of the picture to the hidden buffer. */
static void piece(uint8_t x, uint8_t y, uint8_t w, uint8_t h)
{
    uint8_t *to;

    for (; h; --h, ++y) {
        to = screen_row(y) + x;
        ZXN_WRITE_MMU1(PANEL_PAGE + (y >> 5));
        sp_dma_copy(to + WIN_FROM, to, w);
    }
}

static void letter_rows(uint8_t *to, uint8_t rows, const uint8_t *from, uint8_t colour)
{
    uint8_t bits, *p;

    for (; rows; --rows, to += 256, ++colour) {
        p = to;
        for (bits = *from++; bits; bits <<= 1, ++p)
            if (bits & 0x80)
                *p = colour;
    }
}

#define FONT(c) AT(WIN_FROM + TEXT_FONT + ((uint16_t)(c) << 3))

/* A character on the hidden buffer. It can lie on two pages. */
static void letter(uint8_t x, uint8_t y, uint8_t c, uint8_t ramp)
{
    uint8_t n = 32 - (y & 0x1F);

    ZXN_WRITE_MMU1(PAGE_TEXT);
    if (n > 8)
        n = 8;
    letter_rows(screen_row(y) + x, n, FONT(c), ramp);
    if (n != 8)
        letter_rows(screen_row(y + n) + x, 8 - n, FONT(c) + n, ramp + n);
}

static void digits(uint8_t y, uint16_t v, uint8_t n)
{
    uint8_t x = 208 + (n << 3);

    piece(208, y, n << 3, 8);
    do {
        x -= 8;
        letter(x, y, '0' + (uint8_t)(v % 10), RAMP_DIGIT);
        v /= 10;
    } while (--n);
}

/* A line of the original's kind, from (x, y) to (x +- dx, y +- dy). */
static void line(uint8_t x, uint8_t y, uint8_t dx, uint8_t dy, uint8_t left, uint8_t down, uint8_t colour)
{
    uint8_t more = dx > dy ? dx : dy, less = dx > dy ? dy : dx, sum = more >> 1, n;

    screen_row(y)[x] = colour;
    for (n = more; n; --n) {
        sum += less;
        if (sum >= more) {
            sum -= more;
            x += left ? -1 : 1;
            y += down ? 1 : -1;
        } else if (dx > dy) {
            x += left ? -1 : 1;
        } else {
            y += down ? 1 : -1;
        }
        screen_row(y)[x] = colour;
    }
}

/* --- the parts -------------------------------------------------------------*/

static void needle_draw(void)
{
    uint8_t k = needle < 0x40 ? needle : 0x7E - needle;
    const uint8_t *end = dial + 0x3E - k;

    piece(170, 97, 68, 14);
    line(203, 110, end[0], end[1], needle < 0x40, 0, COLOUR_NEEDLE);
}

static void hand(uint8_t at, uint8_t colour, uint8_t is_short)
{
    uint8_t quarter = 0, dx, dy;
    const uint8_t *end;

    while (at >= 15) {
        at -= 15;
        ++quarter;
    }
    if (quarter & 1)
        at = 14 - at;
    end = clock_ends + 2 * at;
    dx = end[0];
    dy = end[1];
    if (is_short) {
        dx = (uint8_t)(3 * dx + 1) >> 2;
        dy = (uint8_t)(3 * dy + 1) >> 2;
    }
    line(19, 172, dx, dy, quarter > 1, quarter == 1 || quarter == 2, colour);
}

static void clock_draw(void)
{
    piece(12, 165, 15, 15);
    hand(hour, COLOUR_HOUR, 1);
    hand(minute, COLOUR_MINUTE, 0);
}

/* n: the lines that are empty. */
static void fuel_draw(uint8_t n)
{
    uint8_t *p;
    uint8_t x, y = 163;

    piece(228, 163, 18, 19);
    for (; n; --n, ++y) {
        p = screen_row(y) + 228;
        for (x = 18; x; --x, ++p)
            if (*p >= RAMP_FUEL && *p < RAMP_FUEL + 8)
                *p += 8;                /* the same tone of an empty can */
    }
}

/* --- the things on the motorbike -------------------------------------------*/

static uint8_t icons;                   /* those that show, as bits */
static uint16_t icon_record[8], icon_pic[8];

void icon_new(uint16_t record, uint16_t pic_no)
{
    uint8_t n;

    for (n = 0; icons >> n & 1; ++n)
        if (icon_record[n] == record)
            return;
    icon_record[n] = record;
    icon_pic[n] = pic_no;
    icons |= 1 << n;
}

static void icon_draw(uint8_t n)
{
    uint16_t record = icon_record[n];
    uint8_t x = orig_byte(record) << 3, y = (uint8_t)(24 - orig_byte(record + 1)) << 3;
    uint8_t w = orig_byte(record + 4), h = orig_byte(record + 5), c, r, i, v, *to;
    const uint8_t *from;
    pic_t pic;

    pic_get(icon_pic[n], &pic);
    ZXN_WRITE_MMU1(pic.page);
    from = AT(WIN_FROM + pic.off);
    for (; h; --h, y += 8)
        for (c = 0; c != w; ++c)
            for (r = 0; r != 8; ++r) {
                to = screen_row(y + r) + x + (c << 3);
                for (i = 8; i; --i, ++to) {
                    v = *from++;
                    if (v != PIC_TRANSPARENT)
                        *to = v;
                }
            }
}

/* --- the text line ---------------------------------------------------------*/

static uint8_t text_offset, text_change = 1;

static uint8_t *text_row(uint8_t y)
{
    ZXN_WRITE_MMU0(PAGE_TEXT);
    return AT(WIN_TO + TEXT_ROWS + ((uint16_t)y << 8));
}

void text_new(uint16_t address)
{
    static uint8_t text[24];
    uint8_t n;

    for (n = 0; n != 24; ++n)
        text[n] = orig_byte(address++);
    memset(text_row(8), COLOUR_TEXT_BACK, 0x800);
    ZXN_WRITE_MMU1(PAGE_TEXT);
    for (n = 0; n != 24; ++n)
        letter_rows(text_row(8) + (n << 3), 8, FONT(text[n]), RAMP_TEXT);
}

void text_up(uint8_t n)
{
    ++text_change;
    text_offset = n;
    if (n == 8) {
        memcpy(text_row(0), text_row(8), 0x800);
        memset(text_row(8), COLOUR_TEXT_BACK, 0x800);
        text_offset = 0;
    }
}

static void text_draw(void)
{
    uint8_t n, *to;

    ZXN_WRITE_MMU1(PAGE_TEXT);
    for (n = 0; n != 8; ++n) {
        to = screen_row(168 + n);
        sp_dma_copy(AT(WIN_FROM + TEXT_ROWS + ((uint16_t)(n + text_offset) << 8)), to + 32, 192);
    }
}

void room_text(uint16_t address, uint8_t n, uint8_t x, uint8_t y)
{
    uint8_t c;

    for (; n; --n, x += 8) {
        c = orig_byte(address++);
        ZXN_WRITE_MMU1(PAGE_TEXT);
        ZXN_WRITE_MMU0(room_pages[y >> 5]);
        letter_rows(AT(WIN_TO + ((uint16_t)(y & 0x1F) << 8 | x)), 8, FONT(c), RAMP_MENU);
    }
}

/* --- all of it -------------------------------------------------------------*/

void panel_start(void)
{
    uint8_t n;

    for (n = 0; n != DIAL_BYTES; ++n)
        dial[n] = orig_byte(ORIG_FIRST + DAT_DIAL + n);
    for (n = 0; n != sizeof clock_ends; ++n)
        clock_ends[n] = orig_byte(ORIG_FIRST + DAT_CLOCK + n);
    memset(text_row(0), COLOUR_TEXT_BACK, 0x1000);
}

void panel_begin(void)
{
    uint8_t n, y;

    icons = 0;
    for (n = 0; n != 2; ++n) {
        y = 0;
        do {
            if (y >= WIN_Y && y < WIN_Y + WIN_SIZE) {
                piece(0, y, WIN_X, 1);
                piece((uint8_t)(WIN_X + WIN_SIZE), y, (uint8_t)(256 - WIN_X - WIN_SIZE), 1);
            } else {
                piece(0, y, 128, 1);
                piece(128, y, 128, 1);
            }
        } while (++y != 192);
        drawn[n].score = drawn[n].high = 0xFFFF;
        drawn[n].sleep = drawn[n].needle = drawn[n].minute = drawn[n].fuel = 0xFF;
        drawn[n].text = text_change - 1;
        drawn[n].icons = 0;
        hidden ^= 1;
        hidden_page = hidden ? PAGE_L2_B : PAGE_L2_A;
    }
    on = 1;
}

void panel_make(void)
{
    uint8_t n;

    if (!on)
        return;
    d = &drawn[hidden];
    if (d->score != score) {
        d->score = score;
        digits(60, score, 4);
    }
    if (d->high != high) {
        d->high = high;
        digits(44, high, 4);
    }
    if (d->sleep != sleep) {
        d->sleep = sleep;
        digits(76, sleep, 2);
    }
    /* the needle goes to the new speed in some pictures */
    n = 100 - 10 * slow;
    if (needle < n)
        needle += 2;
    else if (needle > n)
        needle -= 2;
    if (d->needle != needle) {
        d->needle = needle;
        needle_draw();
    }
    if (d->minute != minute || d->hour != hour) {
        d->minute = minute;
        d->hour = hour;
        clock_draw();
    }
    n = FUEL_FULL - fuel;
    if (d->fuel != n) {
        d->fuel = n;
        fuel_draw(n);
    }
    if (d->text != text_change) {
        d->text = text_change;
        text_draw();
    }
    for (n = 0; d->icons != icons; ++n)
        if ((icons ^ d->icons) >> n & 1) {
            d->icons |= 1 << n;
            icon_draw(n);
        }
}
