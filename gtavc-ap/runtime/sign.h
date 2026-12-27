/* sign.h: "Loading..." at the top right of the black picture, as the two Stories games show it by themselves
 * while they load.
 *
 * The add-on that uses it says when the picture is black (SIGN_DARK) and names the functions of its game's texts:
 * SIGN_AFTER_FADE (what the game draws in front of a dark picture), SIGN_STYLE() (font, size and the like),
 * SIGN_COLOUR(rgba) and SIGN_PRINT; also the kind of its letters (SIGN_LETTER), its colour, its place and FADE_COLOUR. */
#define SIGN_WAITS 10           /* pictures: a short black moment needs no sign */
#define SIGN_TURN 30            /* pictures from bright to bright */

static const SIGN_LETTER sign_text[] = {'L', 'o', 'a', 'd', 'i', 'n', 'g', '.', '.', '.', 0};
static u32 dark_for;

/* one of the game's functions with two numbers with a point (as their bits) and up to one other */
static void with_points(u32 function, u32 first, u32 second, const void *other) {
    register const void *a0 __asm__("$4") = other;
    __asm__ volatile(".set push\n\t.set hardfloat\n\t.set noreorder\n\tmtc1 %1, $f12\n\tmtc1 %2, $f13\n\tnop\n\tjalr %3\n\tnop\n\t.set pop"
                     : "+r"(a0) : "r"(first), "r"(second), "r"(function)
                     : "$1", "$2", "$3", "$5", "$6", "$7", "$8", "$9", "$10", "$11", "$12", "$13", "$14", "$15", "$24", "$25", "$31", "memory");
}
#define plainly(function, number) ((void (*)(u32))(function))(number)

/* instead of the function that draws what stands in front of a dark picture */
void after_fade(void) {
    u32 at;
    ((void (*)(void))SIGN_AFTER_FADE)();
    if (!SIGN_DARK || FADE_COLOUR > 1 || PAUSED || SIGN_FILM || !box->mission || own->ending) {     /* the credits are on black, too */
        dark_for = 0;
        return;
    }
    if (++dark_for <= SIGN_WAITS)
        return;
    at = (dark_for - SIGN_WAITS - 1) % SIGN_TURN;
    if (at > SIGN_TURN / 2)
        at = SIGN_TURN - at;
    SIGN_STYLE();
    at = SIGN_RGB | (255 - 11 * at) << 24;      /* never quite gone: the picture may stand still while something is loaded */
    SIGN_COLOUR(at);
    with_points(SIGN_PRINT, SIGN_X, SIGN_Y, sign_text);
    SIGN_DONE();
}
