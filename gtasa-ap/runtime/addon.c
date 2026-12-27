/* Grand Theft Auto: San Andreas (PS2, SLUS-20946 v1.03) Archipelago add-on.
 *
 * Loaded behind the game's own data through a program header the game ships empty. The game's memory manager is
 * told to begin 40 KB later. Everything here runs on the game's main thread.
 *
 * What the game has to do itself (weapons, cars, weather) is ordered from a script thread, see patching/world.py. */
#include "mailbox.h"

#define box ((volatile struct mailbox *)MAILBOX_ADDRESS)

__attribute__((section(".config"), used)) const volatile struct seed_config config = {
    {'G', 'T', 'A', 'S', 'A', 'A', 'P', 0}, 2, 1, {0}, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, {0}, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0};

/* ------------------------------------------------------------ the game */
#define game_process ((void (*)(void))0x00243370)
#define game_pad_read ((s32 (*)(s32 port, s32 slot, u8 *data))0x005325C8)
#define game_help ((void (*)(const char *text, u32 quick, u32 forever, u32 brief))0x002A9170)
#define game_pickup ((u32 (*)(struct pickup *, void *ped, void *car, s32 number))0x002D9D50)
#define game_subtitle ((void (*)(const char *text, u32 time, u32 flag, u32 brief))0x0018B8B0)
#define game_big_text ((void (*)(const char *text, u32 time, u32 kind))0x0018BCD0)
#define game_rand ((u32 (*)(void))0x00550248)
#define game_money_display ((void (*)(void))0x002AB300)    /* money, clock, health, weapon */
#define game_blip_colour ((u32 (*)(s32 colour, u32 bright))0x0026CD40)
#define game_marker ((void (*)(u8 *marker))0x002F6C50)
#define game_hour_colours ((void (*)(void))0x00278180)     /* the colours of this minute and weather */
#define game_give_weapon ((void (*)(void *ped, u32 weapon, u32 ammunition))0x00198EE0) /* loads its model first */
#define game_choose_weapon ((void (*)(void *ped, u32 weapon))0x001993B0)
#define game_price_line ((u32 (*)(u32 what))0x004F22A0)
#define game_goods_row ((u32 (*)(u32 key))0x004F16A0)
#define game_statistic ((void (*)(u32 number))0x002D29D0)
#define game_hand_over ((void (*)(void *ped, u32 weapon, u32 ammunition, u32 more))0x00199050)
#define game_hold ((void (*)(void *ped, s32 slot))0x001992E0)
#define PRICE_LIST 0x008584B0
#define PED_ARMOUR 0x588
#define game_weapon ((const u32 *(*)(u32 weapon, u32 skill))0x001410B0)
#define game_new_pickup ((s32 (*)(const u32 *where, u32 model, u32 type, u32 amount, u32 per_day, u32 empty, const char *text))0x002D9740)
#define game_start_machine ((void (*)(void *machines, u32 number, void *owner, u32 rank))0x004D0480)
#define game_module ((u32 (*)(const char *name, u32 place))0x003C6990)
#define game_stop_clock ((void (*)(void))0x0027B790)
#define game_go_on_clock ((void (*)(void))0x0027B7E0)
/* these stand in a module of the program, MC.NM, which has to be loaded first */
#define MODULES 0x0088D880
#define MEMORY_CARD ((const char *)0x00664F28) /* "mc.nm" */
#define game_read_slots ((void (*)(u32 card, u32 port))0x00892600)
#define game_save_slot ((void (*)(u32 card, u32 slot))0x00893340)
#define game_open_save ((u32 (*)(const char *name, u32 port))0x0088EEA0)
#define game_next_part ((u32 (*)(void))0x0088EDE0)
#define game_after_save ((void (*)(void))0x003C6E40) /* six hours later: healthy, not wanted */

#define VARIABLES ((volatile s32 *)0x006B1FF0) /* the script's global variables */
#define ON_MISSION VARIABLES[409]
#define MONEY (*(volatile s32 *)0x007096B4)
#define FILM (*(volatile u8 *)0x0066C078)      /* a cutscene is running */
#define FADE (*(volatile u32 *)0x0066B1FC)     /* 0 = the picture is clear, 255 = black */
#define TIMER (*(volatile s32 *)0x0066BA14)    /* the time played, in milliseconds */
#define FREE_SCRIPT (*(u32 **)0x0066B50C)      /* the first script that is not used, each names the next one */
#define PAD_0 0x00700B40
#define NO_CONTROL (*(volatile u16 *)(PAD_0 + 0x6E)) /* the player cannot move: a scripted scene */
#define HELP_STATE (*(volatile s32 *)0x0066BC20) /* 0 = no help message on screen */
#define DISPLAY_COLOURS ((volatile u32 *)0x0088B880) /* 15 colours: the display, messages, menus and the map use them */
#define CAR_COLOURS ((volatile u32 *)0x007B7320)     /* 128, what CARCOLS.DAT names by number */
#define TINTS ((volatile u32 *)0x0070682C)           /* two colours laid over the picture: red, green, blue, strength */
#define PLAYER_PED (*(u8 *volatile *)0x007095D0)

/* where things stand in the game's records */
#define PED_KIND 0x5D8
#define POLICE 6
#define WEAPON_OF(ped, place) (*(const u32 *)((ped) + 0x5E0 + 0x1C * (place)))
#define WEAPON_PLACE 5      /* in a weapon's record, in words */
#define THING_MATRIX 0x14
#define MARKER_KIND 0x48
#define MARKER_COLOUR 0x50

struct pickup {
    u32 revenue, object, amount, timer;
    s16 x, y, z; /* steps of 1/8 */
    u16 per_day, model, number;
    u8 type, flags, rest[2];
};

/* our own script variables: the order of the first STATE_FIELDS in patching/missions.py */
#define GUNS 48     /* more than any weapon has as its number */
struct own {
    s32 items, seed, goal, slot, alive, dead, order, value, extra, model, riot, layout, wide, pick, parked,
        held_health, held_armour, held_gun[GUNS], follow, rested, ending, guise;
};
#define own ((volatile struct own *)(VARIABLES + config.variables))

/* A real PS2 can leave a loop of six instructions or fewer too early. */
#define PAD_LOOP __asm__ volatile("nop\n\tnop\n\tnop\n\tnop")

/* ------------------------------------------------------------ messages */
#define QUEUE 6
static char shown[TEXT_SIZE];
static char queue[QUEUE][TEXT_SIZE];
static u32 queue_first, queue_length, message_rest;

static void say(volatile const char *text) {
    char *to;
    u32 i;
    if (!text[0] || queue_length == QUEUE)
        return;
    to = queue[(queue_first + queue_length) % QUEUE];
    for (i = 0; i < TEXT_SIZE - 1 && text[i]; i++) {
        to[i] = text[i];
        PAD_LOOP;
    }
    to[i] = 0;
    queue_length++;
}

static void show_messages(void) {
    const char *from;
    u32 i;
    if (message_rest) {
        message_rest--;
        return;
    }
    if (!queue_length || HELP_STATE)
        return;
    from = queue[queue_first];
    for (i = 0; i < TEXT_SIZE - 1 && from[i]; i++) {
        shown[i] = from[i];
        PAD_LOOP;
    }
    shown[i] = 0;
    queue_first = (queue_first + 1) % QUEUE;
    queue_length--;
    message_rest = 10;
    game_help(shown, queue_length != 0, 0, 1); /* 1 = shorter, because the next one waits */
}

/* What was sent, without waiting for the help box: as a subtitle, or as the second line of a large text. The game keeps the
 * address of a text and not the text itself, so each has a place of its own. */
struct big_text {
    const char *text;
    u32 a;
    s32 time, start;    /* in milliseconds */
    s32 numbers[6];
    const char *string;
    u8 rest[0xC0 - 0x2C];
};
#define BIG_TEXTS ((volatile struct big_text *)0x0069E950)
#define BIG_KINDS 7
#define BIG_LENGTH 126  /* the game's own copy has room for 128 letters */
#define NOTE_TIME 5000

/* How much of a text can stay when it is cut off after n letters. The game looks for the end of a colour code however far away
 * that is, so none may be left open. */
static u32 closed(const char *text, u32 n) {
    u32 i, at = n;
    for (i = 0; i < n; i++) {
        if (text[i] == '~')
            at = at == n ? i : n;
        PAD_LOOP;
    }
    return at;
}

static void put_note(void) {
    static char subtitle[TEXT_SIZE], big[TEXT_SIZE];
    static const char next_line[] = "~w~ ~n~";  /* the game does not look at the letter behind a code: never two in a row */
    static u32 first;   /* how much of `big` is the game's own text */
    u32 style = box->text_style, i, n = 0;
    char *to = style == TEXT_SUBTITLE ? subtitle : big;
    volatile struct big_text *now = &BIG_TEXTS[(style - TEXT_BIG) % BIG_KINDS];
    if (style != TEXT_SUBTITLE) {
        const char *text = now->text;
        if (!text || TIMER - now->start > now->time) {
            first = 0;
        } else if (text != big) {
            for (first = 0; first < 60 && text[first]; first++) {
                big[first] = text[first];
                PAD_LOOP;
            }
            first = closed(big, first);
            for (i = 0; next_line[i]; i++) {
                big[first++] = next_line[i];
                PAD_LOOP;
            }
        }
        n = first;
    }
    if (n && box->text[0] == '~' && box->text[1] != 'w')
        to[n++] = ' ';
    for (i = n && box->text[0] == '~' && box->text[1] == 'w' ? 3 : 0; n < BIG_LENGTH && box->text[i]; i++) {
        to[n++] = box->text[i];
        PAD_LOOP;
    }
    to[closed(to, n)] = 0;
    if (style == TEXT_SUBTITLE) {
        game_subtitle(subtitle, NOTE_TIME, 1, 1);
    } else if (first) {
        now->text = big;
        now->start = TIMER;
        now->time = NOTE_TIME;
    } else {
        game_big_text(big, NOTE_TIME, (style - TEXT_BIG) % BIG_KINDS);
    }
}

