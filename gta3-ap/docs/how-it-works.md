# How it works, and what to know for the next GTA

Written while the GTA III world was made. Addresses are those of SLUS-20062, version 1.40.

## The four parts

| Part | Job | Where |
|---|---|---|
| World | Items, checks, logic, options | `gta3_ps2/world.py`, `names.py`, `catalogue.py`, `story.py`, `options.py` |
| Patcher | Makes the seed's disc out of the player's own one | `gta3_ps2/patching/` |
| Add-on | A small program inside the game | `runtime/addon.c`, built to `patching/addon.bin` |
| Client | Talks to the server and to PCSX2 (PINE) | `gta3_ps2/client/` |

Most of the randomizer is done in the **game's own script**, `DATA/MAIN.SCM`. `patching/scm.py` takes it apart into commands,
changes them, and puts it together again with all jumps and mission offsets corrected. The add-on only does what a
script cannot: see pickups disappear, colour the HUD, talk to the client, end riots, save by itself.

## Reading the game

- The executable still has its symbols. Every function and variable has a name, which saves months.
- A file offset in `SLUS_200.62` is the address - 0x100000 + 0x80.
- The add-on sits behind the last used byte of the program, at 0x6AF4C0, and the heap starts later instead.
- `CTheScripts::ScriptSpace` is at 0x4A06A0. Variable `$n` is at that address + 4 n. The game has 4313; ours come after them.
- Our variables are saved with the game. That is how a save knows its seed, its order and how many items it has.

## Random missions at their old markers

- A marker is a small script that waits for the player and starts "its" mission. Only the number changes.
- What a mission does when it is **passed** (flags, phone calls, the next marker) belongs to the marker, not to the mission.
  The patcher takes this part out of every mission and gives it to the marker's own thread.
- Before a mission starts, the player goes to where its own marker was, and the things it expects are set.
- Afterwards the player goes to where the marker's own mission would have ended. Those places are in `story.ENDINGS`.
- The closing cutscene and the credits belong to the last marker. They stay in the script of "The Exchange", which jumps over them. When
  the last marker is passed, the picture gets black, and that mission is started once more with the variable `ending` set: then it plays
  nothing but its ending.
- "Last Requests" opens the way off Portland and "Give Me Liberty" the first hideout. Both happen at the start here.

## Checks and logic

- A check is a bit in the mailbox. The add-on sets it from a script variable that reached a value, or from a pickup
  that is gone. The client reads the bits and never has to guess.
- The logic is small, because the whole map is open: a marker needs the markers before it and, with gates, its items.
  `tests/script_logic.py` plays seeds on the real patched script and compares it with the world's logic.
- An item is one command in the mailbox. The save counts what it has received, so older saves and new games catch up.
- Hidden packages are items too. The add-on keeps the game's own counter at the number of received ones: an item adds one, and a
  package that is picked up at its place is taken back again and only leaves its check. Everything that hangs on the counter
  (statistics, the script that hands out the rewards, the milestone checks) follows without a change of its own.

## Shops, vehicles and characters

- Goods in the gun shops are pickups. The add-on sits in the original's "take a pickup" routine.
- The first purchase of a thing is caught where the original hands it over: the money is taken, the mark for the check is set and
  the weapon is left out. For random weapons the add-on draws one from a list the patch writes behind its settings.
- A side mission exchanges the vehicle by its own script (`patching/rides.py`): it picks another model of the same type, waits until
  it is loaded and puts the player into it. A course first looks at its own parking space, so no vehicle elsewhere can start it.
- People of the cutscenes and of the streets have bodies of one kind but heads of two. The add-on finds and draws the right one.

## What the add-on draws

- The model on the pickups (`runtime/logo.h`, the same file in all five games) is 6 balls of 80 or 20 triangles. The add-on finds
  the pickup's object, hides it, works out the corners itself and hands them to the game's own 2D drawing function with their
  depth, so walls hide them. Its shadow is a soft disc at the height and slope the game reports for the ground.
- It is drawn right before the lights. In San Andreas the reflections of the lights come much earlier, before the ground: what is
  drawn there without its depth disappears.
- "Loading..." (`runtime/sign.h`) stands only in a picture that is completely black. Liberty City Stories and Vice City Stories
  have a sign of their own.
- Each press of the skip button sets a cutscene's clock back to where its camera ends. A script that waits for a later moment never
  gets there while somebody keeps pressing (`skip_pad`).
- A fade colour of 0,0,0 makes the game show one of its pictures. Black is 0,0,1.
- Every texture that is taken by hand must be given back, or the store of textures overflows after a few hundred models.
- The game's cutscene music player waits for ever if two cutscenes ask for music at once. The add-on stops the first one before.

## Bugs of the original that a randomizer has to fix

| Bug | Cause | Cure |
|---|---|---|
| Purple Nines never come back | "Rumble" calls `SET_GANG_PED_MODEL_PREFERENCE 6, 0`, and `CGangs::Initialise` does not reset it | Rumble sets -1, and `Initialise` clears it |
| The riot cheat never ends | It overwrites the relations of all kinds of people, and saves store them | The add-on keeps a copy, puts it back, and never saves in between |
| NPC rockets miss | The game turns the rocket around its own axis instead of up and down, and reads a target it has forgotten | The add-on works out the flight direction |
| NPCs with sniper rifles never fire | The game aims every sniper rifle through the camera, and only the player has one | They fire like any other gun |
| A mission waits for ever after an RC car's death | A full-size car leaves a wreck, an RC Bandit does not | The add-on ends the remote control then |

## Traps for whoever writes the add-on

- The PS2's floating point unit is not the usual MIPS one. `sqrt.s` takes its number from another field, and only
  `c.eq`, `c.olt` and `c.ole` exist. `tools/build_addon.py` refuses everything else.
- Loops of six instructions or fewer need padding (a bug of the processor). No `ll`/`sc`, no 64-bit multiplication.
- Function arguments are in $4 to $11, not only in $4 to $7.
- PCSX2 does not save its state while the memory card is being written.

## Testing without playing for weeks

- Test discs get one more script thread that takes orders through the mailbox: go there, start mission n, make somebody
  with weapon w.
- A mission is "passed" by moving its thread to the passed part. Put the thread to sleep first, and never do it during
  a cutscene: the cutscene's settings stay on otherwise.
- `tools/pine_hub.py` lets the client and a test share one PINE connection.
