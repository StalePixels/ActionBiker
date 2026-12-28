/* One round of the original's main loop, and what it needs. */
#include "rules.h"

/* --- random numbers --------------------------------------------------------*/

uint8_t random16(void)
{
    /* 75 * (seed + 1) mod 65537 - 1; seed + 1 wraps, and the sum stays in 16 bits */
    uint16_t s = seed + 1, d = s;
    uint8_t n;

    for (n = 0x4A; n; --n) {
        uint16_t t = d + s;
        d = t < s ? t - 1 : t;
    }
    seed = d - 1;
    return (uint8_t)seed;
}

static uint8_t random8(void)
{
    uint16_t t = 254 * (uint16_t)chance + 254;
    uint8_t lo = (uint8_t)t, hi = (uint8_t)(t >> 8);

    chance = lo - hi;
    if (lo >= hi)
        --chance;
    return chance;
}

/* --- cells -----------------------------------------------------------------*/

static uint8_t *cell(uint8_t x, uint8_t y)
{
    return MAP + ((uint16_t)y << 7 | x);
}

/* What a cell shows. `dark` is the x for the test of the dark area: a cell that
 * scrolls in takes the one to its right, a fault of the original. */
static uint16_t cell_look(uint8_t x, uint8_t y, uint8_t dark)
{
    uint8_t *p = cell(x, y), *q;
    uint8_t c = *p, d, e, tile;

    if (!(found & FOUND_LAMP) && y > 0x50 && dark <= 0x29) {
        COST(SMALL, LOOK_DARK);
        return LOOK_DARK;
    }
    if (!c)
        return 0;
    if (c >= 0xCD) {                    /* a door: road, as all of its picture is */
        COST(SMALL, c - 0x1F);
        return 0;
    }
    if (c >= 0x20) {
        COST(SMALL, c - 0x1F);
        return c - 0x1F;
    }
    d = 0;
    for (q = p - MAP_W; *q == c; q -= MAP_W)
        ++d;
    e = 0;
    for (q = p - 1; *q == c; --q)
        ++e;
    COST(BIG, 1);
    COST(BIG_TILE, c);
    COST(BIG_ROW, d);
    COST(BIG_COLUMN, e);
    d = 6 * d + e;
    tile = c;
    /* two cells of the map show a part of the next tile */
    while (d >= 36) {
        d -= 36;
        ++tile;
    }
    return (uint16_t)tile << 8 | d;
}

static void cell_draw(uint8_t x, uint8_t y)
{
    show_cell(x, y, cell_look(x, y, x));
}

/* --- the town --------------------------------------------------------------*/

static uint8_t *random_house(void)
{
    uint8_t n;

    do
        n = random16();
    while (n >= 50);
    return houses + 3 * n;
}

static uint8_t *list[12];

static uint8_t *new_house(void)
{
    uint8_t *h;
    uint8_t i;

again:
    h = random_house();
    for (i = 0; i != 12; ++i)
        if (list[i] == h)
            goto again;
    return h;
}

static uint8_t four_free(uint8_t *p)
{
    return !p[0] && !p[1] && !p[MAP_W + 1] && !p[MAP_W];
}

static uint8_t *random_place(void)
{
    uint8_t *p;
    uint8_t hi;

    for (;;) {
        do {
            hi = random16() >> 2;
            if (!hi)
                hi = 1;
            /* the map is at 0x9858 in the original, so the high byte is 0x98 more */
            p = MAP + ((uint16_t)hi << 8) + random16() - 0x58;
        } while (*p);
        if (p[1])
            --p;
        if (p[MAP_W])
            p -= MAP_W;
        if (four_free(p))
            return p;
    }
}

static void put4(uint8_t *p, uint8_t code)
{
    p[0] = code;
    p[1] = code + 1;
    p[MAP_W] = code + 2;
    p[MAP_W + 1] = code + 3;
}

static void clear4(uint8_t *p)
{
    p[0] = p[1] = p[MAP_W] = p[MAP_W + 1] = 0;
}

#define PACKET 0xBE
#define OIL 0xC2
#define PETROL 0xC6

void put_petrol(void)
{
    put4(MAP + (0xBE6F - 0x9858), PETROL);
    put4(MAP + (0xA247 - 0x9858), PETROL);
    put4(MAP + (0xB23F - 0x9858), PETROL);
}