/* ------------------------------------------------------------ colours */
#define PAUSED (*(volatile u8 *)0x0066BA3C) /* the pause menu is open */
static u32 display_seen, display_turn, was_paused;

static u32 mix(u32 n) {
    n ^= n >> 16;
    n *= 0x45D9F3Bu;
    n ^= n >> 15;
    n *= 0x2C1B3C6Du;
    n ^= n >> 14;
    return n;
}

/* A strong colour. hue: 1536 steps around the circle. Returns 0x00bbggrr. */
static u32 colour_of(u32 hue) {
    u32 up = hue & 255, down = 255 - up;
    switch (hue >> 8 & 7) {
    case 0: return 255 | up << 8;
    case 1: return down | 255 << 8;
    case 2: return 255 << 8 | up << 16;
    case 3: return down << 8 | 255 << 16;
    case 4: return up | 255 << 16;
    default: return 255 | down << 16;
    }
}

static u32 new_colour(u32 mode, u32 thing) {
    u32 n;
    if (mode == COLOUR_RAINBOW)
        return colour_of((box->frames * config.rainbow_speed + mix(thing) % 512) % 1536);
    n = mix(thing * 31 + config.seed_mark) % 1536;
    if (mode == COLOUR_RELOAD) /* at least 70 degrees away from the last one */
        n += display_turn + mix(thing + display_turn) % 200;
    n = colour_of(n % 1536);
    return n | 0x303030; /* a little lighter, so that it can be read on a dark street */
}

/* The game's table: red, green, dark blue, light blue, light grey, black, gold, purple, dark grey, dark red, dark green,
 * cream, night blue, blue, yellow. The dark ones belong to a bright one: what is missing in a bar, a mark far below. */
#define DISPLAY_COUNT 15
static const u32 game_colours[DISPLAY_COUNT] = {
    0xFF1D19B4, 0xFF2C6836, 0xFF7F3C32, 0xFFF1CBAC, 0xFFE1E1E1, 0xFF000000, 0xFF106290, 0xFFFC6EA8, 0xFF969696, 0xFF110F68,
    0xFF1F4726, 0xFF63C0E2, 0xFF6B5A4A, 0xFFC81914, 0xFF00FFFF};
static const u8 bright_one[DISPLAY_COUNT] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 0, 1, 11, 3, 13, 14};

static void display_colours(void) {
    u32 i, n;
    if (!config.hud)
        return;
    for (i = 0; i < DISPLAY_COUNT; i++) {
        if (i == 4 || i == 5 || i == 8) /* white text, shadows and what is switched off */
            continue;
        n = new_colour(config.hud, bright_one[i]);
        if (bright_one[i] != i)
            n = n >> 1 & 0x7F7F7F;
        DISPLAY_COLOURS[i] = n | 0xFF000000;
    }
}

/* In place of the game's drawing of the money: on every picture that has the display. */
void money_display(void) {
    if (box->frames - display_seen > 5) {
        display_turn += 500 + game_rand() % 536; /* it was hidden and is back */
        display_seen = box->frames;
        display_colours();
    }
    display_seen = box->frames;
    game_money_display();
}

/* The pause menu: every colour becomes another one, and the same everywhere. It stays as bright as it was, because that is how
 * the menu shows what is selected. Shadows and other dark things stay as they are. */
static u32 menu_colour(u32 was) {
    u32 red = was & 255, green = was >> 8 & 255, blue = was >> 16 & 255, most = red > green ? red : green, n;
    if (most < blue)
        most = blue;
    if (!config.menu || !PAUSED || most < 100)
        return was;
    n = new_colour(config.menu, (was & 0xF0F0F0) + 900) | 0x505050; /* letters have to be readable */
    return (n & 255) * most / 255 | ((n >> 8 & 255) * most / 255) << 8 | ((n >> 16 & 255) * most / 255) << 16;
}

/* In front of the function that chooses the colour of a text: the colour, or another one while the menu is open. */
const u8 *other_colour(const u8 *colour) {
    static u8 made[4];
    u32 was = colour[0] | colour[1] << 8 | colour[2] << 16, n = menu_colour(was), i;
    if (n == was)
        return colour;
    for (i = 0; i < 3; i++) {
        made[i] = n >> 8 * i;
        PAD_LOOP;
    }
    made[3] = colour[3];
    return made;
}

/* The marks on the map. The first nine colours are numbers, anything else is red, green, blue and strength. */
u32 blip_colour(s32 colour, u32 bright) {
    static const u8 mark_colours[9][2] = {{9, 0}, {10, 1}, {13, 3}, {8, 4}, {6, 11}, {9, 0}, {13, 3}, {0, 0}, {11, 11}};
    u32 n;
    if (config.markers) {
        n = new_colour(config.markers, colour + 100);
        if (!(bright & 255))
            n = n >> 1 & 0x7F7F7F;
        n |= 0xFF000000;
    } else if (colour >= 0 && colour < 9) { /* the display's own colours are not meant for these */
        n = colour == 7 ? game_colours[0] : game_colours[mark_colours[colour][(bright & 255) != 0]];
    } else {
        return game_blip_colour(colour, bright);
    }
    return n << 24 | (n >> 8 & 255) << 16 | (n >> 16 & 255) << 8 | 255;
}

/* A marker in the world is drawn: cylinders, arrows, rings. */
void marker(u8 *it) {
    u32 n = new_colour(config.markers, it[MARKER_KIND] + 200);
    it[MARKER_COLOUR] = n;
    it[MARKER_COLOUR + 1] = n >> 8;
    it[MARKER_COLOUR + 2] = n >> 16;
    game_marker(it);
}

/* Called from pickup_corona: the glow around a pickup, as strong as the game's own */
u32 pickup_glow(u32 red, u32 green, u32 blue) {
    u32 most = red &= 255, n = new_colour(config.glow, 300);
    if (most < (green & 255))
        most = green & 255;
    if (most < (blue & 255))
        most = blue & 255;
    return (n & 255) * most / 255 | ((n >> 8 & 255) * most / 255) << 8 | ((n >> 16 & 255) * most / 255) << 16;
}

/* The lamps of the streets and the other lights of the city: each one has a colour of its own, as strong as it was. */
u32 lamp_colour(u32 red, u32 green, u32 blue, u32 lamp) {
    static u32 last;                /* the glow comes first, then the light it throws on people, then the one on the ground */
    u32 most = red &= 255, n;
    if (lamp)
        last = lamp;
    n = new_colour(config.lamps, last) & 0xFFFFFF;
    if (config.lamps == COLOUR_RAINBOW)
        n = colour_of((box->frames * config.rainbow_speed + mix(last)) % 1536);
    if (most < (green & 255))
        most = green & 255;
    if (most < (blue & 255))
        most = blue & 255;
    return (n & 255) * most / 255 | ((n >> 8 & 255) * most / 255) << 8 | ((n >> 16 & 255) * most / 255) << 16;
}

/* Whole numbers up to 255 and back, as the processor stores numbers with a point */
static u32 as_float(u32 n) {
    u32 e = 134;
    if (!n)
        return 0;
    while (!(n & 128)) {
        n <<= 1;
        e--;
        PAD_LOOP;
    }
    return e << 23 | (n & 127) << 16;
}

static u32 as_number(u32 f) {
    s32 e = (s32)(f >> 23) - 127;
    if (e < 0 || e > 22)
        return 0;
    return ((f & 0x7FFFFF) | 0x800000) >> (23 - e);
}

/* What San Andreas has in place of Trails: two colours over the whole picture, which belong to the hour and the weather.
 * The picture is multiplied with their sum, so only a part of each is colour, and there is as much light as before. */
void hour_colours(void) {
    static const u8 strength[2] = {35, 70}; /* percent */
    u32 i, k, n, light, sum;
    game_hour_colours();
    if (!config.trails)
        return;
    for (i = 0; i < 2; i++) {
        volatile u32 *tint = TINTS + 4 * i;
        n = new_colour(config.trails, 500 + i);
        light = (as_number(tint[0]) + as_number(tint[1]) + as_number(tint[2])) / 3;
        sum = (n & 255) + (n >> 8 & 255) + (n >> 16 & 255);
        if (light > 255)
            continue;
        for (k = 0; k < 3; k++) {
            u32 now = light * (100 - strength[i]) / 100 + light * strength[i] * 3 / 100 * (n >> (8 * k) & 255) / sum;
            tint[k] = as_float(now > 255 ? 255 : now);
        }
    }
}

