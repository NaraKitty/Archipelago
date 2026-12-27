/* The model of every pickup that is a check and was not found yet: the Archipelago logo, six balls in a ring. The ring turns
 * clockwise like a wheel, and all of it turns around the upright axis like the game's own pickups.
 *
 * The game's own object is made invisible and the model is drawn in its place, triangle by triangle, as part of the world:
 * what stands in front of it hides it, and it hides what is behind. The light comes from above.
 *
 * The same file is in all five games. What it needs from the game stands in front of it in addon.c. The compiler must not
 * use the processor's numbers with a point, so they are carried around as they are stored and only handled in here.
 *
 * The Archipelago logo is by Krista Corkos and Christopher Wilson, CC BY-NC 4.0. */
#ifndef LOGO_H
#define LOGO_H

typedef u32 real;
typedef signed char s8;
#define REAL(name, what) \
    static inline real name(real a, real b) { \
        real r; \
        __asm__(".set push\n\t.set hardfloat\n\tmtc1 %1, $f0\n\tmtc1 %2, $f1\n\tnop\n\t" what " $f0, $f0, $f1\n\t" \
                "mfc1 %0, $f0\n\t.set pop" : "=r"(r) : "r"(a), "r"(b)); \
        return r; \
    }
REAL(plus, "add.s")
REAL(minus, "sub.s")
REAL(times, "mul.s")
REAL(over, "div.s")

static inline real real_of(s32 n) {
    real r;
    __asm__(".set push\n\t.set hardfloat\n\tmtc1 %1, $f0\n\tnop\n\tcvt.s.w $f0, $f0\n\tmfc1 %0, $f0\n\t.set pop" : "=r"(r) : "r"(n));
    return r;
}

static inline s32 whole_of(real n) {
    s32 r;      /* the PS2's way to cut off what is behind the point */
    __asm__(".set push\n\t.set hardfloat\n\tmtc1 %1, $f0\n\tnop\n\t.word 0x46000024\n\tmfc1 %0, $f0\n\t.set pop" : "=r"(r) : "r"(n));
    return r;
}

#ifdef LOGO_RENDERWARE
struct logo_point { real x, y, z, none, u, v, ahead, no, red, green, blue, alpha, rest[4]; };
#else
struct logo_point { u16 u, v; u8 red, green, blue, alpha; s16 x, y; real z; };
#endif
static real depth, one_over;

static void logo_depth(real ahead) {    /* how far a ball is away -> what the picture's own depth is there */
#ifdef LOGO_RENDERWARE
    real near = CLIP_NEAR, far = CLIP_FAR, first = SCREEN_NEAR;
    one_over = over(0x3F800000, ahead);
    depth = plus(first, over(times(times(minus(ahead, near), minus(SCREEN_FAR, first)), far), times(ahead, minus(far, near))));
#else
    real r;
    __asm__ volatile(".set push\n\t.set hardfloat\n\t.set noreorder\n\tmtc1 %1, $f12\n\tjalr %2\n\tnop\n\tmfc1 %0, $f0\n\t.set pop"
                     : "=r"(r) : "r"(ahead), "r"(GAME_DEPTH)
                     : "$1", "$2", "$3", "$4", "$5", "$6", "$7", "$8", "$9", "$10", "$11", "$12", "$13", "$14", "$15", "$24", "$25", "$31",
                       "memory");
    depth = r;
    one_over = 0;
#endif
}

static void logo_point(struct logo_point *p, const real *at, u32 colour, u32 alpha) {
#ifdef LOGO_RENDERWARE
    p->x = at[0];
    p->y = at[1];
    p->u = p->v = p->ahead = one_over;
    p->red = real_of(colour & 255);
    p->green = real_of(colour >> 8 & 255);
    p->blue = real_of(colour >> 16 & 255);
    p->alpha = real_of(alpha);
#else
    p->u = p->v = 0;
    p->x = whole_of(at[0]);
    p->y = whole_of(at[1]);
    p->red = colour;
    p->green = colour >> 8;
    p->blue = colour >> 16;
    p->alpha = alpha;
#endif
    p->z = at[2];
}

