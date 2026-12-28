/* The bike and the traffic, on hardware sprites with 4-bit patterns.
 *
 * All patterns are in pattern memory from the start. The colour of a vehicle is
 * its group of 16 palette entries. */
#include <stdint.h>
#include <arch/zxn.h>
#include <z80.h>

#include "sprite/sprite.h"
#include "rules/rules.h"
#include "view/view.h"

/* Patterns. */
#define PAT_BIKE 0              /* 3 sets of 8, then 2 parked, then the fault */
#define PAT_CARS 27             /* for each kind: left 2, down, right 2, up */
#define PATS_CAR 6

static slide_t bike_at_x, bike_at_y, car_x[VEHICLES], car_y[VEHICLES];

static uint8_t pattern[128];

/* A character of a picture to a quarter of the pattern: 0, 1 above, 2, 3 below. */
static void quarter(uint8_t where, const uint8_t *from)
{
    uint8_t *to = pattern + (where & 1 ? 4 : 0) + (where & 2 ? 64 : 0);
    uint8_t r, c;

    for (r = 8; r; --r, to += 4)
        for (c = 4; c; --c, from += 2)
            *to++ = (uint8_t)(from[0] << 4) | (from[1] & 0x0F);
}

/* The low 4 bits of the transparent index: no other pixel of a sprite has them. */
#define CLEAR (PIC_TRANSPARENT & 0x0F)

static void pattern_clear(void)
{
    uint8_t n;

    for (n = 0; n != 128; ++n)
        pattern[n] = CLEAR << 4 | CLEAR;
}

/* The pattern from 4 characters of a picture. 0xFF: none. */
static void cut(uint8_t n, uint16_t pic_no, uint8_t a, uint8_t b, uint8_t c, uint8_t d)
{
    static uint8_t which[4];
    pic_t pic;
    uint8_t k;

    which[0] = a;
    which[1] = b;
    which[2] = c;
    which[3] = d;
    pic_get(pic_no, &pic);
    ZXN_WRITE_MMU1(pic.page);
    pattern_clear();
    for (k = 0; k != 4; ++k)
        if (which[k] != 0xFF)
            quarter(k, AT(WIN_FROM + pic.off + ((uint16_t)which[k] << 6)));
    sp_spr_4bpp_pattern_upload(n, 1, pattern);
}

/* The original shows a piece of its code as a picture. */
static void fault(void)
{
    uint8_t cell, r, c, bits, *to;

    pattern_clear();
    for (cell = 0; cell != 4; ++cell)
        for (r = 0; r != 8; ++r) {
            bits = orig_byte(ORIG_FIRST + DAT_GLITCH + (cell << 3) + r);
            to = pattern + (cell & 2 ? 64 : 0) + (r << 3) + (cell & 1 ? 4 : 0);
            for (c = 0; c != 8; ++c, bits <<= 1)
                if (bits & 0x80)
                    to[c >> 1] = c & 1 ? (to[c >> 1] & 0xF0) | SPRITE_WHITE
                        : (to[c >> 1] & 0x0F) | SPRITE_WHITE << 4;
        }
    sp_spr_4bpp_pattern_upload(PAT_BIKE + 26, 1, pattern);
}

void sprites_start(void)
{
    static const uint16_t sets[3] = { PIC_BIKE_SOLO_LEFT, PIC_BIKE_TWO_LEFT, PIC_BIKE_DIVE_LEFT };
    uint8_t set, n, p = PAT_BIKE;
    uint16_t pic;

    for (set = 0; set != 3; ++set)
        for (n = 0; n != 8; ++n)
            cut(p++, sets[set] + n, 0, 1, 2, 3);
    cut(p++, PIC_BIKE_PARK_LEFT, 0, 1, 2, 3);
    cut(p++, PIC_BIKE_PARK_RIGHT, 0, 1, 2, 3);
    fault();
    p = PAT_CARS;
    pic = PIC_MOVERS_CAR_LEFT;
    for (n = 0; n != 6; ++n) {
        cut(p++, pic, 0, 1, 3, 4);
        cut(p++, pic, 2, 0xFF, 5, 0xFF);
        ++pic;
        cut(p++, pic++, 1, 2, 4, 5);
    }
    sp_spr_hide_all(0, 0);
    sp_spr_clip_set(WIN_X, (uint8_t)(WIN_X + WIN_SIZE - 1), WIN_Y, (uint8_t)(WIN_Y + WIN_SIZE - 1));
    sp_spr_layers_set(RSLS_SPRITES_VISIBLE | RSLS_LAYER_PRIORITY_SLU | 0x40);
}