/* Cars in rainbow colours: every number of the colour list */
static void rainbow_cars(void) {
    u32 i;
    if (config.vehicles != COLOUR_RAINBOW)
        return;
    for (i = 0; i < 128; i++)
        CAR_COLOURS[i] = new_colour(COLOUR_RAINBOW, i + 400) | 0xFF000000;
}

/* ------------------------------------------------------------ widescreen
 * The picture shows more at the sides instead of less above and below. What is drawn on it keeps its shape: it gets
 * three quarters of its width, and stays at the left, in the middle or at the right. */
#define WIDE (*(volatile u8 *)0x006FF98F)     /* the game's own widescreen setting */
#define BIG_MAP (*(volatile u8 *)0x006FF9A5)  /* the map in the menu is drawn by the same functions as the small one */
#define TEXT_STYLE 0x007C2310
#define STYLE_RIGHT (*(volatile u8 *)(TEXT_STYLE + 0x35))
#define STYLE_WIDTH 1           /* of the letters; this and the next ones are words */
#define STYLE_SLANT 3
#define STYLE_SLANT_X 4         /* where slanted text has its proper height */
#define STYLE_BORDER 10         /* right border */
#define STYLE_CENTRE_SIZE 11
#define STYLE_RIGHT_BORDER 12   /* left border of text on the right */
/* numbers with a point, as the processor stores them; as long as they are positive they can be compared like this */
#define F1 0x3F800000
#define F213 0x43550000
#define F320 0x43A00000
#define F427 0x43D58000
#define F639 0x441FC000
#define AT_LEFT 0
#define IN_MIDDLE 0x42A00000 /* 80.0 */
#define AT_RIGHT 0x43200000  /* 160.0 */

void squeeze(volatile s32 *number, u32 add); /* number * 0.75 + add */
void steepen(volatile s32 *number); /* number * 4 / 3 */

static u32 side(s32 x) {
    return x < F213 ? AT_LEFT : x > F427 ? AT_RIGHT : IN_MIDDLE;
}

void wide_rect(volatile s32 *rect) { /* left, bottom, right, top */
    s32 left = rect[0], right = rect[2];
    u32 to;
    if (!WIDE || BIG_MAP || (left <= F1 && right >= F639))
        return;
    if (left <= F1) {   /* the black beside a rifle scope */
        squeeze(rect + 2, IN_MIDDLE);
    } else if (right >= F639) {
        squeeze(rect, IN_MIDDLE);
    } else {
        to = left <= F320 && right >= F320 ? IN_MIDDLE : right < F320 ? side(right) : side(left);
        squeeze(rect, to);
        squeeze(rect + 2, to);
    }
}

void wide_points(s32 count, volatile s32 *points) { /* the map */
    s32 i;
    if (!WIDE || BIG_MAP)
        return;
    for (i = 0; i < count; i++)
        squeeze(points + 2 * i, AT_LEFT);
}

void wide_point(volatile s32 *point) {
    wide_points(1, point);
}

u32 wide_bar_begin(volatile s32 *x, u32 width) { /* health and the like: where it starts and how long it is */
    if (!WIDE)
        return width;
    squeeze(x, side(*x));
    return (width & 0xFFFF) * 3 / 4;
}

static const u8 style_words[6] = {STYLE_WIDTH, STYLE_SLANT, STYLE_SLANT_X, STYLE_BORDER, STYLE_CENTRE_SIZE, STYLE_RIGHT_BORDER};
static s32 text_style[6];

void wide_text_begin(volatile s32 *x) {
    volatile s32 *style = (volatile s32 *)TEXT_STYLE;
    u32 to = STYLE_RIGHT && *x > F320 ? AT_RIGHT : side(*x), i;
    for (i = 0; i < 6; i++) {
        text_style[i] = style[style_words[i]];
        PAD_LOOP;
    }
    if (!WIDE)
        return;
    squeeze(style + STYLE_WIDTH, 0);
    squeeze(x, to);
    steepen(style + STYLE_SLANT);
    squeeze(style + STYLE_SLANT_X, to);
    squeeze(style + STYLE_BORDER, to);
    squeeze(style + STYLE_CENTRE_SIZE, 0);
    squeeze(style + STYLE_RIGHT_BORDER, to);
}

void wide_text_end(void) {
    volatile s32 *style = (volatile s32 *)TEXT_STYLE;
    u32 i;
    for (i = 0; i < 6; i++) {
        style[style_words[i]] = text_style[i];
        PAD_LOOP;
    }
}

/* ------------------------------------------------------------ people */
/* The model of every weapon, 0 = no such weapon to give away */
static const u16 weapon_models[] = {
    0, 331, 333, 334, 335, 336, 337, 338, 339, 341, 321, 322, 323, 324, 325, 326, 342, 343, 344, 0, 0, 0, 346, 347, 348,
    349, 350, 351, 352, 353, 355, 356, 372, 357, 358, 359, 360, 361, 362, 363, 364, 365, 366, 367, 368, 369, 371};

/* Police with other weapons, and other weapons where somebody died. */
#define EVERY_GUN 12
static const u8 guns[] = {22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, /* and the rest: */
                          2, 3, 4, 5, 6, 7, 8, 9, 14, 15, 16, 18, 34, 35, 36, 37, 38, 41, 42};
static u32 last_weapon;

static u32 pick_weapon(u32 choice) {
    return guns[(game_rand() >> 4) % (choice == 1 ? EVERY_GUN : sizeof guns)];
}

void police_weapon(void *ped, u32 weapon, u32 ammunition) {
    last_weapon = config.npc_weapons ? pick_weapon(config.npc_weapons) : weapon;
    game_give_weapon(ped, last_weapon, ammunition);
}

void police_choose(void *ped, u32 weapon) {
    game_choose_weapon(ped, config.npc_weapons ? last_weapon : weapon);
}

/* Comes first whenever somebody takes a weapon into the hand. The game tells police to take the pistol or the shotgun; if
 * they have none, they take what they have. Returns the weapon to take. */
u32 choose_weapon(const u8 *ped, u32 weapon) {
    static const u8 order[] = {3, 5, 4, 6, 7, 2, 8, 9, 10, 0, 1}; /* what fires best, the baton last */
    u32 i, own_weapon;
    if (!config.npc_weapons || *(const u32 *)(ped + PED_KIND) != POLICE || !weapon || weapon >= sizeof weapon_models / 2)
        return weapon;
    if (!WEAPON_OF(ped, game_weapon(weapon, 1)[WEAPON_PLACE])) {
        for (i = 0; i < sizeof order; i++) {
            own_weapon = WEAPON_OF(ped, order[i]);
            if (own_weapon)
                return own_weapon;
        }
    }
    return weapon;
}

/* What people drop when they die: another weapon, with half as much ammunition as the game gives with it on the street. */
#define STREET_AMMUNITION ((const u16 *)0x005FF860)
s32 weapon_drop(const u32 *where, u32 model, u32 type, u32 amount, u32 per_day, u32 empty, const char *text) {
    u32 weapon = pick_weapon(2);
    (void)model;
    amount = STREET_AMMUNITION[weapon] / 2;
    return game_new_pickup(where, weapon_models[weapon], type, amount ? amount : 1, per_day, empty, text);
}

/* ------------------------------------------------------------ riots
 * This game has a riot of its own, which begins and ends without a trace: everything asks for it again and again. The
 * switch of the story only counts in Los Santos, the one of the cheat counts everywhere. */
#define RIOT (*(volatile u8 *)0x0088D745)
#define WEATHER_PLACE (*(volatile u32 *)0x0066BD34)
#define WEATHER_FORCED (*(volatile s16 *)0x0066BD2C)

static void riots(u32 state) {
    static u32 weather_told, ours;
    u32 place = WEATHER_PLACE & 63, weather, now;
    weather = state != STATE_MENU && !ON_MISSION && !FILM && WEATHER_FORCED < 0 && config.riots[place >> 5] >> (place & 31) & 1;
    now = state != STATE_MENU && (weather || own->riot > TIMER);
    if (weather != weather_told && state == STATE_FREE) {
        say(weather ? "Riot weather! ~y~Everybody on the street is fighting." : "The riot is over.");
        weather_told = weather;
    }
    if (now)
        RIOT = 1;
    else if (ours || state == STATE_MENU)
        RIOT = 0;
    ours = now;
}

/* ------------------------------------------------------------ locations */
#define PICKUPS ((const struct pickup *)0x00803170)
#define STATISTICS ((volatile s32 *)0x008020D0)    /* whole numbers, from number 82 on */
#define TAG_LIST ((volatile const u8 *)0x00856FC0) /* 8 bytes each: the wall, how much of it is sprayed */
#define JUMPS (*(volatile u32 *)0x0066C6D0)        /* the pool of the unique stunt jumps, 0x44 bytes each */
#define JUMP_DONE 0x40
#define GOODS_BOUGHT ((volatile const u8 *)0x0085B2F0) /* a flag for every line of the price list */

static u32 our_game(void) {
    return config.variables && own->seed == (s32)config.seed_mark;
}

