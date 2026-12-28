/* Palette indexes. Written by tools/art/palette.py. */
#ifndef RAMPS_H
#define RAMPS_H

#define WORLD_LAST         127
#define RAMP_TEXT          228
#define RAMP_DIGIT         236
#define RAMP_MENU          244
#define RAMP_FUEL          160
#define RAMP_CARPET        252
#define CARPETS            4
#define COLOUR_NEEDLE      152
#define COLOUR_HOUR        153
#define COLOUR_MINUTE      154
#define COLOUR_TEXT_BACK   177
#define SPRITE_GROUP_BIKE  0
#define SPRITE_GROUP_DIVE  7
#define SPRITE_WHITE       6
#define BORDER             0x01                /* blue, as the original has it */

/* For each colour of the original. It is in one C file only. */
#ifdef CARPET_COLOURS
static const uint16_t carpet_colours[8][CARPETS] = {
    { 0x0124, 0x0049, 0x016D, 0x0000 },
    { 0x0105, 0x000A, 0x012E, 0x0001 },
    { 0x0060, 0x0084, 0x01A8, 0x0040 },
    { 0x0161, 0x0086, 0x01AA, 0x0041 },
    { 0x000C, 0x0130, 0x0055, 0x0008 },
    { 0x0109, 0x002E, 0x0152, 0x0005 },
    { 0x008C, 0x01B0, 0x00D5, 0x0068 },
    { 0x0092, 0x01B6, 0x00DB, 0x016D },
};
#endif

#endif