/* --- where they are --------------------------------------------------------*/

void sprites_bike(uint8_t n)
{
    slide_to(&bike_at_x, bike_x, n);
    slide_to(&bike_at_y, bike_y, n);
}

void sprites_traffic(void)
{
    static uint8_t last;
    uint8_t n, k = frame_no - last + 1;
    const vehicle_t *v = vehicles;

    last = frame_no;
    if (k > 20)
        k = 20;
    for (n = 0; n != VEHICLES; ++n, ++v) {
        slide_to(&car_x[n], v->x, k);
        slide_to(&car_y[n], v->y, k);
    }
}

void sprites_place(void)
{
    uint8_t n;

    slide_set(&bike_at_x, bike_x);
    slide_set(&bike_at_y, bike_y);
    for (n = 0; n != VEHICLES; ++n) {
        slide_set(&car_x[n], vehicles[n].x);
        slide_set(&car_y[n], vehicles[n].y);
    }
}

/* --- the list --------------------------------------------------------------*/

#define LIST 48                 /* the bike, 20 vehicles of two sprites, and some */
static uint8_t list[LIST * 5], *list_at;
static uint8_t listed, listed_was;

/* x and y from the corner of the window. */
static void put(int16_t x, int16_t y, uint8_t pat, uint8_t group)
{
    uint8_t *p = list_at;

    if (x <= -16 || x >= WIN_SIZE || y <= -16 || y >= WIN_SIZE)
        return;
    *p++ = (uint8_t)x + WIN_X + 32;
    *p++ = (uint8_t)y + WIN_Y + 32;
    *p++ = group << 4;
    *p++ = 0xC0 | pat >> 1;
    *p++ = pat & 1 ? 0xC0 : 0x80;
    list_at = p;
    ++listed;
}

void sprites_make(void)
{
    static const uint8_t way_pat[4] = { 0, 2, 3, 5 };   /* left, down, right, up */
    const vehicle_t *v = vehicles;
    uint8_t n, pat, way;
    int16_t x, y, cx = cam_x.at >> 4, cy = cam_y.at >> 4;

    slide(&bike_at_x);
    slide(&bike_at_y);
    for (n = 0; n != VEHICLES; ++n) {
        slide(&car_x[n]);
        slide(&car_y[n]);
    }
    listed = 0;
    list_at = list;
    if (window == SHOW_TOWN) {
        pat = bike_pic >= PIC_PARK_LEFT ? PAT_BIKE + 16 + bike_pic
            : PAT_BIKE + (bike_set << 3) + bike_pic;
        if (arriving)
            put(64, 64, pat, SPRITE_GROUP_BIKE);
        else
            put((bike_at_x.at - cam_x.at) >> 4, (bike_at_y.at - cam_y.at) >> 4, pat,
                bike_pic < PIC_PARK_LEFT && diving ? SPRITE_GROUP_DIVE : SPRITE_GROUP_BIKE);
        for (n = 0; n != VEHICLES; ++n, ++v) {
            x = (car_x[n].at >> 4) - cx;
            y = (car_y[n].at >> 4) - cy;
            way = v->flags >> 6;
            pat = PAT_CARS + PATS_CAR * (v->flags >> 4 & 3) + way_pat[way];
            put(x, y, pat, v->flags & 7);
            if (!(way & 1))
                put(x + 16, y, pat + 1, v->flags & 7);
        }
    }
}

void sprites_show(void)
{
    uint8_t n = listed;
    const uint8_t *p = list;

    IO_SPRITE_SLOT = 0;
    for (; n; --n) {
        IO_SPRITE_ATTRIBUTE = *p++;
        IO_SPRITE_ATTRIBUTE = *p++;
        IO_SPRITE_ATTRIBUTE = *p++;
        IO_SPRITE_ATTRIBUTE = *p++;
        IO_SPRITE_ATTRIBUTE = *p++;
    }
    for (n = listed; n < listed_was; ++n) {
        IO_SPRITE_ATTRIBUTE = 0;
        IO_SPRITE_ATTRIBUTE = 0;
        IO_SPRITE_ATTRIBUTE = 0;
        IO_SPRITE_ATTRIBUTE = 0x40;
        IO_SPRITE_ATTRIBUTE = 0;
    }
    listed_was = listed;
}