/* what the logo needs from the game, see logo.h */
#define LOGO_RENDERWARE
#define SCREEN_NEAR (*(volatile u32 *)0x00824FC8)
#define SCREEN_FAR (*(volatile u32 *)0x00824FCC)
#define CLIP_NEAR (*(volatile u32 *)0x0066B1E0)
#define CLIP_FAR (*(volatile u32 *)0x0066B1E4)
#define game_screen(from, to, wide, high) ((u32 (*)(const u32 *, u32 *, u32 *, u32 *, u32, u32))0x0011D0E0)(from, to, wide, high, 1, 1)
#define game_fan (*(void (*volatile *)(u32 kind, const void *points, u32 count))0x00824FE0)
#define game_draw_state (*(void (*volatile *)(u32 state, u32 value))0x00824FD0)
#define game_draw_lights ((void (*)(void))0x00297040)
#define ENTITY_FLAGS 0x1C
#define ENTITY_SEEN 0x80
#define LOGO_PICKUPS ((const volatile struct pickup *)0x00803170)
#define LOGO_PICKUP_COUNT 620
#define LOGO_OBJECT object
#define LOGO_EXTRA 0
#define LOGO_SAME_HEIGHT (place->z == p->z)
#define LOGO_REAL(n) times(real_of(n), 0x3E000000)      /* the game keeps their places in steps of an eighth */
#define LOGO_CHECKS VARIABLES
#define LOGO_OURS our_game()
#define LOGO_PLAYER (*(u8 *const volatile *)(PLAYER_PED + 0x14) ? *(u8 *const volatile *)(PLAYER_PED + 0x14) + 0x30 : PLAYER_PED + 4)
#define LOGO_SOLD (0)
#define LOGO_SOLD_OUT (0)             /* the sign that says so, in the same place */
#define GAME_GROUND 0x00286BB0                 /* x, y, z, was there any?, what is it: how high the ground is */
#include "logo.h"

/* ------------------------------------------------------------ who the player looks like */
/* The game takes the player's body apart and puts it together again from his clothes. For somebody else's look the last step
 * takes the body of another model, that patching/world.py (look_thread) has loaded; inside houses the player is himself. */
#define MODEL_OF(ped) (*(volatile s16 *)((ped) + 0x22))
#define STEPS_OF(ped) (*(volatile u32 *)((ped) + 0x50C))        /* how the player walks */
#define STATS_OF(ped) (*(volatile u32 *)((ped) + 0x5DC))
#define TURNS_OF(ped) (*(volatile u32 *)((ped) + 0x5A0))        /* how fast the player turns, from the stats */
#define AREA (*(volatile u32 *)0x0066B868)
#define MODELS ((volatile u32 *)0x007A8780)

void undressed(u32 ped) {           /* before the clothes are put together: they belong to the player's own model */
    ((void (*)(u32))0x0027DF60)(ped);
    if (ped == (u32)PLAYER_PED)
        MODEL_OF(ped) = 0;
}

void dressed(u32 ped) {
    u32 steps = STEPS_OF(ped), stats = STATS_OF(ped);
    s32 guise = own->guise;
    if (ped == (u32)PLAYER_PED && guise > 0 && guise < 300 && !AREA && MODELS[guise] && *(volatile u32 *)(MODELS[guise] + 0x1C))
        MODEL_OF(ped) = guise;
    ((void (*)(u32))0x0019DDF0)(ped);
    if (ped == (u32)PLAYER_PED && MODEL_OF(ped)) {
        STEPS_OF(ped) = steps;
        STATS_OF(ped) = stats;
        TURNS_OF(ped) = *(volatile u32 *)(stats + 0x20);
    }
}

/* "Loading..." while the picture stays black, in the old letters of the game's place names */
#define FADE_COLOUR (*(volatile u8 *)0x0066b1f0 | *(volatile u8 *)0x0066b1f4 | *(volatile u8 *)0x0066b1f8)
#define SIGN_DARK (FADE >= 254)
#define SIGN_AFTER_FADE 0x002B0230
#define SIGN_FILM FILM
#define SIGN_STYLE() (((void (*)(u32, u32))0x002A8BE0)(0, 0), plainly(0x002A8BD0, 1), plainly(0x002A89F0, 0), plainly(0x002A8C50, 2), \
                      with_points(0x002A8A80, 0, 0, 0), plainly(0x002A8BB0, 0), with_points(0x002A8800, 0x3F666666u, 0x3FCCCCCDu, 0))
#define SIGN_COLOUR(rgba) ((void (*)(const u32 *))0x002A8900)(&(rgba))
#define SIGN_RGB 0xFFFFFFu
#define SIGN_PRINT 0x002A6E20
#define SIGN_LETTER u8
#define SIGN_X 0x44180000u      /* 608 */
#define SIGN_Y 0x41D00000u      /* 26 */
#define SIGN_DONE() plainly(0x002A8C50, 1)
#include "sign.h"

/* Something that lies in the world was taken: which location was it? */
static void taken(s32 x, s32 y, s32 z) {
    const struct place *place = (const struct place *)config.place_table;
    u32 i;
    for (i = 0; i < config.place_count; i++, place++) {
        if (place->x == x && place->y == y && place->z == z)
            VARIABLES[config.check_variables + (place->check >> 5 & 0x1FF)] |= 1 << (place->check & 31);
        PAD_LOOP;
    }
}

u32 pickup_update(struct pickup *p, void *ped, void *car, s32 number) {
    s32 x = p->x, y = p->y, z = p->z;
    u32 got = game_pickup(p, ped, car, number);
    if (got && our_game())
        taken(x, y, z);
    return got;
}

/* A place of the snapshots is on a photograph; it is not walked into like the other pickups. */
void photographed(u32 number) {
    if (our_game())
        taken(PICKUPS[number].x, PICKUPS[number].y, PICKUPS[number].z);
}

/* Is it done? The table's numbers from CHECK_STAT on are not variables of the script (see catalogue.py). */
static u32 reached(u32 what, s32 least) {
    u32 number = what & 0xFFF;
    if (what < CHECK_STAT)
        return VARIABLES[what] >= least;
    if (what >= CHECK_BOUGHT)
        return GOODS_BOUGHT[number] >= least;
    if (what >= CHECK_JUMP)
        return JUMPS && ((volatile const u8 *)*(volatile u32 *)JUMPS)[(what - CHECK_JUMP) * 0x44 + JUMP_DONE] >= least;
    if (what >= CHECK_TAG)
        return TAG_LIST[number * 8 + 4] >= least;
    return STATISTICS[number] >= least;
}

static void find_checks(void) {
    static u32 bits[CHECK_WORDS];
    const struct check *check = (const struct check *)config.check_table;
    u32 i;
    for (i = 0; i < CHECK_WORDS; i++) {
        bits[i] = VARIABLES[config.check_variables + i];
        PAD_LOOP;
    }
    for (i = 0; i < config.check_count; i++, check++) {
        if (check->variable && reached(check->variable, check->least))
            bits[i >> 5] |= 1u << (i & 31);
        PAD_LOOP;
    }
    /* A job's level starts again with every try. What was reached once is kept with the save. */
    for (i = 0; i < CHECK_WORDS; i++) {
        VARIABLES[config.check_variables + i] = bits[i];
        box->checks[i] = bits[i];
    }
}

/* ------------------------------------------------------------ gun shops */
/* The first purchase only sends the location. After that the shop hands over what it sells, or by chance one of these: */
struct gun {
    u16 weapon, ammunition;
    char text[36];                              /* what the player reads then */
};

/* never the same one twice in a row */
static const struct gun *pick_gun(void) {
    static u32 last;
    u32 i = (game_rand() >> 4) % config.gun_count;
    if (i == last)
        i = (i + 1) % config.gun_count;
    last = i;
    return (const struct gun *)config.gun_table + i;
}

static u32 shop_line, first_buy, shop_held, armour_kept, armour_back;

/* The three calls stand in the game's routine that sells something. First it looks for the line of its price list. */
u32 shop_price(u32 what) {
    shop_line = game_price_line(what);
    return shop_line;
}

/* This one it only makes in Ammu-Nation, with the price in f12 for the statistics. */
void shop_paid(u32 statistic) {
    const struct check *check = (const struct check *)config.check_table;
    u32 row, i;
    game_statistic(statistic);
    first_buy = 0;
    if (!our_game() || !(config.options & OPTION_FIRST_BUY))
        return;
    row = CHECK_BOUGHT + game_goods_row(*(volatile u32 *)(PRICE_LIST + shop_line * 24));
    for (i = 0; i < config.check_count; i++, check++) {
        if (check->variable == row)
            first_buy = !(VARIABLES[config.check_variables + (i >> 5)] >> (i & 31) & 1);
        PAD_LOOP;
    }
    if (first_buy) {                            /* body armour is put on right after this */
        armour_kept = *(volatile u32 *)(PLAYER_PED + PED_ARMOUR);
        armour_back = 1;
    }
}

void shop_gun(void *ped, u32 weapon, u32 ammunition, u32 more) {
    const struct gun *gun;
    shop_held = 0;
    if (first_buy)
        return;
    if (our_game() && config.gun_count) {
        gun = pick_gun();
        game_give_weapon(ped, gun->weapon, gun->ammunition);
        game_choose_weapon(ped, gun->weapon);
        say(gun->text);
        return;
    }
    game_hand_over(ped, weapon, ammunition, more);
    shop_held = 1;
}

void shop_hold(void *ped, s32 slot) {
    if (shop_held)
        game_hold(ped, slot);
}

