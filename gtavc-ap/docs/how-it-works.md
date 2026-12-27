# How it works, and what differs from GTA III

Written while the Vice City world was made. Addresses are those of SLUS-20552, version 1.40. The design is that of the
GTA III world, so this page only says what is different here.

## The four parts

| Part | Job | Where |
|---|---|---|
| World | Items, checks, logic, options | `gtavc_ps2/world.py`, `names.py`, `catalogue.py`, `story.py`, `options.py` |
| Patcher | Makes the seed's disc out of the player's own one | `gtavc_ps2/patching/` |
| Add-on | A small program inside the game | `runtime/addon.c`, built to `patching/addon.bin` |
| Client | Talks to the server and to PCSX2 (PINE) | `gtavc_ps2/client/` |

## Reading the game

- The executable has **no symbols**. GTA III's has them, and both games are built from the same engine. Functions were
  recognised by comparing their code with GTA III's, by the strings they use, and by the script command that calls them.
- A file offset in `SLUS_205.52` is the address - 0x100000 + 0x80. The global pointer is 0x4B1DF0.
- The add-on sits at 0x6CE8C0, the mailbox at 0x6DB600, and the heap starts later instead.
- `CTheScripts::ScriptSpace` is at 0x54B580: 205000 bytes for the main script and 35000 for a mission. Variable `$n` is at
  that address + 4 n. The game has 8569; ours come after them.
- There is no free room on the disc. The patcher finds files that are there twice and uses the place of the second copy.

## Missions and markers

- There are 57 story markers of 17 contacts: the hotel, the usual markers, the payphones and Kaufman Cabs.
- The intro and the ride to the Ocean View Hotel are the original's. The marker in its lobby is the first one, and "An Old Friend",
  which the original plays there, is a mission like the others.
- The bridges are open from the start, but the script goes on asking whether "Phnom Penh '86" was passed: for its storm
  warnings, and to keep the ambulance, the fire engine and the police on the beach side. `_forget_the_storm` ends that.
- The player must not get another model while sitting in a car. The game keeps a pointer to the sitting animation, which is
  freed with the old model, and writes -1000.0 into whatever stands there later. The taxi company's missions begin in a
  cab, so there the clothes come first.
- Two markers are inside the mansion. After a mission that ends in there the script `doors` has to run once, or the player
  stays locked in. "Shakedown", "Bar Brawl" and "Keep Your Friends Close..." need the mansion open, so `open` runs in front of them.
  Afterwards, also after a failure or a death, `doors` shuts it again unless the marker of "Rub Out" is passed. It asks the game's own
  variable for that, the one that the original asks too. Nothing else that belongs to the owner is given out early.
- The closing cutscene and the credits belong to the last marker. They stay in the script of "Keep Your Friends Close...", which jumps
  over them. When the last marker is passed, the picture gets black, and that mission is started once more with the variable `ending`
  set: then it plays nothing but its ending.
- A press of cross or start skips a cutscene by setting its clock to the end of the camera's path. In "Keep Your Friends Close..." the
  script waits for a moment 0.7 seconds after that end, so in the original the game hangs for as long as the button is tapped. `skip_pad`
  in the add-on lets only the first press count.
- The businesses are for sale after the estate's first marker. Cap The Collector waits until seven of them earn money: the
  print works and the estate, whose markers come before it anyway, four that only have to be bought and used, and one of the
  film studio, Kaufman Cabs and the Malibu Club with all its markers passed. The logic knows all three ways.
- The last marker needs Cap The Collector.

## What Vice City has more of

| New | How it is a check |
|---|---|
| Properties | The variable the script sets when one is bought |
| Store robberies | The script counts every store once |
| Outfits | The pickup with the outfit has been taken |
| Shops with counters | The add-on sees which article was paid for |
| Sunshine Autos | Six cars on each of four lists |
| Stadium, races, choppers, RC missions | The variable that opens the next step or keeps the best time |

## Shops, vehicles and characters

- The first purchase of a thing is caught where the original hands it over: the money is taken, the mark for the check is set and
  the weapon is left out. For random weapons the add-on draws one from a list the patch writes behind its settings.
- A hardware store refuses what the player already holds. That could block a check, so the first purchase always works.
- A side mission exchanges the vehicle by its own script (`patching/rides.py`): it picks another model of the same type, waits until
  it is loaded and puts the player into it. A course first looks at its own parking space, so no vehicle elsewhere can start it.
- Fifteen people exist only as small cutscene bodies. `people.py` writes a street body for each of them.

## Hidden packages

- Hidden packages are items too. The add-on keeps the game's own counter (0x5C6F64) at the number of received ones: an item adds
  one, and a package that is picked up at its place is taken back again and only leaves its check. Everything that hangs on the
  counter (statistics, the script that hands out the rewards, the milestone checks) follows without a change of its own.
- The script copies the counter to variable 1293 every half second. The milestone checks and the rewards look at that variable.

## Bugs of the original

| Bug | In Vice City |
|---|---|
| Purple Nines never come back | Not there: gangs are set up differently |
| The riot cheat never ends | The same as in GTA III, and cured the same way |
| NPC rockets miss | The same as in GTA III, and cured the same way |
| A rocket that hits after its shooter is gone reads through an empty pointer | It asks first whether there is a shooter (0x148F80) |
| The mark of the hospital's taxi is saved, the taxi is not. After loading, the radar follows a car that is not there | `old_marks` in the add-on ends every mark whose car, person or object is gone |
| Questions about what stands between two points have no limit: a line that leaves the map reads, and even writes, behind the table of map sectors | `sight_clear` and `sight_hit` answer "nothing in the way" for sectors outside the table |
| NPCs with sniper rifles never fire | The makers fixed it themselves |

## Testing without playing for weeks

As for GTA III: test discs get one more script thread that takes orders through the mailbox, and a mission is "passed" by moving
its thread to the passed part. Two things to know:

- Look at which mission is running before moving its thread. The passed part of another mission crashes the game.
- The autosave stops the game for a moment after each mission. That is not a freeze. It waits while the player sits in a boat or a
  helicopter, because the loaded game puts them next to nothing but water or air.
