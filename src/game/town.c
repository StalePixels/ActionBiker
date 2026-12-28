/* The cells of the town on the ring. Main memory, because the rules show cells
 * from their bank. */
#include <stdint.h>
#include <arch/zxn.h>

#include "game/machine.h"
#include "game/pages.h"
#include "rules/rules.h"

uint8_t tile_page[TILES];
uint16_t tile_at[TILES];

void ring_cell(uint8_t x, uint8_t y, const uint8_t *from)
{
    ZXN_WRITE_MMU0(PAGE_RING + (y >> 5));
    ring_copy(AT(WIN_TO + ((uint16_t)(y & 0x1F) << 8 | x)), from);
}

void show_cell(uint8_t x, uint8_t y, uint16_t look)
{
    uint8_t tile = look >> 8, n = (uint8_t)look;

    if (!tile && n & 0x80) {
        tile = 21;
        n &= 0x7F;
    }
    ZXN_WRITE_MMU1(tile_page[tile]);
    ring_cell(x << 3, y << 3, AT(WIN_FROM + tile_at[tile] + ((uint16_t)n << 6)));
}