/* ------------------------------------------------------------ items */
static u32 alive_seen, alive_rest, was_dead, kill_rest;

static u32 look(void) {
    if (!config.variables || !own->seed)
        return STATE_MENU;
    if ((u32)own->alive != alive_seen) {
        alive_seen = own->alive;
        alive_rest = 8;
    } else if (alive_rest) {
        alive_rest--;
    }
    if (!alive_rest || FILM || NO_CONTROL || FADE & 0x7FFFFFFF)
        return STATE_BUSY;
    return ON_MISSION ? STATE_MISSION : STATE_FREE;
}

static void order(u32 kind, u32 value, u32 extra) {
    own->value = value;
    own->extra = extra;
    if (kind == ITEM_WEAPON && value < sizeof weapon_models / 2)
        own->model = weapon_models[value];
    own->order = kind;
}

/* ------------------------------------------------------------ what waits
 * Health, armour and weapons that come while there is no room for them are not wasted: they wait, in the script's own
 * variables like everything else, and are saved with the game. Health and armour come as soon as half of them is of use,
 * a weapon as soon as nothing else is in its place. */
#define HEALTH_OF(ped) (*(const volatile s32 *)((ped) + 0x580))   /* floats; of two that are not negative the larger one */
#define ARMOUR_OF(ped) (*(const volatile s32 *)((ped) + PED_ARMOUR))   /* is the larger number as well */
#define FLOAT_50 0x42480000

#define MOST_HEALTH (as_number(*(const volatile u32 *)(PLAYER_PED + 0x584)))

static u32 room_for_health(const u8 *ped) {
    s32 health = HEALTH_OF(ped);
    return health > 0 && health <= (s32)as_float(MOST_HEALTH - 50);
}

static u32 room_for_armour(const u8 *ped) {
    return HEALTH_OF(ped) > 0 && ARMOUR_OF(ped) <= FLOAT_50;
}

static u32 room_for_gun(u8 *ped, u32 weapon) {
    s32 place = (s32)game_weapon(weapon, 1)[WEAPON_PLACE];
    const volatile u32 *there = (const volatile u32 *)(ped + 0x5E0 + 0x1C * place); /* weapon, what it does, in the clip, all */
    return !there[0] || there[0] == weapon || (place > 1 && !there[3]);
}

/* Something of these three kinds has come. Returns 0 if it has to wait. */
static u32 hold(u32 kind, u32 value, u32 extra) {
    u8 *ped = PLAYER_PED;
    u32 waits;
    if (kind == ITEM_HEALTH) {
        waits = own->held_health++;
        return waits || (ped && room_for_health(ped)); /* what waits already was announced once */
    }
    if (kind == ITEM_ARMOUR) {
        waits = own->held_armour++;
        return waits || (ped && room_for_armour(ped));
    }
    waits = own->held_gun[value];
    own->held_gun[value] += extra ? extra : 1;
    if (own->held_gun[value] > 9999)
        own->held_gun[value] = 9999;
    return waits || (ped && room_for_gun(ped, value));
}

static void hand_out(void) {
    static u32 next;
    u8 *ped = PLAYER_PED;
    u32 ammunition;
    if (own->order || own->dead || !ped)
        return;
    if (own->held_health > 0 && room_for_health(ped)) {
        own->held_health--;
        order(ITEM_HEALTH, MOST_HEALTH, 0);
        return;
    }
    if (own->held_armour > 0 && room_for_armour(ped)) {
        own->held_armour--;
        order(ITEM_ARMOUR, 100, 0);
        return;
    }
    next = (next + 1) % GUNS;
    ammunition = own->held_gun[next];
    if (ammunition && room_for_gun(ped, next)) {
        own->held_gun[next] = 0;
        order(ITEM_WEAPON, next, ammunition);
    }
}

/* A collectible has come. The game's own counter goes up, and with it everything that hangs on it: rewards, statistics. */
#define TAG 0       /* the numbers in catalogue.COLLECTIBLES */
#define HORSESHOE 2
#define TAGS_SCRIPT VARIABLES[801]                  /* the script gives the rewards by it; saved with the game */
#define TAGS (*(volatile s32 *)0x0066C540)          /* the game's own copy, for respect and the statistics */
#define LUCK STATISTICS[233]
#define MOST_LUCK 1000
#define PRIZE 100000                                /* what the game pays for all of a kind, but not for the tags */

static void collect(u32 which, s32 most) {
    volatile s32 *count = which == TAG ? &TAGS_SCRIPT : &STATISTICS[which == 1 ? 231 : which == HORSESHOE ? 241 : 243];
    if (which > 3 || most <= 0 || *count >= most)
        return;
    ++*count;
    if (which == TAG) {
        TAGS = *count;
        return;
    }
    if (which == HORSESHOE)
        LUCK = LUCK + MOST_LUCK / most < MOST_LUCK ? LUCK + MOST_LUCK / most : MOST_LUCK;
    if (*count == most && !(config.options & OPTION_NO_PRIZE))
        MONEY += PRIZE;
}

static void take_item(void) {
    u32 kind = box->item_kind, value = box->item_value, waits = 0;
    if (box->item_put != (u32)own->items + 1 || own->order)
        return;
    if (kind == ITEM_ADD)
        VARIABLES[value]++;
    else if (kind == ITEM_SET)
        VARIABLES[value] = 1;
    else if (kind == ITEM_RIOT)
        own->riot = TIMER + (s32)value * 1000;
    else if (kind == ITEM_HEALTH || kind == ITEM_ARMOUR || (kind == ITEM_WEAPON && value < GUNS))
        waits = !hold(kind, value, box->item_extra);
    else if (kind == ITEM_COLLECT)
        collect(value, (s32)box->item_extra);
    else if (kind)
        order(kind, value, box->item_extra);
    say(box->item_text);
    if (waits && box->item_text[0])
        say("It waits until you have room for it.");
    own->items++; /* stands in the same variables, so it is saved and loaded together with what it gave */
}

/* ------------------------------------------------------------ autosave
 * File 8 is written after every mission that was passed, as soon as the player stands or drives on firm ground. */
#define MISSIONS_PASSED STATISTICS[147]
#define CARD 0x0083D680
#define CARD_ANSWER (*(volatile s8 *)(CARD + 0xC88))
#define CARD_FINE 0x1B
#define AUTOSAVE_SLOT 7
#define PED_IN_CAR 0x4A5    /* bit 0 */
#define PED_CAR 0x5CC
#define ENTITY_MODEL 0x22
static u32 saving, save_due;

/* A save in a hideout takes six hours, heals, and makes the police forget. This one does nothing of the kind. */
void after_save(void) {
    if (!saving)
        game_after_save();
}

static u32 write_autosave(void) {
    /* A file that says the player sits in a car cannot be loaded: that car is not in it. They will stand where they are now. */
    u8 *ped = PLAYER_PED, seat = ped[PED_IN_CAR];
    u32 fine = 0, follow = own->follow;
    own->follow = 0; /* no mission begins by itself when the file is loaded */
    ped[PED_IN_CAR] = seat & ~1;
    saving = 1;
    game_stop_clock();
    if (game_module(MEMORY_CARD, MODULES)) {
        game_read_slots(CARD, 0);
        if (CARD_ANSWER == CARD_FINE) {
            game_save_slot(CARD, AUTOSAVE_SLOT);
            fine = CARD_ANSWER == CARD_FINE;
        }
    }
    game_go_on_clock();
    saving = 0;
    own->follow = follow;
    ped[PED_IN_CAR] = seat;
    return fine;
}

/* Aircraft, boats and trains: nobody wants to wake up there. One bit for each model from 416 on. */
static u32 up_or_out(const u8 *car) {
    static const u8 kinds[] = {0x02, 0x42, 0x00, 0xc0, 0x72, 0x10, 0x20, 0x13, 0x90, 0x21, 0x02, 0x80, 0x83, 0x01, 0x00, 0x06, 0x10, 0x02, 0x08, 0x00, 0x02, 0x00, 0x0b};
    u32 n = *(const u16 *)(car + ENTITY_MODEL) - 416;
    return n < sizeof kinds * 8 && kinds[n >> 3] >> (n & 7) & 1;
}

static void autosave(u32 state) {
    static s32 passed_seen, height;     /* the height as the bits of a number with a point */
    static u32 playing, firm;
    s32 passed = MISSIONS_PASSED, change, limit;
    u8 *ped = PLAYER_PED, *matrix;
    if (!(config.options & OPTION_AUTOSAVE))
        return;
    if (state == STATE_MENU) {
        playing = save_due = 0;
        return;
    }
    if (playing && passed == passed_seen + 1)
        save_due = 1;
    playing = 1;
    passed_seen = passed;
    if (!save_due || state != STATE_FREE || own->order || !ped) {
        firm = 0;
        return;
    }
    matrix = *(u8 *volatile *)(ped + THING_MATRIX);
    change = *(volatile s32 *)(matrix ? matrix + 0x38 : ped + 0xC) - height;
    height += change;
    limit = height >> 23 & 255;
    limit = limit > 131 ? 0x8000 >> (limit - 131) : 0x8000;     /* 6 cm in a picture, also high up, where a step of the bits is longer */
    if ((ped[PED_IN_CAR] & 1 && up_or_out(*(u8 *volatile *)(ped + PED_CAR))) || change > limit || change < -limit) /* not in the air */
        firm = 0;
    else
        firm++;
    if (save_due == 1 && firm == 30) {
        say("Autosave: file 8. Do not remove the memory card.");
        save_due = 2;
    } else if (save_due == 2 && firm >= 60) {
        save_due = 0;
        if (!write_autosave())
            say("~y~The autosave did not work. ~w~Is there a memory card with free space in slot 1?");
    }
}