#define LOGOS 28                /* in one place there can be 23 checks at once */
#ifdef LOGO_RENDERWARE
#define LOGO_HIDES 8            /* the number of this setting in the game */
#else
#define LOGO_HIDES 6
#endif
#define LOGO_FAR 70             /* metres */
#define LOGO_TIME 40            /* frames until one that is not seen again is forgotten: more than one round of find_logos() */
#define RING 0x38A2877Fu        /* 0.31 / 4000: from the middle of the ring to a ball, in the world */
#define BALL 0x381D4952u        /* 0.15 / 4000: half a ball */
#define RAISED 0x3E800000u      /* 0.25: it stands a little higher than what it takes the place of */
#define CORNER 0x3C088889u      /* 1 / 120, see the tables */
#define NEAR_BALL 7             /* half a ball in points of the picture: from here on it has 80 sides, and 20 further away */
#define SHADOW 120              /* how dark the shadow is, of 255 */
#define BATCH 48                /* corners that are handed over at once */

struct side { u8 a, b, c; s8 x, y, z; };     /* three corners, and where it faces, in hundredths */
static const s8 near_corners[42][3] = {
    {-63, 102, 0}, {63, 102, 0}, {-63, -102, 0}, {63, -102, 0}, {0, -63, 102}, {0, 63, 102}, {0, -63, -102}, {0, 63, -102},
    {102, 0, -63}, {102, 0, 63}, {-102, 0, -63}, {-102, 0, 63}, {-97, 60, 37}, {-60, 37, 97}, {-37, 97, 60}, {37, 97, 60},
    {0, 120, 0}, {37, 97, -60}, {-37, 97, -60}, {-60, 37, -97}, {-97, 60, -37}, {-120, 0, 0}, {60, 37, 97}, {97, 60, 37},
    {-60, -37, 97}, {0, 0, 120}, {-97, -60, -37}, {-97, -60, 37}, {0, 0, -120}, {-60, -37, -97}, {97, 60, -37}, {60, 37, -97},
    {97, -60, 37}, {60, -37, 97}, {37, -97, 60}, {-37, -97, 60}, {0, -120, 0}, {-37, -97, -60}, {37, -97, -60}, {60, -37, -97},
    {97, -60, -37}, {120, 0, 0}};
