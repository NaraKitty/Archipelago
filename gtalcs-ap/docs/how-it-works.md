# How it works, and what differs from GTA III and Vice City

Written while the Liberty City Stories world was made. Addresses are those of SLUS-21423. The design is that of the GTA III
world, so this page only says what is different here.

## The four parts

| Part | Job | Where |
|---|---|---|
| World | Items, checks, logic, options | `gtalcs_ps2/world.py`, `names.py`, `catalogue.py`, `story.py`, `options.py` |
| Patcher | Makes the seed's disc out of the player's own one | `gtalcs_ps2/patching/` |
| Add-on | A small program inside the game | `runtime/addon.c`, built to `patching/addon.bin` |
| Client | Talks to the server and to PCSX2 (PINE) | `gtalcs_ps2/client/` |

## Reading the game

- The program was made for the PSP first and moved to the PS2. It has no symbols and other compilers' habits, but the engine is
  Vice City's. Functions were found by the strings they use and by the script command that calls them.
- A file offset in `SLUS_214.23` is the address - 0x100000 + 0x1000. The global pointer is 0x3D6EF0.
- The add-on sits at 0x673200, the mailbox at 0x67EF00.
- The game has its own widescreen mode, so nothing had to be patched for that.

## The script is another one

`MAIN.SCM` looks like Vice City's from far away. Up close, nearly everything is packed differently:

- Numbers are stored in as few bytes as they need, floats too. Changing a number can change the length of a command, so the
  patcher takes the whole script apart and puts it together again (`patching/scm.py`).
- `ANDOR` carries the **count** of the conditions: 2 is "both of two", 22 is "one of two". A single condition stands alone.
- There are real routines with arguments, results and local variables of their own: `CALL (in, out, frame)`. They count on
  locals that begin at zero.
- The missions share their variables from $3934 on. A check may never watch one of those.
- The main script has 4597 variables with ours, 128 scripts can run at once.

## Missions and markers

- There are 70 story markers. They belong to Vincenzo Cilli, JD O'Toole, Salvatore Leone (three rows), Ma Cipriani, Maria
  Latore, Leon McAffrey, Donald Love (two rows), Ned Burner and Toshiko Kasen. Some are phones that ring.
- While a phone call is running the script hides the markers. It must not count as "the player has walked away".
- **Story locks** (`story_locks`): what the original keeps for a story mission waits for the marker of that mission, in the script and
  in the logic. What it only keeps for another part of the map is open, because the map is. `catalogue.WITH_STORY` is the list for the
  logic. `tests/script_logic.py` reads the questions in the finished script after each round of a seed, and compares both.
- One marker is on a roof, with a note on the door. The original puts the note there, and so does the patch.
- The closing cutscenes and the credits belong to the last marker. When its mission is passed, nothing is said, and the picture gets
  black. That mission's own script ends behind the black picture, and what would fade in there is skipped. Then the script of The
  Sicilian Gambit is started once more with the variable `ending` set, and plays nothing but the original's routine for its ending.
  That routine waits for traffic, so the player has to be in its place in Portland first. As long as `ending` is not 0, the add-on keeps
  the game's own "Loading..." and its postcard for the way to another island off the black picture. The autosave comes after the
  credits. On any other marker The Sicilian Gambit ends like every mission: it puts the player in front of the lighthouse and fades in.
- Mission 81 and some others lead the player away before they begin. That belongs to them.
- A mission that ends inside a building takes the player there. The way back switches the interior off first.

## Characters and vehicles

- The files of the story's people come in two formats: one for the cutscenes, one for the streets. The add-on looks into the file
  when it is loaded (`body_hook`) and reads either kind, so anybody can play in a cutscene and walk in the streets.
- The two kinds have different skeletons. A cutscene body has its legs at the pelvis and its arms at the chest, a street body at the
  spine and the neck, and cutscenes find bones by number while the streets go by their place in the row. `line_up`, `fit` and `fit_body`
  in the add-on hang every limb where the movement expects it, and `faces.h` says how far each face is from the original one.
- Models 105 and 106 are in the list of people, but there is no file for them on the disc. They are never used.
- Missions hand model numbers to shared routines, or keep them in variables. Those numbers have to stay as they are
  (`shuffle._handed_on`), or the mission waits for one model and builds another.
- Bodies have sets of movements of different sizes. Where a body lacks a movement, the add-on gives it a plain one.

## What Liberty City Stories has more of

| New | How it is a check |
|---|---|
| Safe house rewards | Three houses, the same weapons in each. Taken in any of them |
| Outfits | The wardrobe says which one was put on |
| Shops with counters | A counter after each payment, told apart by the price |
| Love Media's car list | The variable that crosses out the vehicle |
| Car and bike salesman, noodles, pizza, Trash Dash, tour guide | The variable that opens the next step |
| Street races, Bumps & Grinds, RC missions, hit lists, Slash TV, Avenging Angels | The variable for "won" |

A pickup belongs to its **exact** place: the script and the check are compared bit by bit, and the patcher refuses to
build a disc if one check has no pickup.

## Hidden packages

- The original's script does everything itself. A thread (`H_PACKS`) marks each package that was picked up in $11 to $110 and counts in
  $561. It shows the text, pays, and hands out a reward for every tenth: $111 to $120. Only the marks are saved. After loading, mission 1 of
  the script puts back the packages without a mark and counts the others. Command 05F0 gives the number to the statistics (0x408F04).
- With packages as items, $561 only holds the received ones. The add-on counts them in a saved variable of ours, behind the bits of the checks,
  and writes the number into $561 and the statistics. The patch takes all counting and the texts out of the thread and out of mission 1
  (`world.packages_as_items`), and mission 1 starts $561 with our variable.
- The rewards are looked at in every round of the thread, not only after a pickup. When many packages come at once, the rewards follow one
  after the other.
- The original puts no packages back once all ten rewards were given, and ends the thread. With packages as items, places may still
  be left then, so both of that is gone.

## Shops and side missions

- The first purchase of a thing is caught where the original hands it over: the money is taken, the mark for the check is set and
  the weapon is left out. For random weapons the add-on draws one from a list the patch writes behind its settings.
- A side mission exchanges the vehicle by its own script (`patching/rides.py`): it picks another model of the same type, waits until
  it is loaded and puts the player into it. A course first looks at its own parking space, so no vehicle elsewhere can start it.

## Bugs of the original

| Bug | In Liberty City Stories |
|---|---|
| The riot cheats never end | They change the table of enemies for good, as in GTA III. Now they are switched on and off |
| A rocket that hits after its shooter is gone reads through an empty pointer | It asks first whether there is a shooter |
| `SET_PLAYER_DRUNKENNESS` was never finished | The Drunk Trap uses the late steering alone |

## Testing without playing for weeks

As for GTA III: test discs get one more script that takes orders through the mailbox, and a mission is "passed" by moving its
script to the passed part. Two things to know:

- Setting only our own "passed" marks does not move the original's counters. The markers after that may stay away.
- The autosave waits until the player has been free for two seconds, and until they have got out of a boat or an aircraft.
