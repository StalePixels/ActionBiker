/* The rules on a PC. It reads the original's memory, a seed and a list of keys,
 * and writes the state at the start of each tick (rules.py compares it). */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "rules/rules.h"

uint8_t map_[16384 + 256];
static uint8_t mem[65536];
static uint8_t script[1 << 20];
static long script_n;
static long ticks;
uint32_t counts_[N_COUNT];
static uint32_t rest_time, sound_time;
static uint8_t start_key;

/* tick, variable, value: what the test changes in both programs */
static long pokes[256][3];
static int poke_n;
static uint8_t *vars[] = { &bike_x, &bike_y, &win_x, &win_y, &found, &sleep, &facing, &slow };

static uint16_t base_of[] = { 0x75C8, 0x5C09, 0x5B09 };

static void out(void)
{
    uint8_t r[512], *p = r;
    uint16_t pic = bike_pic < 8 ? base_of[bike_set] + 32 * bike_pic
        : bike_pic == PIC_PARK_LEFT ? 0x76C8 : bike_pic == PIC_PARK_RIGHT ? 0x76E8 : 0xDD4E;
    uint32_t sum = 0;
    int i;
#define P8(v) (*p++ = (uint8_t)(v))
#define P16(v) (P8(v), P8((v) >> 8))
    P16(seed); P16(score); P16(high); P16(pic); P16(base_of[bike_set]);
    P8(chance); P8(sleep); P8(found); P8(bike_x); P8(bike_y); P8(win_x); P8(win_y); P8(facing); P8(diving);
    P8(slow); P8(waiting); P8(outside); P8(fuel); P8(fuel_up); P8(fuel_part);
    P8(minute); P8(hour); P8(ticks_left); P8(minutes_left);
    for (i = 0; i != 16384; ++i)
        sum = sum * 31 + map_[i];
    P16(sum); P16(sum >> 16);
    memcpy(p, vehicles, 60); p += 60;
    memcpy(p, houses, 150); p += 150;
    fwrite(r, 1, p - r, stdout);
    counts_[N_COUNT - 1] += 0;
    fwrite(counts_, 4, N_COUNT, stdout);
    fwrite(&rest_time, 4, 1, stdout);
    fwrite(&sound_time, 4, 1, stdout);
    memset(counts_, 0, sizeof counts_);
    rest_time = sound_time = 0;
}

void count(int name, uint32_t n)
{
    if (name == N_TICK) {
        int i;
        if (ticks == script_n)
            exit(0);
        for (i = 0; i != poke_n; ++i)
            if (pokes[i][0] == ticks)
                *vars[pokes[i][1]] = pokes[i][2];
        out();
        ++ticks;
    }
    counts_[name] += n;
}

void spend(void) {}
void rest(uint16_t n) { rest_time += n; }
void beep(uint16_t de, uint16_t hl) { sound_time += (de + 1) * 2 * (118 + 4 * hl); }
uint8_t keys(void) { return script[ticks - 1]; }
void show_cell(uint8_t x, uint8_t y, uint16_t look) {}
void moved_bike(void) {}
void moved_vehicles(void) {}
void invert(uint8_t on) {}
void text_set(uint16_t a) {}
void text_move(void) { count(N_TEXT, 1); }
uint16_t orig_word(uint16_t a) { return mem[a] | mem[a + 1] << 8; }
void door_step(uint8_t n) {}
void room_open(uint8_t *h) {}
void room_picture(uint16_t r) {}
void room_close(void) {}
void window_clear(void) {}
uint8_t menu(void) { return 5; }
void panel_new(void) {}

int main(int argc, char **argv)
{
    FILE *f = fopen(argv[1], "rb");
    fread(mem, 1, 65536, f);
    fclose(f);
    f = fopen(argv[2], "rb");
    script_n = fread(script, 1, sizeof script, f);
    fclose(f);
    seed = atoi(argv[3]);
    for (; 4 + 3 * poke_n < argc; ++poke_n) {
        pokes[poke_n][0] = atol(argv[4 + 3 * poke_n]);
        pokes[poke_n][1] = atol(argv[5 + 3 * poke_n]);
        pokes[poke_n][2] = atol(argv[6 + 3 * poke_n]);
    }
    memcpy(map_, mem + 0x9858, 16384);
    memcpy(houses, mem + 0x66B2, 150);
    memcpy(vehicles, mem + 0x758C, 60);
    game_run();
    return 0;
}
