/* Grand Theft Auto: Vice City Stories (PS2, SLUS-21590 v1.00) Archipelago add-on.
 *
 * Loaded behind the game's own data through a second program header. The game's memory manager is told to begin
 * 32 KB later. Everything here runs on the game's main thread.
 *
 * What the game has to do itself (weapons, cars, weather) is ordered from a script thread, see patching/world.py. */
#include "mailbox.h"

#define box ((volatile struct mailbox *)MAILBOX_ADDRESS)

__attribute__((section(".config"), used)) const volatile struct seed_config config = {
    {'G', 'T', 'A', 'V', 'C', 'S', 'A', 0}, 2, 1, {0}, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, {0}, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0};

/* ------------------------------------------------------------ the game */
#define game_process ((void (*)(void))0x003BA8D8)
#define game_pad_read ((s32 (*)(s32 port, s32 slot, u8 *data))0x00449488)
#define game_pickup ((u32 (*)(struct pickup *, void *ped, void *car, s32 number, u32 more, s32 model))0x001DED90)
#define game_help ((void (*)(u8 *display, const u16 *text, u32 quick, u32 forever, u32 write_down))0x0031C180)
#define game_load_script ((u32 (*)(const u32 *data, u32 size))0x0025A348)
#define game_save_slot ((void (*)(u32 card, u32 slot))0x002778A8)
#define game_rand ((u32 (*)(void))0x00408058)
#define game_blip_colour ((u32 (*)(void *radar, s32 colour, u32 bright))0x00116928)
#define game_paint ((void (*)(u8 *model, const u8 *first, const u8 *second))0x00395190) /* red, green, blue, 255 */
#define game_filter ((void (*)(u8 *camera))0x0037BF10)
#define game_is_player ((u32 (*)(const void *ped))0x0020C310)
#define game_ped_voice ((u32 (*)(void *audio, u8 *ped, u32 sound))0x001C2448)
#define game_give_weapon ((void (*)(void *ped, u32 weapon, u32 ammunition))0x001FFE68) /* loads its model first */
#define game_choose_weapon ((void (*)(void *ped, u32 weapon))0x00200238)
#define PLAYER_PED (*(u8 *volatile *)0x004E4910)
#define game_weapon_slot ((s32 (*)(void *ped, u32 weapon))0x00200148)
#define SELECTED 0x789                          /* in a person: the slot of the weapon in the hand */
#define game_forget_plan ((void (*)(u8 *ped))0x003BC778)
#define game_walk_on ((void (*)(u8 *ped, s32 direction))0x00206568)
#define game_more_of_it ((u32 (*)(const u32 *where, u32 weapon, u32 type, u32 amount))0x001DDED0)
#define game_subtitle ((void (*)(const u16 *text, u32 time, u32 flag, u32 a, u32 b))0x003AF160)
#define game_big_text ((void (*)(const u16 *text, u32 time, u32 kind))0x003AF508)
#define game_new_drop ((u32 (*)(const u32 *where, u32 weapon, u32 type, u32 amount, u32 a, u32 b))0x001DDE40)

#define SCRIPT (*(volatile s32 *volatile *)0x0048741C) /* the script; its first part is the global variables */
#define ON_MISSION 684
#define WORN 262        /* the number of the clothes the player wears */
#define INSIDE 822      /* 0 = in the street, else the number of the house */
#define LOADED 4        /* 1 in a saved game */
#define BALLOONS SCRIPT[1398]   /* how many red balloons the player has; saved with the game */
#define BALLOONS_SHOWN (*(volatile u16 *)0x004CD1E0) /* the same for the statistics, which are not saved */
#define WAKE_UP (*(volatile u8 *)0x004CD5F0)   /* 1 = a script chose where the player wakes up next */
#define FILMS (*(volatile s32 *volatile *)0x0048F820)
#define FILM (FILMS && FILMS[7])           /* a cutscene is running */
#define FADE (*(volatile u32 *)0x006F4FC4)     /* 0.0 = the picture is clear, 255.0 = black */
#define TIMER (*(volatile s32 *)0x004CD104)    /* the time played, in milliseconds */
#define SETTINGS (*(volatile u32 *volatile *)0x0048F3D0)
#define WIDE (SETTINGS[12])                    /* the widescreen setting of the menu */
#define PAUSED (*(volatile u32 *)0x004CD2AC)   /* the player has opened the menu */
#define NO_CONTROL (*(volatile u16 *)(0x005147A8 + 0x96)) /* the player cannot move: a scripted scene */
#define DISPLAY (*(u8 *volatile *)0x0048F374)
#define HELP_STATE (*(volatile s32 *)(DISPLAY + 0x2430)) /* 0 = no help message on screen */
#define GLOW ((volatile u8 *)0x00486990)       /* the glow of the pickups: red, green, blue, 0, 1.0 */
#define GLOWS 47

#define PED_ORIGIN 0x7C0     /* 1 = walks around by itself, 2 = belongs to a script */
#define PED_PLAN 0x8A4       /* 0 = none, 8 and 9 = kill somebody */
#define PED_ENEMIES 0x2AC    /* one bit for each kind of people */
#define PED_STATE 0x8C4      /* 1 = stands around, 5 = walks */
#define PED_IN_CAR 0x480
#define PED_KIND 0x550
#define ENTITY_MODEL 0x56

struct pickup {
    u32 x, y, z;
    u32 rest[9];
    u8 flags[2], type, gone;
    u32 more[3];
};

/* our own script variables: the order of the first STATE_FIELDS in patching/missions.py */
#define GUNS 48     /* more than any weapon has as its number */
struct own {
    s32 items, seed, goal, slot, alive, dead, order, value, extra, model, riot, layout, waking, wide, pick, parked, shop,
        held_health, held_armour;
    u8 held_gun[GUNS];      /* this game has few variables to spare: the rounds, as held_rounds() reads them */
    s32 ending;             /* the closing cutscene and the credits are due, or play. Only the script writes this */
};
#define own ((volatile struct own *)(SCRIPT + config.variables))

/* A real PS2 can leave a loop of six instructions or fewer too early. */
#define PAD_LOOP __asm__ volatile("nop\n\tnop\n\tnop\n\tnop")

/* ------------------------------------------------------------ messages */
#define QUEUE 6
static u16 shown[TEXT_SIZE];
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
    if (!queue_length || !DISPLAY || HELP_STATE)
        return;
    from = queue[queue_first];
    for (i = 0; i < TEXT_SIZE - 1 && from[i]; i++) {
        shown[i] = (u8)from[i];
        PAD_LOOP;
    }
    shown[i] = 0;
    queue_first = (queue_first + 1) % QUEUE;
    queue_length--;
    message_rest = 10;
    game_help(DISPLAY, shown, queue_length != 0, 0, 1); /* 1 = shorter, because the next one waits */
}

/* What was sent, without waiting for the help box: as a subtitle, or as the second line of a large text. The game keeps the
 * address of a text and not the text itself, so each has a place of its own. */
struct big_text {
    const u16 *text;
    u32 a;
    s32 time, start;    /* in milliseconds */
    s32 numbers[6];
    const u16 *string;
    u8 rest[0xC0 - 0x2C];
};
#define BIG_TEXTS ((volatile struct big_text *)0x00740C10)
#define BIG_KINDS 8
#define BIG_LENGTH 126  /* the game's own copy has room for 128 letters */
#define NOTE_TIME 5000

/* How much of a text can stay when it is cut off after n letters. The game looks for the end of a colour code however far away
 * that is, so none may be left open. */
static u32 closed(const u16 *text, u32 n) {
    u32 i, at = n;
    for (i = 0; i < n; i++) {
        if (text[i] == '~')
            at = at == n ? i : n;
        PAD_LOOP;
    }
    return at;
}

