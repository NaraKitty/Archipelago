/* Grand Theft Auto: Vice City (PS2, SLUS-20552 v1.40) Archipelago add-on.
 *
 * Loaded behind the game's own data through a program header the game ships empty. The game's memory manager is
 * told to begin 32 KB later. Everything here runs on the game's main thread.
 *
 * What the game has to do itself (weapons, cars, weather) is ordered from a script thread, see patching/world.py. */
#include "mailbox.h"

#define box ((volatile struct mailbox *)MAILBOX_ADDRESS)

__attribute__((section(".config"), used)) const volatile struct seed_config config = {
    {'G', 'T', 'A', 'V', 'C', 'A', 'P', 0}, 2, 1, {0}, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, {0}, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0};

/* ------------------------------------------------------------ the game */
#define game_process ((void (*)(void))0x0026F760)
#define game_pad_read ((s32 (*)(s32 port, s32 slot, u8 *data))0x001221B8)
#define game_pickup ((u32 (*)(struct pickup *, void *ped, void *car, s32 number))0x00315970)
#define game_help ((void (*)(const u16 *text, u32 quick, u32 forever))0x002D4E20)
#define game_subtitle ((void (*)(const u16 *text, u32 time, u32 flag))0x001945E0)
#define game_big_text ((void (*)(const u16 *text, u32 time, u32 kind))0x001942E0)
#define game_rand ((u32 (*)(void))0x00109B20)
#define game_blip_colour ((u32 (*)(s32 colour, u32 bright))0x00291EE0)
#define game_paint ((void (*)(u8 *model, u32 first, u32 second))0x002ACB90)
#define game_trails ((void (*)(u8 *camera))0x00241320)
#define game_is_player ((u32 (*)(const void *ped))0x001A3D90)
#define game_ped_voice ((u32 (*)(void *audio, u8 *ped, u32 sound))0x002271F0)
#define game_give_weapon ((void (*)(void *ped, u32 weapon, u32 ammunition))0x001B33D0) /* loads its model first */
#define game_choose_weapon ((void (*)(void *ped, u32 weapon))0x001B2E60)
#define game_goods ((u32 (*)(u32 model, s32 number))0x003125C0)
#define game_weapon_slot ((s32 (*)(void *ped, u32 weapon))0x001B3130)
#define game_sound ((void (*)(u32 audio, u32 sound, u32 what))0x002390E0)
#define SOUNDS 0x004B0734
#define BOUGHT 0x4D
#define FIRST_MODEL 270
#define SELECTED 0x628                          /* in a person: the slot of the weapon in the hand */
#define game_weapon ((const s32 *(*)(u32 weapon))0x001595C0)
#define game_forget_plan ((void (*)(u8 *ped))0x002FE7F0)
#define game_walk_on ((void (*)(u8 *ped, s32 direction))0x001ACFF0)
#define game_pass_time ((void (*)(u32 minutes))0x002CAB30)
#define game_new_pickup ((u32 (*)(const u32 *where, u32 model, u32 type, u32 amount, u32 rate, u32 first, const char *text))0x003179F0)
#define game_end_remote ((void (*)(void))0x0033CC90)
#define game_read_slots ((void (*)(u32 card, u32 port))0x004097B0)
#define game_save_slot ((void (*)(u32 card, u32 slot))0x004094C0)
#define game_stop_clock ((void (*)(void))0x0029D390)
#define game_go_on_clock ((void (*)(void))0x0029D500)

#define VARIABLES ((volatile s32 *)0x0054B580) /* the script's global variables */
#define ON_MISSION VARIABLES[313]
#define MONEY (*(volatile s32 *)0x005C6F5C)
#define FILM (*(volatile u8 *)0x004B1638)      /* a cutscene is running */
#define FADE (*(volatile u32 *)0x005B1328)     /* 0.0 = the picture is clear */
#define TIMER (*(volatile s32 *)0x004B0DCC)    /* the time played, in milliseconds */
#define PAD_0 0x005C0380
#define NO_CONTROL (*(volatile u16 *)(PAD_0 + 0x6E)) /* the player cannot move: a scripted scene */
#define HELP_STATE (*(volatile s32 *)0x004B10FC) /* 0 = no help message on screen */
#define TRAILS_ON (*(volatile u8 *)0x004AEE0C) /* Trails in the display settings */
#define GLOW ((volatile u8 *)0x0043B900)       /* the glow of the pickups: red, green, blue, 0, 1.0 */
#define GLOWS 44

/* where things stand in the game's records */
#define PED_POSITION 0x30
#define ENTITY_KIND 0x48     /* 3 bits kind, 5 bits state */
#define ENTITY_MODEL 0x54
#define PED_IN_CAR 0x3C0
#define PED_CAR 0x3BC
#define CAR_KIND(car) (*(volatile u32 *)(*(u8 *volatile *)((car) + 0x120) + 0xCC) & 0xF0000) /* 0 = on four wheels */
#define ON_TWO_WHEELS 0x10000

struct pickup {
    u32 x, y, z;
    u32 rest[6]; /* earnings, objects, amount, timer, ... */
    u16 id;
    char text[8];
    u8 type, gone, bits[4];
};
#define PACKAGE 6   /* pickup type: hidden package */
#define PACKAGES (*(volatile s32 *)0x005C6F64)  /* how many the player has; saved with the game */
#define PACKAGE_PRIZE 100000                    /* what the game pays for all of them */
#define GARAGE_TEXT_END (*(volatile s32 *)0x004B1548) /* "Hidden Package 3 of 100" is shown until then */

/* our own script variables: the order of the first STATE_FIELDS in patching/missions.py */
#define GUNS 48     /* more than any weapon has as its number */
struct own {
    s32 items, seed, goal, slot, alive, dead, order, value, extra, model, riot, layout, wide, tool, pick, parked, shop,
        look, held_health, held_armour, held_gun[GUNS], ending;
};
#define own ((volatile struct own *)(VARIABLES + config.variables))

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
    if (!queue_length || HELP_STATE)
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
    game_help(shown, queue_length != 0, 0); /* 1 = shorter, because the next one waits */
}

/* What was sent, without waiting for the help box: as a subtitle, or in large letters. The game keeps the address of a text and
 * not the text itself, so each has a place of its own. A large text waits until the game's own of that kind is gone. */
#define BIG_TEXT(kind) (*(const u16 *volatile *)(0x004E2150 + (kind) * 0xB0))
#define BIG_KINDS 6
#define NOTE_TIME 5000

static u32 put_note(void) {
    static u16 subtitle[TEXT_SIZE], big[TEXT_SIZE];
    u32 kind = (box->text_style - TEXT_BIG) % BIG_KINDS, i;
    u16 *to = box->text_style == TEXT_SUBTITLE ? subtitle : big;
    if (to == big && BIG_TEXT(kind))
        return 0;
    for (i = 0; i < TEXT_SIZE - 1 && box->text[i]; i++) {
        to[i] = (u8)box->text[i];
        PAD_LOOP;
    }
    to[i] = 0;
    if (to == subtitle)
        game_subtitle(subtitle, NOTE_TIME, 1);
    else
        game_big_text(big, NOTE_TIME, kind);
    return 1;
}