static const struct side near_sides[80] = {
    {0, 12, 14, -58, 75, 32}, {11, 13, 12, -75, 32, 58}, {5, 14, 13, -32, 58, 75}, {12, 13, 14, -58, 58, 58}, {0, 14, 16, -27, 94, 19},
    {5, 15, 14, 0, 78, 63}, {1, 16, 15, 27, 94, 19}, {14, 15, 16, 0, 93, 36}, {0, 16, 18, -27, 94, -19}, {1, 17, 16, 27, 94, -19},
    {7, 18, 17, 0, 78, -63}, {16, 17, 18, 0, 93, -36}, {0, 18, 20, -58, 75, -32}, {7, 19, 18, -32, 58, -75}, {10, 20, 19, -75, 32, -58},
    {18, 19, 20, -58, 58, -58}, {0, 20, 12, -78, 63, 0}, {10, 21, 20, -94, 19, -27}, {11, 12, 21, -94, 19, 27}, {20, 21, 12, -93, 36, 0},
    {1, 15, 23, 58, 75, 32}, {5, 22, 15, 32, 58, 75}, {9, 23, 22, 75, 32, 58}, {15, 22, 23, 58, 58, 58}, {5, 13, 25, -19, 27, 94},
    {11, 24, 13, -63, 0, 78}, {4, 25, 24, -19, -27, 94}, {13, 24, 25, -36, 0, 93}, {11, 21, 27, -94, -19, 27}, {10, 26, 21, -94, -19, -27},
    {2, 27, 26, -78, -63, 0}, {21, 26, 27, -93, -36, 0}, {10, 19, 29, -63, 0, -78}, {7, 28, 19, -19, 27, -94}, {6, 29, 28, -19, -27, -94},
    {19, 28, 29, -36, 0, -93}, {7, 17, 31, 32, 58, -75}, {1, 30, 17, 58, 75, -32}, {8, 31, 30, 75, 32, -58}, {17, 30, 31, 58, 58, -58},
    {3, 32, 34, 58, -75, 32}, {9, 33, 32, 75, -32, 58}, {4, 34, 33, 32, -58, 75}, {32, 33, 34, 58, -58, 58}, {3, 34, 36, 27, -94, 19},
    {4, 35, 34, 0, -78, 63}, {2, 36, 35, -27, -94, 19}, {34, 35, 36, 0, -93, 36}, {3, 36, 38, 27, -94, -19}, {2, 37, 36, -27, -94, -19},
    {6, 38, 37, 0, -78, -63}, {36, 37, 38, 0, -93, -36}, {3, 38, 40, 58, -75, -32}, {6, 39, 38, 32, -58, -75}, {8, 40, 39, 75, -32, -58},
    {38, 39, 40, 58, -58, -58}, {3, 40, 32, 78, -63, 0}, {8, 41, 40, 94, -19, -27}, {9, 32, 41, 94, -19, 27}, {40, 41, 32, 93, -36, 0},
    {4, 33, 25, 19, -27, 94}, {9, 22, 33, 63, 0, 78}, {5, 25, 22, 19, 27, 94}, {33, 22, 25, 36, 0, 93}, {2, 35, 27, -58, -75, 32},
    {4, 24, 35, -32, -58, 75}, {11, 27, 24, -75, -32, 58}, {35, 24, 27, -58, -58, 58}, {6, 37, 29, -32, -58, -75}, {2, 26, 37, -58, -75, -32},
    {10, 29, 26, -75, -32, -58}, {37, 26, 29, -58, -58, -58}, {8, 39, 31, 63, 0, -78}, {6, 28, 39, 19, -27, -94}, {7, 31, 28, 19, 27, -94},
    {39, 28, 31, 36, 0, -93}, {9, 41, 23, 94, 19, 27}, {8, 30, 41, 94, 19, -27}, {1, 23, 30, 78, 63, 0}, {41, 30, 23, 93, 36, 0}};
static const s8 far_corners[12][3] = {
    {-63, 102, 0}, {63, 102, 0}, {-63, -102, 0}, {63, -102, 0}, {0, -63, 102}, {0, 63, 102}, {0, -63, -102}, {0, 63, -102},
    {102, 0, -63}, {102, 0, 63}, {-102, 0, -63}, {-102, 0, 63}};
static const struct side far_sides[20] = {
    {0, 11, 5, -58, 58, 58}, {0, 5, 1, 0, 93, 36}, {0, 1, 7, 0, 93, -36}, {0, 7, 10, -58, 58, -58}, {0, 10, 11, -93, 36, 0},
    {1, 5, 9, 58, 58, 58}, {5, 11, 4, -36, 0, 93}, {11, 10, 2, -93, -36, 0}, {10, 7, 6, -36, 0, -93}, {7, 1, 8, 58, 58, -58},
    {3, 9, 4, 58, -58, 58}, {3, 4, 2, 0, -93, 36}, {3, 2, 6, 0, -93, -36}, {3, 6, 8, 58, -58, -58}, {3, 8, 9, 93, -36, 0},
    {4, 9, 5, 36, 0, 93}, {2, 4, 11, -58, -58, 58}, {6, 2, 10, -58, -58, -58}, {8, 6, 7, 36, 0, -93}, {9, 8, 1, 93, 36, 0}};

static struct { u32 x, y, z, seen; real ground, slope_x, slope_y; u32 lies; } logos[LOGOS];   /* lies: 0 not known yet, 1 yes, 2 no ground near */
static struct logo_point points[BATCH] __attribute__((aligned(16)));
static u32 waiting;