static void put_note(void) {
    static u16 subtitle[TEXT_SIZE], big[TEXT_SIZE];
    static const char next_line[] = "~w~ ~n~";  /* the game does not look at the letter behind a code: never two in a row */
    static u32 first;   /* how much of `big` is the game's own text */
    u32 style = box->text_style, i, n = 0;
    u16 *to = style == TEXT_SUBTITLE ? subtitle : big;
    volatile struct big_text *now = &BIG_TEXTS[(style - TEXT_BIG) % BIG_KINDS];
    if (style != TEXT_SUBTITLE) {
        const u16 *text = now->text;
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
        to[n++] = (u8)box->text[i];
        PAD_LOOP;
    }
    to[closed(to, n)] = 0;
    if (style == TEXT_SUBTITLE) {
        game_subtitle(subtitle, NOTE_TIME, 1, 0, 1);
    } else if (first) {
        now->text = big;
        now->start = TIMER;
        now->time = NOTE_TIME;
    } else {
        game_big_text(big, NOTE_TIME, (style - TEXT_BIG) % BIG_KINDS);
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

static void random_gun(void) {
    u8 *ped = PLAYER_PED;
    const struct gun *gun = pick_gun();
    game_give_weapon(ped, gun->weapon, gun->ammunition);
    ped[SELECTED] = (u8)game_weapon_slot(ped, gun->weapon);
    say(gun->text);
}

/* what the logo needs from the game, see logo.h */
#define game_screen(from, to, wide, high) ((u32 (*)(const u32 *, u32 *, u32 *, u32 *, u32))0x0039FC48)(from, to, wide, high, 1)
#define GAME_DEPTH 0x0039FBF0                    /* takes and returns a number with a point */
#define game_fan ((void (*)(u32 kind, const void *points, u32 count))0x002FBE08)
#define game_draw_state ((void (*)(u32 state, u32 value))0x00175198)
#define game_draw_lights ((void (*)(void))0x0027C418)
#define ENTITY_FLAGS 0x48
#define ENTITY_SEEN 0x80000
#define LOGO_PICKUPS ((const volatile struct pickup *)0x004EA740)
#define LOGO_PICKUP_COUNT 336
#define LOGO_OBJECT rest[5]
#define LOGO_EXTRA p->rest[6]
#define LOGO_SAME_HEIGHT 1
#define LOGO_REAL(n) (n)
#define LOGO_CHECKS SCRIPT
#define LOGO_OURS (config.variables && own->seed == (s32)config.seed_mark)
#define LOGO_PLAYER (PLAYER_PED + 0x30)
#define LOGO_SOLD (0)
#define LOGO_SOLD_OUT (0)             /* the sign that says so, in the same place */
#define GAME_GROUND 0x001967F8                 /* x, y, z, was there any?, what is it: how high the ground is */
#include "logo.h"

/* The last mission fades to the closing cutscene, and the credits are black between their scenes. Nothing is shown there: neither
 * the game's own "Loading..." nor its postcard for the way over the bay. Both stand in place of the function that draws them. */
static u32 ending_plays(void) {
    return config.variables && SCRIPT && own->seed && own->ending;
}

void loading_sign(const u16 *text, u32 x, u32 y) {
    if (!ending_plays())
        ((void (*)(const u16 *, u32, u32))0x003F3D10)(text, x, y);
}

void postcard(const char *place) {
    if (!ending_plays()) {
        ((void (*)(const char *))0x0021E590)(place);
    } else if (((u32 (*)(s32, s32, s32, s32, s32, s32, s32))0x0021CD20)(0, 0, 0, 0, 0, 0, 255)) {
        ((void (*)(u32))0x0021DAD8)(0); /* the black picture the game shows after it */
        ((void (*)(void))0x003CD8A0)();
    }
}

/* ------------------------------------------------------------ locations */
u32 pickup_update(struct pickup *p, void *ped, void *car, s32 number, u32 more, s32 model) {
    u32 x = p->x, y = p->y, i, got;
    const struct place *place = (const struct place *)config.place_table;
    got = game_pickup(p, ped, car, number, more, model);
    if (!got || !config.variables || own->seed != (s32)config.seed_mark)
        return got;
    for (i = 0; i < config.place_count; i++, place++) {
        if (place->x == x && place->y == y)
            SCRIPT[config.check_variables + ((place->check & 0xFFFF) >> 5)] |= 1 << (place->check & 31);
        PAD_LOOP;
    }
    return got;
}

static void find_checks(void) {
    static u32 bits[CHECK_WORDS];
    const struct check *check = (const struct check *)config.check_table;
    u32 i;
    for (i = 0; i < CHECK_WORDS; i++) {
        bits[i] = SCRIPT[config.check_variables + i];
        PAD_LOOP;
    }
    for (i = 0; i < config.check_count; i++, check++) {
        if (check->variable && SCRIPT[check->variable] >= check->least)
            bits[i >> 5] |= 1u << (i & 31);
        PAD_LOOP;
    }
    /* A job's level starts again with every try. What was reached once is kept with the save. */
    for (i = 0; i < CHECK_WORDS; i++) {
        SCRIPT[config.check_variables + i] = bits[i];
        box->checks[i] = bits[i];
    }
}

/* ------------------------------------------------------------ items */
static const u16 weapon_models[] = {0, 331, 332, 333, 334, 335, 336, 337, 338, 339, 340, 341, 342, 342, 0, 0, 0, 344, 0, 346, 347, 349,
    350, 351, 353, 354, 355, 356, 352, 348, 357, 358, 359, 360, 361, 362, 0, 0, 364};
static u32 alive_seen, alive_rest, was_dead, kill_rest;

static u32 look(void) {
    if (!config.variables || !SCRIPT || !own->seed)
        return STATE_MENU;
    if ((u32)own->alive != alive_seen) {
        alive_seen = own->alive;
        alive_rest = 8;
    } else if (alive_rest) {
        alive_rest--;
    }
    if (!alive_rest || FILM || NO_CONTROL || FADE & 0x7FFFFFFF)
        return STATE_BUSY;
    return SCRIPT[ON_MISSION] ? STATE_MISSION : STATE_FREE;
}

static void order(u32 kind, u32 value, u32 extra) {
    own->value = value;
    own->extra = extra;
    if (kind == ITEM_WEAPON)
        own->model = value < sizeof weapon_models / 2 ? weapon_models[value] : 0;
    own->order = kind;
}

/* ------------------------------------------------------------ what waits
 * Health, armour and weapons that come while there is no room for them are not wasted: they wait, in the script's own
 * variables like everything else, and are saved with the game. Health and armour come as soon as half of them is of use,
 * a weapon as soon as nothing else is in its place. */
#define HEALTH_OF(ped) (*(const volatile s32 *)((ped) + 0x4E4))   /* floats; of two that are not negative the larger one */
#define ARMOUR_OF(ped) (*(const volatile s32 *)((ped) + 0x4E8))   /* is the larger number as well */
#define FLOAT_50 0x42480000

static s32 as_float(u32 n) {
    u32 power = 150;
    if (!n)
        return 0;
    while (n < 0x800000) {
        n <<= 1;
        power--;
        PAD_LOOP;
    }
    return (s32)(power << 23 | (n & 0x7FFFFF));
}
#define MOST_HEALTH (*(const volatile u8 *)0x004E4A84)

static u32 room_for_health(const u8 *ped) {
    s32 health = HEALTH_OF(ped);
    return health > 0 && health <= as_float(MOST_HEALTH - 50);
}

static u32 room_for_armour(const u8 *ped) {
    return HEALTH_OF(ped) > 0 && ARMOUR_OF(ped) <= FLOAT_50;
}

static u32 room_for_gun(u8 *ped, u32 weapon) {
    s32 place = game_weapon_slot(ped, weapon);
    const volatile u32 *there = (const volatile u32 *)(ped + 0x578 + 0x1C * place); /* weapon, what it does, in the clip, all */
    if (*(const volatile u16 *)0x004CD4CA == 1)     /* a rampage: its weapon is taken away again, and the old one comes back */
        return 0;
    return !there[0] || there[0] == weapon || (place > 1 && !there[3]);
}

/* Up to 127 rounds are counted one by one, more of them in steps of 20. */
static u32 held_rounds(u32 held) {
    return held < 128 ? held : (held - 128) * 20 + 140;
}

static u32 held_as(u32 rounds) {
    return rounds < 128 ? rounds : rounds > 2680 ? 255 : (rounds - 140 + 39) / 20 + 127;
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
    own->held_gun[value] = held_as(held_rounds(waits) + (extra ? extra : 1));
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
    ammunition = held_rounds(own->held_gun[next]);
    if (ammunition && room_for_gun(ped, next)) {
        own->held_gun[next] = 0;
        order(ITEM_WEAPON, next, ammunition);
    }
}

/* A collectible has come. The game's own counter goes up, and with it everything that hangs on it: the script of the balloons
 * looks at it for the safe houses and the 100 percent, see balloons_as_items in patching/world.py. */
static void collect(s32 most) {
    if (BALLOONS < most)
        BALLOONS++;
}

static void take_item(void) {
    u32 kind = box->item_kind, value = box->item_value, waits = 0;
    if (box->item_put != (u32)own->items + 1 || own->order)
        return;
    if (kind == ITEM_ADD)
        SCRIPT[value]++;
    else if (kind == ITEM_SET)
        SCRIPT[value] = 1;
    else if (kind == ITEM_RIOT)
        own->riot = TIMER + (s32)value * 1000;
    else if (kind == ITEM_HEALTH || kind == ITEM_ARMOUR || (kind == ITEM_WEAPON && value < GUNS))
        waits = !hold(kind, value, box->item_extra);
    else if (kind == ITEM_COLLECT)
        collect((s32)box->item_extra);
    else if (kind)
        order(kind, value, box->item_extra);
    say(box->item_text);
    if (waits && box->item_text[0])
        say("It waits until you have room for it.");
    own->items++; /* stands in the same variables, so it is saved and loaded together with what it gave */
}

/* A saved game that was made with another seed, or with another build of this one, is not loaded: the game says that the
 * loading did not work, and a new game starts. In place of the function that reads the script's variables. */
static u32 foreign_save, wide_known;

u32 save_check(const u32 *data, u32 size) {
    const u32 *variables = data + 3; /* two words in front, then how many bytes follow */
    u32 last = config.variables + 11;
    foreign_save = config.variables && (data[2] <= last * 4 || variables[config.variables + 1] != config.seed_mark
        || variables[last] != config.layout); /* own->seed, own->layout */
    wide_known = 0;
    return foreign_save ? 0 : game_load_script(data, size);
}

/* ------------------------------------------------------------ colours */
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

/* The wanted stars: one that counts, and one that does not. */
#define STAR_ON 0x39AAF1u
#define STAR_OFF 0xBC8D3Eu
#define CLOCK 0x01FFFFu     /* names for things whose own colour stands in the picture */
#define MONEY 0x02FFFFu
#define HEALTH 0x03FFFFu
#define ARMOUR 0x04FFFFu

static u8 *put_colour(u8 *to, u32 n, u32 alpha) {
    to[0] = n & 255;
    to[1] = n >> 8 & 255;
    to[2] = n >> 16 & 255;
    to[3] = alpha;
    return to;
}

/* In place of the colour constructor in the drawing of the display. */
u8 *hud_colour(u8 *to, u32 red, u32 green, u32 blue, u32 alpha) {
    u32 was = (red & 255) | (green & 255) << 8 | (blue & 255) << 16, n = was;
    if (config.hud && (red & 255) + (green & 255) + (blue & 255) > 60) { /* shadows stay dark */
        n = new_colour(config.hud, was == STAR_OFF ? STAR_ON : was);
        if (was == STAR_OFF)
            n = n >> 2 & 0x3F3F3F;
    }
    return put_colour(to, n, alpha);
}

/* The pause menu: every colour becomes another one, and the same everywhere. It stays as bright as it was, because that is how
 * the menu shows what is selected. Shadows and other dark things stay as they are. */
static u32 menu_colour(u32 was) {
    u32 red = was & 255, green = was >> 8 & 255, blue = was >> 16 & 255, most = red > green ? red : green, n;
    if (most < blue)
        most = blue;
    if (!config.menu || most < 100)
        return was;
    n = new_colour(config.menu, (was & 0xF0F0F0) + 900) | 0x505050; /* letters have to be readable */
    return (n & 255) * most / 255 | ((n >> 8 & 255) * most / 255) << 8 | ((n >> 16 & 255) * most / 255) << 16;
}

/* In place of the function that chooses the colour of a text. The texts of the display are written from between these two
 * addresses. from: where the function was called. */
#define DISPLAY_CODE 0x0031C000u
#define DISPLAY_CODE_END 0x00323000u
void font_colour(const u8 *colour, u32 from) {
    u32 was = colour[0] | colour[1] << 8 | colour[2] << 16, n = was;
    if (config.menu && PAUSED)
        n = menu_colour(was);
    else if (config.hud && from > DISPLAY_CODE && from < DISPLAY_CODE_END && colour[0] + colour[1] + colour[2] > 60)
        n = new_colour(config.hud, (was & 0xF0F0F0) + 70) | 0x505050;
    put_colour((u8 *)0x00711F30, n, colour[3]);
}

/* Some texts are white because nobody chose a colour for them: the large ones of the display, and pages of the menu. In place
 * of the function that begins a text. */
#define game_new_text ((void (*)(void))0x003F3C30)
static const u8 plain[4] = {255, 255, 255, 255};

void large_text(void) {
    game_new_text();
    font_colour(plain, DISPLAY_CODE + 4);
}

void menu_text(void) {
    game_new_text();
    font_colour(plain, 0);
}

/* In front of the function that draws a rectangle: its colour, or another one while the menu is open. */
const u8 *rectangle_colour(const u8 *colour) {
    static u8 made[4];
    if (!PAUSED || (colour[0] == colour[1] && colour[1] == colour[2])) /* the grey sheet behind the legend of the map stays */
        return colour;
    return put_colour(made, menu_colour(colour[0] | colour[1] << 8 | colour[2] << 16), colour[3]);
}

/* The digits of the clock and the money, and the bars of health and armour. Their colours stand in the pictures; the
 * patcher makes those grey when the display gets colours. kind: 0 clock, 1 money, see digits_hook. */
u8 *digits_colour(u8 *to, u32 alpha, u32 kind) {
    if (kind) { /* the money: on every picture that has the display */
        if (box->frames - display_seen > 5)
            display_turn += 500 + game_rand() % 536; /* it was hidden and is back */
        display_seen = box->frames;
    }
    return put_colour(to, config.hud ? new_colour(config.hud, kind ? MONEY : CLOCK) : 0xFFFFFF, alpha);
}

u8 *health_colour(u8 *to, u32 red, u32 green, u32 blue, u32 alpha) {
    (void)red, (void)green, (void)blue;
    return put_colour(to, new_colour(config.hud, HEALTH), alpha);
}

u8 *armour_colour(u8 *to, u32 red, u32 green, u32 blue, u32 alpha) {
    (void)red, (void)green, (void)blue;
    return put_colour(to, new_colour(config.hud, ARMOUR), alpha);
}

u32 blip_colour(void *radar, s32 colour, u32 bright) {
    u32 n, was = game_blip_colour(radar, colour, bright);
    if (!config.markers)
        return was;
    n = new_colour(config.markers, colour + 100);
    if (!(bright & 255))
        n = n >> 1 & 0x7F7F7F;
    return n << 24 | (n >> 8 & 255) << 16 | (n >> 16 & 255) << 8 | (was & 255);
}

/* Called from marker_hook: red, green and blue of a marker on the ground. */
u32 marker_colour(u32 red, u32 green, u32 blue) {
    u32 was = (red & 255) | (green & 255) << 8 | (blue & 255) << 16;
    return config.markers ? new_colour(config.markers, was + 200) : was;
}

static void pickup_glow(void) {
    u32 i, n;
    if (!config.glow || (config.glow != COLOUR_RAINBOW && box->frames & 63))
        return;
    for (i = 0; i < GLOWS; i++) {
        n = new_colour(config.glow, i / 2 + 300); /* neighbours in the table are of one kind */
        GLOW[8 * i] = n & 255;
        GLOW[8 * i + 1] = n >> 8 & 255;
        GLOW[8 * i + 2] = n >> 16 & 255;
        PAD_LOOP;
    }
}

/* Called from laser_dot: the point of light of the laser scope. It flickers, from 218 to 255. */
u32 laser_colour(u32 red) {
    u32 n;
    if (!config.laser)
        return red & 255;
    n = new_colour(config.laser, 650);
    return (n & 255) * (red & 255) / 255 | ((n >> 8 & 255) * (red & 255) / 255) << 8 | ((n >> 16 & 255) * (red & 255) / 255) << 16;
}

/* The light of an explosion. The faint ones stay faint. */
u32 explosion_colour(u32 red, u32 green, u32 blue) {
    u32 most = red &= 255, n = new_colour(config.explosions, 600);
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

/* What the menu calls Trails is a coloured light over the whole picture here. The colours of the hour are written into the camera every time, upside down; here they are replaced, as strong as
 * the hour's own. A script, a rifle's scope and a camera have colours of their own, and those stay. */
#define FILTER(field) (*(volatile s32 *)(camera + 0xBD8 + (field)))
void trails(u8 *camera) {
    if (config.trails && FILTER(0) < 0 && FILTER(0x1C) >= 0 && (!FILTER(0x2C) || FILTER(0x2C) == 2)) {
        u32 n = new_colour(config.trails, 500), red = n & 255, green = n >> 8 & 255, blue = n >> 16 & 255;
        u32 full = red > green ? red : green;
        s32 least = FILTER(0x1C);
        if (least > FILTER(0x20))
            least = FILTER(0x20);
        if (least > FILTER(0x24))
            least = FILTER(0x24);
        if (full < blue)
            full = blue;
        if (full && least >= 0 && least < 256) {
            FILTER(0x1C) = 255 - red * (255 - least) / full;
            FILTER(0x20) = 255 - green * (255 - least) / full;
            FILTER(0x24) = 255 - blue * (255 - least) / full;
        }
    }
    game_filter(camera);
}

/* Cars in rainbow colours: painted white, then the material itself gets the colour. */
static void tint(u8 **material, u32 colour) {
    for (; *material; material++) {
        (*material)[4] = colour & 255;
        (*material)[5] = colour >> 8 & 255;
        (*material)[6] = colour >> 16 & 255;
        PAD_LOOP;
    }
}

void paint(u8 *model, const u8 *first, const u8 *second) {
    static const u8 white[4] = {255, 255, 255, 255};
    if (config.vehicles != COLOUR_RAINBOW) {
        game_paint(model, first, second);
        return;
    }
    game_paint(model, white, white);
    tint((u8 **)(model + 0x18C), new_colour(COLOUR_RAINBOW, first[0] + first[1] * 3 + first[2] * 7 + 400));
    tint((u8 **)(model + 0x204), new_colour(COLOUR_RAINBOW, second[0] + second[1] * 3 + second[2] * 7 + 700));
}

/* ------------------------------------------------------------ peds */
/* Somebody else's voice */
u32 ped_voice(void *audio, u8 *ped, u32 sound) {
    volatile s16 *model = (volatile s16 *)(ped + ENTITY_MODEL);
    s16 was = *model;
    u32 result;
    if (config.voice_table && (u16)was < VOICES && !(game_is_player(ped) & 255))
        *model = ((const u8 *)config.voice_table)[was];
    result = game_ped_voice(audio, ped, sound);
    *model = was;
    return result;
}

/* Which file is loaded for a special character. Names are compared without looking at capital letters. */
static u32 same(const char *a, const char *b) {
    u32 i;
    for (i = 0; i < 12; i++) {
        if ((a[i] ^ b[i]) & 0xDF)
            return 0;
        if (!a[i])
            return 1;
    }
    return 1;
}

/* The player's double in films, CSPLR to CSPLR14? What he looks like on the street the script decides, see patching/world.py */
static u32 double_of_player(const char *name) {
    static const char kind[] = "CSPLR";
    u32 i;
    for (i = 0; kind[i]; i++) {
        if ((name[i] ^ kind[i]) & 0xDF)
            return 0;
        PAD_LOOP;
    }
    return 1;
}

/* People from the street in the parts of the story's characters. The game only finds the files of the latter by name; the others
 * are known by their number, which stands in the table after a 1. */
#define game_find_file ((u32 (*)(void *directory, const char *name, u32 *place, u32 *size))0x001754C0)
#define MODEL_INFO(model) ((*(u8 *volatile **)0x00486518)[model])
#define CLOTHES_NAME(slot) ((const char *)(**(u32 *volatile *)0x00489ECC + 0x1C * (slot) + 8))
static u32 passer_by;

/* Which characters the film's models stand for, by the number of the model: whose movements they get */
typedef signed char s8;
#include "faces.h"
#define ACTORS 32
#define ITSELF 0xFF     /* nobody else plays this part, or it is a thing */
#define NO_FACE 0xFE    /* the character has no bones in its face */
#define SPINE 0x40      /* and the legs hang on the spine */
#define ON_STREET 0x80  /* a body for the films on the street */
static struct { u16 model; u8 row; } actors[ACTORS];
static u32 next_actor;

static u32 face_of(const char *name) {
    u32 i;
    for (i = 0; i < sizeof face_rows / sizeof *face_rows; i++) {
        if (same(face_rows[i].name, name))
            return face_rows[i].row;
    }
    return NO_FACE;
}

static const char *actor(const char *name) {
    const struct swap *swap = (const struct swap *)config.swap_table;
    u32 i, slot;
    passer_by = 0;
    for (i = 0; i < config.swap_count; i++, swap++) {
        if (same(swap->name, name)) {
            if (swap->file[0] != 1)
                return swap->file;
            passer_by = (u8)swap->file[1];
            return CLOTHES_NAME(*(const s16 *)(MODEL_INFO(passer_by) + 0x1E));
        }
    }
    if (config.looks && double_of_player(name)) {
        slot = !config.variables ? 0 : config.looks == 2 ? SCRIPT[WORN] : own->slot;
        name = ((const struct look *)swap)[slot < LOOKS ? slot : 0].film;
        if (name[0] == 1) {
            passer_by = (u8)name[1];
            name = CLOTHES_NAME(*(const s16 *)(MODEL_INFO(passer_by) + 0x1E));
        }
    }
    return name;
}

const char *disguise(const char *name, u32 model) {
    const char *file = actor(name);
    u32 i;
    for (i = 0; i < ACTORS && actors[i].model != model; i++)
        PAD_LOOP;
    if (i == ACTORS)
        i = next_actor++ % ACTORS;
    actors[i].model = (u16)model;
    actors[i].row = (u8)(file == name ? ITSELF : face_of(name));
    return file;
}

/* A film only knows how to turn the bones of its own characters, each against the one it hangs on, and it is the same with the
 * movements for the streets. Two things do not fit when somebody goes where he does not belong:
 * The legs of people from the street hang on the spine and their arms on the neck, those of the films' characters on the pelvis
 * and the chest. And a mouth that is shut is a different turn of the bones for every face; people from the street have a jaw,
 * but under another number.
 * So the bones are told anew where they rest: what is skin stays where it is.
 * Limbs: a bit for each of the spine, the chest, the neck and the head: something else hangs beside it. */
#define FILM_LIMBS 5
#define SPINE_LIMBS 6
#define STREET_LIMBS 10
typedef u32 matrix[4][4];           /* floats; three axes and the place */
extern void turn(u32 *out, const u32 *rows, const u32 *by, u32 count);      /* by the axes of another one */
extern u32 ratio(s32 number, s32 by);                                       /* as a float */

static void across(matrix out, const matrix in) {
    u32 i;
    for (i = 0; i < 3; i++) {
        out[0][i] = in[i][0];
        out[1][i] = in[i][1];
        out[2][i] = in[i][2];
        PAD_LOOP;
    }
}

/* the axes of a bone of the face at rest, against the bone it hangs on */
static void face_axes(matrix out, u32 row, u32 bone) {
    static const s8 straight[] = {0, 0, 0, 127}, jaw[] = {0, 1, 0, 1};
    const s8 *q = straight;
    s32 x, y, z, w, n;
    u32 i;
    for (i = 0; i < FACE_BONES && row != NO_FACE; i++) {
        if (face_bones[i] == bone)
            q = faces[row][i];
        PAD_LOOP;
    }
    if (row == NO_FACE && bone == 6)
        q = jaw;                        /* on the street it moves, and rests like this */
    x = q[0], y = q[1], z = q[2], w = q[3];
    n = x * x + y * y + z * z + w * w;
    out[0][0] = ratio(n - 2 * (y * y + z * z), n);
    out[0][1] = ratio(2 * (x * y + w * z), n);
    out[0][2] = ratio(2 * (x * z - w * y), n);
    out[1][0] = ratio(2 * (x * y - w * z), n);
    out[1][1] = ratio(n - 2 * (x * x + z * z), n);
    out[1][2] = ratio(2 * (y * z + w * x), n);
    out[2][0] = ratio(2 * (x * z + w * y), n);
    out[2][1] = ratio(2 * (y * z - w * x), n);
    out[2][2] = ratio(n - 2 * (x * x + y * y), n);
}

#define BONE(i) (bones + 8 * (i))   /* its number, its place in the list, and: 1 = the last one here, 2 = more follow beside it */
static void fit(u8 *clump, u32 row, u32 limbs) {
    u8 *atomic = *(u8 **)(clump + 8) - 0x1C, *bones;
    u32 *tree = *(u32 **)(atomic + 0x2C), *skin, count, i, k, above[8], depth = 0, over = 0, parent, face = 0;
    matrix *rest, axes, was, now;
    u32 place[4];
    if (!tree)
        return;
    skin = *(u32 **)(*(u8 **)(atomic + 0x14) + 0x18);
    count = tree[1];
    bones = (u8 *)tree[0x30 / 4];
    if (!skin || skin[0] != count || count < 20)
        return;
    rest = (matrix *)skin[3];
    for (k = 0; k < count - 4 && BONE(k)[0] != 2; k++)
        PAD_LOOP;
    for (i = 0; i < 4; i++)
        BONE(k + i)[2] = (u8)((BONE(k + i)[2] & ~2u) | ((limbs >> i & 1) << 1));
    for (i = 0; i < count; i++) {
        u8 *bone = BONE(i);
        parent = over;
        if (bone[2] & 2 && depth < 8)
            above[depth++] = over;
        over = !(bone[2] & 1) ? i : depth ? above[--depth] : 0;
        if (bone[0] == 5) {
            rest[i][1][3] = limbs == STREET_LIMBS ? ON_STREET : row == NO_FACE ? 0 : row + 1;    /* not used by the game, and for its mathematics this is 0. See lips() */
            face = 1;
            continue;
        }
        if (bone[0] == 0x15 || bone[0] == 0x1F || bone[0] == 0x29 || bone[0] == 0x33)
            face = 0;               /* the shoulders and the hips */
        if (face && bone[0] == (limbs == STREET_LIMBS ? 8 : 6))
            bone[0] = limbs == STREET_LIMBS ? 6 : 8;    /* the jaw */
        if (!face && !(limbs == STREET_LIMBS && (bone[0] == 0x1A || bone[0] == 0x24)))   /* the tips of the fingers */
            continue;
        face_axes(axes, row, bone[0]);
        across(was, rest[parent]);
        turn(now[0], axes[0], was[0], 3);
        across(was, rest[i]);
        turn(place, rest[i][3], was[0], 1);
        across(rest[i], now);
        turn(rest[i][3], place, rest[i][0], 1);
    }
}

void fit_body(void *info, u8 *clump) {
    u32 i, row = ITSELF;
    for (i = 0; i < ACTORS; i++) {
        if (actors[i].model && MODEL_INFO(actors[i].model) == info)
            row = actors[i].row;
        PAD_LOOP;
    }
    if (row != ITSELF)
        fit(clump, row == NO_FACE ? row : row & ~SPINE, row != NO_FACE && row & SPINE ? SPINE_LIMBS : FILM_LIMBS);
}

/* And the other way round: a character that only has a body for the films, on the street. Its face stays as it is there. A body
 * for the streets comes with a list: what can be hit, which is the same for everybody, and then the body. */
u32 *film_person(u8 *clump) {
    static const u8 parts[] = {6, 0, 0, 1, 2, 3, 4, 5, 4, 5}, sizes[] = {0, 1, 2, 2, 3, 3, 1, 1, 0, 0};
    static const u32 radius[] = {0x3E19999A, 0x3E4CCCCD, 0x3E800000, 0x3E23D70A};       /* 0.15, 0.2, 0.25 and 0.16 m */
    static u32 list[8], hits[24 + 8 * sizeof parts] __attribute__((aligned(16)));
    u32 i;
    hits[3] = 0x40000000;               /* all of it: 2 m around, and a box */
    hits[4] = hits[5] = 0xBF000000, hits[6] = 0xBF99999A;
    hits[8] = hits[9] = 0x3F000000, hits[10] = 0x3F99999A;
    hits[13] = sizeof parts;
    hits[14] = (u32)(hits + 24);
    for (i = 0; i < sizeof parts; i++) {
        hits[24 + 8 * i + 3] = radius[sizes[i]];
        hits[24 + 8 * i + 4] = 0x11 | parts[i] << 8;
    }
    list[0] = (u32)hits;
    list[1] = (u32)clump;
    fit(clump, NO_FACE, STREET_LIMBS);
    return list;
}

/* The movements for the street count on one order of the bones, which all bodies there have. An actor with a body for the films gets
 * a list of its bones in this order, and nothing moves the others: they rest. */
static void line_up(u8 *actor, const u8 *bones, u32 count) {
    static const u8 order[] = {0, 1, 2, 3, 4, 5, 6, 0x1F, 0x20, 0x21, 0x22, 0x23, 0x15, 0x16, 0x17, 0x18, 0x19, 0x29, 0x2A, 0x2B, 0xFF, 0x33, 0x34, 0x35, 0xFF};
    static u32 nobody[9];           /* a bone this body does not have */
    u32 (*list)[6] = *(u32 (**)[6])(actor + 0x10), ordered[sizeof order][6], i, k, n;
    for (i = 0; i < count; i++) {
        u32 *key = (u32 *)list[i][4];
        key[2] = key[3] = key[4] = 0, key[5] = 0x3F800000;
        key[6] = list[i][1], key[7] = list[i][2], key[8] = list[i][3];
    }
    for (n = 0; n < sizeof order; n++) {
        for (i = 0; i < count && BONE(i)[0] != order[n]; i++)
            PAD_LOOP;
        if (order[n] == 0xFF) {     /* the toes have no number, and follow the foot */
            for (i = 0; i < count && BONE(i)[0] != order[n - 1]; i++)
                PAD_LOOP;
            i++;
        }
        for (k = 0; k < 6; k++) {
            ordered[n][k] = list[i < count ? i : 0][k];
            PAD_LOOP;
        }
        if (i >= count)
            ordered[n][4] = (u32)nobody, ordered[n][5] = 0xFF;
    }
    for (n = 0; n < sizeof order; n++) {
        for (k = 0; k < 6; k++) {
            list[n][k] = ordered[n][k];
            PAD_LOOP;
        }
    }
    *(u32 *)(actor + 8) = sizeof order;
}

/* The lips and the jaw are not only turned but also moved, and for that a film names the place where they are in the face of its own
 * character. Every bone of an actor gets the way from there to its place in this face, in steps of 1/1400 m; the game has three
 * bytes to spare beside its marks. Called for everybody who appears. */
extern s32 way(u32 from, s32 to);
void lips(u8 *actor, u8 *clump) {
    u8 *atomic = *(u8 **)(clump + 8) - 0x1C, *bones, *bone = *(u8 **)(actor + 0x10);
    u32 *tree = *(u32 **)(atomic + 0x2C), *skin = *(u32 **)(*(u8 **)(atomic + 0x14) + 0x18), i, k, axis, row = 0;
    bones = (u8 *)tree[0x30 / 4];
    for (i = 0; i < tree[1]; i++, bone += 0x18) {
        u32 number = BONE(i)[0];
        if (number == 5) {
            row = ((matrix *)skin[3])[i][1][3];
            if (row == ON_STREET)
                line_up(actor, bones, tree[1]);
            if (!row || row > sizeof faces / sizeof *faces)
                return;
            continue;
        }
        if (number == 0x15 || number == 0x1F)
            return;
        for (k = 0; k < FACE_BONES && face_bones[k] != number; k++)
            PAD_LOOP;
        for (axis = 0; row && k < FACE_BONES && axis < 3; axis++) {
            s32 steps = way(((u32 *)bone)[1 + axis], faces[row - 1][k][4 + axis]);
            bone[1 + axis] = (u8)(steps > 127 ? 127 : steps < -127 ? -127 : steps);
        }
    }
}

/* The list of names is a part of the loader, which has another one of all models before it: 24 bytes each, the place is the fifth
 * number and then comes the size. */
u32 find_person(u8 *directory, const char *name, u32 *place, u32 *size) {
    const u32 *file;
    if (!passer_by)
        return game_find_file(directory, name, place, size);
    file = (const u32 *)(*(u32 *)(directory - 0xE4 + 0xC8) + 24 * passer_by);
    *place = file[4];
    *size = file[5];
    passer_by = 0;
    return 1;
}

/* Police with other weapons, and other weapons where somebody died. The game loads the model of either by itself. */
#define EVERY_GUN 17
static const u8 guns[] = {19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 34, 35, 32, 33, /* and the rest: */
                          3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 17};
static u32 last_weapon;

static u32 pick_weapon(u32 weapon, u32 choice) {
    if (!choice)
        return weapon;
    return guns[(game_rand() >> 4) % (choice == 1 ? EVERY_GUN : sizeof guns)];
}

void police_weapon(void *ped, u32 weapon, u32 ammunition) {
    last_weapon = pick_weapon(weapon, config.npc_weapons);
    game_give_weapon(ped, last_weapon, ammunition);
}

void police_choose(void *ped, u32 weapon) {
    game_choose_weapon(ped, config.npc_weapons ? last_weapon : weapon);
}

/* What people drop when they die: another weapon, with half as much ammunition as the game gives with it on the street.
 * The game first asks whether one like it lies there already. */
#define STREET_AMMUNITION ((const u16 *)0x004868E0)
static u32 drop_weapon, drop_amount;

u32 weapon_drop(const u32 *where, u32 weapon, u32 type, u32 amount) {
    drop_weapon = pick_weapon(weapon, 2);
    amount = STREET_AMMUNITION[drop_weapon] / 2;
    drop_amount = amount ? amount : 1;
    return game_more_of_it(where, drop_weapon, type, drop_amount);
}

u32 weapon_drop_new(const u32 *where, u32 weapon, u32 type, u32 amount, u32 a, u32 b) {
    (void)weapon, (void)amount;
    return game_new_drop(where, drop_weapon, type, drop_amount, a, b);
}

/* ------------------------------------------------------------ riots
 * The game's cheat writes "enemy of everybody" into the table of the kinds of people, for good, and the table is saved.
 * Here the table is never touched. The people who are on the street are told one by one, and told again how things
 * stand in the table once it is over. */
#define PED_SIZE 0xD20
#define PED_POOL (*(struct pool *volatile *)0x00487A94)
#define OWN_ENEMIES(kind) ((*(volatile u32 *volatile *volatile *)0x0048A038)[kind][1])
#define WEATHER_PLACE (*(volatile u32 *)0x004CD60C)
#define WEATHER_FORCED (*(volatile s16 *)0x004CD608)
#define EVERYBODY 0xFFFFF
#define THE_PLAYER 1
struct pool {
    u8 *things;
    volatile u8 *flags;
    s32 size;
};
#define MOST_PEDS 160
static u32 riot_cheat, hate_cheat, riot_told;
static u8 told[MOST_PEDS]; /* 1 = has been in a riot and does not walk on yet */

/* in place of what the two cheats did: entered once more, they are over */
void cheat_riot(void) {
    riot_cheat ^= 1;
}

void cheat_hate(void) {
    hate_cheat ^= 1;
}

static void tell_street(u32 enemies) {
    const struct pool *pool = PED_POOL;
    s32 i;
    for (i = 0; pool && i < pool->size && i < MOST_PEDS; i++) {
        u8 *ped = pool->things + i * PED_SIZE;
        volatile u32 *mine = (volatile u32 *)(ped + PED_ENEMIES);
        u32 kind = *(volatile u32 *)(ped + PED_KIND), plan = *(volatile u32 *)(ped + PED_PLAN);
        u32 doing = *(volatile u32 *)(ped + PED_STATE);
        /* only people who walk around by themselves, 1. Those of a script, 2, have their own enemies */
        if (pool->flags[i] & 0x80 || ped[PED_ORIGIN] != 1 || kind < 4 || kind > 20) {
            told[i] = 0;
            continue;
        }
        if (enemies) {
            *mine = enemies == EVERYBODY ? enemies : OWN_ENEMIES(kind) | enemies;
            told[i] = 1;
            continue;
        }
        if (!told[i])
            continue;
        *mine = OWN_ENEMIES(kind);
        if ((plan == 8 || plan == 9) && kind != 6) { /* going after somebody. The police have reasons of their own */
            game_forget_plan(ped);
        } else if (doing == 1 && !*(volatile u32 *)(ped + PED_IN_CAR)) {      /* stands around */
            game_walk_on(ped, game_rand() & 7);
            told[i] = 0;
        } else if (doing == 5) {                     /* walks */
            told[i] = 0;
        }
    }
}

static void riots(u32 state) {
    static u32 weather_told, calming;
    u32 place = WEATHER_PLACE & 255, weather, enemies = 0;
    weather = state != STATE_MENU && !SCRIPT[ON_MISSION] && !FILM && WEATHER_FORCED < 0 && config.riots[place >> 5] >> (place & 31) & 1;
    if (state == STATE_MENU)
        riot_cheat = hate_cheat = 0;
    else if (riot_cheat || weather || own->riot > TIMER)
        enemies = EVERYBODY;
    else if (hate_cheat)
        enemies = THE_PLAYER;
    if (weather != weather_told && state == STATE_FREE) {
        say(weather ? "Riot weather! ~h~Everybody on the street is fighting." : "The riot is over.");
        weather_told = weather;
    }
    if (enemies)
        calming = 600;
    if (enemies != riot_told || (calming && !(box->frames & 7))) /* new people come all the time, and nobody calms down at once */
        tell_street(enemies);
    if (calming)
        calming--;
    riot_told = enemies;
}

/* ------------------------------------------------------------ autosave
 * File 8 is written after every mission that was passed, as soon as the player stands or drives on firm ground. The script
 * writes down where the player is and what they carry, as it does in a safe house; then the game's own function does the
 * rest. */
#define MISSIONS_PASSED (*(volatile s32 *)0x004CD1C8)
#define CARD 0x00510480
#define CARD_ANSWER (*(volatile s32 *)(CARD + 0x54))
#define CARD_FINE 0x1B
#define AUTOSAVE_SLOT 7

/* Aircraft and boats: nobody wants to wake up there. One bit for each model from 168 on. */
static u32 up_or_out(const u8 *car) {
    static const u8 kinds[] = {0x20, 0x00, 0x20, 0x00, 0x00, 0xe0, 0x48, 0x02, 0x02, 0x80, 0x07, 0xf6, 0x01, 0xe8};
    u32 n = *(const u16 *)(car + ENTITY_MODEL) - 168;
    return n < sizeof kinds * 8 && kinds[n >> 3] >> (n & 7) & 1;
}

static u32 wish;        /* the autosave: 1 wanted, 2 announced, 3 the script notes what the player has: nothing may be handed out now */

static void autosave(u32 state) {
    static s32 passed_seen, height;
    static u32 playing, firm;
    s32 passed = MISSIONS_PASSED, change;
    u8 *ped = PLAYER_PED, *car;
    if (!(config.options & OPTION_AUTOSAVE))
        return;
    if (state == STATE_MENU) {
        playing = wish = 0;
        return;
    }
    if (playing && passed == passed_seen + 1)
        wish = 1;
    playing = 1;
    passed_seen = passed;
    if (wish == 3) {
        if (own->order == ORDER_SAVE)
            return; /* the script is at it */
        wish = 0;
        game_save_slot(CARD, AUTOSAVE_SLOT);
        SCRIPT[ON_MISSION] = SCRIPT[LOADED] = 0; /* these two were for the save only, see _notes_for_a_save in patching/world.py */
        if (CARD_ANSWER != CARD_FINE)
            say("~r~The autosave did not work. ~w~Is there a memory card with free space in slot 1?");
        return;
    }
    if (!wish || state != STATE_FREE || own->order || !ped || SCRIPT[INSIDE]) {
        firm = 0;
        return;
    }
    change = *(volatile s32 *)(ped + 0x38) - height;
    height += change;
    car = *(u8 *volatile *)(ped + PED_IN_CAR);
    if ((car && up_or_out(car)) || change > 0x8000 || change < -0x8000) /* in the air */
        firm = 0;
    else
        firm++;
    if (wish == 1 && firm == 30) {
        say("Autosave: file 8. Do not remove the memory card.");
        wish = 2;
    } else if (wish == 2 && firm >= 60) {
        wish = 3;
        own->order = ORDER_SAVE;
    }
}

/* Widescreen is what the player chose in the menu. It is saved with the game, and comes back with it. The client has the
 * emulator show the picture in the same shape. */
static void widescreen(u32 state) {
    if (!SETTINGS)
        return;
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
        if (own->shop) {                        /* a shop's script has sold something */
            own->shop = 0;
            random_gun();
        }
        if (!own->waking) /* this title has no command that takes the order back */
            WAKE_UP = 0;
        if (now >= STATE_FREE) {
            if (kill_rest) {
                kill_rest--;
            } else if (wish != 3 && box->kill_put != box->kill_got && !own->order) {
                order(ITEM_KILL, 0, 0); /* and again later if the player got away with it */
                kill_rest = 150;
            }
            if (wish != 3) {
                take_item();
                hand_out();
            }
            show_messages();
        }
        if (own->dead && !was_dead) { /* a death that was sent here is not sent back */
            if (box->kill_put != box->kill_got)
                box->kill_got = box->kill_put;
            else
                box->deaths++;
        }
        was_dead = own->dead;
        if (config.options & OPTION_COLLECT)
            BALLOONS_SHOWN = (u16)BALLOONS; /* the scripts stand still while the menu is open */
        find_checks();
        widescreen(now);
        box->goal = own->goal;
        box->mission = own->slot;
    }
    if (now == STATE_MENU)
        widescreen(now);
    if (foreign_save && now == STATE_FREE) {
        foreign_save = 0;
        say("The save on the memory card belongs to ~h~another seed~w~ or version. It was not loaded.");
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
    return ped ? *(u8 *const volatile *)(ped + PED_IN_CAR) : 0;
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
    if (!car || SCRIPT[ON_MISSION]) {
        own->parked = 0;
        return;
    }
    model = *(const volatile u16 *)(car + ENTITY_MODEL);
    at = (const volatile u32 *)(car + 0x30);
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

/* Characters who only have a body for the films, on the street: they get the number of somebody who is not needed there. Its entry
 * in the list of files leads to their body, and its clothes are theirs. In the table such a number stands after a 1. */
#define game_find_clothes ((s32 (*)(const char *name))0x003A5830)
static void lend_numbers(void) {
    static s16 clothes[32];
    const struct swap *swap = (const struct swap *)config.swap_table;
    u8 *loader = *(u8 *volatile *)0x00489FF8;
    u32 i, n = 0, *file;
    for (i = 0; i < config.swap_count; i++, swap++) {
        s16 *worn;
        if (swap->name[0] != 1 || n == 32)
            continue;
        worn = (s16 *)(MODEL_INFO((u8)swap->name[1]) + 0x1E);
        if (!clothes[n] || *worn != clothes[n]) {
            *worn = clothes[n] = (s16)game_find_clothes(swap->file);
            file = (u32 *)(*(u32 *)(loader + 0xC8) + 24 * (u8)swap->name[1]);
            game_find_file(loader + 0xE4, swap->file, file + 4, file + 5);
        }
        n++;
    }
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
    pickup_glow();
    rides();
    lend_numbers();
    game_process();
}

/* The colours of the items in our messages, by kind: important, useful, junk, trap. The games' own codes for colours are
 * other ones in every game, so the letters ] ^ _ ` get these; no game uses them between two ~. */
const u32 kind_colours[4] = {0xFFFF78C0, 0xFFFF9050, 0xFFE8E800, 0xFF4555FF};

/* In place of the function that gives a text the colour of a letter between two ~. */
#define game_letter_colour ((void (*)(u8 *writer, u32 letter))0x00262398)

void kind_colour(u8 *writer, u32 letter) {
    u32 i, colour;
    if (letter - ']' >= 4) {
        game_letter_colour(writer, letter);
        return;
    }
    for (i = 0, colour = kind_colours[letter - ']']; i < 3; i++, colour >>= 8)
        writer[0x1C + i] = (u8)colour;
}

/* ------------------------------------------------------------ hooks written by hand
 * marker_hook stands in front of C3dMarkers::PlaceMarker, whose floating point arguments have to survive.
 *
 * npc_rocket builds the flight direction of a rocket somebody else than the player fires. The original turned the
 * rocket around its own axis instead of up and down. In: a0 the matrix to fill, a1 the target, s2 shooter, s3 start, f22 how long the
 * button was held. Out: the matrix, f31 speed. */
__asm__(
    ".set push\n.set noreorder\n.set noat\n.set hardfloat\n"
    ".globl hooks_start\nhooks_start:\n"
    ".globl marker_hook\nmarker_hook:\n"
    "addiu $sp, $sp, -0x60\n"
    "sd $ra, 0x00($sp)\nsd $4, 0x08($sp)\nsd $5, 0x10($sp)\nsd $6, 0x18($sp)\nsd $10, 0x20($sp)\nsd $11, 0x28($sp)\n"
    "swc1 $f12, 0x30($sp)\nswc1 $f13, 0x34($sp)\nswc1 $f14, 0x38($sp)\nswc1 $f15, 0x3c($sp)\n"
    "move $4, $7\nmove $5, $8\n"
    "jal marker_colour\nmove $6, $9\n"
    "andi $7, $2, 0xff\nsrl $8, $2, 8\nandi $8, $8, 0xff\nsrl $9, $2, 16\nandi $9, $9, 0xff\n"
    "ld $ra, 0x00($sp)\nld $4, 0x08($sp)\nld $5, 0x10($sp)\nld $6, 0x18($sp)\nld $10, 0x20($sp)\nld $11, 0x28($sp)\n"
    "lwc1 $f12, 0x30($sp)\nlwc1 $f13, 0x34($sp)\nlwc1 $f14, 0x38($sp)\nlwc1 $f15, 0x3c($sp)\n"
    "j 0x0016c4b0\naddiu $sp, $sp, 0x60\n"

    /* in front of CCoronas::RegisterCorona for explosions: a1 to a3 are red, green and blue; what stands on the stack stays */
    ".globl explosion_corona\nexplosion_corona:\n"
    "addiu $sp, $sp, -0x60\n"
    "sd $ra, 0x00($sp)\nsd $4, 0x08($sp)\nsd $8, 0x10($sp)\nsd $9, 0x18($sp)\nsd $10, 0x20($sp)\nsd $11, 0x28($sp)\n"
    "swc1 $f12, 0x30($sp)\nswc1 $f13, 0x34($sp)\nswc1 $f14, 0x38($sp)\nswc1 $f15, 0x3c($sp)\n"
    "move $4, $5\nmove $5, $6\n"
    "jal explosion_colour\nmove $6, $7\n"
    "andi $5, $2, 0xff\nsrl $6, $2, 8\nandi $6, $6, 0xff\nsrl $7, $2, 16\nandi $7, $7, 0xff\n"
    "ld $ra, 0x00($sp)\nld $4, 0x08($sp)\nld $8, 0x10($sp)\nld $9, 0x18($sp)\nld $10, 0x20($sp)\nld $11, 0x28($sp)\n"
    "lwc1 $f12, 0x30($sp)\nlwc1 $f13, 0x34($sp)\nlwc1 $f14, 0x38($sp)\nlwc1 $f15, 0x3c($sp)\n"
    "j 0x0027dd80\naddiu $sp, $sp, 0x60\n"
    /* in front of CPointLights::AddLight for explosions: f13 to f15 are red, green and blue from 0 to 1 */
    ".globl explosion_light\nexplosion_light:\n"
    "addiu $sp, $sp, -0x40\n"
    "sd $ra, 0x00($sp)\nsd $4, 0x08($sp)\nsd $5, 0x10($sp)\nsd $6, 0x18($sp)\nsd $7, 0x20($sp)\nsd $8, 0x28($sp)\n"
    "swc1 $f12, 0x30($sp)\n"
    "li $4, 0xff\nmove $5, $4\n"
    "jal explosion_colour\nmove $6, $4\n"
    "andi $3, $2, 0xff\nmtc1 $3, $f13\nsrl $3, $2, 8\nandi $3, $3, 0xff\nmtc1 $3, $f14\n"
    "srl $3, $2, 16\nandi $3, $3, 0xff\nmtc1 $3, $f15\nlui $3, 0x3b80\nmtc1 $3, $f0\nnop\n"  /* 1/256 */
    "cvt.s.w $f13, $f13\ncvt.s.w $f14, $f14\ncvt.s.w $f15, $f15\n"
    "mul.s $f13, $f13, $f0\nmul.s $f14, $f14, $f0\nmul.s $f15, $f15, $f0\n"
    "ld $ra, 0x00($sp)\nld $4, 0x08($sp)\nld $5, 0x10($sp)\nld $6, 0x18($sp)\nld $7, 0x20($sp)\nld $8, 0x28($sp)\n"
    "lwc1 $f12, 0x30($sp)\n"
    "j 0x0040e1d0\naddiu $sp, $sp, 0x40\n"

    /* in front of CCoronas::RegisterCorona for lamps: a0 is the lamp, a1 to a3 are red, green and blue */
    ".globl lamp_corona\nlamp_corona:\n"
    "addiu $sp, $sp, -0x60\n"
    "sd $ra, 0x00($sp)\nsd $4, 0x08($sp)\nsd $8, 0x10($sp)\nsd $9, 0x18($sp)\nsd $10, 0x20($sp)\nsd $11, 0x28($sp)\n"
    "swc1 $f12, 0x30($sp)\nswc1 $f13, 0x34($sp)\nswc1 $f14, 0x38($sp)\nswc1 $f15, 0x3c($sp)\n"
    "move $3, $4\nmove $4, $5\nmove $5, $6\nmove $6, $7\n"
    "jal lamp_colour\nmove $7, $3\n"
    "andi $5, $2, 0xff\nsrl $6, $2, 8\nandi $6, $6, 0xff\nsrl $7, $2, 16\nandi $7, $7, 0xff\n"
    "ld $ra, 0x00($sp)\nld $4, 0x08($sp)\nld $8, 0x10($sp)\nld $9, 0x18($sp)\nld $10, 0x20($sp)\nld $11, 0x28($sp)\n"
    "lwc1 $f12, 0x30($sp)\nlwc1 $f13, 0x34($sp)\nlwc1 $f14, 0x38($sp)\nlwc1 $f15, 0x3c($sp)\n"
    "j 0x0027dd80\naddiu $sp, $sp, 0x60\n"
    /* in front of CPointLights::AddLight for lamps: f13 to f15 are red, green and blue from 0 to 1 */
    ".globl lamp_light\nlamp_light:\n"
    "addiu $sp, $sp, -0x40\n"
    "sd $ra, 0x00($sp)\nsd $4, 0x08($sp)\nsd $5, 0x10($sp)\nsd $6, 0x18($sp)\nsd $7, 0x20($sp)\nsd $8, 0x28($sp)\n"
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
    "ld $ra, 0x00($sp)\nld $4, 0x08($sp)\nld $5, 0x10($sp)\nld $6, 0x18($sp)\nld $7, 0x20($sp)\nld $8, 0x28($sp)\n"
    "lwc1 $f12, 0x30($sp)\n"
    "j 0x0040e1d0\naddiu $sp, $sp, 0x40\n"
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
    "j 0x003899b0\naddiu $sp, $sp, 0x60\n"

    ".globl laser_dot\nlaser_dot:\n" /* a0 to a2: red, green, blue; f12 to f17 and a3, t0 stay */
    "addiu $sp, $sp, -0x40\n"
    "sd $ra, 0x00($sp)\nsd $7, 0x08($sp)\nsd $8, 0x10($sp)\n"
    "swc1 $f12, 0x18($sp)\nswc1 $f13, 0x1c($sp)\nswc1 $f14, 0x20($sp)\nswc1 $f15, 0x24($sp)\nswc1 $f16, 0x28($sp)\n"
    "jal laser_colour\nswc1 $f17, 0x2c($sp)\n"
    "andi $4, $2, 0xff\nsrl $5, $2, 8\nandi $5, $5, 0xff\nsrl $6, $2, 16\nandi $6, $6, 0xff\n"
    "ld $ra, 0x00($sp)\nld $7, 0x08($sp)\nld $8, 0x10($sp)\n"
    "lwc1 $f12, 0x18($sp)\nlwc1 $f13, 0x1c($sp)\nlwc1 $f14, 0x20($sp)\nlwc1 $f15, 0x24($sp)\nlwc1 $f16, 0x28($sp)\n"
    "lwc1 $f17, 0x2c($sp)\n"
    "j 0x003a03a8\naddiu $sp, $sp, 0x40\n"

    ".globl npc_rocket\nnpc_rocket:\n"
    "move $2, $5\n"
    "lwc1 $f1, 0($19)\nlwc1 $f2, 4($19)\nlwc1 $f3, 8($19)\n"
    "swc1 $f1, 0x30($4)\nswc1 $f2, 0x34($4)\n"
    "beqz $2, 1f\nswc1 $f3, 0x38($4)\n"
    "lui $3, 0x3eb3\nori $3, $3, 0x3333\nmtc1 $3, $f4\nlui $3, 0x3e19\nori $3, $3, 0x999a\nmtc1 $3, $f5\nnop\n"
    "mul.s $f4, $f4, $f22\nadd.s $f31, $f4, $f5\n"                  /* as fast as the original made it: 0.35 * f22 + 0.15 */
    "lwc1 $f4, 0x30($2)\nlwc1 $f5, 0x34($2)\nlwc1 $f6, 0x38($2)\n"
    "sub.s $f4, $f4, $f1\nsub.s $f5, $f5, $f2\nsub.s $f6, $f6, $f3\n"
    "mul.s $f7, $f4, $f4\nmul.s $f8, $f5, $f5\nadd.s $f7, $f7, $f8\n"  /* f7: distance along the ground, squared */
    "lui $3, 0x3f80\nmtc1 $3, $f9\nnop\nc.olt.s $f7, $f9\nnop\nbc1f 2f\nnop\n"
    "1:\n" /* nobody to aim at, or too close: straight ahead */
    "lwc1 $f4, 0x10($18)\nlwc1 $f5, 0x14($18)\nmtc1 $0, $f6\n"
    "mul.s $f7, $f4, $f4\nmul.s $f8, $f5, $f5\nadd.s $f7, $f7, $f8\n"
    "2:\n"
    "mul.s $f8, $f6, $f6\nadd.s $f8, $f8, $f7\n"
    ".word 0x460701c4\n.word 0x46080204\n" /* sqrt.s $f7, $f7 and sqrt.s $f8, $f8: the PS2 writes them in its own way */
    "div.s $f1, $f5, $f7\nneg.s $f2, $f4\ndiv.s $f2, $f2, $f7\n"   /* right: across the direction, level */
    "div.s $f4, $f4, $f8\ndiv.s $f5, $f5, $f8\ndiv.s $f6, $f6, $f8\n" /* forward */
    "swc1 $f1, 0x00($4)\nswc1 $f2, 0x04($4)\nsw $0, 0x08($4)\n"
    "swc1 $f4, 0x10($4)\nswc1 $f5, 0x14($4)\nswc1 $f6, 0x18($4)\n"
    "mul.s $f7, $f2, $f6\nswc1 $f7, 0x20($4)\n"
    "mul.s $f7, $f1, $f6\nneg.s $f7, $f7\nswc1 $f7, 0x24($4)\n"
    "mul.s $f7, $f1, $f5\nmul.s $f8, $f2, $f4\nsub.s $f7, $f7, $f8\n"
    "jr $ra\nswc1 $f7, 0x28($4)\n"

    /* An animation of a weapon that its set does not have, or a set that is not loaded yet. The original reads past the end of
       the set. The last one of the set does instead, or one of the first set, which is always there. In place of the
       original's function. $4: the set {block, animations, count, its number}, $5: the number of the animation. */
    ".globl anim_lookup\nanim_lookup:\n"
    "addiu $sp, $sp, -0x20\nsd $ra, 0x00($sp)\nsd $4, 0x08($sp)\nlui $2, 0x49\nlw $2, -0xfb8($2)\nbnez $2, 1f\nsd $5, 0x10($sp)\n"
    "jal 0x0046fe00\nnop\nlui $2, 0x49\nlw $2, -0xfb8($2)\n"
    "1:\nld $ra, 0x00($sp)\nld $4, 0x08($sp)\nld $5, 0x10($sp)\naddiu $sp, $sp, 0x20\n"
    "lw $6, 0xc($2)\n"                                                 /* the list of kinds of sets, 56 bytes each */
    "lw $3, 0xc($4)\nsll $7, $3, 6\nsll $3, $3, 3\nsubu $3, $7, $3\naddu $3, $3, $6\nlw $3, 0x28a0($3)\n"
    "subu $5, $5, $3\nlw $2, 8($4)\nsltu $3, $5, $2\nbnez $3, 3f\nnop\n"
    "bnez $2, 2f\nnop\n"
    "lui $3, 1\naddu $3, $3, $6\nlw $4, 0x14c($3)\nlw $2, 8($4)\nsltu $3, $5, $2\nbnez $3, 3f\nnop\n"
    "2:\naddiu $5, $2, -1\n"
    "3:\nlw $2, 4($4)\nsll $6, $5, 6\nsll $5, $5, 2\naddu $2, $2, $6\njr $31\naddu $2, $2, $5\n"

    ".globl font_hook\nfont_hook:\n"
    "j font_colour\nmove $5, $31\n"

    ".globl rectangle_hook\nrectangle_hook:\n" /* a0 the rectangle, a1 its colour */
    "addiu $sp, $sp, -0x20\nsd $ra, 0x00($sp)\nsd $4, 0x08($sp)\nsd $6, 0x10($sp)\n"
    "jal rectangle_colour\nmove $4, $5\n"
    "move $5, $2\n"
    "ld $ra, 0x00($sp)\nld $4, 0x08($sp)\nld $6, 0x10($sp)\naddiu $sp, $sp, 0x20\n"
    "addiu $sp, $sp, -0x10\nj 0x003e0b18\nmove $9, $6\n"

    ".globl digits_hook\ndigits_hook:\n" /* s7: 0 = clock, 1 = money; the colour in a1 to a3 is always white */
    "move $5, $8\n"
    "j digits_colour\nmove $6, $23\n"

    ".globl disguise_hook\ndisguise_hook:\n" /* s7: the name the file, and its texture, are looked up with; a1 is the same */
    "addiu $sp, $sp, -0x20\nsd $ra, 0x00($sp)\nsd $4, 0x08($sp)\nsd $6, 0x10($sp)\nsd $7, 0x18($sp)\n"
    "move $5, $20\n"    /* s4: the number of the model */
    "jal disguise\nmove $4, $23\n"
    "move $23, $2\nmove $5, $2\n"
    "ld $ra, 0x00($sp)\nld $4, 0x08($sp)\nld $6, 0x10($sp)\nld $7, 0x18($sp)\n"
    "j find_person\naddiu $sp, $sp, 0x20\n"

    /* A file for the films is a body, and one for the streets is a list: what can be hit, and the body. Where only a body is
     * wanted, take it out of the list. a1: the file; the first byte of a body is a 2, and a list begins with an address */
    ".globl body_hook\nbody_hook:\n"
    "lbu $2, 0($5)\nli $3, 2\nbeq $2, $3, 1f\nnop\nlw $5, 4($5)\n"
    "1: lbu $2, 0($5)\nbne $2, $3, 2f\nnop\n"
    "addiu $sp, $sp, -0x20\nsd $ra, 0x00($sp)\nsd $4, 0x08($sp)\nsd $5, 0x10($sp)\nsd $6, 0x18($sp)\n"
    "jal fit_body\nnop\n"
    "ld $ra, 0x00($sp)\nld $4, 0x08($sp)\nld $5, 0x10($sp)\nld $6, 0x18($sp)\naddiu $sp, $sp, 0x20\n"
    "2: addiu $sp, $sp, -0x10\nj 0x001072e8\nsd $16, 0($sp)\n"

    /* The same for people on the street, who are loaded with a list. What the films know of a body does not matter there */
    ".globl person_hook\nperson_hook:\n"
    "lbu $2, 0($5)\nli $3, 2\nbne $2, $3, 1f\nnop\n"
    "addiu $sp, $sp, -0x20\nsd $ra, 0x00($sp)\nsd $4, 0x08($sp)\nsd $6, 0x10($sp)\n"
    "jal film_person\nmove $4, $5\nmove $5, $2\n"
    "ld $ra, 0x00($sp)\nld $4, 0x08($sp)\nld $6, 0x10($sp)\naddiu $sp, $sp, 0x20\n"
    "1: addiu $sp, $sp, -0x40\nj 0x00328da8\nsd $20, 0x20($sp)\n"
    ".globl plain_body\nplain_body:\naddiu $sp, $sp, -0x10\nj 0x001072e8\nsd $16, 0($sp)\n"

    /* rows of three floats, 16 bytes apart, by the axes of a matrix. a0 what comes out, a1 the rows, a2 the matrix, a3 how many */
    ".globl turn\nturn:\n"
    "1:\nlwc1 $f0, 0($5)\nlwc1 $f1, 4($5)\nlwc1 $f2, 8($5)\n"
    "lwc1 $f3, 0x00($6)\nlwc1 $f4, 0x10($6)\nlwc1 $f5, 0x20($6)\n"
    "mul.s $f3, $f3, $f0\nmul.s $f4, $f4, $f1\nmul.s $f5, $f5, $f2\nadd.s $f3, $f3, $f4\nadd.s $f3, $f3, $f5\nswc1 $f3, 0($4)\n"
    "lwc1 $f3, 0x04($6)\nlwc1 $f4, 0x14($6)\nlwc1 $f5, 0x24($6)\n"
    "mul.s $f3, $f3, $f0\nmul.s $f4, $f4, $f1\nmul.s $f5, $f5, $f2\nadd.s $f3, $f3, $f4\nadd.s $f3, $f3, $f5\nswc1 $f3, 4($4)\n"
    "lwc1 $f3, 0x08($6)\nlwc1 $f4, 0x18($6)\nlwc1 $f5, 0x28($6)\n"
    "mul.s $f3, $f3, $f0\nmul.s $f4, $f4, $f1\nmul.s $f5, $f5, $f2\nadd.s $f3, $f3, $f4\nadd.s $f3, $f3, $f5\nswc1 $f3, 8($4)\n"
    "addiu $4, $4, 0x10\naddiu $5, $5, 0x10\naddiu $7, $7, -1\nbnez $7, 1b\nnop\njr $ra\nnop\n"
    ".globl ratio\nratio:\n"
    "mtc1 $4, $f0\nmtc1 $5, $f1\nnop\ncvt.s.w $f0, $f0\ncvt.s.w $f1, $f1\nnop\nnop\ndiv.s $f0, $f0, $f1\nnop\nmfc1 $2, $f0\njr $ra\nnop\n"

    /* a0 metres, a1 in 1/800 m: how far apart, in 1/1400 m */
    ".globl way\nway:\n"
    "lui $2, 0x3aa3\nori $2, $2, 0xd70a\nlui $3, 0x44af\n"
    "mtc1 $4, $f0\nmtc1 $5, $f1\nmtc1 $2, $f2\nmtc1 $3, $f3\ncvt.s.w $f1, $f1\nmul.s $f1, $f1, $f2\nsub.s $f0, $f0, $f1\nmul.s $f0, $f0, $f3\n"
    ".word 0x46000024\n"     /* cvt.w.s $f0, $f0 */
    "nop\nmfc1 $2, $f0\njr $ra\nnop\n"

    ".globl lips_hook\nlips_hook:\n" /* s3: what moves an actor, s0: its clump */
    "addiu $sp, $sp, -0x10\nsd $ra, 0($sp)\njal 0x00401ad8\nnop\n"
    "move $4, $19\njal lips\nmove $5, $16\nld $ra, 0($sp)\njr $ra\naddiu $sp, $sp, 0x10\n"

    /* the place of a bone that is moved: s3 what is known of it, s4 where it goes to, and the place is on the stack */
    ".globl moved_hook\nmoved_hook:\n"
    "lb $2, 1($19)\nlb $3, 2($19)\nlb $4, 3($19)\nlui $5, 0x3a3b\nori $5, $5, 0x3ee7\n"
    "mtc1 $2, $f3\nmtc1 $3, $f4\nmtc1 $4, $f5\nmtc1 $5, $f6\n"
    "lwc1 $f0, 0x10($sp)\nlwc1 $f1, 0x14($sp)\nlwc1 $f2, 0x18($sp)\n"
    "cvt.s.w $f3, $f3\ncvt.s.w $f4, $f4\ncvt.s.w $f5, $f5\nmul.s $f3, $f3, $f6\nmul.s $f4, $f4, $f6\nmul.s $f5, $f5, $f6\n"
    "add.s $f0, $f0, $f3\nadd.s $f1, $f1, $f4\nadd.s $f2, $f2, $f5\n"
    "swc1 $f0, 0x18($20)\nswc1 $f1, 0x1c($20)\nj 0x001552cc\nswc1 $f2, 0x20($20)\n"

    /* A line that leaves the map: the game takes whatever stands behind its table of 50 x 50 map sectors for a sector,
     * and even writes into it. Outside there is nothing in the way. a0: the sector, 56 bytes */
    ".globl sight_clear\nsight_clear:\n"
    "lui $2, 0x48\nlw $2, 0x6464($2)\nsubu $2, $4, $2\nlui $3, 0x2\nori $3, $3, 0x22e0\nsltu $2, $2, $3\n"
    "bnez $2, 1f\nnop\njr $ra\nli $2, 1\n"
    "1:\naddiu $sp, $sp, -0xb0\nj 0x001918f0\nlui $12, 0x4d\n"
    ".globl sight_hit\nsight_hit:\n"
    "lui $2, 0x48\nlw $2, 0x6464($2)\nsubu $2, $4, $2\nlui $3, 0x2\nori $3, $3, 0x22e0\nsltu $2, $2, $3\n"
    "bnez $2, 1f\nnop\njr $ra\nli $2, 0\n"
    "1:\naddiu $sp, $sp, -0xa0\nj 0x001944c0\n.word 0x7fb00000\n" /* sq s0, 0(sp) */
    ".globl hooks_end\nhooks_end:\n"
    ".set pop\n");

/* ------------------------------------------------------------ test discs only: a script presses the buttons */
s32 pad_read(s32 port, s32 slot, u8 *data) {
    s32 result = game_pad_read(port, slot, data);
    u32 i, buttons = box->pad_buttons;
    static const u8 pressure[12] = {13, 15, 12, 14, 4, 5, 6, 7, 2, 3, 0, 1}; /* the button of each pressure byte */
    if (box->pad_key != PAD_KEY || port)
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