static void scatter(uint8_t code, uint8_t n)
{
    uint8_t *p = MAP;
    uint16_t left;

    for (left = 128 * 128; left; --left, ++p)
        if (*p == code)
            clear4(p);
    do
        put4(random_place(), code);
    while (--n);
}

void new_town(void)
{
    uint8_t *h = houses;
    uint8_t i;

    for (i = 50; i; --i) {
        h[1] &= 0x1F;
        h[2] &= 0x0F;
        h += 3;
    }
    for (i = 0; i != 12; ++i)
        list[i] = 0;
    i = 0;
    if (random16() < 0xAA)
        list[i++] = houses + 3 * 37;
    for (; i != 12; ++i)
        list[i] = new_house();
    list[0][1] |= 0x40;
    while (list[1] == houses + 3 * 37)
        list[1] = new_house();
    list[1][2] |= 0x40;
    while (list[2] >= houses + 3 * 38)
        list[2] = new_house();
    list[2][2] |= 0x10;
    list[3][2] |= 0x20;
    list[4][2] |= 0x80;
    list[5][1] |= 0x20;
    for (i = 6; i != 12; ++i)
        list[i][1] |= 0x80;
    scatter(PACKET, 30);
    scatter(OIL, 20);
}

/* --- the window ------------------------------------------------------------*/

/* A column or a row of 18 cells that has come in. */
static void show_column(uint8_t x)
{
    uint8_t n, y = win_y;

    for (n = 18; n; --n, ++y)
        show_cell(x, y, cell_look(x, y, x + 1));
}

static void show_row(uint8_t y)
{
    uint8_t n, x = win_x;

    for (n = 18; n; --n, ++x)
        show_cell(x, y, cell_look(x, y, x + 1));
}

#define SCREEN_COL ((uint8_t)(bike_x - win_x + 1))
#define SCREEN_ROW ((uint8_t)(bike_y - win_y + 1))

/* What drawing the bike does besides the picture. */
void bike_draw(void)
{
    COST(LOOK, 1);
    beep(1, 1);
}
#define look bike_draw

/* Moves the window one cell the way that the bike faces. */
static void scroll(void)
{
    switch (facing & WAY) {
    case UP:
        if (!win_y)
            return;
        --win_y;
        COST(SCROLL_UP, 1);
        show_row(win_y);
        break;
    case DOWN:
        if (win_y == 0x6E)
            return;
        ++win_y;
        COST(SCROLL_DOWN, 1);
        show_row(win_y + 17);
        break;
    case RIGHT:
        if (win_x == 0x6E)
            return;
        ++win_x;
        COST(SCROLL_RIGHT, 1);
        show_column(win_x + 17);
        break;
    default:
        if (!win_x)
            return;
        --win_x;
        COST(SCROLL_LEFT, 1);
        show_column(win_x);
    }
    COST(SCROLL_ROW, win_y);
    /* the bike is drawn again as the rows under it move, and at the end */
    bike_draw();
    bike_draw();
}

/* --- the bike --------------------------------------------------------------*/

/* The picture of the direction, alone, with Martin, or under water. */
static void look_set(uint8_t set)
{
    bike_set = set;
    diving = set == DIVE;
    switch (facing & WAY) {
    case LEFT: bike_pic = 0; break;
    case UP: bike_pic = 2; break;
    case RIGHT: bike_pic = 4; break;
    default: bike_pic = 6;
    }
}

void look_normal(void)
{
    look_set(found & FOUND_MARTIN ? TWO : SOLO);
}

/* The direction that the picture has now. */
static void turned(void)
{
    static const uint8_t ways[4] = { LEFT, UP, RIGHT, DOWN };

    if (bike_pic & 1)
        facing |= BETWEEN;
    else
        facing = (facing & 0x1F) | ways[bike_pic >> 1];
}

static void turn_on(void)
{
    bike_pic = bike_pic == 7 ? 0 : bike_pic + 1;
    turned();
    COST(TURN, 1);
    look();
}

static void turn_back(void)
{
    bike_pic = bike_pic ? bike_pic - 1 : 7;
    turned();
    COST(TURN, 1);
    look();
}

static void sleep_less(void)
{
    if (sleep) {
        --sleep;
        COST(DIGITS, 1);
    }
}

static void shock(void)
{
    beep(0x105, 0x10);
    invert(1);
    COST(INVERT, 1);
    beep(0x105, 0x10);
    invert(0);
    COST(INVERT, 1);
    sleep_less();
}