static s32 sine(u32 turn) {     /* a full turn is 256, and one is 4000 */
    static const u16 quarter[65] = {
        0, 98, 196, 294, 392, 490, 587, 684, 780, 876, 972, 1067, 1161, 1255, 1347, 1440, 1531, 1621, 1711, 1799, 1886, 1972, 2057,
        2140, 2222, 2303, 2383, 2461, 2538, 2613, 2686, 2758, 2828, 2897, 2964, 3029, 3092, 3153, 3213, 3270, 3326, 3379, 3431, 3480,
        3528, 3573, 3616, 3657, 3696, 3732, 3766, 3798, 3828, 3855, 3880, 3903, 3923, 3941, 3957, 3970, 3981, 3989, 3995, 3999, 4000};
    s32 n = quarter[turn & 64 ? 64 - (turn & 63) : turn & 63];
    return turn & 128 ? -n : n;
}

/* There is one of the game's pickups at this place, and it is a check that was not found yet. Returns 0 if the list is full. */
static u32 logo_at(u32 x, u32 y, u32 z) {
    u32 i, place = LOGOS;
    for (i = 0; i < LOGOS; i++) {
        if (logos[i].seen && logos[i].x == x && logos[i].y == y) {
            logos[i].seen = box->frames | 1;
            return 1;
        }
        if (!logos[i].seen)
            place = i;
        PAD_LOOP;
    }
    if (place == LOGOS)
        return 0;
    logos[place].x = x;
    logos[place].y = y;
    logos[place].z = z;
    logos[place].seen = box->frames | 1;
    logos[place].lies = 0;
    return 1;
}

static void logo_gone(u32 x, u32 y) {
    u32 i;
    for (i = 0; i < LOGOS; i++) {
        if (logos[i].x == x && logos[i].y == y)
            logos[i].seen = 0;
        PAD_LOOP;
    }
}

/* Most of the time every pickup of the map has its object. Only those near the player are drawn. */
static u32 is_near(real x, real y) {
    const volatile real *player = (const volatile real *)LOGO_PLAYER;
    s32 dx = whole_of(minus(x, player[0])), dy = whole_of(minus(y, player[1]));
    return dx > -LOGO_FAR && dx < LOGO_FAR && dy > -LOGO_FAR && dy < LOGO_FAR;
}

/* The game leaves health to somebody who is unhurt, body armour to somebody whose armour is full, a bribe while nobody is after
 * him, and a gun of a kind he already has. As long as such a thing is a check, walking into it is enough. It stays there for later. */
static u32 is_touched(real x, real y, real z) {
    const volatile real *player = (const volatile real *)LOGO_PLAYER;
    s32 dx, dy, dz;
    if (!is_near(x, y))
        return 0;
    dx = whole_of(times(minus(x, player[0]), 0x41000000));     /* in eighths */
    dy = whole_of(times(minus(y, player[1]), 0x41000000));
    dz = whole_of(times(minus(z, player[2]), 0x41000000));
    return dx * dx + dy * dy <= 12 * 12 && dz > -16 && dz < 16;
}

static void show_object(u32 object, u32 shown) {
    volatile u32 *flags = (volatile u32 *)(object + ENTITY_FLAGS);
    if (object)
        *flags = shown ? *flags | ENTITY_SEEN : *flags & ~ENTITY_SEEN;
}

/* One of the game's pickups that is a check of this seed. Its object is there while the player is near. What is for sale stays
 * to be seen with its price, and the logo stands above it. `extra` is the second half of a weapon. */
static void logo_pickup(u32 object, u32 extra, real x, real y, real z, u32 found, u32 sold) {
    u32 drawn = 0;
    if (found)
        logo_gone(x, y);
    else if (is_near(x, y))
        drawn = logo_at(x, y, sold ? plus(z, 0x3F4CCCCDu) : z);     /* 0.8 */
    if (!sold) {
        u32 shown = found || (is_near(x, y) && !drawn);
        show_object(object, shown);
        show_object(extra, shown);
    }
}