/* The parts of the finale follow each other by themselves: once the last one is saved, and its messages could be read. */
#define REST 90
static void rest(u32 state) {
    static u32 calm;
    calm = state == STATE_FREE && !save_due ? calm + 1 : 0;
    if (state != STATE_MENU)
        own->rested = calm >= REST;
}

/* The game reads a file once to add it all up before it loads it, when it starts and in the menu. That is where a file
 * made with another seed or with another build of this one is found out. Its sum is spoilt, so that it counts as
 * unreadable and a new game starts. */
#define FILE_PART (*(const volatile u8 *volatile *)0x0066C3B8)
#define FILE_PART_SIZE (*(volatile u32 *)0x00667C90)
#define FILE_VARIABLES 0x156 /* where the script's variables begin */
static u32 foreign_save, file_place, file_fits, wide_known;

u32 save_open(const char *name, u32 port) {
    file_place = file_fits = wide_known = 0;
    return game_open_save(name, port);
}

u32 save_part(void) {
    u32 more = game_next_part(), i;
    if (!more)
        return more;
    for (i = 0; i < 8; i++) { /* own->seed, own->layout */
        u32 at = FILE_VARIABLES + 4 * (config.variables + (i < 4 ? 1 : 11)) + (i & 3) - file_place;
        u32 want = (i < 4 ? config.seed_mark : config.layout) >> 8 * (i & 3) & 255;
        if (at < FILE_PART_SIZE && FILE_PART[at] == want)
            file_fits |= 1 << i;
    }
    file_place += FILE_PART_SIZE;
    return more;
}

void save_sum(u8 *to, const u8 *from) {
    u32 i;
    for (i = 0; i < 4; i++) {
        to[i] = from[i];
        PAD_LOOP;
    }
    foreign_save = file_fits != 255;
    if (foreign_save)
        to[0] ^= 1;
}

/* Widescreen is what the player chose in the menu. It is saved with the game, and comes back with it. The client has the
 * emulator show the picture in the same shape. */
static void widescreen(u32 state) {
    if (state == STATE_MENU) {
        wide_known = 0;
    } else if (!wide_known) {
        if (own->wide)
            WIDE = own->wide - 1;
        wide_known = 1;
    } else {
        own->wide = (WIDE != 0) + 1;
    }
    box->wide = WIDE != 0;
}

static u32 run(void) {
    u32 now = look();
    if (now != STATE_MENU && own->seed == (s32)config.seed_mark) {
        own->layout = config.layout;
        if (armour_back) {
            *(volatile u32 *)(PLAYER_PED + PED_ARMOUR) = armour_kept;
            armour_back = 0;
        }
        if (now >= STATE_FREE) {
            if (kill_rest) {
                kill_rest--;
            } else if (box->kill_put != box->kill_got && !own->order) {
                order(ITEM_KILL, 0, 0); /* and again later if the player got away with it */
                kill_rest = 150;
            }
            take_item();
            hand_out();
            show_messages();
        }
        if (own->dead && !was_dead) { /* a death that was sent here is not sent back */
            if (box->kill_put != box->kill_got)
                box->kill_got = box->kill_put;
            else
                box->deaths++;
        }
        was_dead = own->dead;
        find_checks();
        widescreen(now);
        box->goal = own->goal;
        box->mission = own->slot;
    }
    if (now == STATE_MENU)
        widescreen(now);
    if (foreign_save && now == STATE_FREE) {
        foreign_save = 0;
        say("The save on the memory card belongs to ~y~another seed~w~ or version. It was not loaded.");
    }
    if (box->text_put != box->text_got && !(box->text_style && now != STATE_MENU && (FILM || FADE & 0x7FFFFFFF))) {
        if (!box->text_style)
            say(box->text);
        else if (now != STATE_MENU)
            put_note();
        box->text_got = box->text_put;
    }
    box->state = now;
    box->save_seed = now == STATE_MENU ? 0 : own->seed;
    box->items = now == STATE_MENU ? 0 : own->items;
    box->refreshed++;
    return now;
}

/* ------------------------------------------------------------ random vehicles for races and side missions, patching/rides.py
 * The script asks for a random vehicle with the number of a list, as a negative number in own->pick. The one the player
 * sits in is no change, so it is not taken.
 *
 * A course that starts with a vehicle in its parking space starts with any vehicle of that type: own->parked is the sign
 * of that space while the player sits in a vehicle he got into right there, and 0 everywhere else. */
struct spot {
    s32 x, y, z;        /* in sixteenths */
    u16 reach;
    u16 model;          /* what the original parks there */
    u16 sign;           /* what the script wants to see in own->parked */
    u8 takes;           /* the list of what counts as well */
    u8 drive_in;        /* 1 = with the original model it is enough to be there, as in the original */
};

static u8 *own_car(void) {
    const volatile u8 *ped = PLAYER_PED;
    return ped && ped[PED_IN_CAR] & 1 ? *(u8 *const volatile *)(ped + PED_CAR) : 0;
}

static const u16 *ride_list(u32 n) {
    const u16 *list = (const u16 *)config.ride_table;
    while (--n) {
        list += 1 + list[0];
        PAD_LOOP;
    }
    return list;
}

static u32 is_listed(u32 n, u32 model) {
    const u16 *list = ride_list(n);
    u32 i = list[0];
    while (i) {
        if (list[i--] == model)
            return 1;
        PAD_LOOP;
    }
    return 0;
}

static u32 close_by(u32 f, s32 to, s32 reach) {
    u32 less = 146 - (f >> 23 & 255), m = less > 31 ? 0 : ((f & 0x7FFFFF) | 0x800000) >> less;     /* no floating point here */
    s32 way = ((s32)f < 0 ? -(s32)m : (s32)m) - to;
    return way < reach && -way < reach;
}

static void rides(void) {
    static u32 inside;
    const struct spot *spot = (const struct spot *)config.spot_table;
    const u8 *car = own_car();
    const volatile u32 *at;
    const u16 *list;
    u32 boarded = car && !inside, always = 0, found = 0, model, n;
    inside = car != 0;
    if (!config.ride_table)
        return;
    if (own->pick < 0) {
        list = ride_list(-own->pick);
        do
            model = list[1 + game_rand() % list[0]];
        while (car && model == *(const volatile u16 *)(car + ENTITY_MODEL));
        own->pick = model;
    }
    if (!car || ON_MISSION) {
        own->parked = 0;
        return;
    }
    model = *(const volatile u16 *)(car + ENTITY_MODEL);
    at = (const volatile u32 *)(*(u8 *const volatile *)(car + THING_MATRIX) + 0x30);
    for (n = config.spot_count; n; n--, spot++) {
        u32 driven = spot->drive_in && spot->model == model;
        always |= driven;
        if ((driven || (boarded && is_listed(spot->takes, model))) && close_by(at[0], spot->x, spot->reach) && close_by(at[1], spot->y, spot->reach)
            && close_by(at[2], spot->z, 64))
            found = spot->sign;
    }
    if (boarded || always)
        own->parked = found;
}

void frame(void) {
    u32 i, now;
    if (box->magic != MAILBOX_MAGIC) {
        for (i = 0; i < sizeof box->seed; i++) {
            box->seed[i] = config.seed[i];
            PAD_LOOP;
        }
        box->seed_mark = config.seed_mark;
        box->version = MAILBOX_VERSION;
        box->magic = MAILBOX_MAGIC;
    }
    box->frames++;
    if (PAUSED) {
        if (!was_paused)
            display_turn += 500 + game_rand() % 536;
        display_seen = box->frames; /* behind the menu the display has the menu's new colours */
    }
    was_paused = PAUSED;
    now = run();
    riots(now);
    autosave(now);
    rest(now);
    display_colours();
    rainbow_cars();
    rides();
    game_process();
}

/* Slot machines, gamblers, vending machines: each of them runs a script of its own while the player is near. The game has room
 * for 96 scripts, and without a free one it crashes. The big casinos come close to that, so a few are kept for missions. A
 * machine that gets none stays out of order until the player comes back. */
#define KEPT_SCRIPTS 8
void start_machine(void *machines, u32 number, void *owner, u32 rank) {
    u32 *free = FREE_SCRIPT, i;
    for (i = 0; i < KEPT_SCRIPTS; i++) {
        if (!free)
            return;
        free = (u32 *)*free;
        PAD_LOOP;
    }
    game_start_machine(machines, number, owner, rank);
}

/* The colours of the items in our messages, by kind: important, useful, junk, trap. The games' own codes for colours are
 * other ones in every game, so the letters ] ^ _ ` get these; no game uses them between two ~. */
const u32 kind_colours[4] = {0xFFFF78C0, 0xFFFF9050, 0xFFE8E800, 0xFF4555FF};

