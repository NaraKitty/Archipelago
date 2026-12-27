/* Shared memory between the game add-on and the Archipelago client.
 * The client reads and writes it through the emulator's PINE link.
 * Keep gtasa_ps2/client/mailbox.py and gtasa_ps2/patching/program.py in step with this file. */
#ifndef MAILBOX_H
#define MAILBOX_H

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef int s32;
typedef short s16;
typedef signed char s8;

#define ADDON_ADDRESS 0x008A5140
#define MAILBOX_ADDRESS 0x008B1E00
#define MAILBOX_END 0x008B2100
#define MAILBOX_MAGIC 0x31415347u /* "GSA1" */
#define MAILBOX_VERSION 1
#define CHECK_WORDS 48 /* room for 1536 locations */
#define TEXT_SIZE 160

struct mailbox {
    u32 magic;        /* 00 set by the game once the add-on runs */
    u32 version;      /* 04 */
    u32 frames;       /* 08 counts up while the game runs */
    u32 state;        /* 0c STATE_... below */
    char seed[24];    /* 10 the seed and player this disc was made for */
    u32 save_seed;    /* 28 the mark in the running game's own variables; 0 = not started yet */
    u32 items;        /* 2c how many items this save has already received */
    u32 refreshed;    /* 30 counts refreshes of the fields around it */
    u32 goal;         /* 34 1 once the goal mission is passed */
    u32 item_put;     /* 38 client: number of the item in the window, counted from 1. Written last */
    u32 item_kind;    /* 3c ITEM_... below */
    u32 item_value;   /* 40 */
    u32 item_extra;   /* 44 */
    u32 text_put;     /* 48 client adds 1 after filling text */
    u32 text_got;     /* 4c game copies text_put once it has taken the text */
    u32 deaths;       /* 50 counts the player's own deaths */
    u32 kill_put;     /* 54 client adds 1 to end the player's life (DeathLink) */
    u32 kill_got;     /* 58 */
    u32 pad_key;      /* 5c test discs only: PAD_KEY turns scripted input on */
    u32 pad_buttons;  /* 60 1 = pressed */
    u8 pad_sticks[4]; /* 64 right x, right y, left x, left y */
    u32 mission;      /* 68 the slot that was started last */
    u32 seed_mark;    /* 6c what save_seed has to be on this disc */
    u32 text_style;   /* 70 where the game shows `text`: TEXT_... below */
    u32 wide;         /* 74 1 = widescreen is on in the game's menu */
    u32 spare[2];
    char item_text[TEXT_SIZE]; /* 80 shown when the item is handed over; empty = nothing */
    char text[TEXT_SIZE];      /* 120 */
    u32 checks[CHECK_WORDS];   /* 1c0 bit n = location n of this disc's table is done */
};

#define TEXT_HELP 0     /* in the box at the top */
#define TEXT_SUBTITLE 1 /* below, at once */
#define TEXT_BIG 2      /* 2 + n = the large text of kind n (0 to 5), behind what stands there already */

#define PAD_KEY 0x21444150u /* "PAD!" */

#define STATE_MENU 0    /* no game is running */
#define STATE_BUSY 1    /* a film, a scripted scene, a fade, dead, a menu: nothing is handed over now */
#define STATE_FREE 2
#define STATE_MISSION 3 /* like free, but a mission is running */

#define ITEM_NOTHING 0
#define ITEM_MONEY 1    /* value: dollars */
#define ITEM_ADD 2      /* adds 1 to script variable value */
#define ITEM_SET 3      /* sets script variable value to 1 */
/* from here on a script does the work, see patching/world.py */
#define ITEM_WEAPON 4   /* value: weapon, extra: ammunition */
#define ITEM_HEALTH 5   /* value: new health */
#define ITEM_ARMOUR 6   /* value: how much */
#define ITEM_WANTED 7   /* value: stars at least */
#define ITEM_CLEAN 8    /* no more wanted stars */
#define ITEM_WEATHER 9  /* value: the weather for a while */
#define ITEM_CAR 10     /* value: model */
#define ITEM_SLOW 11
#define ITEM_FAST 12
#define ITEM_KILL 13
#define ITEM_SHAKE 14   /* value: how strong */
#define ITEM_FIRE 15    /* the player's car catches fire */
/* and this the add-on does itself */
#define ITEM_RIOT 16    /* value: how many seconds everybody fights everybody */
/* again a script */
#define ITEM_DRUNK 17   /* value: how much, up to 255; extra: how late the sticks answer */
#define ITEM_SKILL 18   /* value: number of a statistic that is a float, extra: how much more, as a float */
#define ITEM_TYRES 19   /* the player's car gets flat tires */
#define ITEM_JETPACK 20 /* waits until the player is on foot, outside */
#define ITEM_DRESS 32   /* + part of the body; value: texture, extra: model. Seen as soon as the player stands somewhere */
#define ITEM_UPGRADE 24 /* value: number in catalogue.UPGRADES; what a side job of the original gives for good */
#define ITEM_COLLECT 25 /* value: number in catalogue.COLLECTIBLES, extra: how many there are. The game counts one more */

