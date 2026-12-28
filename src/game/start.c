/* Main memory: from the end of the start-up to the start of the game. */
#include <stdint.h>
#include <string.h>
#include <arch/zxn.h>
#include <arch/zxn/esxdos.h>
#include <errno.h>
#include <z80.h>

#include "irq/irq.h"
#include "layer2/layer2.h"
#include "mem/mem.h"
#include "rules/rules.h"
#include "game/machine.h"
#include "game/pages.h"
#include "spooge.h"

/* Waits for some frames, or for a key. */
static void hold(uint8_t n)
{
    for (; n; --n) {
        if (~z80_inp(0x00FE) & 0x1F)
            return;
        sp_frame_wait(1);
    }
}

/* Copies a full picture, in 6 pages, to Layer 2. */
static void whole(uint8_t page)
{
    uint8_t n;

    for (n = 0; n != 6; ++n) {
        ZXN_WRITE_MMU6(page + n);
        ZXN_WRITE_MMU7(PAGE_L2_A + n);
        memcpy(AT(0xE000), AT(0xC000), 0x2000);
    }
    ZXN_WRITE_MMU6(0);
    ZXN_WRITE_MMU7(1);
}

/* Bytes of the original to main memory. */
static void orig_copy(void *to, uint16_t offset, uint8_t n)
{
    uint8_t *p = to;

    do
        *p++ = sp_peek(offset++, DATA_GAME);
    while (--n);
}

/* The characters are those of a 48K Spectrum. NextZXOS has that ROM on drive C.
 * Without it they are those of the BASIC in the Next. */
static void font_load(void)
{
    uint8_t h;
    uint16_t n = 0;

    errno = 0;
    h = esx_f_open("C:/machines/next/48.rom", ESX_MODE_R | ESX_MODE_OPEN_EXIST);
    if (!errno) {
        esx_f_seek(h, 0x3D00, ESX_SEEK_SET);
        n = esx_f_read(h, notes, 0x300);
        esx_f_close(h);
    }
    if (n != 0x300) {
        ZXN_NEXTREG(REG_SPECTRUM_128K_MAPPING, 0x03);
        memcpy(notes, AT(0x3D00), 0x300);
    }
    ZXN_WRITE_MMU7(PAGE_TEXT);
    memcpy(AT(0xE000 + TEXT_FONT + 0x100), notes, 0x300);
    ZXN_WRITE_MMU7(1);
}

#define LOAD_FRAMES 150

void game_load(void)
{
    uint8_t n;
    pic_t pic;

    /* The tape has an advertisement and a title, which show while it loads. */
    hold(LOAD_FRAMES);
    load_group(GROUP_ADVERT);
    sp_l2_256_clear(0);
    load_palette(SET_ADVERT, RPC_SELECT_LAYER_2_PALETTE_0);
    whole(80);
    load_group(GROUP_GAME);
    hold(LOAD_FRAMES);
    load_group(GROUP_PANEL);
    sp_l2_256_clear(0);
    load_palette(SET_COMMON, RPC_SELECT_LAYER_2_PALETTE_0);
    load_palette(SET_SPRITES, RPC_SELECT_SPRITES_PALETTE_0);
    font_load();
    orig_copy(houses, DAT_HOUSES, sizeof houses);
    orig_copy(vehicles, DAT_MOVERS, sizeof vehicles);

    /* where the tiles are */
    for (n = 0; n != TILES; ++n) {
        pic_get(!n ? PIC_SMALL_A : n == 21 ? PIC_SMALL_B : PIC_BIG_HOUSE_YELLOW + n - 1, &pic);
        tile_page[n] = pic.page;
        tile_at[n] = pic.off;
    }

    /* the last use of the system variables: a number that differs from start to
     * start, the high bytes of FRAMES in the original */
    seed = *(uint16_t *)AT(0x5C78);

    /* no more file calls: the town takes the place of the system variables */
    ZXN_WRITE_MMU2(PAGE_MAP);
    ZXN_WRITE_MMU3(PAGE_MAP + 1);
    for (n = 0; n != 2; ++n) {
        /* the map starts inside a page of the region, and is in 3 of them */
        ZXN_WRITE_MMU6(DAT_PAGE(DATA_GAME, DAT_MAP) + n);
        ZXN_WRITE_MMU7(DAT_PAGE(DATA_GAME, DAT_MAP) + n + 1);
        memcpy(AT(0x4000 + ((uint16_t)n << 13)), AT(0xC000 + DAT_OFS(DAT_MAP)), 0x2000);
    }
    ZXN_WRITE_MMU6(0);
    ZXN_WRITE_MMU7(1);

    view(V_START, 0);
    machine_on();
}
