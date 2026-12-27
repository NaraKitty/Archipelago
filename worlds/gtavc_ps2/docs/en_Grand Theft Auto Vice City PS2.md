# Grand Theft Auto: Vice City (PlayStation 2)

A randomizer in the style of the Rainbomizers, with Archipelago checks and items.

## Where is the options page?

The [player options page for this game](../player-options) contains all the options you need to configure and export a
config file. Every single thing below is a setting of its own.

## What does randomization do to this game?

The game plays its intro, and you drive to the Ocean View Hotel as usual. The marker in the hotel is the first one. From there on
the mission markers appear in their normal places and in their normal order, but each one starts a random story mission, "An Old
Friend" among them. When you pass it, you stand where the marker's own
mission would have ended. If you fail, the marker comes back with the same mission.
While a mission from another part of the map is loaded, the screen stays black with a small "Loading" in the corner.

The whole map is open from the start: both islands with all bridges, Starfish Island, the golf club and the film studio. A
mission can start on one side and send you to the other one.

What the original pays you for missions, hidden packages, rampages and so on are items now, spread over the multiworld.
So are the hidden packages themselves, the weapons that appear in your hideouts for them, and the parked Sea Sparrow, Rhino and
Hunter. What you pick up in the city is sent to somebody, and your packages, your weapons and your money come from you or from
anybody else.

## What is the goal?

| Goal | You win when |
|---|---|
| last_mission | you pass the mission at the Vercetti Estate's fourth marker, the last one of the story |
| all_missions | you have passed the missions at all 57 story markers |

With **Keep The Last Mission Last** the last marker always has its own mission, Keep Your Friends Close. When you pass the last
marker, whatever its mission is, the closing cutscene and the credits play, and then you are free to go on. Keep Your Friends Close
on any other marker simply ends with "Mission Passed". If it comes before the mansion is yours, the mansion is open for that mission only.

As in the original, the businesses are for sale once the Vercetti Estate's first marker is passed, and Cap The Collector
waits until seven of them earn money. **Property Prices** makes them cheaper or free.

## What is a check?

There are up to 519 of them. The full list with all places is in `checks.md`, which comes with the world file. Each line
is a setting:

| Setting | Checks | What you do |
|---|---|---|
| Story missions (always on) | 57 | Pass the mission at a marker, the payphones and Kaufman Cabs included |
| Race And Side Mission Checks | 22 | The three stadium events, the shooting range, four chopper checkpoints, six street races, the RC missions, Trial By Dirt, Test Track, PCJ Playground, Cone Crazy and Checkpoint Charlie |
| Property Checks | 15 | Buy a business or a house |
| Randomize Hidden Packages | 100 | Pick up what lies where the original hides a package |
| Hidden Package Milestone Checks | 10 | Have 10, 20 and so on up to 100 packages |
| Rampage Checks | 36 | Finish a rampage, and all of them |
| Unique Stunt Checks | 37 | Land a unique jump, and all of them |
| Store Robbery Checks | 16 | Rob a store, and all of them |
| Sunshine Autos Checks | 24 | Bring each vehicle on the four lists |
| Side Job Checks | 21 or 32 | Taxi, paramedic, firefighter, vigilante, pizza, ice cream and the Pole Position Club |
| Randomize Side Job Rewards | 5 of these | What the side jobs give for good becomes items. The long jobs that end in one are checks then, even with Side Job Checks on "some" |
| Street Weapon Checks | 41 | Pick up a weapon that lies in the city, the first time |
| Street Pickup Checks | 74 | The same for health, body armour, adrenaline and police bribes |
| Randomize Hideout Rewards | 7 | Pick up a weapon in your hideout after you received its item |
| Clothing Shop Checks | 12 | Put on an outfit for the first time |
| Gun Shop Checks | 21 | Buy something in Ammu-Nation or from Phil. The first purchase of each thing only sends its check; from the second one on you get it |
| Tool Shop Checks | 15 | The same for the three hardware stores |

Many things are on sale from the start. The others come once a marker is passed, as in the original:

| Shop | What comes, and after whose marker |
|---|---|
| Ocean Beach Ammu-Nation | Body Armour (Ken Rosenberg's third), Shotgun (Colonel Cortez's second), Kruger (Cortez's third) |
| North Point Mall Ammu-Nation | Body Armour (Ken's third), Uzi (Ricardo Diaz's first), Stubby Shotgun (Diaz's second) |
| Downtown Ammu-Nation | Python, MP5 and M4 (Diaz's fifth), PSG-1 (the Vercetti Estate's first), SPAS-12 (the Estate's second) |
| Washington Beach Hardware Store | Baseball Bat (Ken's fourth), Machete (Cortez's first) |
| Vice Point Hardware Store | Katana (Diaz's first) |
| Phil's Place | Everything (Phil Cassidy's second) |

Nothing asks for a certain outfit any more: soldiers and policemen let you in as you are.

### How do I see which pickups are checks?

Six coloured balls in a ring, the Archipelago logo, turn above the ground wherever a pickup is still a check. Once it is sent, the
pickup looks as it always did. What a shop has on display stays visible with its price, and the logo turns above it.

A pickup with the logo can always be taken: walk into it and its check is sent, even with full health or armor, with no police after
you, or with the same kind of weapon in your hands. If the game would not have given you the thing itself just then, it stays there.

A check belongs to a **place**. If the pickups are shuffled, a shotgun may lie where the original has a police bribe, and it
sends that place's check.

### How do hidden packages work?

With **Randomize Hidden Packages**, 100 of the items in the multiworld are your hidden packages. You can find them yourself, and so can
everybody else: they may lie at any check of any game. The 100 places in Vice City are 100 checks, and each one sends whatever
it holds.

Only the packages you **receive** count. When one arrives, the game shows it in its own way, "Hidden Package 3 of 100", and
the statistics, Hidden Package Milestone Checks and, without Randomize Hideout Rewards, the weapons in your hideouts and the parked
Sea Sparrow, Rhino and Hunter go by that number. Picking something up at one of the places does not change it, unless your own
package was there.

Off: hidden packages are as in the original. They count when you pick them up, and they are no checks.

## Which items can I receive?

| Item | What it does |
|---|---|
| Progressive Mission | Opens the next locked story marker |
| Progressive Ken Rosenberg, Progressive Ricardo Diaz and so on | Opens the next locked marker of that contact |
| Hidden Package | One more of your 100 hidden packages |
| Hideout Python, Hideout Minigun ... | Makes this weapon appear in the hideouts |
| Parked Sea Sparrow, Parked Rhino, Parked Hunter | Puts this vehicle where the original would put it |
| $500 up to $1,000,000 | Money, the same amounts the original pays |
| Weapons and tools | With ammunition, straight into your hand. While you carry another loaded weapon of the same kind, the new one waits until that one is empty. Everything the gun and tool shops sell is among them |
| Clothes: ... | You wear it at once. Only for the looks |
| Health, Body Armour | Fill you up. While you have no room for them they wait, and come when you need them |
| Police Bribe | Works at once |
| Upgrade: Never Get Tired | You can run as long as you like. In the original a side job gives this |
| Upgrade: Fireproof | Fire does not hurt you. In the original a side job gives this |
| Upgrade: More Armour, Upgrade: More Health | Up to 150 instead of 100. In the original a side job gives this |
| Upgrade: Taxi Boost Jump | Press L3 in a taxi and it jumps. In the original a side job gives this |
| Upgrade: Fast Reload | You reload at once. In the original a side job gives this |
| Vehicle: Banshee, Rhino and others | The vehicle appears beside you |

The traps, of which you can choose any (**Traps**, and **Trap Chance** for how many): Wanted Level Trap, Slow Motion Trap,
Fast Forward Trap, Earthquake Trap, Burning Car Trap, Fog Trap, Hurricane Trap, Riot Trap and Boomshine Trap, which makes
you drunk.

With **Randomize Money** off, things pay as they always did and there are no money items for them. Races, side jobs, robberies and your businesses always pay.

The game shows each item you receive, and what each check of yours sent, and to whom. After a mission or a side job that is a
subtitle. For everything that you pick up, a rampage or a stunt it stands where the original shows its large "1 out of 100".

The save counts what it has received: an older save, or a new game of the same seed, gets everything again that it lacks.

## What do the colours of the items mean?

When the game tells you what you sent, found or received, the colour of the item shows its kind, as in Archipelago's own
client:

| Colour | Kind |
|---|---|
| Purple | Important: somebody may need it to get on |
| Blue | Useful |
| Turquoise | Junk |
| Red | A trap |

## How do the progression gates work?

**Mission Progression Gates** locks the story markers:

| Choice | What opens the next marker |
|---|---|
| off | Passing the one before, as in the original |
| in_order | A Progressive Mission as well. It always opens the next locked marker of the story |
| by_contact | An item of that contact as well. The second Progressive Ricardo Diaz opens Diaz' second marker |

**Starting Missions** says how many are open from the start, and **Spare Progressive Missions** adds more items than are
needed, so that the last ones do not hold you up. A locked marker is not on the map, and says so if you walk to it. In the
client, `/missions` shows what you can start and what the others
wait for.

## All the other settings

### Missions

| Setting | What it does |
|---|---|
| Randomize Missions | Every marker starts a random story mission. Off: its own |
| After A Mission | Where you are after passing: at the original ending of that marker, at the marker, or where the mission left you |
| After Wasted Or Busted | Where you respawn when you get wasted: at the hospital near the marker, at the marker, or at the hospital near you. When you get busted, the police stations work the same way |
| Autosave In File 8 | Saves in file 8 after every passed mission. Files 1 to 7 are yours. It works on foot, in cars and on bikes, and waits while you are in a boat or a helicopter |

### Vehicles

| Setting | What it does |
|---|---|
| Random Mission Vehicles | Missions use other vehicles of a kind that fits. A car with four doors is only swapped for another one with four doors, so everybody fits in |
| Random Sub Mission Vehicles | Races, courses, stadium events and side jobs put you into another vehicle of the same type when they start: press R3 in a taxi and it is a Kuruma, for example. Firefighter keeps its fire truck, because of the water cannon |
| Random RC Vehicles | The three RC missions give you another RC vehicle, or a full-size car in the car race |
| Random Parked Vehicles | Parked vehicles are random |
| Random Traffic | Other vehicles drive around, police and gang cars included |
| Vehicle Colours | New colours for every model, or a rainbow |

With **Random Sub Mission Vehicles** a course starts in its own parking space: get into the vehicle that waits there, or park
one of your own of that type in the same space and get in. Yours is not swapped. After a side job you get your own back.

### Characters

| Setting | What it does |
|---|---|
| Player Model | You are one random character, or a new one after every mission start. Every outfit that you pick up gives you a new random character: in a shop, in a hideout, or where a mission sends you to get one. Missions still want you to go and get their clothes; only in Riot you may skip them, as in the original |
| Random Mission Characters | The characters in missions are random: pedestrians, or characters from the cutscenes |
| Random Cutscene Characters | The characters in the cutscenes are random: other cutscene characters, or pedestrians. Their lips do not move, because these models have no moving mouths |
| Random Pedestrians | Which pedestrians walk where is random, in every part of the city |
| Random Ped Voices | Pedestrians have random voices |
| Random Voice Lines | The voice lines of the story are shuffled, with their subtitles |

### Weapons and pickups

| Setting | What it does |
|---|---|
| Mission Weapons, Gang Weapons, Police Weapons | "guns" gives everybody a random gun. "anything" adds melee weapons, grenades, Molotovs, flamethrowers and rocket launchers, which is hard |
| Random Rampage Weapons | Another weapon that can do the job |
| Random Weapon Drops | Peds who die drop a random weapon |
| Random Shop Weapons | The gun and tool shops hand over a random weapon each time you buy one. Off: the one you chose |
| Random Street Pickups | What lies in the city trades places |

### Colours and weather

| Setting | What it does |
|---|---|
| HUD Colours, Menu Colours, Marker Colours, Pickup Colours, Explosion Colours, Street Lamp Colours, Laser Dot Colours | normal, static, one_set or rainbow, see below |
| Trails Colours | The colour of the game's Trails: one that belongs to the weather, a static one, or a rainbow |
| Rainbow Speed | How fast rainbows change |
| Random Weather | The weather comes in a random order, hurricanes included |
| Riot Weather | Riots are one more kind of weather |
| Random Timecycle | The timecycle is random: wild colours for sky, light and clouds, at every hour and in every weather |
| Random Radar Icons | The icons on the radar are shuffled |
| Random Cheats | The button codes of the cheats are shuffled |
| Widescreen Patch | Makes the game's own Wide Screen setting real 16:9: more at the sides, nothing cut off, and the HUD keeps its shape. A new game starts in 4:3; switch it on in the display settings, and your save keeps it |

**rainbow** changes all the time. **static** stands still, and is another random colour each time the HUD hides and
comes back, for example after a cutscene. **one_set** is random too but stays the same for the whole game.

## What happens in a riot?

For about a minute all peds fight each other. In the original the riot cheat can never be turned off
again, and a save keeps it for good. Here it ends completely: the old relations between all groups come back, and it is
never saved. Riots do not start during a mission. Riot Weather "sometimes" gives 4 of 64 hours in the game, "often" 12.

If you use one of the two riot cheats yourself, it works as this kind of riot too.

## How do saves work?

- Every seed has its own files on the memory card. Your normal Vice City saves are not touched and do not show up.
- If a save of another seed is loaded anyway, the game starts a new game instead of loading it.
- A save only fits the ISO it was made with. After an update of the world, a seed you already play keeps its disc.

## What does DeathLink do?

If you turn it on, your death is sent to the other DeathLink players, and theirs kills you. If you sit in a vehicle at that
moment, it explodes with you inside.

## What did you fix in the original?

- **NPCs with rocket launchers** aim up and down too. In the original their rockets only fly level.
- **The riot cheats** end, see above.
- **Three places where the game reads memory it should not** ask first now, for example when a save is loaded that was
  made while a taxi waited for you at the hospital.
- **The Cherry Popper's save point:** people report broken saves there. The door that the purchase leaves in the way is taken out,
  and you stand clear of the entrance before the game saves.
- The gang war bug that takes the Purple Nines away is one of GTA III. Vice City does not have it.

## What is in the Rainbomizers and not in here?

| Left out | Why |
|---|---|
| Statistics of weapons, vehicles and handling | They make the game unstable |
| Random particles, objects and animations | The same |
| Random place after getting wasted | You respawn near your marker instead |
| Wanted level rules | There is a Wanted Level Trap instead |
| Number plates, special abilities, character switches | Vice City does not have them |

## Who made the logo?

The Archipelago logo is by Krista Corkos and Christopher Wilson, under
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The model in the game is made after it.