/* How a location is found out: script variable `variable` is at least `least`. variable 0 = found by its place.
 * Larger numbers are something else than a variable of the script (see gtasa_ps2/catalogue.py): */
#define CHECK_STAT 0xC000   /* + number of a statistic that is a whole number */
#define CHECK_TAG 0xD000    /* + number of a gang tag */
#define CHECK_JUMP 0xD100   /* + number of a unique stunt jump */
#define CHECK_BOUGHT 0xE000 /* + line of the shops' price list */
struct check {
    u16 variable;
    u16 least;
};

/* A pickup that is a location: where it lies, in steps of 1/8 as the game keeps it, and its number. */
struct place {
    s16 x, y, z;
    u16 check;
};
#define LOGO 0x8000 /* on place.check: it is a check of this seed, so the logo stands there until it was found */
#define TAKE 0x4000 /* also on place.check: the player gets it by walking into it, even if the game would not let him take it */

/* What a colour setting does */
#define COLOUR_NORMAL 0
#define COLOUR_STATIC 1 /* new colours, the same all the time */
#define COLOUR_RELOAD 2 /* new colours every time the display comes back */
#define COLOUR_RAINBOW 3

/* Written into the add-on by the patcher, different for every seed. */
struct seed_config {
    char magic[8];       /* 00 "GTASAAP" */
    u32 format;          /* 08 */
    u32 seed_mark;       /* 0c never 0 */
    char seed[24];       /* 10 */
    u32 variables;       /* 28 the first of our own script variables, see patching/missions.py */
    u32 check_table;     /* 2c address of struct check */
    u32 check_count;     /* 30 */
    u32 options;         /* 34 OPTION_... */
    u32 place_table;     /* 38 address of struct place */
    u32 place_count;     /* 3c */
    u32 voice_table;     /* 40 address of 128 bytes: the ped model whose voice each ped model uses; 0 = normal */
    u32 check_variables; /* 44 script variables that keep the bits of the pickups */
    u8 hud, markers, glow, vehicles; /* 48 COLOUR_... */
    u8 rainbow_speed;    /* 4c steps of the hue in each frame, 1536 are a full circle */
    u8 npc_weapons;      /* 4d 0 normal, 1 any gun, 2 anything */
    u8 menu;             /* 4e COLOUR_..., of the pause menu */
    u8 looks;            /* 4f 1 = the player looks like somebody else */
    u32 swap_table;      /* 50 address of struct swap; with looks, 80 pairs of struct swap follow behind them:
                               body and head of the player for each marker */
    u32 swap_count;      /* 54 */
    u32 riots[2];        /* 58 one bit for each of the 64 places in the weather list: 1 = a riot as well */
    u8 trails;           /* 60 COLOUR_..., of the game's Trails */
    u8 lamps;            /* 61 COLOUR_..., of the street lamps */
    u8 rc_car;           /* 62 the model that the RC missions use in place of remote-controlled ones; 0 = those */
    u8 laser;            /* 63 COLOUR_..., of the laser scope's dot */
    u32 layout;          /* 64 where everything lies in this disc's script. A saved game points into the script, so it
                               only fits a disc with the same layout */
    u32 ride_table;      /* 68 the lists of patching/rides.py: for each, how many models follow and the models, as u16; 0 = none */
    u32 spot_table;      /* 6c struct spot in addon.c: the parking spaces where a course starts */
    u32 spot_count;      /* 70 */
    u32 gun_table;       /* 74 struct gun in addon.c: what the gun shops hand over by chance */
    u32 gun_count;       /* 78 0 = what they sell */
};

/* When a special character is loaded, the file of another one is taken. It keeps its name, because the films find
 * their actors by name. */
struct swap {
    char name[8], file[8];
};
struct look {
    char body[8], head[8];
};

#define OPTION_AUTOSAVE 4         /* file 8 is written after every passed mission */
#define OPTION_FIRST_BUY 8        /* the first purchase in a gun shop only sends the location */
#define OPTION_NO_PRIZE 16        /* the money for all of a kind of collectible is somebody's item */
#define OPTION_COLLECT 256        /* << number in catalogue.COLLECTIBLES: these are items, and what lies around does not count */
#endif
