/* The clock, the keys, and the sound of the rules.
 *
 * The rules add up the time of the original in `cost`. spend() lets that time
 * go by: for each frame that is over, it makes a picture and waits for the
 * interrupt. When the program is late, it leaves out pictures and not time. */
#include <stdint.h>
#include <arch/zxn.h>
#include <intrinsic.h>
#include <z80.h>

#include "irq/irq.h"
#include "mem/mem.h"
#include "rules/rules.h"
#include "game/machine.h"
#include "game/pages.h"
#include "spooge.h"

/* A frame in units of 8 T-states of 3.5 MHz: the lines of the Next's own video
 * timing at 3.5 MHz. */
#define FRAME_50 8863           /* 311 lines of 228 T-states */
#define FRAME_60 7524           /* 264 lines of 228 T-states */

volatile uint8_t frames;
uint8_t sixty, frame_no;
uint16_t shown, missed;

static uint16_t frame_time, clock;
uint8_t seen;

/* --- the interrupts --------------------------------------------------------*/

/* 32-byte aligned, inside this. */
static uint8_t vectors[63];
void frame_isr(void);
void note_isr(void);

void machine_on(void)
{
    uint8_t *v = (uint8_t *)(((uint16_t)vectors + 31) & 0xFFE0);

    sp_irq_im2_on(v, 0);
    intrinsic_di();
    *(uint16_t *)(v + 22) = (uint16_t)frame_isr;
    *(uint16_t *)(v + 6) = (uint16_t)note_isr;  /* CTC channel 0 */
    ZXN_NEXTREG(REG_INTERRUPT_ENABLE_1, 0x01);
    sixty = sp_video_is_60hz();
    frame_time = sixty ? FRAME_60 : FRAME_50;
    intrinsic_ei();
    seen = frames;
}

/* --- time ------------------------------------------------------------------*/

static void frame_over(void)
{
    ++frame_no;
    ++seen;
    if ((int8_t)(frames - seen) >= 0) {
        /* late: this frame has begun already */
        ++missed;
        if ((uint8_t)(frames - seen) > 12)
            seen = frames;
        return;
    }
    view(V_MAKE, 0);
    /* the interrupt can have come while the picture was made */
    while ((int8_t)(frames - seen) < 0)
        ;
    view(V_SHOW, 0);
    ++shown;
}

static uint16_t after_sound;    /* the time since the last sound ended, without what is in cost */
static uint16_t cost_then;      /* cost at the end of the last sound */

void spend(void)
{
    uint16_t c = cost, to, part = c - cost_then;

    after_sound = after_sound + part < part ? 0xFFFF : after_sound + part;
    cost_then = 0;
    cost = 0;
    for (;;) {
        to = frame_time - clock;
        if (c < to)
            break;
        c -= to;
        clock = 0;
        frame_over();
    }
    clock += c;
}

void rest(uint16_t n)
{
    spend();
    while (n > 256) {
        cost = 0x8000;
        spend();
        n -= 256;
    }
    cost = n << 7;
    spend();
}

/* --- sound -----------------------------------------------------------------*/

/* A note in the ring: wait `ticks`, then the speaker changes, `edges` times. A
 * tick is 2 T-states of 3.5 MHz, 16 of 28 MHz. */

extern volatile uint8_t note_in, note_out, note_busy;
void note_start(void);          /* sound.asm */

static void note(uint16_t ticks, uint16_t edges)
{
    uint8_t *p = notes + note_in;

    p[0] = (uint8_t)ticks;
    p[256] = (uint8_t)(ticks >> 8);
    p[512] = (uint8_t)edges;
    p[768] = (uint8_t)(edges >> 8);
    ++note_in;
}

/* The time from the end of the last sound to this one. After a silence it is
 * the time from the start of this frame. */
static uint16_t pause(void)
{
    uint16_t t = cost - cost_then;

    if (note_busy)
        t = t + after_sound < t ? 0xFFFF : t + after_sound;
    else
        t = cost + clock;
    after_sound = 0;
    return t > 16000 ? 64000 : t << 2;
}

