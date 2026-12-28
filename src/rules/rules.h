/* The rules of the game: the state, one round of the main loop, and what the
 * rules ask of the rest of the program. docs/map.md has where each rule is from.
 *
 * The rules change the state and never the screen. The same files compile on a
 * PC for test/rules. */
#ifndef RULES_H
#define RULES_H

#include <stdint.h>

/* --- the state, in main memory (state.c) -----------------------------------*/

#define MAP_W 128
#ifdef HOST
extern uint8_t map_[];
#define MAP map_
#else
#define MAP ((uint8_t *)0x4000)         /* pages 24 and 25 during the game */
#endif

#define WAY 0xC0                        /* of `facing` and of a vehicle's flags */
#define LEFT 0x00
#define UP 0xC0
#define RIGHT 0x80
#define DOWN 0x40
#define BETWEEN 0x20                    /* of `facing` */

#define KEY_LEFT 0x01
#define KEY_RIGHT 0x02
#define KEY_UP 0x04
#define KEY_DOWN 0x08
#define KEY_FIRE 0x10

#define FOUND_LAMP 0x01
#define FOUND_TYRES 0x02
#define FOUND_SNORKEL 0x04
#define FOUND_PERISCOPE 0x08
#define FOUND_TURBO 0x10
#define FOUND_MARTIN 0x20
#define FOUND_MUM 0x40

#define VEHICLES 20
typedef struct { uint8_t x, y, flags; } vehicle_t;

/* The bike's pictures: a set, and an eighth of a turn. */
enum { SOLO, TWO, DIVE };
#define PIC_PARK_LEFT 8                 /* in `bike_pic`, after the eighths */
#define PIC_PARK_RIGHT 9
#define PIC_FAULT 10                    /* the code that shows as a picture */

extern uint16_t seed, score, high;
extern uint8_t chance, sleep, found;
extern uint8_t bike_x, bike_y, win_x, win_y;
extern uint8_t facing, bike_pic, bike_set, diving;
extern uint8_t arriving;                /* the window comes to the bike, which stays in its middle */
extern uint8_t slow, waiting, last_keys, door, outside;
#define FUEL_FULL 19
extern uint8_t fuel, fuel_up, fuel_part;     /* lines of the can; the last step was up */
extern uint8_t minute, hour, ticks_left, minutes_left;
extern vehicle_t vehicles[VEHICLES];
extern uint8_t houses[150];
extern uint8_t controls;                /* 1 to 5 */

/* --- time ------------------------------------------------------------------*/

/* The original's time goes by in units of 8 T-states. COST(NAME, n) adds n times
 * the time C_NAME of cost.h; test/rules finds these times from the original. */
extern uint16_t cost;
#ifdef HOST
#include "cost_names.h"
void count(int name, uint32_t n);
#define COST(name, n) count(N_##name, n)
#else
#include "cost.h"
#define COST(name, n) (cost += C_##name * (uint16_t)(n))
#endif

/* --- what the rules ask for ------------------------------------------------*/

/* Lets the time in `cost` go by, with a picture for each frame. */
void spend(void);
/* Waits for n x 1024 T-states. */
void rest(uint16_t n);
/* The sound of the ROM's beeper with these DE and HL. Its time goes to `cost`. */
void beep(uint16_t de, uint16_t hl);
/* The keys that are down, KEY_*, by `controls`. */
uint8_t keys(void);

/* A cell of the town changes on the screen. `look`: the tile in the high byte,
 * 0 for the small ones and 1 to 20 for a big one, and its character. */
#define LOOK_DARK (0xCD - 0x1F)         /* the small tile of the dark area */
void show_cell(uint8_t x, uint8_t y, uint16_t look);
/* The bike or the window moved, or a vehicle: for the smooth picture. */
void moved_bike(void);
void moved_vehicles(void);
/* The colours of the window are inverted from now, or not. */
void invert(uint8_t on);

/* Puts a text of 24 characters under the line, at an address of the original. */
void text_set(uint16_t address);
/* Moves the line up, so that the text comes in, or goes. */
void text_move(void);

/* A 16-bit word of the original. */
uint16_t orig_word(uint16_t address);

/* The pictures of a house. */
void door_step(uint8_t n);              /* the man at the door, 0 to 4 */
void room_open(uint8_t *h);             /* the window shows the room of a house */
void room_picture(uint16_t record);     /* a picture by its record in the original */
void room_close(void);
void window_clear(void);
/* The controls: returns the choice, 1 to 5. */
uint8_t menu(void);
void panel_new(void);                   /* the panel with nothing found */

/* --- rules.c --------------------------------------------------------------*/

uint8_t random16(void);
void new_town(void);                    /* houses, packets, oil, petrol */
void put_petrol(void);
void new_bike(void);
void round_run(void);
void tick(void);
void look_normal(void);
uint8_t fuel_fill(void);                /* a step; 0 when it was full */
void clock_tick(void);
void step_right(void);                  /* for the way into a house */
void bike_draw(void);                   /* what drawing the bike costs, with its sound */

/* --- flow.c ----------------------------------------------------------------*/

void *game_run(void);
void house(void);                       /* fire was down at a door */
void say(uint16_t address);             /* a text comes in */
void score_add(uint8_t n);

#endif