void score_add(uint8_t n)
{
    score += n;
    if (score >= high)
        high = score;
    COST(DIGITS, 1);
}

void say(uint16_t address)
{
    text_set(address);
    text_move();
}

#define pause_long() rest(508)          /* 0xF12C */

/* The bike comes to a cell. 1: it cannot go on. */
static uint8_t blocked(uint8_t *p)
{
    uint8_t c = *p, n;

    switch (c) {
    case 0x00:
    case 0x45:
        look_normal();
        return 0;
    case PACKET:
        beep(0x10, 0x96);
        clear4(p);
        if (!outside) {
            say(0xEF08);
            pause_long();
            pause_long();
            pause_long();
            text_move();
        }
        put4(random_place(), PACKET);
        score_add(2);
        look_normal();
        return 0;
    case OIL:
        if (!(found & FOUND_TYRES) && !slow) {
            say(0xEF6C);
            for (n = 16; n; --n) {
                turn_on();
                rest(115);
            }
            text_move();
            say(0xEF84);
            if (sleep) {
                sleep_less();
                pause_long();
                pause_long();
                pause_long();
            }
            text_move();
        }
        look_normal();
        return 0;
    case 0x41:
        if (!(found & FOUND_SNORKEL)) {
            shock();
            return 1;
        }
        if (!(found & FOUND_PERISCOPE))
            return 1;
        look_set(DIVE);
        return 0;
    case PETROL:
        clear4(p);
        say(0xEFBE);
        while (fuel_fill()) {
            beep(0x0A, 0x4B);
            spend();
        }
        pause_long();
        pause_long();
        pause_long();
        text_move();
        return 0;
    case 0xCB:
        if (!(found & FOUND_LAMP) && outside) {
            outside = 0;
            say(0xF040);
            pause_long();
            pause_long();
            pause_long();
            text_move();
            say(0xF058);
            pause_long();
            pause_long();
            text_move();
        }
        return 0;
    case 0xCC:
        if (!(found & FOUND_LAMP) && outside != 0xFF) {
            outside = 0xFF;
            say(0xF09A);
            pause_long();
            text_move();
        }
        return 0;
    }
    if (c >= 0xCD) {
        door = c;
        return 0;
    }
    /* the other cells of a packet, of oil and of petrol */
    return c < 0xBE || c == 0xCA;
}

/* The two cells before the bike. */
static uint8_t stopped(uint8_t x, uint8_t y, uint8_t next)
{
    uint8_t *p = cell(x, y);

    COST(TEST_ROW, y);
    return blocked(p) || blocked(p + next);
}

static void try_left(void)
{
    if ((facing & (WAY | BETWEEN)) == LEFT) {
        if (stopped(bike_x - 1, bike_y, MAP_W))
            return;
        COST(TRAIL, 1);
        COST(TRAIL_ROW, bike_y);
        if (!win_x || SCREEN_COL > 8)
            look();
        else
            scroll();
        --bike_x;
        cell_draw(bike_x + 2, bike_y);
        cell_draw(bike_x + 2, bike_y + 1);
        moved_bike();
        return;
    }
    switch (facing & WAY) {
    case LEFT: bike_pic = 0; facing &= ~BETWEEN; look(); break;
    case UP: turn_back(); break;
    default: turn_on();
    }
}

static void try_right(void)
{
    if ((facing & (WAY | BETWEEN)) == RIGHT) {
        if (stopped(bike_x + 2, bike_y, MAP_W))
            return;
        COST(TRAIL, 1);
        COST(TRAIL_ROW, bike_y);
        if (win_x == 0x6E || SCREEN_COL <= 8)
            look();
        else
            scroll();
        ++bike_x;
        cell_draw(bike_x - 1, bike_y);
        cell_draw(bike_x - 1, bike_y + 1);
        moved_bike();
        return;
    }
    switch (facing & WAY) {
    case RIGHT: bike_pic = 4; facing &= ~BETWEEN; look(); break;
    case DOWN: turn_back(); break;
    default: turn_on();
    }
}

void step_right(void)
{
    try_right();
}

static void try_up(void)
{
    if ((facing & (WAY | BETWEEN)) == UP) {
        if (stopped(bike_x, bike_y - 1, 1))
            return;
        COST(TRAIL, 1);
        COST(TRAIL_ROW, bike_y);
        if (!win_y || SCREEN_ROW >= 8)
            look();
        else
            scroll();
        --bike_y;
        cell_draw(bike_x, bike_y + 2);
        cell_draw(bike_x + 1, bike_y + 2);
        moved_bike();
        return;
    }
    switch (facing & WAY) {
    case UP: bike_pic = 2; facing &= ~BETWEEN; break;
    case RIGHT: turn_back(); break;
    default: turn_on();
    }
}