/* ------------------------------------------------------------ colours */
#define PAUSED (*(volatile u8 *)0x004B0DE8) /* the pause menu is open */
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

/* The wanted stars: one that counts, one that flashes because of a mission, one that does not count. */
#define STAR_ON 0xF7C261u
#define STAR_FLASH 0xBC8D3Eu
#define STAR_OFF 0x82591Bu

/* In place of the colour constructor in the drawing of the display. */
u8 *hud_colour(u8 *to, u32 red, u32 green, u32 blue, u32 alpha) {
    u32 r = red & 255, g = green & 255, b = blue & 255;
    if ((r | g << 8 | b << 16) == 0x85CF00) { /* the money: on every picture that has the display */
        if (box->frames - display_seen > 5)
            display_turn += 500 + game_rand() % 536; /* it was hidden and is back */
        display_seen = box->frames;
    }
    if (config.hud && r + g + b > 60) { /* shadows stay dark */
        u32 was = r | g << 8 | b << 16, off = was == STAR_OFF, half = was == STAR_FLASH;
        u32 n = new_colour(config.hud, off || half ? STAR_ON : was);
        if (half)
            n = n >> 1 & 0x7F7F7F;
        if (off)
            n = n >> 2 & 0x3F3F3F;
        r = n & 255;
        g = n >> 8 & 255;
        b = n >> 16 & 255;
    }
    to[0] = r;
    to[1] = g;
    to[2] = b;
    to[3] = alpha;
    return to;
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

static u8 *put_colour(u8 *to, u32 n, u32 alpha) {
    to[0] = n & 255;
    to[1] = n >> 8 & 255;
    to[2] = n >> 16 & 255;
    to[3] = alpha;
    return to;
}

/* In place of the colour constructor for the texts, bars and what is selected in the menu. */
u8 *menu_made(u8 *to, u32 red, u32 green, u32 blue, u32 alpha) {
    return put_colour(to, menu_colour((red & 255) | (green & 255) << 8 | (blue & 255) << 16), alpha);
}

/* In place of the colour constructor for the bar of a loading screen. No frames pass while the game loads: a rainbow moves with
 * the bar, and other colours are new ones with every loading. */
u8 *bar_colour(u8 *to, u32 red, u32 green, u32 blue, u32 alpha) {
    static u32 loading, drawn, turn;
    u32 r = red & 255, g = green & 255, b = blue & 255, most = r > g ? r : g, n = r | g << 8 | b << 16;
    if (most < b)
        most = b;
    if (!config.menu || !most)
        return put_colour(to, n, alpha);
    if (!drawn || loading != box->frames) {
        u32 ticks; /* the processor's clock: a disc that was just started has no other chance */
        __asm__ volatile("mfc0 %0, $9" : "=r"(ticks));
        turn = mix(ticks);
        loading = box->frames;
    }
    drawn++;
    if (config.menu == COLOUR_RAINBOW)
        n = colour_of((turn + drawn * 8 + mix(n) % 512) % 1536);
    else
        n = colour_of(((config.menu == COLOUR_RELOAD ? turn : config.seed_mark) + mix(n)) % 1536);
    if (most < 100) /* the part that is still empty stays dark */
        n = n >> 2 & 0x3F3F3F;
    return put_colour(to, n, alpha);
}

u32 blip_colour(s32 colour, u32 bright) {
    u32 n, was = game_blip_colour(colour, bright);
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

/* Trails: the last picture shines through the new one, in the colour of the hour. Here it gets the colour of the
 * display settings, as strong as the hour's own: the pictures are added up again and again, so more would be blinding.
 * The pictures of a rifle's scope, a camera and a death have kinds of their own and stay as they are, and so does the
 * picture without Trails. */
#define BLUR(camera, field) (*(volatile s32 *)((camera) + (field)))
void trails(u8 *camera) {
    if (config.trails && TRAILS_ON && BLUR(camera, 0xA8) == 2) {
        u32 n = new_colour(config.trails, 500), red = n & 255, green = n >> 8 & 255, blue = n >> 16 & 255;
        u32 full = red > green ? red : green, most = BLUR(camera, 0xA4);
        if (most < (u32)BLUR(camera, 0xA0))
            most = BLUR(camera, 0xA0);
        if (most < (u32)BLUR(camera, 0x9C))
            most = BLUR(camera, 0x9C);
        if (full < blue)
            full = blue;
        if (full) {
            BLUR(camera, 0xA4) = red * most / full;
            BLUR(camera, 0xA0) = green * most / full;
            BLUR(camera, 0x9C) = blue * most / full;
        }
    }
    game_trails(camera);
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

void paint(u8 *model, u32 first, u32 second) {
    if (config.vehicles != COLOUR_RAINBOW) {
        game_paint(model, first, second);
        return;
    }
    game_paint(model, 1, 1); /* number 1 of the colour list is white */
    tint((u8 **)(model + 0x94), new_colour(COLOUR_RAINBOW, (first & 255) + 400));
    tint((u8 **)(model + 0xF4), new_colour(COLOUR_RAINBOW, (second & 255) + 700));
}

/* ------------------------------------------------------------ peds */
/* Somebody else's voice */
u32 ped_voice(void *audio, u8 *ped, u32 sound) {
    volatile s16 *model = (volatile s16 *)(ped + ENTITY_MODEL);
    s16 was = *model;
    u32 result;
    if (config.voice_table && (u16)was < 128 && !(game_is_player(ped) & 255))
        *model = ((const u8 *)config.voice_table)[was];
    result = game_ped_voice(audio, ped, sound);
    *model = was;
    return result;
}

/* Which file is loaded for a special character. Names are compared without looking at capital letters. */
static u32 same(const char *a, const char *b) {
    u32 i;
    for (i = 0; i < 8; i++) {
        if ((a[i] ^ b[i]) & 0xDF)
            return 0;
        if (!a[i])
            return 1;
    }
    return 1;
}

/* One of the player's outfits, or its double for the films? */
static u32 outfit(const char *name, const char *kind) {
    u32 i;
    for (i = 0; kind[i]; i++) {
        if ((name[i] ^ kind[i]) & 0xDF)
            return 0;
        PAD_LOOP;
    }
    return 1;
}

static u32 wanted_look(void) {
    return config.variables ? (u32)own->look % LOOKS : 0;
}

static u32 worn;    /* the look whose body was loaded last */

const char *disguise(const char *name) {
    const struct swap *swap = (const struct swap *)config.swap_table;
    u32 i;
    for (i = 0; i < config.swap_count; i++, swap++) {
        if (same(swap->name, name))
            return swap->file;
    }
    if (config.looks) {
        const struct look *look = (const struct look *)swap + wanted_look();
        /* PLAYER, PLAYER2 ... PLAYER9, PLAY10, PLAY11; '*': the name change_look() gives, and which a save made then keeps */
        if (name[0] == '*' || outfit(name, "PLAY")) {
            worn = wanted_look();
            return look->body;
        }
        if (outfit(name, "CSPLAY"))
            return look->head;
    }
    return name;
}

/* People from the street in the parts of the story's characters. The original only finds the files of the latter by name, so for
 * the others the file of the ordinary model is taken. */
#define game_find_file ((u32 (*)(void *directory, const char *name, u32 *place, u32 *size))0x00346CB0)
#define MODELS ((u8 **)0x00606490)
#define MODEL_FILE(model) (*(u32 *)(0x0068F60C + 16 * (model)))     /* size << 20 | place */
u32 find_person(void *directory, const char *name, u32 *place, u32 *size) {
    u32 model;
    if (game_find_file(directory, name, place, size))
        return 1;
    for (model = 1; model < 107; model++) {
        if (MODELS[model] && same(name, (const char *)MODELS[model] + 4)) {
            *place = MODEL_FILE(model) & 0xFFFFF;
            *size = MODEL_FILE(model) >> 20;
            return 1;
        }
    }
    return 0;
}

/* A new marker or outfit, a new look: the player's model gets a name nobody has, so that the mission loads it anew. */
static void change_look(void) {
    volatile u8 *model = *(volatile u8 **)0x00606490;
    const struct look *look = (const struct look *)((const struct swap *)config.swap_table + config.swap_count);
    u32 now = wanted_look();
    if (!config.looks || now == worn || !model)
        return;
    if (!same(look[now].body, look[worn].body))
        model[4] = '*';
    worn = now;
}

/* Police with other weapons, and other weapons where somebody died. The game loads the model of either by itself. */
#define EVERY_GUN 15
static const u8 guns[] = {17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 32, 33, /* and the rest: */
                          2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 14, 15, 30, 31};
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

/* What people drop when they die: another weapon, with half as much ammunition as the game gives with it on the street. */
#define STREET_AMMUNITION ((const u16 *)0x0043B860)
#define WEAPON_MODEL 21 /* its place in a weapon's record */
u32 weapon_drop(const u32 *where, u32 model, u32 type, u32 amount, u32 rate, u32 first, const char *text) {
    u32 weapon = pick_weapon(0, 2);
    model = game_weapon(weapon)[WEAPON_MODEL];
    amount = STREET_AMMUNITION[weapon] / 2;
    return game_new_pickup(where, model, type, amount ? amount : 1, rate, first, text);
}

/* A remote-controlled car is gone when it blows up. A car that took its place leaves a wreck, and the game would wait at
 * it for ever. */
#define WRECKED 5
#define REMOTE_CAR (*(u8 *volatile *)0x005C6EC4)
static void leave_wreck(void) {
    u8 *car = REMOTE_CAR;
    if (config.rc_car && car && car[ENTITY_KIND] >> 3 == WRECKED)
        game_end_remote();
}

/* ------------------------------------------------------------ riots
 * The game's cheat writes "enemy of everybody" into the table of the kinds of people, for good, and the table is saved.
 * Here the table is never touched. The people who are on the street are told one by one, and told again how things
 * stand in the table once it is over. */
#define PED_SIZE 0x700
#define PED_POOL (*(struct pool *volatile *)0x004B0B9C)
#define OWN_ENEMIES(kind) ((*(volatile u32 *volatile *)(0x004E3520 + (kind) * 4))[6])
#define WEATHER_PLACE (*(volatile u32 *)0x004B11C8)
#define WEATHER_FORCED (*(volatile s16 *)0x004B11C4)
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
        volatile u32 *mine = (volatile u32 *)(ped + 0x1A0);
        u32 kind = *(volatile u32 *)(ped + 0x3E8), plan = *(volatile u32 *)(ped + 0x178);
        u32 doing = *(volatile u32 *)(ped + 0x258);
        /* only people who walk around by themselves, 1. Those of a script, 2, have their own enemies */
        if (pool->flags[i] & 0x80 || ped[0x174] != 1 || kind < 4 || kind > 20) {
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
        } else if (doing == 1 && !ped[PED_IN_CAR]) {      /* stands around */
            game_walk_on(ped, game_rand() & 7);
            told[i] = 0;
        } else if (doing == 5) {                     /* walks */
            told[i] = 0;
        }
    }
}

static void riots(u32 state) {
    static u32 weather_told, calming;
    u32 place = WEATHER_PLACE & 63, weather, enemies = 0;
    weather = state != STATE_MENU && !ON_MISSION && !FILM && WEATHER_FORCED < 0 && config.riots[place >> 5] >> (place & 31) & 1;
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
 * File 8 is written after every mission that was passed, as soon as the player stands or drives on firm ground. */
#define MISSIONS_PASSED (*(volatile s32 *)0x004B13F8)
#define PLAYER_PED (*(u8 *volatile *)0x005C6EC0)
#define CARD 0x006C7EC0
#define CARD_ANSWER (*(volatile s32 *)(CARD + 0x54))
#define CARD_FINE 0x1B
#define AUTOSAVE_SLOT 7
static u32 saving;

/* A save in a hideout takes six hours. This one takes none. */
void save_time(u32 minutes) {
    if (!saving)
        game_pass_time(minutes);
}

static u32 write_autosave(u8 *ped, u8 *car) {
    volatile u32 *here = (volatile u32 *)(ped + 0x30), *there = (volatile u32 *)(car + 0x30);
    volatile u8 *inside = ped + PED_IN_CAR;
    u32 x = here[0], y = here[1], z = here[2], fine;
    saving = 1;
    if (car) { /* the game only saves a player who is on foot */
        here[0] = there[0];
        here[1] = there[1];
        here[2] = there[2];
        *inside = 0;
    }
    game_read_slots(CARD, 0);
    if (CARD_ANSWER == CARD_FINE) {
        game_save_slot(CARD, AUTOSAVE_SLOT);
    } else {
        game_stop_clock();
        game_go_on_clock();
    }
    fine = CARD_ANSWER == CARD_FINE;
    if (car) {
        here[0] = x;
        here[1] = y;
        here[2] = z;
        *inside = 1;
    }
    saving = 0;
    return fine;
}

/* Helicopters: nobody wants to wake up there. One bit for each model from 152 on. */
static u32 up_or_out(const u8 *car) {
    static const u8 kinds[] = {0x08, 0x00, 0x00, 0x02, 0x00, 0x80, 0x00, 0x00, 0x06, 0x08};
    u32 n = *(const u16 *)(car + ENTITY_MODEL) - 152;
    return n < sizeof kinds * 8 && kinds[n >> 3] >> (n & 7) & 1;
}

static void autosave(u32 state) {
    static s32 passed_seen, height;
    static u32 playing, wish, firm;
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
    if (!wish || state != STATE_FREE || own->order || !ped) {
        firm = 0;
        return;
    }
    car = ped[PED_IN_CAR] ? *(u8 *volatile *)(ped + PED_CAR) : 0;
    change = *(volatile s32 *)((car ? car : ped) + 0x38) - height;
    height += change;
    /* not on a boat or in a helicopter, and not in the air */
    if ((car && CAR_KIND(car) && CAR_KIND(car) != ON_TWO_WHEELS) || (car && up_or_out(car)) || change > 0x8000 || change < -0x8000)
        firm = 0;
    else
        firm++;
    if (wish == 1 && firm == 30) {
        say("Autosave: file 8. Do not remove the memory card.");
        wish = 2;
    } else if (wish == 2 && firm >= 60) {
        wish = 0;
        if (!write_autosave(ped, car))
            say("~h~The autosave did not work. ~w~Is there a memory card with free space in slot 1?");
    }
}

/* ------------------------------------------------------------ widescreen
 * The picture shows more at the sides instead of less above and below. What is drawn on it keeps its shape: it gets
 * three quarters of its width, and stays at the left, in the middle or at the right. */
#define WIDE (*(volatile u8 *)0x004B0A3C)   /* the game's own widescreen setting */
#define TEXT_STYLE 0x0068D5F0
#define STYLE_RIGHT (*(volatile u8 *)(TEXT_STYLE + 0x1A))
#define STYLE_WIDTH 1           /* of the letters; this and the next ones are words */
#define STYLE_SLANT 3
#define STYLE_SLANT_X 4         /* where slanted text has its proper height */
#define STYLE_BORDER 11         /* right border */
#define STYLE_CENTRE_SIZE 12
#define STYLE_RIGHT_BORDER 13   /* left border of text on the right */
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
    if (!WIDE || (left <= F1 && right >= F639))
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
    if (!WIDE)
        return;
    for (i = 0; i < count; i++)
        squeeze(points + 2 * i, AT_LEFT);
}

static const u8 style_words[6] = {STYLE_WIDTH, STYLE_SLANT, STYLE_SLANT_X, STYLE_BORDER, STYLE_CENTRE_SIZE, STYLE_RIGHT_BORDER};
static s32 text_style[6];
u8 text_stays; /* this text belongs to something in the city: only its letters get narrower */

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
    if (text_stays)
        return;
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
    text_stays = 0;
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

static u32 shop_x, shop_y;                      /* the pickup the game is looking at */

/* Is the location at this place done? One that no location belongs to counts as done. */
static u32 been_here(u32 x, u32 y) {
    const struct place *place = (const struct place *)config.place_table;
    u32 i;
    for (i = 0; i < config.place_count; i++, place++) {
        if (place->x == x && place->y == y)     /* without the mark, buying it is no check of this seed */
            return !(place->check & LOGO) || VARIABLES[config.check_variables + ((place->check & 0xFFFF) >> 5)] >> (place->check & 31) & 1;
        PAD_LOOP;
    }
    return 1;
}

/* The player has paid for something that lies in a shop. Returns 0 if the game shall hand over the weapon itself. */
u32 shop_goods(u32 model, s32 number) {
    u32 ours = config.variables && own->seed == (s32)config.seed_mark, got;
    if (ours && config.options & OPTION_FIRST_BUY && !been_here(shop_x, shop_y)) {
        game_sound(SOUNDS, BOUGHT, model - FIRST_MODEL);
        return 1;
    }
    got = game_goods(model, number);                 /* body armour and the like */
    if (!got && ours && config.gun_count) {
        random_gun();
        game_sound(SOUNDS, BOUGHT, model - FIRST_MODEL);
        return 1;
    }
    return got;
}

/* what the logo needs from the game, see logo.h */
#define LOGO_RENDERWARE
#define SCREEN_NEAR (*(volatile u32 *)0x00440000)
#define SCREEN_FAR (*(volatile u32 *)0x00440004)
#define CLIP_NEAR (*(volatile u32 *)0x004B014C)
#define CLIP_FAR (*(volatile u32 *)0x004B0150)
#define game_screen(from, to, wide, high) ((u32 (*)(const u32 *, u32 *, u32 *, u32 *, u32))0x0013CF40)(from, to, wide, high, 1)
#define game_fan ((void (*)(u32 kind, const void *points, u32 count))0x0039BB00)
#define game_draw_state ((void (*)(u32 state, u32 value))0x0039BA50)
#define game_draw_lights ((void (*)(void))0x002BDB30)
#define ENTITY_FLAGS 0x48
#define ENTITY_SEEN 0x40000
#define LOGO_PICKUPS ((const volatile struct pickup *)0x006ACA80)
#define LOGO_PICKUP_COUNT 336
#define LOGO_OBJECT rest[1]
#define LOGO_EXTRA p->rest[2]
#define LOGO_SAME_HEIGHT 1
#define LOGO_REAL(n) (n)
#define LOGO_CHECKS VARIABLES
#define LOGO_OURS (config.variables && own->seed == (s32)config.seed_mark)
#define LOGO_PLAYER (PLAYER_PED + 0x30)
#define LOGO_SOLD (p->type == 1)
#define LOGO_SOLD_OUT (p->type == 7)             /* the sign that says so, in the same place */
#define GAME_GROUND 0x002A2590                 /* x, y, z, was there any?, what is it: how high the ground is */
#include "logo.h"

/* The game's own grey box with "Loading...", for the ground it needs at once: not while the picture is dark or on its way there */
void loading_box(u32 menu, const char *text, u32 full) {
    if ((FADE & 0x7FFFFFFF) < 0x43000000u)
        ((void (*)(u32, const char *, u32))0x00260630)(menu, text, full);
}

/* "Loading..." while the picture stays black, in the handwriting of the game's titles, pink as in Vice City Stories */
#define FADE_COLOUR (*(volatile u8 *)0x004b015c | *(volatile u8 *)0x004b0160 | *(volatile u8 *)0x004b0164)
#define SIGN_DARK ((FADE & 0x7FFFFFFF) >= 0x437E0000u)     /* 254.0 */
#define SIGN_AFTER_FADE 0x002D0190
#define SIGN_FILM FILM
#define SIGN_STYLE() (plainly(0x002CD860, 0), plainly(0x002CD7F0, 0), plainly(0x002CD730, 0), plainly(0x002CD790, 0), \
                      with_points(0x002CD6D0, 0, 0, 0), plainly(0x002CD770, 0), plainly(0x002CD6E0, 0), \
                      plainly(0x002CD5F0, 0), with_points(0x002CD990, 0x3FA66666u, 0x3FC00000u, 0))