/* Goes through the game's list of pickups, a part of it in every frame. */
static void find_logos(void) {
    static u32 next;
    u32 n, i;
    for (n = 0; n < 42; n++) {
        const volatile struct pickup *p = LOGO_PICKUPS + next;
        const struct place *place = (const struct place *)config.place_table;
        u32 object = (u32)p->LOGO_OBJECT;
        next = next + 1 < LOGO_PICKUP_COUNT ? next + 1 : 0;
        if (!object || LOGO_SOLD_OUT)
            continue;
        for (i = 0; i < config.place_count; i++, place++) {
            if (place->check & LOGO && place->x == p->x && place->y == p->y && LOGO_SAME_HEIGHT) {
                u32 check = place->check & 0x3FFF, found = box->checks[check >> 5] >> (check & 31) & 1;
                real x = LOGO_REAL(p->x), y = LOGO_REAL(p->y), z = LOGO_REAL(p->z);
                if (!found && place->check & TAKE && !LOGO_SOLD && !FILM && is_touched(x, y, z))
                    LOGO_CHECKS[config.check_variables + (check >> 5)] |= 1 << (check & 31);
                logo_pickup(object, LOGO_EXTRA, x, y, z, found, LOGO_SOLD);
                break;
            }
            PAD_LOOP;
        }
    }
}

static void hand_over_sides(void) {
    if (waiting)
        game_fan(3, points, waiting);   /* 3: triangles */
    waiting = 0;
}

static void logo_side(const real *a, const real *b, const real *c, u32 colour, u32 alpha, u32 alpha_c) {
    logo_point(&points[waiting], a, colour, alpha);
    logo_point(&points[waiting + 1], b, colour, alpha);
    logo_point(&points[waiting + 2], c, colour, alpha_c);
    waiting += 3;
    if (waiting == BATCH)
        hand_over_sides();
}

static u32 shade(u32 colour, u32 part) {    /* part of 256 */
    return ((colour & 0xFF00FF) * part >> 8 & 0xFF00FF) | ((colour & 0xFF00) * part >> 8 & 0xFF00);
}

/* Where a place of the world is in the picture: across, down, and the picture's own depth. 0 = behind the camera or far off */
static u32 in_picture(const real *from, real *to) {
    real wide, high;
    s32 across, down;
    if (!game_screen(from, to, &wide, &high))
        return 0;
    across = whole_of(to[0]);
    down = whole_of(to[1]);
    if (across < -200 || across > 840 || down < -200 || down > 650)
        return 0;
    logo_depth(to[2]);
    to[2] = depth;
    return 1;
}

/* `axes` are the three directions of the ball, half a ball long. It is small, so one step along each of them is measured in the
 * picture, and all corners are put together from those. */
static void draw_ball(const real *middle, real axes[3][3], const s32 *light, u32 colour) {
    static real corners[42][3];
    const s8 (*corner)[3] = near_corners;
    const struct side *side = near_sides;
    real from[4], at[4], to[4], step[3][3];
    u32 i, k, n, count = 42, sides = 80;
    if (!in_picture(middle, at))
        return;
    for (k = 0; k < 3; k++) {
        for (i = 0; i < 3; i++)
            from[i] = plus(middle[i], axes[k][i]);
        if (!in_picture(from, to))
            return;
        for (i = 0; i < 3; i++)
            step[k][i] = times(minus(to[i], at[i]), CORNER);
    }
    for (k = 0, n = 0; k < 3; k++) {     /* how big it is: the longest of the three steps, across or down */
        for (i = 0; i < 2; i++) {
            s32 size = whole_of(times(step[k][i], 0x42F00000));
            if (size < 0)
                size = -size;
            if ((u32)size > n)
                n = size;
        }
    }
    if (!n)
        return;
    if (n < NEAR_BALL) {
        corner = far_corners;
        side = far_sides;
        count = 12;
        sides = 20;
    }
    for (n = 0; n < count; n++) {
        real x = real_of(corner[n][0]), y = real_of(corner[n][1]), z = real_of(corner[n][2]);
        for (i = 0; i < 3; i++)
            corners[n][i] = plus(at[i], plus(times(x, step[0][i]), plus(times(y, step[1][i]), times(z, step[2][i]))));
    }
    for (n = 0; n < sides; n++, side++) {
        const real *a = corners[side->a], *b = corners[side->b], *c = corners[side->c];
        real turn = minus(times(minus(b[0], a[0]), minus(c[1], a[1])), times(minus(b[1], a[1]), minus(c[0], a[0])));
        s32 bright = (side->x * light[0] + side->y * light[1] + side->z * light[2]) / 100;     /* -4000 to 4000 */
        u32 now;
        if (!(turn >> 31))      /* it faces away */
            continue;
        now = shade(colour, 150 + (bright > 0 ? bright * 105 : bright * 60) / 4000);
        logo_side(a, b, c, now, 255, 255);
    }
}