static void try_down(void)
{
    if ((facing & (WAY | BETWEEN)) == DOWN) {
        if (stopped(bike_x, bike_y + 2, 1))
            return;
        COST(TRAIL, 1);
        COST(TRAIL_ROW, bike_y);
        if (win_y == 0x6E || SCREEN_ROW < 9)
            look();
        else
            scroll();
        ++bike_y;
        cell_draw(bike_x, bike_y - 1);
        cell_draw(bike_x + 1, bike_y - 1);
        moved_bike();
        return;
    }
    switch (facing & WAY) {
    case DOWN: bike_pic = 6; facing &= ~BETWEEN; look(); break;
    case LEFT: turn_back(); break;
    default: turn_on();
    }
}

static void drive(void)
{
    uint8_t k = keys() & 0x0F;

    COST(ACT, 1);
    if (k) {
        if (slow)
            --slow;
        last_keys = k;
    } else {
        if (slow == 10) {
            look();
            return;
        }
        ++slow;
        k = last_keys;
    }
    if (k & KEY_LEFT)
        try_left();
    else if (k & KEY_UP)
        try_up();
    else if (k & KEY_RIGHT)
        try_right();
    else if (k & KEY_DOWN)
        try_down();
}

/* --- the traffic -----------------------------------------------------------*/

/* 1: the vehicle cannot go on this cell. */
static uint8_t closed(uint8_t c)
{
    if (!c)
        return 0;
    if (c == 0x45)
        return !(random8() & 0x80);
    return c <= 0xBD;
}

static uint8_t closed2(uint8_t x, uint8_t y, uint8_t next)
{
    uint8_t *p = cell(x, y);

    COST(CAR_ROW, y);
    return closed(p[0]) || closed(p[next]);
}

static void to_left(vehicle_t *v)
{
    if ((v->flags & WAY) != RIGHT) {
        COST(CAR_ROW, v->y);
        if (closed(*cell(v->x - 1, v->y)))
            return;
        --v->x;
    }
    v->flags &= 0x3F;
}

static void to_right(vehicle_t *v)
{
    if (closed2(v->x + 3, v->y, MAP_W))
        return;
    v->flags = (v->flags & 0x3F) | RIGHT;
}

static void to_down(vehicle_t *v)
{
    uint8_t w = v->flags & WAY;

    if (w != LEFT && w != UP)
        ++v->x;
    v->flags = (v->flags & 0x3F) | DOWN;
}

static void to_up(vehicle_t *v)
{
    uint8_t w = v->flags & WAY;

    if (w != LEFT && w != DOWN)
        ++v->x;
    v->flags |= UP;
}

static uint8_t inside(uint8_t x, uint8_t y)
{
    return (uint8_t)(x - win_x) < 18 && (uint8_t)(y - win_y) < 18;
}

static void repair(uint8_t x, uint8_t y)
{
    if (inside(x, y)) {
        COST(REPAIR, 1);
        COST(TRAIL_ROW, y);
        cell_draw(x, y);
    }
}

/* The work of a round is spread over its time, so that no picture is late. */
static void part(uint8_t n)
{
    if (n & 3)
        return;
    COST(ROUND_PART, 1);
    spend();
}