#define SIGN_COLOUR(rgba) ((void (*)(const u32 *))0x002CD8A0)(&(rgba))
#define SIGN_RGB 0xB482EDu      /* red 237, green 130, blue 180 */
#define SIGN_PRINT 0x002CE6A0
#define SIGN_LETTER u16
#define SIGN_X 0x44180000u      /* 608 */
#define SIGN_Y 0x41D00000u      /* 26 */
#define SIGN_DONE() plainly(0x002CD750, 0)
#include "sign.h"

/* ------------------------------------------------------------ locations */
u32 pickup_update(struct pickup *p, void *ped, void *car, s32 number) {
    u32 x = p->x, y = p->y, type = p->type, i, got, ours = config.variables && own->seed == (s32)config.seed_mark;
    s32 money = MONEY, packages = PACKAGES;
    const struct place *place = (const struct place *)config.place_table;
    shop_x = x;
    shop_y = y;
    if (type == PACKAGE && ours && config.options & OPTION_COLLECT) {
        PACKAGES = 0;               /* what lies here is no package, and never the last one */
        got = game_pickup(p, ped, car, number);
        PACKAGES = packages;
        if (got)
            GARAGE_TEXT_END = 0;    /* the game says that it was one */
    } else {
        got = game_pickup(p, ped, car, number);
    }
    if (!got || !ours)
        return got;
    if (type == PACKAGE) {
        if (config.options & OPTION_NO_PRIZE && MONEY - money >= PACKAGE_PRIZE)
            MONEY -= PACKAGE_PRIZE;
        if (config.options & OPTION_NO_PACKAGE_MONEY)
            MONEY = money;
    }
    for (i = 0; i < config.place_count; i++, place++) {
        if (place->x == x && place->y == y)
            VARIABLES[config.check_variables + ((place->check & 0xFFFF) >> 5)] |= 1 << (place->check & 31);
        PAD_LOOP;
    }
    return got;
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
        if (check->variable && VARIABLES[check->variable] >= check->least)
            bits[i >> 5] |= 1u << (i & 31);
        PAD_LOOP;
    }
    /* A job's level starts again with every try. What was reached once is kept with the save. */
    for (i = 0; i < CHECK_WORDS; i++) {
        VARIABLES[config.check_variables + i] = bits[i];
        box->checks[i] = bits[i];
    }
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
    if (kind == ITEM_WEAPON)
        own->model = game_weapon(value)[WEAPON_MODEL];
    own->order = kind;
}

