/* The game from its menu to its ends, and the visit to a house. */
#include "rules.h"

#define pause_house() rest(8320)        /* 0xFDC9 and 0xE411 */

static void tune(uint16_t notes, uint8_t n)
{
    do {
        beep(orig_word(notes), orig_word(notes + 2));
        rest(39);
        notes += 4;
    } while (--n);
    rest(831);
}

/* --- a house ---------------------------------------------------------------*/

#define THINGS 0xFB9C                   /* 7 records of 57 bytes */
#define RECORD 57

void house(void)
{
    uint8_t *h = houses + 3 * (door - 0xCD);
    uint8_t bits, had, n, v, mask;
    uint16_t t;

    slow = 10;
    COST(DIAL, 10);
    switch (facing & WAY) {
    case LEFT:
        bike_pic = PIC_PARK_LEFT;
        break;
    case RIGHT:
        step_right();
        bike_pic = PIC_PARK_RIGHT;
        break;
    default:
        /* a fault of the original: it takes its own code for the picture */
        bike_pic = PIC_FAULT;
    }
    bike_draw();
    for (n = 0; n != 5; ++n) {
        door_step(n);
        if (n != 4)
            rest(1006);
    }
    room_open(h);
    rest(336);

    bits = h[2] >> 4 | ((h[1] >> 4 << 3) & 0x78 & ~0x08);
    t = THINGS;
    for (n = 0, mask = 1; n != 7; ++n, mask <<= 1, t += RECORD) {
        if (!(bits & mask))
            continue;
        v = (uint8_t)orig_word(t);
        had = orig_word(t + 1);
        if (v & 0x80)
            h[2] &= ~had;
        else
            h[1] &= ~had;
        pause_house();
        say(t + 2);
        pause_house();
        say(t + 26);
        pause_house();
        if (h[1] & 0x80) {
            /* tea with somebody's mother */
            uint16_t i;
            for (i = 600; i; --i) {
                clock_tick();
                COST(TEA, 1);
                spend();
            }
            found &= ~FOUND_MUM;
        }
        text_move();
        score_add(v & 0x7F);
        room_picture(t + 50);
    }
    had = found;
    found |= bits;
    if (found == had) {
        say(0xF8A6);
        pause_house();
        text_move();
    }
    tune(0xFEEB, 19);
    rest(577);
    room_close();
    /* only a visit that started to the left has a score */
    if (facing) {
        bike_pic = 4;
        return;
    }
    bike_pic = 0;
    score_add(3);
}

/* --- the ends --------------------------------------------------------------*/

static void end(uint16_t text, uint16_t notes, uint8_t n)
{
    say(text);
    pause_house();
    say(text + 24);
    pause_house();
    text_move();
    pause_house();
    tune(notes, n);
    window_clear();
    while (fuel_fill())
        spend();
    outside = 0xFF;
    pause_house();
}

static void new_game(void)
{
    new_town();
    put_petrol();
    minute = 0;
    hour = 40;
    ticks_left = minutes_left = 1;
    sleep = 50;
    score = 0;
    found = 0;
    panel_new();
    new_bike();
    /* the original runs on into its first round here, with no test for an end */
    round_run();
    tune(0xFE2F, 5);
}

static void play(void)
{
    new_game();
    for (;;) {
        round_run();
        if ((found & FOUND_MARTIN) && bike_x == 0x69 && bike_y == 0x1B) {
            score_add(50);
            end(0xE422, 0xFE7B, 28);
            return;
        }
        if (!sleep) {
            end(0xE336, 0xFE43, 14);
            return;
        }
        if (hour == 40 && !minute) {
            end(0xE306, 0xFE43, 14);
            return;
        }
        if (!fuel) {
            end(0xE366, 0xFE43, 14);
            return;
        }
    }
}

void *game_run(void)
{
    controls = menu();
    for (;;)
        play();
}