static void draw_logo(u32 x, u32 y, u32 z, u32 wheel, u32 turn) {
    static const u32 colours[6] = {0x7060D8, 0x60C860, 0xD080D8, 0x6098E8, 0xD07868, 0x70E0F4};     /* blue, green, red; from the top */
    static const s16 side[6] = {0, 3464, 3464, 0, -3464, -3464}, up[6] = {4000, 2000, -2000, -4000, -2000, 2000};
    s32 cx = sine(turn + 64), sx = sine(turn), cw = sine(wheel + 64), sw = sine(wheel);
    /* the wheel's own directions in the world: along it, up along it, and out of it */
    s32 way[3][3] = {{cx * cw / 4000, sx * cw / 4000, -sw}, {cx * sw / 4000, sx * sw / 4000, cw}, {sx, -cx, 0}};
    s32 light[3];
    real axes[3][3], middle[4];
    u32 i, k;
    for (i = 0; i < 3; i++) {
        light[i] = (way[i][0] * 1200 + way[i][1] * 1600 + way[i][2] * 3464) / 4000;
        for (k = 0; k < 3; k++)
            axes[i][k] = times(real_of(way[i][k]), BALL);
    }
    z = plus(z, RAISED);
    for (i = 0; i < 6; i++) {
        for (k = 0; k < 3; k++)
            middle[k] = plus(k == 0 ? x : k == 1 ? y : z, times(real_of((side[i] * way[0][k] + up[i] * way[1][k]) / 4000), RING));
        draw_ball(middle, axes, light, colours[i]);
    }
}

/* The game's own answer: how high the ground is below a place. 0 = there is none, or it is not loaded yet */
static u32 logo_ground(real x, real y, real z, real *height) {
    u32 found = 0;
    real h;
    register u32 *a0 __asm__("$4") = &found;
    __asm__ volatile(".set push\n\t.set hardfloat\n\t.set noreorder\n\tmtc1 %2, $f12\n\tmtc1 %3, $f13\n\tmtc1 %4, $f14\n\tjalr %5\n\tmove $5, $0\n\t"
                     "mfc1 %0, $f0\n\t.set pop"
                     : "=r"(h), "+r"(a0) : "r"(x), "r"(y), "r"(z), "r"(GAME_GROUND)
                     : "$1", "$2", "$3", "$5", "$6", "$7", "$8", "$9", "$10", "$11", "$12", "$13", "$14", "$15", "$24", "$25", "$31", "memory");
    *height = h;
    return found & 255;
}

/* Where the shadow lies. Asked once for every model, and again now and then while the ground is not there yet. */
static void find_ground(u32 i) {
    real x = logos[i].x, y = logos[i].y, z = plus(logos[i].z, 0x3E99999Au), h, side;     /* 0.3 */
    s32 far;
    if (!logo_ground(x, y, z, &h))
        return;
    logos[i].lies = 2;
    if (whole_of(times(minus(z, h), 0x40800000u)) > 16)      /* more than 4 metres below */
        return;
    logos[i].lies = 1;
    logos[i].ground = plus(h, 0x3D4CCCCDu);       /* 0.05 */
    logos[i].slope_x = logos[i].slope_y = 0;
    if (logo_ground(plus(x, 0x3F000000u), y, plus(z, 0x3E99999Au), &side)) {
        far = whole_of(times(minus(side, h), 0x42C80000u));       /* centimetres on half a metre: a step is no slope */
        if (far > -40 && far < 40)
            logos[i].slope_x = times(minus(side, h), 0x40000000u);
    }
    if (logo_ground(x, plus(y, 0x3F000000u), plus(z, 0x3E99999Au), &side)) {
        far = whole_of(times(minus(side, h), 0x42C80000u));
        if (far > -40 && far < 40)
            logos[i].slope_y = times(minus(side, h), 0x40000000u);
    }
}