/* ------------------------------------------------------------ what waits
 * Health, armour and weapons that come while there is no room for them are not wasted: they wait, in the script's own
 * variables like everything else, and are saved with the game. Health and armour come as soon as half of them is of use,
 * a weapon as soon as nothing else is in its place. */
#define HEALTH_OF(ped) (*(const volatile s32 *)((ped) + 0x368))   /* floats; of two that are not negative the larger one */
#define ARMOUR_OF(ped) (*(const volatile s32 *)((ped) + 0x36C))   /* is the larger number as well */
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
#define MOST_HEALTH (*(const volatile u8 *)0x005C6FFF)

static u32 room_for_health(const u8 *ped) {
    s32 health = HEALTH_OF(ped);
    return health > 0 && health <= as_float(MOST_HEALTH - 50);
}

static u32 room_for_armour(const u8 *ped) {
    return HEALTH_OF(ped) > 0 && ARMOUR_OF(ped) <= FLOAT_50;
}

static u32 room_for_gun(u8 *ped, u32 weapon) {
    s32 place = game_weapon_slot(ped, weapon);
    const volatile u32 *there = (const volatile u32 *)(ped + 0x41C + 0x18 * place); /* weapon, what it does, in the clip, all */
    if (*(const volatile u16 *)0x004B1350 == 1)     /* a rampage: its weapon is taken away again, and the old one comes back */
        return 0;
    if (VARIABLES[915] || (ON_MISSION && there[0] == weapon)) /* a detector took them, or a mission lends this one */
        return 0;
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
static void collect(s32 most) {
    if (PACKAGES >= most)
        return;
    PACKAGES++;
    if (PACKAGES == most && !(config.options & OPTION_NO_PRIZE))
        MONEY += PACKAGE_PRIZE;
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
        collect((s32)box->item_extra);
    else if (kind)
        order(kind, value, box->item_extra);
    say(box->item_text);
    if (waits && box->item_text[0])
        say("It waits until you have room for it.");
    own->items++; /* stands in the same variables, so it is saved and loaded together with what it gave */
}

/* After a death a taxi waits at the hospital, with a mark on the map. Such a mark is saved but its taxi is not, and the
 * game does not ask whether what a mark belongs to is still there. */
#define VEHICLE_POOL (*(struct pool *volatile *)0x004B0BA0)
#define OBJECT_POOL (*(struct pool *volatile *)0x004B0BAC)
#define MARKS ((volatile struct mark *)0x005C1160)
#define MOST_MARKS 75

struct mark {
    u32 colour, kind; /* 1 car, 2 person, 3 object */
    s32 handle;       /* place * 256 + flags of that place */
    u8 rest[0x1B], used, more[0x10];
};

static void old_marks(void) {
    u32 i;
    for (i = 0; i < MOST_MARKS; i++) {
        volatile struct mark *mark = &MARKS[i];
        const struct pool *pool = mark->kind == 1 ? VEHICLE_POOL : mark->kind == 2 ? PED_POOL : OBJECT_POOL;
        if (!mark->used || mark->kind < 1 || mark->kind > 3 || !pool)
            continue;
        if (mark->handle < 0 || (mark->handle >> 8) >= (s32)pool->size || pool->flags[mark->handle >> 8] != (mark->handle & 0xff))
            mark->used = 0;
    }
}

/* The game reads a file once to add it all up before it loads it, when it starts and in the menu. This stands where it
 * looks at the first part, and spoils the sum if the file was made with another seed or with another build of this one:
 * such a file counts as unreadable, so that a new game starts. */
#define FILE_PART 0x005B21C0                    /* the part that was read last */
#define FILE_SUM (*(volatile u32 *)0x004B18D8)
#define FILE_SCRIPT 0x00524353u                 /* "SCR", in front of the script's variables */
static u32 foreign_save, wide_known;

void save_check(u32 *to, const u32 *from) {
    const volatile u32 *script = (const volatile u32 *)(FILE_PART + 0x110);
    u32 place = 3 + config.variables;
    *to = *from;
    wide_known = 0;
    foreign_save = script[0] != FILE_SCRIPT || script[2] < (place + 9) * 4 || script[place + 1] != config.seed_mark
        || script[place + 11] != config.layout; /* own->seed, own->layout */
    if (foreign_save)
        FILE_SUM = FILE_SUM + 1;
}

/* Widescreen is what the player chose in the menu. It is saved with the game, and comes back with it. The client has the
 * emulator show the picture in the same shape. */
static void widescreen(u32 state) {
    static s32 last;
    u32 passed = TIMER - last;
    last = TIMER;
    if (state == STATE_MENU || passed > 5000) { /* another game was loaded */
        wide_known = 0;
    }
    if (state != STATE_MENU) {
        if (wide_known)
            own->wide = (WIDE != 0) + 1;
        else if (own->wide)
            WIDE = own->wide - 1;
        wide_known = 1;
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
        say("The save on the memory card belongs to ~h~another seed~w~ or version. It was not loaded.");
    }
    if (box->text_put != box->text_got) {
        if (!box->text_style || now == STATE_MENU) {
            say(box->text);
            box->text_got = box->text_put;
        } else if (!(FILM || FADE & 0x7FFFFFFF) && put_note()) {
            box->text_got = box->text_put;
        }
    }
    box->state = now;
    box->save_seed = now == STATE_MENU ? 0 : own->seed;
    box->items = now == STATE_MENU ? 0 : own->items;
    box->refreshed++;
    return now;
}

static u8 *own_car(void) {
    const volatile u8 *ped = PLAYER_PED;
    return ped && ped[PED_IN_CAR] ? *(u8 *const volatile *)(ped + PED_CAR) : 0;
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

/* The ice cream job with another vehicle: its horn starts and stops the jingle. */
#define TOOL_JINGLE 1

u32 has_jingle(const u8 *car) {
    return own->tool == TOOL_JINGLE && car == own_car();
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
    change_look();
    leave_wreck();
    old_marks();
    rides();
    game_process();
}

/* The colours of the items in our messages, by kind: important, useful, junk, trap. The games' own codes for colours are
 * other ones in every game, so the letters ] ^ _ ` get these; no game uses them between two ~. */
const u32 kind_colours[4] = {0xFFFF78C0, 0xFFFF9050, 0xFFE8E800, 0xFF4555FF};

/* ------------------------------------------------------------ hooks written by hand
 * marker_hook stands in front of C3dMarkers::PlaceMarker, whose floating point arguments have to survive.
 *
 * npc_rocket builds the flight direction of a rocket somebody else than the player fires. The original turned the
 * rocket around its own axis instead of up and down. In: s2 shooter, sp+0xe0 start, f24 how long the button was held.
 * Out: the matrix at sp+0xa0, f22 speed. */
__asm__(
    ".set push\n.set noreorder\n.set noat\n.set hardfloat\n"
    ".globl marker_hook\nmarker_hook:\n"
    "addiu $sp, $sp, -0x60\n"
    "sd $ra, 0x00($sp)\nsd $4, 0x08($sp)\nsd $5, 0x10($sp)\nsd $6, 0x18($sp)\nsd $10, 0x20($sp)\nsd $11, 0x28($sp)\n"
    "swc1 $f12, 0x30($sp)\nswc1 $f13, 0x34($sp)\nswc1 $f14, 0x38($sp)\n"
    "move $4, $7\nmove $5, $8\n"
    "jal marker_colour\nmove $6, $9\n"
    "andi $7, $2, 0xff\nsrl $8, $2, 8\nandi $8, $8, 0xff\nsrl $9, $2, 16\nandi $9, $9, 0xff\n"
    "ld $ra, 0x00($sp)\nld $4, 0x08($sp)\nld $5, 0x10($sp)\nld $6, 0x18($sp)\nld $10, 0x20($sp)\nld $11, 0x28($sp)\n"
    "lwc1 $f12, 0x30($sp)\nlwc1 $f13, 0x34($sp)\nlwc1 $f14, 0x38($sp)\n"
    "j 0x0032c500\naddiu $sp, $sp, 0x60\n"

    /* in front of CCoronas::RegisterCorona for explosions: a1 to a3 are red, green and blue; what stands on the stack stays */
    ".globl explosion_corona\nexplosion_corona:\n"
    "addiu $sp, $sp, -0x60\n"
    "sd $ra, 0x00($sp)\nsd $4, 0x08($sp)\nsd $8, 0x10($sp)\nsd $9, 0x18($sp)\nsd $10, 0x20($sp)\nsd $11, 0x28($sp)\n"
    "swc1 $f12, 0x30($sp)\nswc1 $f13, 0x34($sp)\nswc1 $f14, 0x38($sp)\n"
    "move $4, $5\nmove $5, $6\n"
    "jal explosion_colour\nmove $6, $7\n"
    "andi $5, $2, 0xff\nsrl $6, $2, 8\nandi $6, $6, 0xff\nsrl $7, $2, 16\nandi $7, $7, 0xff\n"
    "ld $ra, 0x00($sp)\nld $4, 0x08($sp)\nld $8, 0x10($sp)\nld $9, 0x18($sp)\nld $10, 0x20($sp)\nld $11, 0x28($sp)\n"
    "lwc1 $f12, 0x30($sp)\nlwc1 $f13, 0x34($sp)\nlwc1 $f14, 0x38($sp)\n"
    "j 0x002bc700\naddiu $sp, $sp, 0x60\n"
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
    "j 0x002ccff0\naddiu $sp, $sp, 0x40\n"

    /* in front of CCoronas::RegisterCorona for lamps: a0 is the lamp, a1 to a3 are red, green and blue */
    ".globl lamp_corona\nlamp_corona:\n"
    "addiu $sp, $sp, -0x60\n"
    "sd $ra, 0x00($sp)\nsd $4, 0x08($sp)\nsd $8, 0x10($sp)\nsd $9, 0x18($sp)\nsd $10, 0x20($sp)\nsd $11, 0x28($sp)\n"
    "swc1 $f12, 0x30($sp)\nswc1 $f13, 0x34($sp)\nswc1 $f14, 0x38($sp)\n"
    "move $3, $4\nmove $4, $5\nmove $5, $6\nmove $6, $7\n"
    "jal lamp_colour\nmove $7, $3\n"
    "andi $5, $2, 0xff\nsrl $6, $2, 8\nandi $6, $6, 0xff\nsrl $7, $2, 16\nandi $7, $7, 0xff\n"
    "ld $ra, 0x00($sp)\nld $4, 0x08($sp)\nld $8, 0x10($sp)\nld $9, 0x18($sp)\nld $10, 0x20($sp)\nld $11, 0x28($sp)\n"
    "lwc1 $f12, 0x30($sp)\nlwc1 $f13, 0x34($sp)\nlwc1 $f14, 0x38($sp)\n"
    "j 0x002bc700\naddiu $sp, $sp, 0x60\n"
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
    "j 0x002ccff0\naddiu $sp, $sp, 0x40\n"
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
    "j 0x00138290\naddiu $sp, $sp, 0x60\n"

    ".globl laser_dot\nlaser_dot:\n" /* a0 to a2: red, green, blue; f12 to f17 and a3, t0 stay */
    "addiu $sp, $sp, -0x40\n"
    "sd $ra, 0x00($sp)\nsd $7, 0x08($sp)\nsd $8, 0x10($sp)\n"
    "swc1 $f12, 0x18($sp)\nswc1 $f13, 0x1c($sp)\nswc1 $f14, 0x20($sp)\nswc1 $f15, 0x24($sp)\nswc1 $f16, 0x28($sp)\n"
    "jal laser_colour\nswc1 $f17, 0x2c($sp)\n"
    "andi $4, $2, 0xff\nsrl $5, $2, 8\nandi $5, $5, 0xff\nsrl $6, $2, 16\nandi $6, $6, 0xff\n"
    "ld $ra, 0x00($sp)\nld $7, 0x08($sp)\nld $8, 0x10($sp)\n"
    "lwc1 $f12, 0x18($sp)\nlwc1 $f13, 0x1c($sp)\nlwc1 $f14, 0x20($sp)\nlwc1 $f15, 0x24($sp)\nlwc1 $f16, 0x28($sp)\n"
    "lwc1 $f17, 0x2c($sp)\n"
    "j 0x0013bf70\naddiu $sp, $sp, 0x40\n"

    ".globl npc_rocket\nnpc_rocket:\n"
    "lw $2, 0x51c($18)\n"
    "lwc1 $f1, 0xe0($sp)\nlwc1 $f2, 0xe4($sp)\nlwc1 $f3, 0xe8($sp)\n"
    "swc1 $f1, 0xd0($sp)\nswc1 $f2, 0xd4($sp)\n"
    "beqz $2, 1f\nswc1 $f3, 0xd8($sp)\n"
    "lui $3, 0x3eb3\nori $3, $3, 0x3333\nmtc1 $3, $f4\nlui $3, 0x3e19\nori $3, $3, 0x999a\nmtc1 $3, $f5\nnop\n"
    "mul.s $f4, $f4, $f24\nadd.s $f22, $f4, $f5\n"                  /* as fast as the original made it: 0.35 * f24 + 0.15 */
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
    "swc1 $f1, 0xa0($sp)\nswc1 $f2, 0xa4($sp)\nsw $0, 0xa8($sp)\n"
    "swc1 $f4, 0xb0($sp)\nswc1 $f5, 0xb4($sp)\nswc1 $f6, 0xb8($sp)\n"
    "mul.s $f7, $f2, $f6\nswc1 $f7, 0xc0($sp)\n"
    "mul.s $f7, $f1, $f6\nneg.s $f7, $f7\nswc1 $f7, 0xc4($sp)\n"
    "mul.s $f7, $f1, $f5\nmul.s $f8, $f2, $f4\nsub.s $f7, $f7, $f8\n"
    "jr $ra\nswc1 $f7, 0xc8($sp)\n"
    ".globl squeeze\nsqueeze:\n"
    "lwc1 $f0, 0($4)\nlui $2, 0x3f40\nmtc1 $2, $f1\nnop\nmul.s $f0, $f0, $f1\nmtc1 $5, $f1\nnop\nadd.s $f0, $f0, $f1\n"
    "jr $ra\nswc1 $f0, 0($4)\n"

    ".globl steepen\nsteepen:\n"
    "lwc1 $f0, 0($4)\nlui $2, 0x3faa\nori $2, $2, 0xaaab\nmtc1 $2, $f1\nnop\nmul.s $f0, $f0, $f1\njr $ra\nswc1 $f0, 0($4)\n"

    ".globl wide_camera\nwide_camera:\n" /* 4/3 of the picture's width */
    "lui $2, 0x3faa\nori $2, $2, 0xaaab\nmtc1 $2, $f0\nnop\n"
    "j 0x00131610\nmul.s $f12, $f12, $f0\n"

    ".globl wide_planes\nwide_planes:\n" /* what stands at the sides is no longer out of sight */
    "lui $1, 0x4b\nlbu $1, 0x0a3c($1)\nbeqz $1, 1f\nmov.s $f5, $f20\n"
    "lui $1, 0x3f40\nmtc1 $1, $f1\nnop\nmul.s $f5, $f20, $f1\n"
    "1:\njr $ra\nswc1 $f5, 0x70($sp)\n"

    ".globl wide_sprite\nwide_sprite:\n" /* lights and smoke keep their shape; f0 width, f1 factor, s2 where it goes */
    "lui $1, 0x4b\nlbu $1, 0x0a3c($1)\nbeqz $1, 1f\nmul.s $f0, $f0, $f1\n"
    "lui $1, 0x3f40\nmtc1 $1, $f1\nnop\nmul.s $f0, $f0, $f1\n"
    "1:\njr $ra\nswc1 $f0, 0($18)\n"

    ".globl wide_icon\nwide_icon:\n" /* weapons other than the fist, at the right: f12 the middle of the picture, f15 half its width */
    "lui $1, 0x4b\nlbu $1, 0x0a3c($1)\nbeqz $1, 1f\nnop\n"
    "lui $1, 0x3f40\nmtc1 $1, $f0\nlui $1, 0x4320\nmtc1 $1, $f1\nnop\n"
    "mul.s $f12, $f12, $f0\nmul.s $f15, $f15, $f0\nadd.s $f12, $f12, $f1\n"
    "1:\nj 0x0013bf70\nnop\n"

    ".globl wide_scope\nwide_scope:\n" /* the sight of the rocket launcher, in the middle: f12 its middle, f15 half its width */
    "lui $1, 0x4b\nlbu $1, 0x0a3c($1)\nbeqz $1, 1f\nnop\n"
    "lui $1, 0x3f40\nmtc1 $1, $f0\nlui $1, 0x42a0\nmtc1 $1, $f1\nnop\n"
    "mul.s $f12, $f12, $f0\nmul.s $f15, $f15, $f0\nadd.s $f12, $f12, $f1\n"
    "1:\nj 0x0013bf70\nnop\n"

    ".globl wide_dot\nwide_dot:\n" /* the laser's point stays where it aims, and round */
    "lui $1, 0x4b\nlbu $1, 0x0a3c($1)\nbeqz $1, 1f\nnop\n"
    "lui $1, 0x3f40\nmtc1 $1, $f0\nnop\nmul.s $f15, $f15, $f0\n"
    "1:\nj laser_dot\nnop\n"

    ".globl wide_arrow\nwide_arrow:\n" /* four corners in f12 to f19: turned pictures on the map */
    "lui $1, 0x4b\nlbu $1, 0x0a3c($1)\nbeqz $1, 1f\nnop\n"
    "lui $1, 0x3f40\nmtc1 $1, $f0\nnop\n"
    "mul.s $f12, $f12, $f0\nmul.s $f14, $f14, $f0\nmul.s $f16, $f16, $f0\nmul.s $f18, $f18, $f0\n"
    "1:\nj 0x002d6f40\nnop\n"

    ".globl wide_label\nwide_label:\n"
    "la $1, text_stays\nli $2, 1\nj wide_text\nsb $2, 0($1)\n"

    ".globl wide_text\nwide_text:\n"
    "addiu $sp, $sp, -0x20\nsd $ra, 0x00($sp)\nsd $4, 0x08($sp)\nswc1 $f12, 0x10($sp)\nswc1 $f13, 0x14($sp)\n"
    "jal wide_text_begin\naddiu $4, $sp, 0x10\n"
    "ld $4, 0x08($sp)\nlwc1 $f12, 0x10($sp)\n"
    "jal 0x002ce6a0\nlwc1 $f13, 0x14($sp)\n"
    "jal wide_text_end\nnop\n"
    "ld $ra, 0x00($sp)\njr $ra\naddiu $sp, $sp, 0x20\n"

    /* in front of a function that draws: first our own with the rectangle or the points, then the game's */
    ".macro in_front name, ours, target, first, second\n"
    ".globl \\name\n\\name:\n"
    "addiu $sp, $sp, -0x40\n"
    "sd $ra, 0x00($sp)\nsd $4, 0x08($sp)\nsd $5, 0x10($sp)\nsd $6, 0x18($sp)\nsd $7, 0x20($sp)\nsd $8, 0x28($sp)\nsd $9, 0x30($sp)\n"
    "move $4, \\first\njal \\ours\nmove $5, \\second\n"
    "ld $ra, 0x00($sp)\nld $4, 0x08($sp)\nld $5, 0x10($sp)\nld $6, 0x18($sp)\nld $7, 0x20($sp)\nld $8, 0x28($sp)\nld $9, 0x30($sp)\n"
    "j \\target\naddiu $sp, $sp, 0x40\n"
    ".endm\n"
    "in_front wide_box, wide_rect, 0x002d5a20, $4, $5\n"
    "in_front wide_part, wide_rect, 0x002d7030, $5, $5\n"
    "in_front wide_fade, wide_rect, 0x002d6fb0, $5, $5\n"
    "in_front wide_picture, wide_rect, 0x002d70a0, $5, $5\n"
    "in_front wide_mask, wide_points, 0x002d5f20, $4, $5\n"
    "in_front wide_map, wide_points, 0x002d5f90, $4, $5\n"

    ".globl siren_hook\nsiren_hook:\n" /* does this vehicle, a0, have a siren? */
    "addiu $sp, $sp, -0x10\nsd $ra, 0x00($sp)\njal has_jingle\nsd $4, 0x08($sp)\n"
    "ld $ra, 0x00($sp)\nld $4, 0x08($sp)\naddiu $sp, $sp, 0x10\nbnez $2, 1f\nnop\n"
    "lh $3, 0x54($4)\nj 0x001855a8\nli $2, 0xec\n"
    "1:\njr $ra\nli $2, 1\n"

    ".globl disguise_hook\ndisguise_hook:\n" /* s5: the name the file, and its texture, are looked up with */
    "addiu $sp, $sp, -0x20\nsd $ra, 0x00($sp)\nsd $4, 0x08($sp)\nsd $5, 0x10($sp)\n"
    "jal disguise\nmove $4, $21\n"
    "move $21, $2\n"
    "ld $ra, 0x00($sp)\nld $4, 0x08($sp)\nld $5, 0x10($sp)\n"
    "j 0x002aa8b0\naddiu $sp, $sp, 0x20\n"

    /* A line that leaves the map: the game takes whatever stands behind its table of 80 x 80 map sectors for a sector, and
     * even writes into it. Outside there is nothing in the way. a0: the sector */
    ".globl sight_clear\nsight_clear:\n"
    "lui $2, 0x5c\nori $2, $2, 0x7030\nsubu $2, $4, $2\nlui $3, 0x3\nori $3, $3, 0xe800\nsltu $2, $2, $3\n"
    "bnez $2, 1f\nnop\njr $ra\nli $2, 1\n"
    "1:\naddiu $sp, $sp, -0xa0\nj 0x002a4718\nsd $ra, 0x90($sp)\n"
    ".globl sight_hit\nsight_hit:\n"
    "lui $2, 0x5c\nori $2, $2, 0x7030\nsubu $2, $4, $2\nlui $3, 0x3\nori $3, $3, 0xe800\nsltu $2, $2, $3\n"
    "bnez $2, 1f\nnop\njr $ra\nli $2, 0\n"
    "1:\naddiu $sp, $sp, -0xb0\nj 0x002a7418\nsd $ra, 0x90($sp)\n"
    /* what stands between two ~ is no code of the game: $5 the letter */
    ".globl kind_hook\nkind_hook:\n"
    "addiu $2, $5, -0x5d\nsltiu $3, $2, 4\n"
    "beqz $3, 1f\nsll $2, $2, 2\n"
    "lui $3, %hi(kind_colours)\naddu $3, $3, $2\nlw $2, %lo(kind_colours)($3)\n"
    "lui $3, 0x0069\nsb $2, -0x2a10($3)\n"     /* the text's colour */
    "srl $2, $2, 8\nsb $2, -0x2a0f($3)\n"
    "srl $2, $2, 8\nsb $2, -0x2a0e($3)\n"
    "addiu $2, $0, 1\nsb $2, -0x29c4($3)\n"    /* it has changed */
    "1:\nj 0x002cdd44\nnop\n"
    /* in front of the function that stops the music: the music of a film that was loaded and never begun (0x5000) waits for
     * its start and never looks at the order to stop, and the next film waited for its end for ever. So it gets its start first */
    ".globl stop_music\nstop_music:\n"
    "addiu $sp, $sp, -0x10\nsd $ra, 0x00($sp)\nsd $4, 0x08($sp)\n"
    "jal 0x00239b70\nnop\n"
    "lui $1, 0x5b\nlw $3, -0x11c0($1)\nori $2, $0, 0x5000\n"
    "bne $3, $2, stop_now\nnop\n"
    "jal 0x0023a0d0\nnop\n"
    "stop_now:\nld $4, 0x08($sp)\nld $ra, 0x00($sp)\naddiu $sp, $sp, 0x10\n"
    "addiu $sp, $sp, -0x20\nj 0x00239ec8\nlui $7, 0x5b\n"
    ".globl hooks_end\nhooks_end:\n"
    ".set pop\n");

/* ------------------------------------------------------------ a mistake of the original */
/* The controller, for the question whether a cutscene shall be skipped. In the original each press sets the clock of the
 * cutscene back to where its camera ends, and a script that waits for a later moment waits as long as somebody presses. */
const void *skip_pad(u32 number) {
    static const u16 untouched[64];
    if (((u32 (*)(void))0x00344C40)())      /* the cutscene is at its end */
        return untouched;
    return ((const void *(*)(u32))0x00275EB0)(number);
}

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