static void traffic(void)
{
    vehicle_t *v = vehicles;
    uint8_t n, w, a, b, r, in;

    for (n = VEHICLES; n; --n, ++v) {
        part(n);
        w = v->flags & WAY;
        switch (w) {
        case UP: r = closed2(v->x, v->y - 1, 1); break;
        case LEFT: r = closed2(v->x - 1, v->y, MAP_W); break;
        case RIGHT: r = closed2(v->x + 3, v->y, MAP_W); break;
        default: r = closed2(v->x, v->y + 2, 1);
        }
        if (!r) {
            switch (w) {
            case UP: --v->y; break;
            case LEFT: --v->x; break;
            case RIGHT: ++v->x; break;
            default: ++v->y;
            }
            continue;
        }
        COST(CAR_TURN, 1);
        if (w == LEFT) {
            repair(v->x + 2, v->y);
            repair(v->x + 2, v->y + 1);
        } else if (w == RIGHT) {
            repair(v->x, v->y);
            repair(v->x, v->y + 1);
        }
        r = random8();
        a = !((uint8_t)(r - 0x55) & 0x80);
        b = (uint8_t)(r - 0xAA) & 0x80;
        switch (w) {
        case LEFT:
            if (a) to_up(v); else if (b) to_right(v); else to_down(v);
            break;
        case RIGHT:
            if (a) to_down(v); else if (b) to_left(v); else to_up(v);
            break;
        case DOWN:
            if (a) to_right(v); else if (b) to_up(v); else to_left(v);
            break;
        default:
            if (a) to_left(v); else if (b) to_down(v); else to_right(v);
        }
    }
    moved_vehicles();
    /* the drawing: the cells that a vehicle leaves show the town again */
    v = vehicles;
    for (n = VEHICLES; n; --n, ++v) {
        part(n);
        w = v->flags & WAY;
        in = 0;
        r = w == LEFT || w == RIGHT ? 3 : 2;
        for (a = 0; a != r; ++a) {
            if (inside(v->x + a, v->y))
                ++in;
            if (inside(v->x + a, v->y + 1))
                ++in;
        }
        COST(CAR_CELL, in);
        switch (w) {
        case LEFT:
            repair(v->x + 3, v->y);
            repair(v->x + 3, v->y + 1);
            break;
        case RIGHT:
            repair(v->x - 1, v->y + 1);
            repair(v->x - 1, v->y);
            break;
        case UP:
            repair(v->x, v->y + 2);
            repair(v->x + 1, v->y + 2);
            break;
        default:
            repair(v->x, v->y - 1);
            repair(v->x + 1, v->y - 1);
        }
    }
}

static void crash_test(void)
{
    vehicle_t *v = vehicles;
    uint8_t n, w, d;

    COST(CRASH_TEST, 1);
    for (n = VEHICLES; n; --n, ++v) {
        w = v->flags & 0x40 ? 2 : 3;
        COST(CRASH_WIDE, w - 2);
        d = v->y - bike_y + 1;
        if (d > 2)
            continue;
        d = bike_x + 1 - v->x;          /* 0 to w: they touch */
        if (d > w)
            continue;
        shock();
        return;
    }
}

/* --- the panel -------------------------------------------------------------*/

/* A step up. The original also takes the tank for full two lines below the top,
 * when the last step was down. */
uint8_t fuel_fill(void)
{
    if (fuel == FUEL_FULL || (fuel == FUEL_FULL - 2 && !fuel_up))
        return 0;
    ++fuel;
    fuel_up = 1;
    COST(FUEL, 1);
    return 1;
}

static void fuel_less(void)
{
    if (fuel)
        --fuel;
    fuel_up = 0;
    COST(FUEL, 1);
}

void clock_tick(void)
{
    if (--ticks_left)
        return;
    ticks_left = 5;
    COST(CLOCK, 1);
    if (!--minutes_left) {
        minutes_left = 12;
        COST(CLOCK_HOUR, 1);
        if (++hour == 60)
            hour = 0;
    }
    if (++minute == 60) {
        minute = 0;
        put_petrol();
        sleep += 5;
        if (sleep > 50)
            sleep = 50;
        COST(DIGITS, 1);
    }
}

static void fire_test(void)
{
    if (door && (keys() & KEY_FIRE))
        house();
}

void tick(void)
{
    uint8_t part;

    COST(TICK, 1);
    if (!waiting) {
        drive();
        fire_test();
        crash_test();
        waiting = slow;
    } else {
        --waiting;
        look();
        crash_test();
        fire_test();
    }
    COST(DIAL, slow);
    if (slow != 10) {
        part = (uint8_t)(10 - slow) >> 1;
        fuel_part += part;
        if (fuel_part < part)
            fuel_less();
    }
    clock_tick();
    door = 0;
    spend();
}

void round_run(void)
{
    traffic();
    spend();
    tick();
    tick();
}

/* --- a new game ------------------------------------------------------------*/

void new_bike(void)
{
    uint8_t n;

    bike_x = 0x3B;
    bike_y = 0x64;
    win_x = 0x33;
    win_y = 0x6F;
    facing = UP;
    bike_pic = 2;
    bike_set = SOLO;
    arriving = 1;
    for (n = 19; n; --n) {
        scroll();
        moved_bike();
        spend();
    }
    arriving = 0;
}
