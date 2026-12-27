# How it works, and what differs from GTA III and Vice City

Written while the San Andreas world was made. Addresses are those of SLUS-20946, version 1.03. The design is that of the GTA
III and Vice City worlds, so this page only says what is different here.

## The four parts

| Part | Job | Where |
|---|---|---|
| World | Items, checks, logic, options | `gtasa_ps2/world.py`, `names.py`, `catalogue.py`, `story.py`, `options.py` |
| Patcher | Makes the seed's disc out of the player's own one | `gtasa_ps2/patching/` |
| Add-on | A small program inside the game | `runtime/addon.c`, built to `patching/addon.bin` |
| Client | Talks to the server and to PCSX2 (PINE) | `gtasa_ps2/client/` |

## Reading the game

- The executable has no symbols. A file offset in `SLUS_209.46` is the address - 0x100000 + 0x180. The global pointer is 0x66B0F0.
- The add-on sits at 0x8A5140, the mailbox at 0x8B1E00, and the heap starts later instead.
- Script variables start at 0x6B1FF0, the running mission is loaded 200,000 bytes later and may have 69,000. Variable `$n` is at
  that address + 4 n. The game has 10,942; ours come after them. Mission 37 fills its space, so superfluous instructions are
  taken out of the long missions (`Script.shorten`).
- Small scripts of their own, like those of the shops, are in `SCRIPT.IMG`.

## Missions and markers

- The intro and the ride home on the bicycle are the original's. Random missions begin with the marker at the Johnson House.
- **Story locks** (`story_locks`): what the original keeps for a story mission waits for the marker of that mission, in the script and
  in the logic. What it only keeps for another part of the map is open, because the map is. `catalogue.WITH_STORY` is the list for the
  logic. `tests/script_logic.py` reads the questions in the finished script after each round of a seed, and compares both.
  A slot that opens something runs the original's own instructions for it (`_opened_by`). The telephone calls that did the rest are
  gone, so a thread of ours (`_lock_thread`) opens what also asks for a licence, and shuts or opens the doors after each mission.
- Without the locks all of that happens at the start of the game.
- Zero's shop and Wang Cars show a green house when they are for sale, and only when you are near.
- There are 99 story markers of 20 contacts. One script thread looks after all of them: the game has room for 96 threads, and the
  casinos alone start more than forty.
- Story missions that are a cutscene or a drive, then a race, then a cutscene are put back together by one more thread (`_chain_thread`).
- What a mission does when it is passed is split in three: its own tidying up stays with it, its reward belongs to the marker, and
  what opens a part of the map happens at the start of the game.
- Missions that shut shops, gyms or garages get them opened again when they end (`finish`).
- **End Of The Line** is three missions in the pool, but its three markers run back to back (`story.FOLLOWED`). When one of them starts
  a mission, the state `follow` gets the number of the next. Once that marker is open, the marker thread starts it without anybody
  standing there, as soon as the add-on has set `rested`: the player moves freely again and the autosave is written. Starting a
  mission sets `follow` anew, so after a failed one nothing starts by itself, and its marker is back. For the progression gates the
  three count as one mission (`story.ONE_GATE`). Nobody moves the player between the parts: after the pass he stays where he is, and
  the picture gets black there when the next one starts. Only missions 110 and 111 leave him in the dark, in the palace that is shut
  from then on or at its door: after these he comes out at the door.
- **Moving the player** (`fold`, `hold`, `land`, `leave`, `glide`): the game's parachute script (PLCHUTE, state in variable 1513) takes the
  sudden stop of a move for the end of the fall and kills him. So before each move of ours it is told to clear up (state 6, as the
  original does in two missions), his speed is set to zero, and whoever loses the control in the air stays there until the picture is
  black. A parachute that is only on his back stays there. One case is different: after a mission, who falls or glides with the parachute
  in his hands (`glide`, `moved` is 2) is moved at his height and keeps his speed, so that he can open it and land by himself. That
  needs 40 m under him when the picture gets black, and 100 m (15 m if it is open) above the ground he goes to.
- **The ending** belongs to the last marker and not to the last mission. `_ending` takes the closing cutscenes and the credits out of
  mission 112's flow, so that it ends like any other mission wherever it is played. The pass of the last marker says nothing: it takes
  the control away, lets the picture get black and sets `ending` to 1. While it is 1, neither `finish` nor the tidying of the mission
  that was played there (`_stay_dark`) brings the picture back. The marker thread sets 2 and starts mission 112 once more. With 2 the
  mission plays only the ending: RIOT4E1, RIOT4E2, EPILOG and the credits. The add-on draws no "Loading" meanwhile (`sign.h`), and
  the autosave comes after the credits.