/* Written by hand: the game's code around these places expects its registers untouched. */
__asm__(
    ".set push\n.set noreorder\n.set noat\n"
    /* The game counts a photographed snapshot. The pickup's number is in s1. */
    ".globl photo_hook\nphoto_hook:\n"
    "addiu $sp, $sp, -32\n"
    "sd $ra, 0($sp)\n"
    "sd $a0, 8($sp)\n"
    "swc1 $f12, 16($sp)\n"
    "jal photographed\n"
    "move $a0, $s1\n"
    "ld $ra, 0($sp)\n"
    "ld $a0, 8($sp)\n"
    "lwc1 $f12, 16($sp)\n"
    "j 0x002D2A10\n"
    "addiu $sp, $sp, 32\n"
    /* in front of CCoronas::RegisterCorona for pickups: a2, a3 and t0 are red, green and blue; what stands on the stack stays */
    ".globl pickup_corona\npickup_corona:\n"
    "addiu $sp, $sp, -0x60\n"
    "sd $ra, 0x00($sp)\nsd $4, 0x08($sp)\nsd $5, 0x10($sp)\nsd $9, 0x18($sp)\nsd $10, 0x20($sp)\nsd $11, 0x28($sp)\n"
    "swc1 $f12, 0x30($sp)\nswc1 $f13, 0x34($sp)\nswc1 $f14, 0x38($sp)\nswc1 $f15, 0x3c($sp)\nswc1 $f16, 0x40($sp)\n"
    "move $4, $6\nmove $5, $7\n"
    "jal pickup_glow\nmove $6, $8\n"
    "andi $6, $2, 0xff\nsrl $7, $2, 8\nandi $7, $7, 0xff\nsrl $8, $2, 16\nandi $8, $8, 0xff\n"
    "ld $ra, 0x00($sp)\nld $4, 0x08($sp)\nld $5, 0x10($sp)\nld $9, 0x18($sp)\nld $10, 0x20($sp)\nld $11, 0x28($sp)\n"
    "lwc1 $f12, 0x30($sp)\nlwc1 $f13, 0x34($sp)\nlwc1 $f14, 0x38($sp)\nlwc1 $f15, 0x3c($sp)\nlwc1 $f16, 0x40($sp)\n"
    "j 0x00299380\naddiu $sp, $sp, 0x60\n"

    /* in front of CCoronas::RegisterCorona for lamps: a0 is the lamp, a2, a3 and t0 are red, green and blue; what stands on the stack stays */
    ".globl lamp_corona\nlamp_corona:\n"
    "addiu $sp, $sp, -0x60\n"
    "sd $ra, 0x00($sp)\nsd $4, 0x08($sp)\nsd $5, 0x10($sp)\nsd $9, 0x18($sp)\nsd $10, 0x20($sp)\nsd $11, 0x28($sp)\n"
    "swc1 $f12, 0x30($sp)\nswc1 $f13, 0x34($sp)\nswc1 $f14, 0x38($sp)\nswc1 $f15, 0x3c($sp)\nswc1 $f16, 0x40($sp)\n"
    "move $3, $4\nmove $4, $6\nmove $5, $7\nmove $6, $8\n"
    "jal lamp_colour\nmove $7, $3\n"
    "andi $6, $2, 0xff\nsrl $7, $2, 8\nandi $7, $7, 0xff\nsrl $8, $2, 16\nandi $8, $8, 0xff\n"
    "ld $ra, 0x00($sp)\nld $4, 0x08($sp)\nld $5, 0x10($sp)\nld $9, 0x18($sp)\nld $10, 0x20($sp)\nld $11, 0x28($sp)\n"
    "lwc1 $f12, 0x30($sp)\nlwc1 $f13, 0x34($sp)\nlwc1 $f14, 0x38($sp)\nlwc1 $f15, 0x3c($sp)\nlwc1 $f16, 0x40($sp)\n"
    "j 0x002993f0\naddiu $sp, $sp, 0x60\n"
    /* in front of CPointLights::AddLight for lamps: f13 to f15 are red, green and blue from 0 to 1 */
    ".globl lamp_light\nlamp_light:\n"
    "addiu $sp, $sp, -0x40\n"
    "sd $ra, 0x00($sp)\nsd $4, 0x08($sp)\nsd $5, 0x10($sp)\nsd $6, 0x18($sp)\nsd $7, 0x20($sp)\nsd $8, 0x28($sp)\nsd $9, 0x38($sp)\n"
    "swc1 $f12, 0x30($sp)\n"
    "lui $3, 0x437f\nmtc1 $3, $f0\nnop\n"      /* 255 */
    "mul.s $f13, $f13, $f0\nmul.s $f14, $f14, $f0\nmul.s $f15, $f15, $f0\n"
    "cvt.w.s $f13, $f13\ncvt.w.s $f14, $f14\ncvt.w.s $f15, $f15\n"
    "mfc1 $4, $f13\nmfc1 $5, $f14\nmfc1 $6, $f15\n"
    "jal lamp_colour\nmove $7, $0\n"
    "andi $3, $2, 0xff\nmtc1 $3, $f13\nsrl $3, $2, 8\nandi $3, $3, 0xff\nmtc1 $3, $f14\n"
    "srl $3, $2, 16\nandi $3, $3, 0xff\nmtc1 $3, $f15\nlui $3, 0x3b80\nmtc1 $3, $f0\nnop\n"  /* 1/256 */
    "cvt.s.w $f13, $f13\ncvt.s.w $f14, $f14\ncvt.s.w $f15, $f15\n"
    "mul.s $f13, $f13, $f0\nmul.s $f14, $f14, $f0\nmul.s $f15, $f15, $f0\n"
    "ld $ra, 0x00($sp)\nld $4, 0x08($sp)\nld $5, 0x10($sp)\nld $6, 0x18($sp)\nld $7, 0x20($sp)\nld $8, 0x28($sp)\nld $9, 0x38($sp)\n"
    "lwc1 $f12, 0x30($sp)\n"
    "j 0x002a39d0\naddiu $sp, $sp, 0x40\n"
    /* in front of CShadows::StoreStaticShadow for the light of lamps on the ground: a0 is the lamp, t1 to t3 are red, green, blue */
    ".globl lamp_ground\nlamp_ground:\n"
    "addiu $sp, $sp, -0x60\n"
    "sd $ra, 0x00($sp)\nsd $4, 0x08($sp)\nsd $5, 0x10($sp)\nsd $6, 0x18($sp)\nsd $7, 0x20($sp)\nsd $8, 0x28($sp)\n"
    "swc1 $f12, 0x30($sp)\nswc1 $f13, 0x34($sp)\nswc1 $f14, 0x38($sp)\nswc1 $f15, 0x3c($sp)\n"
    "swc1 $f16, 0x40($sp)\nswc1 $f17, 0x44($sp)\nswc1 $f18, 0x48($sp)\nswc1 $f19, 0x4c($sp)\n"
    "move $7, $4\nmove $4, $9\nmove $5, $10\n"
    "jal lamp_colour\nmove $6, $11\n"
    "andi $9, $2, 0xff\nsrl $10, $2, 8\nandi $10, $10, 0xff\nsrl $11, $2, 16\nandi $11, $11, 0xff\n"
    "ld $ra, 0x00($sp)\nld $4, 0x08($sp)\nld $5, 0x10($sp)\nld $6, 0x18($sp)\nld $7, 0x20($sp)\nld $8, 0x28($sp)\n"
    "lwc1 $f12, 0x30($sp)\nlwc1 $f13, 0x34($sp)\nlwc1 $f14, 0x38($sp)\nlwc1 $f15, 0x3c($sp)\n"
    "lwc1 $f16, 0x40($sp)\nlwc1 $f17, 0x44($sp)\nlwc1 $f18, 0x48($sp)\nlwc1 $f19, 0x4c($sp)\n"
    "j 0x00113780\naddiu $sp, $sp, 0x60\n"

    /* stands at the beginning of CPed::SetCurrentWeapon: a0 who, a1 which weapon */
    ".globl choose_hook\nchoose_hook:\n"
    "addiu $sp, $sp, -0x10\nsd $ra, 0x00($sp)\njal choose_weapon\nsd $4, 0x08($sp)\n"
    "move $5, $2\nld $ra, 0x00($sp)\nld $4, 0x08($sp)\naddiu $sp, $sp, 0x10\n"
    "addiu $sp, $sp, -0x30\nj 0x001993b8\nsd $ra, 0x20($sp)\n"

    ".globl squeeze\nsqueeze:\n"
    "lwc1 $f0, 0($4)\nlui $2, 0x3f40\nmtc1 $2, $f1\nnop\nmul.s $f0, $f0, $f1\nmtc1 $5, $f1\nnop\nadd.s $f0, $f0, $f1\n"
    "jr $ra\nswc1 $f0, 0($4)\n"
    ".globl steepen\nsteepen:\n"
    "lwc1 $f0, 0($4)\nlui $2, 0x3faa\nori $2, $2, 0xaaab\nmtc1 $2, $f1\nnop\nmul.s $f0, $f0, $f1\njr $ra\nswc1 $f0, 0($4)\n"

    /* The game's own number for the shape of the picture stays 4/3 on such a disc, because it aims with it. Here the
     * picture gets 4/3 of its width: f12 half the width of the view, f13 width by height */
    ".globl wide_camera\nwide_camera:\n"
    "lui $2, 0x70\nlbu $2, -0x671($2)\nbeqz $2, 1f\nlui $2, 0x3faa\n"
    "ori $2, $2, 0xaaab\nmtc1 $2, $f0\nlui $2, 0x3fe3\nori $2, $2, 0x8e39\nmtc1 $2, $f13\nnop\nmul.s $f12, $f12, $f0\n"
    "1:\nj 0x00111f50\nnop\n"
    ".globl wide_planes\nwide_planes:\n" /* what stands at the sides is no longer out of sight. f0, f1, v0 and v1 stay */
    "lui $1, 0x70\nlbu $1, -0x671($1)\nbeqz $1, 1f\nmov.s $f5, $f20\n"
    "lui $1, 0x3f40\nmtc1 $1, $f2\nnop\nmul.s $f5, $f20, $f2\n"
    "1:\njr $ra\nswc1 $f5, 0xd0($sp)\n"
    ".globl wide_sprite\nwide_sprite:\n" /* lights and smoke keep their shape; f0 width, f1 factor, s3 where it goes */
    "lui $1, 0x70\nlbu $1, -0x671($1)\nbeqz $1, 1f\nmul.s $f0, $f0, $f1\n"
    "lui $1, 0x3f40\nmtc1 $1, $f1\nnop\nmul.s $f0, $f0, $f1\n"
    "1:\njr $ra\nswc1 $f0, 0($19)\n"
    ".globl wide_icon\nwide_icon:\n" /* the weapon at the right: f12 its middle, f15 half its width */
    "lui $1, 0x70\nlbu $1, -0x671($1)\nbeqz $1, 1f\nnop\n"
    "lui $1, 0x3f40\nmtc1 $1, $f0\nlui $1, 0x4320\nmtc1 $1, $f1\nnop\n"
    "mul.s $f12, $f12, $f0\nmul.s $f15, $f15, $f0\nadd.s $f12, $f12, $f1\n"
    "1:\nj 0x0011da20\nnop\n"
    ".globl wide_scope\nwide_scope:\n" /* the same in the middle of the picture: the four quarters of a rifle scope */
    "lui $1, 0x70\nlbu $1, -0x671($1)\nbeqz $1, 1f\nnop\n"
    "lui $1, 0x3f40\nmtc1 $1, $f0\nlui $1, 0x42a0\nmtc1 $1, $f1\nnop\n"
    "mul.s $f12, $f12, $f0\nmul.s $f15, $f15, $f0\nadd.s $f12, $f12, $f1\n"
    "1:\nj 0x0011da20\nnop\n"
    ".globl wide_arrow\nwide_arrow:\n" /* four corners in f12 to f19: turned pictures on the map */
    "lui $1, 0x70\nlbu $2, -0x671($1)\nbeqz $2, 1f\nlbu $2, -0x65b($1)\nbnez $2, 1f\nnop\n"
    "lui $1, 0x3f40\nmtc1 $1, $f0\nnop\n"
    "mul.s $f12, $f12, $f0\nmul.s $f14, $f14, $f0\nmul.s $f16, $f16, $f0\nmul.s $f18, $f18, $f0\n"
    "1:\nj 0x002b09d0\nnop\n"
    ".globl wide_shape\nwide_shape:\n" /* the same without a picture: marks that are higher or lower than the player */
    "lui $1, 0x70\nlbu $2, -0x671($1)\nbeqz $2, 1f\nlbu $2, -0x65b($1)\nbnez $2, 1f\nnop\n"
    "lui $1, 0x3f40\nmtc1 $1, $f0\nnop\n"
    "mul.s $f12, $f12, $f0\nmul.s $f14, $f14, $f0\nmul.s $f16, $f16, $f0\nmul.s $f18, $f18, $f0\n"
    "1:\nj 0x002b0a40\nnop\n"

    ".globl wide_text\nwide_text:\n"
    "addiu $sp, $sp, -0x20\nsd $ra, 0x00($sp)\nsd $4, 0x08($sp)\nswc1 $f12, 0x10($sp)\nswc1 $f13, 0x14($sp)\n"
    "jal wide_text_begin\naddiu $4, $sp, 0x10\n"
    "ld $4, 0x08($sp)\nlwc1 $f12, 0x10($sp)\n"
    "jal 0x002a6e20\nlwc1 $f13, 0x14($sp)\n"
    "jal wide_text_end\nnop\n"
    "ld $ra, 0x00($sp)\njr $ra\naddiu $sp, $sp, 0x20\n"

    /* in front of a function that draws: first our own with the rectangle or the points, then the game's */
    ".macro in_front name, ours, target, first, second\n"
    ".globl \\name\n\\name:\n"
    "addiu $sp, $sp, -0x40\n"
    "sd $ra, 0x00($sp)\nsd $4, 0x08($sp)\nsd $5, 0x10($sp)\nsd $6, 0x18($sp)\nsd $7, 0x20($sp)\nswc1 $f12, 0x28($sp)\n"
    "move $4, \\first\njal \\ours\nmove $5, \\second\n"
    "ld $ra, 0x00($sp)\nld $4, 0x08($sp)\nld $5, 0x10($sp)\nld $6, 0x18($sp)\nld $7, 0x20($sp)\nlwc1 $f12, 0x28($sp)\n"
    "j \\target\naddiu $sp, $sp, 0x40\n"
    ".endm\n"
    "in_front wide_box, wide_rect, 0x002b2090, $4, $5\n"
    "in_front wide_picture, wide_rect, 0x002b0960, $5, $5\n"
    "in_front wide_mask, wide_points, 0x002b1fd0, $4, $5\n"
    "in_front wide_map, wide_points, 0x002b1e80, $4, $5\n"
    "in_front wide_spot, wide_point, 0x002b2200, $4, $5\n"

    ".globl wide_bar\nwide_bar:\n" /* f12 where it starts, a0 how long it is, and nine more */
    "addiu $sp, $sp, -0x60\n"
    "sd $ra, 0x00($sp)\nsd $5, 0x08($sp)\nsd $6, 0x10($sp)\nsd $7, 0x18($sp)\nsd $8, 0x20($sp)\nsd $9, 0x28($sp)\n"
    "sd $10, 0x30($sp)\nsd $11, 0x38($sp)\nswc1 $f12, 0x40($sp)\nswc1 $f13, 0x44($sp)\nswc1 $f14, 0x48($sp)\n"
    "move $5, $4\njal wide_bar_begin\naddiu $4, $sp, 0x40\n"
    "move $4, $2\n"
    "ld $ra, 0x00($sp)\nld $5, 0x08($sp)\nld $6, 0x10($sp)\nld $7, 0x18($sp)\nld $8, 0x20($sp)\nld $9, 0x28($sp)\n"
    "ld $10, 0x30($sp)\nld $11, 0x38($sp)\nlwc1 $f12, 0x40($sp)\nlwc1 $f13, 0x44($sp)\nlwc1 $f14, 0x48($sp)\n"
    "j 0x002b0b00\naddiu $sp, $sp, 0x60\n"
    /* a0 the colour of the texts from now on */
    ".globl font_hook\nfont_hook:\n"
    "addiu $sp, $sp, -0x10\nsd $ra, 0x00($sp)\n"
    "jal other_colour\nnop\n"
    "move $4, $2\n"
    "ld $ra, 0x00($sp)\naddiu $sp, $sp, 0x10\n"
    "lui $1, 0x7c\nj 0x002a8908\nlui $3, 0x437f\n"
    /* one of our letters between two ~: $18 where it stands, $17 the colour, $6 whether that stays, $16 room for the letter */
    ".globl kind_hook\nkind_hook:\n"
    "lbu $2, 0($18)\n"
    "bnez $6, 1f\nsll $3, $2, 2\n"
    "lui $4, %hi(kind_colours - 0x174)\naddu $4, $4, $3\nlw $3, %lo(kind_colours - 0x174)($4)\n"
    "sb $3, 0($17)\nsrl $3, $3, 8\nsb $3, 1($17)\nsrl $3, $3, 8\nsb $3, 2($17)\n"
    "1:\nbeqz $16, 2f\nnop\nsb $2, 0($16)\n"
    "2:\nj 0x002a8518\nnop\n"
    ".globl hooks_end\nhooks_end:\n"
    ".set pop\n");

/* ------------------------------------------------------------ test discs only: a script presses the buttons */
s32 pad_read(s32 port, s32 slot, u8 *data) {
    s32 result = game_pad_read(port, slot, data);
    u32 i, buttons = box->pad_buttons;
    static const u8 pressure[12] = {13, 15, 12, 14, 4, 5, 6, 7, 2, 3, 0, 1}; /* the button of each pressure byte */
    if (box->magic != MAILBOX_MAGIC || box->pad_key != PAD_KEY || port)
        return result;
    data[0] = 0;
    data[1] = 0x79;
    data[2] = (u8)~(buttons >> 8);
    data[3] = (u8)~(buttons & 0xFF);
    for (i = 0; i < 4; i++) {
        data[4 + i] = box->pad_sticks[i];
        PAD_LOOP;
    }
    for (i = 0; i < 12; i++) {
        data[8 + i] = buttons >> pressure[i] & 1 ? 0xFF : 0;
        PAD_LOOP;
    }
    return 32;
}
