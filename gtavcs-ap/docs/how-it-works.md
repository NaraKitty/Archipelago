# How it works, and what differs from Liberty City Stories

Written while the Vice City Stories world was made. Addresses are those of SLUS-21590. The design is that of the GTA III
world and most details are those of the Liberty City Stories world, so this page only says what is different here.

## The four parts

| Part | Job | Where |
|---|---|---|
| World | Items, checks, logic, options | `gtavcs_ps2/world.py`, `names.py`, `catalogue.py`, `story.py`, `options.py` |
| Patcher | Makes the seed's disc out of the player's own one | `gtavcs_ps2/patching/` |
| Add-on | A small program inside the game | `runtime/addon.c`, built to `patching/addon.bin` |
| Client | Talks to the server and to PCSX2 (PINE) | `gtavcs_ps2/client/` |

## Reading the game

- The program has no symbols. Its functions were found by comparing it with Liberty City Stories, by the strings they use and by
  the script command that calls them.
- A file offset in `SLUS_215.90` is the address - 0x100000 + 0x1000. The global pointer is 0x4D50F0.
- The add-on sits at 0x74E000, the mailbox at 0x758C00.
- Traffic, zones and vehicle colours are in `PS2/GAME.DTZ`, which is packed and has to fit into its old size again.

## The script

- The player is a character like every other one: `$677` in all commands. There are no "player" commands.
- `CALL (in, out, frame)` calls a routine with arguments and results. The third number says where its own variables begin in
  the row of the caller. An index in brackets has to be a local variable.
- The main script never comes back from its call at 0x2FBA8, so whatever has to start with the game stands before it.
- 6400 variables are the limit, and the original uses nearly all. Ours lie in a gap at $5014.
- `$130` is the act of the story, `$6` the next mission of each contact, `$18` who is finished, `$4046` how many missions
  each one has in this act. The patch keeps these books as the original does, because shops, gangs, the empire and
  the houses look at them.
- A check can be a **mark**: the patched script sets a bit itself (`SET_BIT`-like commands 048D to 048F of the original). The
  add-on reads these bits together with the pickups it watches.

## Missions and markers

- 59 markers, 13 rows. Lance Vance and Louise have a row in two acts.
- **Story locks** (`story_locks`): what the original keeps for a story mission waits for the marker of that mission, in the script and
  in the logic. What it only keeps for another part of the map is open, because the map is. `catalogue.WITH_STORY` is the list for the
  logic. `tests/script_logic.py` reads the questions in the finished script after each round of a seed, and compares both.
- Mission 11 is the concert. It can be started again for money, and then it does not count for a marker.
- Missions 85 and 90 did not start without enough businesses. Any marker can hold them now, so they no longer ask.
- The closing cutscene and the credits belong to the last marker, whatever mission lies there (`_ending` in `patching/missions.py`).
  When that mission is passed, nothing is said: the picture gets black, the closing cutscene of Last Stand begins, then the credits run
  for some minutes, and then the player is free. The autosave is written after that. The state `ending` says how far it is.
- Last Stand's own script plays them: it is started once more for that. On any other marker the mission just ends like the others.
- The original starts the credits from its story script, five seconds after the last contact of the third act is done. That call is
  taken out; what it notes for the world afterwards ($662 and $260) stays.
- While `ending` is set, the add-on keeps back the game's own "Loading..." and its postcard for the way over the bay, so the
  black moments stay black (`loading_sign`, `postcard`).
- Seven endings of the original only say "on the ground". The patch has the measured heights.

## Characters and vehicles

- `disguise` in the add-on changes who the player is. In cutscenes the original looks for a cutscene body with the same number as the
  clothes; the patch has a cutscene body for every look.
- Cutscene bodies and street bodies are two kinds of file. The add-on looks into the file when it is loaded (`body_hook`) and reads
  either kind, so anybody can play in a cutscene and walk in the streets.
- The two kinds have different skeletons. A cutscene body has its legs at the pelvis and its arms at the chest, a street body at the
  spine and the neck, and cutscenes find bones by number while the streets go by their place in the row. `line_up`, `fit` and `fit_body`
  in the add-on hang every limb where the movement expects it. `faces.h` says how far each face is from the original one, and
  `lips` lets the one jaw bone of a street body follow the cutscene's.
- Vehicle 242, the Topfun van, has no shape to collide with. Making one crashes the game, so it is never used.
- Vehicle and person numbers travel through variables and routines. `shuffle._Finder` follows them.

## What Vice City Stories has more of

| New | How it is a check |
|---|---|
| Red balloons | The variable for each one |
| The empire | The titles and the number of sites, both the original's own variables |
| Races, car collection, outfits, gun shops, vehicle sellers | Marks |
| Watersports, quad, BMX and Sanchez courses, Crash!, PCJ, hover races and more | The variable for "won" |
| Skywolf | Its helicopter is an item |

Red balloons are items too. The add-on counts each received one in the original's own counter ($1398). A balloon that bursts at its
place only leaves its mark ($1299 and the 98 behind it), and that is its check. In the original everything a number of balloons brings
stood right behind the counting. Now the script of the balloons looks at the counter whenever it goes round
(`balloons_as_items` in `patching/world.py`). The statistics, the weapons in the safe houses, the 100 percent and the milestone
checks follow without a change of their own.

## Shops and side missions

- The first purchase of a thing is caught where the original hands it over: the money is taken, the mark for the check is set and
  the weapon is left out. For random weapons the add-on draws one from a list the patch writes behind its settings.
- A side mission exchanges the vehicle by its own script (`patching/rides.py`): it picks another model of the same type, waits until
  it is loaded and puts the player into it. A course first looks at its own parking space, so no vehicle elsewhere can start it.

## Testing without playing for weeks

As for the other games: test discs get one more script that takes orders through the mailbox, and a mission is "passed" by
moving its script to the passed part. `tests/script_logic.py` plays whole seeds inside the finished script, the original's
books included, and compares every step with the logic. `tests/script_models.py` looks for people, vehicles and weapons that
a mission uses without loading them.