- **CJ's body** (`_turned_away`): two missions at the airstrip send a fat CJ away in the original. Here they never do, because the Fast
  Food Trap would lock them. Amphibious Assault still wants more than 50 lung capacity. Without it the mission ends unpassed, CJ goes
  back to the marker, and the marker shows again. The logic does not ask for the lungs: diving trains them from the start.
- Names that are given to script commands must have fewer than 16 letters. `CUTOFFCHINOSBLUE` has 16: the game then looks for clothes
  that do not exist and stands still for ever.

## What San Andreas has more of

| New | How it is a check |
|---|---|
| Gang tags | The game's own table says how much of each is sprayed over |
| Snapshots, horseshoes, oysters | Pickups with a place |
| Schools | The best score of each lesson |
| Unique stunts | The game's own table of jumps |
| Export cars | A counter for each of the ten lines of the board. The second list's third car is done when the third counter is 2 |
| Shops, clothes, haircuts, tattoos | The game's own list of what was bought. The patch lets it tell bought things from given ones |
| Girlfriends, territories | A variable of the script and a statistic |

## Gang tags, snapshots, horseshoes and oysters

- They are items too, and the game's own counters stand at the number of received ones. An item adds one (`collect` in `addon.c`),
  and what the player comes across only leaves its check. Everything that hangs on the counters (statistics, respect, the script
  that hands out the rewards, the milestone checks) follows without a change of its own.
- Snapshots, horseshoes and oysters are statistics 231, 241 and 243. In the three functions that pay for them the patch lets the
  game add 0 instead of 1 and skip the text and the prize (`NOT_COUNTED` in `program.py`). The luck of a horseshoe (statistic 233)
  and the $100,000 for all of a kind come from the add-on.
- Gang tags are script variable 801, which is saved. The original counts the sprayed walls in two places: `UpdateNumTagged`
  (0x4C1B80), which copies variable 801 now, and an instruction in the script `COLLS`, which is taken out. The walls themselves
  stay sprayed, and the checks and the missions look at them.
- The script compares each counter with 50 or 100 and not with "at least", so the add-on never counts any further.

## Shops, vehicles, cutscenes and the radio

- The first purchase of a thing is caught where the original hands it over: the money is taken, the mark for the check is set and
  the weapon is left out. For random weapons the add-on draws one from a list the patch writes behind its settings.
- Bought things are marked by the program in its own list. A 3 there means "really bought" and not just "worn".
- A side mission exchanges the vehicle by its own script (`patching/rides.py`): it picks another model of the same type, waits until
  it is loaded and puts the player into it. A course first looks at its own parking space, so no vehicle elsewhere can start it.
- Cutscenes and streets use different skeletons. `people.py` gives street people a cutscene body with the same skin, and their jaws move
  with the cutscene's own jaw bones. Only the pieces of the archives that change are written.
- Three bones mean something else from body to body. 201 is the belly, but a hat in OG Loc, Dwayne and the burger sellers, and what
  the policemen carry at the hip. 301 and 302 are the breasts, but Suzie's glasses, and in the men of the cutscenes they help the
  shoulders. `people.LOOSE` gives such a part back to the head, the hip or the upper arm whenever two kinds of bodies meet.
- A song of the radio is a body, up to three openings and up to three endings. The table `TRAKLKUP.DAT` says where each piece
  lies. `radio.py` lets whole songs trade places in it. The program itself and the large sound archives stay as they are.

## Testing without playing for weeks

As for GTA III: test discs get one more script thread that takes orders through the mailbox, and a mission is "passed" by moving its
thread to the passed part. The autosave stops the game for a moment after each mission. That is not a freeze.

A game that is saved in a car remembers "sits in a car" without the car, and crashes when it is loaded. The add-on takes that mark
away while it writes. In boats, trains and aircraft it waits until the player has got out.

The original takes the colours of the gangs' territories off the map after every load, just when the gang wars are on: the call at
0x3C6E18 gets the opposite of what it should get. They would stay away until the next gang war, death or mission, so `program.py`
changes that one instruction. The map itself still shows them only while the gang wars are on.