void beep(uint16_t de, uint16_t hl)
{
    uint16_t half = 2 * hl + 59, edges = 2 * de + 2;
    uint32_t t;

    /* leave room in `cost` */
    if (cost > 0x8000)
        spend();
    note(pause() + half, 1);
    note(half, edges - 1);
    t = (uint32_t)edges * half >> 2;
    while (t > 0x4000) {
        cost += 0x4000;
        t -= 0x4000;
        cost_then = cost;
        if (!note_busy)
            note_start();
        spend();
    }
    cost += (uint16_t)t;
    cost_then = cost;
    if (!note_busy)
        note_start();
}

/* --- keys ------------------------------------------------------------------*/

#define row(high) ((uint8_t)~z80_inp((uint16_t)(high) << 8 | 0xFE))

/* Left, right, up, down, fire: a half row and its bit. */
static const uint8_t key_sets[3][10] = {
    { 0x7F, 0x08, 0x7F, 0x04, 0xFD, 0x01, 0xFE, 0x02, 0x7F, 0x01 },     /* 1 */
    { 0xEF, 0x10, 0xEF, 0x08, 0xEF, 0x02, 0xEF, 0x04, 0xEF, 0x01 },     /* 3 */
    { 0xF7, 0x10, 0xEF, 0x04, 0xEF, 0x08, 0xEF, 0x10, 0x7F, 0x01 },     /* 5 */
};

uint8_t keys(void)
{
    const uint8_t *k;
    uint8_t v, bit, out = 0;

    if (!(controls & 1)) {
        /* 2, and 4: the Next has no port of a Fuller box, and reads its joystick */
        v = z80_inp(0x001F);
        if (v & 0x02)
            out |= KEY_LEFT;
        if (v & 0x01)
            out |= KEY_RIGHT;
        if (v & 0x08)
            out |= KEY_UP;
        if (v & 0x04)
            out |= KEY_DOWN;
        if (v & 0x10)
            out |= KEY_FIRE;
        return out;
    }
    k = key_sets[controls >> 1];
    for (bit = 1; bit != 0x20; bit <<= 1, k += 2)
        if (row(k[0]) & k[1])
            out |= bit;
    return out;
}

uint8_t menu(void)
{
    uint8_t v, n;

    view(V_MENU, 0);
    for (;;) {
        v = row(0xF7) & 0x1F;
        for (n = 1; v; ++n, v >>= 1)
            if (v & 1)
                return n;
        rest(68);
        ++seed;                         /* the original's counts while the tape loads */
    }
}

/* --- the original's bytes --------------------------------------------------*/

uint8_t orig_byte(uint16_t address)
{
    address -= ORIG_FIRST;
    ZXN_WRITE_MMU1(DAT_PAGE(DATA_GAME, address));
    return *AT(WIN_FROM + DAT_OFS(address));
}

uint16_t orig_word(uint16_t address)
{
    uint8_t lo = orig_byte(address);

    return (uint16_t)orig_byte(address + 1) << 8 | lo;
}

/* --- the bank of the drawing -----------------------------------------------*/

void view(uint8_t what, uint16_t n)
{
    static view_t v;

    v.what = what;
    v.n = n;
    sp_far16_ptr(view_entry, &v, SP_BANK16(BANK_VIEW));
}

void moved_bike(void)
{
    view(V_BIKE, 0);
}

void moved_vehicles(void)
{
    view(V_TRAFFIC, 0);
}

void invert(uint8_t on)
{
    view(V_INVERT, on);
}

void text_set(uint16_t address)
{
    view(V_TEXT, address);
}

void text_move(void)
{
    uint8_t n;

    for (n = 1; n != 9; ++n) {
        view(V_TEXT_UP, n);
        spend();
        cost = C_TEXT_STEP;
        spend();
    }
}

void door_step(uint8_t n)
{
    view(V_DOOR, n);
}

void room_open(uint8_t *h)
{
    view(V_ROOM, (uint16_t)h);
}

void room_picture(uint16_t record)
{
    view(V_RECORD, record);
}

void room_close(void)
{
    view(V_ROOM_CLOSE, 0);
}

void window_clear(void)
{
    view(V_CLEAR, 0);
}

void panel_new(void)
{
    view(V_PANEL, 0);
}
