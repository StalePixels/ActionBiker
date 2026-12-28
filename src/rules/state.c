/* The state of the game, in main memory, so that every bank and every test can
 * read it. The values are those that the original has after loading. */
#include "rules.h"

uint16_t seed, score, high, cost;
uint8_t chance, sleep, found;
uint8_t bike_x, bike_y, win_x, win_y;
uint8_t facing, bike_pic, bike_set, diving, arriving;
uint8_t slow = 10, waiting = 10, last_keys = 0x40, door, outside = 0xFF;
uint8_t fuel = FUEL_FULL, fuel_up = 1, fuel_part;
uint8_t minute, hour, ticks_left, minutes_left;
vehicle_t vehicles[VEHICLES];
uint8_t houses[150];
uint8_t controls;