/* The shadow of the ring on the ground: long along the ring, narrow across it, and soft at its edge. It turns with the model. */
static void draw_shadow(u32 i, u32 turn) {
#define RIM 12
    static real rim[2][RIM][4];
    real from[4], middle[4];
    s32 cx = sine(turn + 64), sx = sine(turn);
    u32 k, n;
    if (logos[i].lies != 1)
        return;
    from[0] = logos[i].x;
    from[1] = logos[i].y;
    from[2] = logos[i].ground;
    if (!in_picture(from, middle))
        return;
    for (k = 0; k < 2; k++) {
        for (n = 0; n < RIM; n++) {
            s32 along = sine(n * 64 / 3 + 64) * (k ? 50 : 26) / 100, across = sine(n * 64 / 3) * (k ? 24 : 9) / 100;    /* 4000 = 1 metre */
            real dx = times(real_of((along * cx - across * sx) / 4000), 0x3983126Fu), dy = times(real_of((along * sx + across * cx) / 4000), 0x3983126Fu);
            from[0] = plus(logos[i].x, dx);
            from[1] = plus(logos[i].y, dy);
            from[2] = plus(logos[i].ground, plus(times(dx, logos[i].slope_x), times(dy, logos[i].slope_y)));
            if (!in_picture(from, rim[k][n]))
                return;
        }
    }
    for (n = 0; n < RIM; n++) {
        u32 next = n + 1 < RIM ? n + 1 : 0;
        logo_side(rim[0][n], rim[0][next], middle, 0, SHADOW, SHADOW);
        logo_side(rim[0][n], rim[0][next], rim[1][n], 0, SHADOW, 0);
        logo_side(rim[1][n], rim[1][next], rim[0][next], 0, 0, SHADOW);
    }
}

/* Called in place of the function that draws the lights. It sets all of this for itself. */
void draw_logos(void) {
    u32 i, any = 0;
    if (LOGO_OURS && PLAYER_PED)
        find_logos();
    for (i = 0; i < LOGOS; i++) {
        if (logos[i].seen && box->frames - logos[i].seen > LOGO_TIME && box->frames + 1 != logos[i].seen)
            logos[i].seen = 0;
        any |= logos[i].seen;
        PAD_LOOP;
    }
    if (any && LOGO_OURS && !FILM) {
        u32 turn = box->frames * 3;
        /* nothing painted on it; hidden by what is in front of it; as transparent as it says */
        game_draw_state(1, 0);
#ifdef LOGO_RENDERWARE
        game_draw_state(6, 1);
        game_draw_state(10, 5);
        game_draw_state(11, 6);
        game_draw_state(12, 1);
        game_draw_state(14, 0);     /* no fog */
#else
        game_draw_state(4, 1);
        game_draw_state(8, 5);
        game_draw_state(9, 6);
#endif
        game_draw_state(LOGO_HIDES, 0);     /* the shadows only darken what is there, */
        for (i = 0; i < LOGOS; i++) {
            if (logos[i].seen) {
                if (!logos[i].lies && (box->frames + i) % 16 == 0)
                    find_ground(i);
                draw_shadow(i, turn + (logos[i].x >> 12));
            }
            PAD_LOOP;
        }
        hand_over_sides();
        game_draw_state(LOGO_HIDES, 1);     /* the balls hide what is behind them */
        for (i = 0; i < LOGOS; i++) {
            if (logos[i].seen)
                draw_logo(logos[i].x, logos[i].y, logos[i].z, box->frames * 2, turn + (logos[i].x >> 12));
            PAD_LOOP;
        }
        hand_over_sides();
    }
    game_draw_lights();
}
#endif
