# Grand Theft Auto: Vice City Stories (PlayStation 2)

A randomizer in the style of the Rainbomizers, with Archipelago checks and items.

## Where is the options page?

The [player options page for this game](../player-options) contains all the options you need to configure and export a
config file. Every single thing below is a setting of its own.

## What does randomization do to this game?

The game plays its intro and then starts a random mission. After that the mission markers appear in their normal places
and in their normal order, but each one starts a random story mission. When you pass it, you stand where the marker's own
mission would have ended. If you fail, the marker comes back with the same mission. The very first mission starts
again by itself until you pass it, as it does in the original.
While a mission from another part of the map is loaded, the screen stays black with a small "Loading" in the corner.

The whole map is open from the start: the mainland, the beach and everything between them. A mission can start on one side
of the bay and send you to the other one.

What the original pays you for missions, red balloons, rampages and stunts are items now, spread over the multiworld. So
are the red balloons themselves, and the weapons that they bring to your safe houses. What you pop or pick up in the city is
sent to somebody, and your balloons, your weapons and your money come from you or from anybody else.

## What is the goal?

| Goal | You win when |
|---|---|
| last_mission | you pass the mission at Ricardo Diaz's last marker, Last Stand, the last one of the story |
| all_missions | you have passed the missions at all 59 story markers |

When you pass the mission at the last marker, whichever mission that is, the closing cutscene and the credits play.

With **Keep The Last Mission Last** the last marker always has its own mission, Last Stand.

## What is a check?

There are up to 561 of them. The full list with all places is in `checks.md`, which comes with the world file. Each line
is a setting:

| Setting | Checks | What you do |
|---|---|---|
| Story missions (always on) | 59 | Pass the mission at a marker |
| Race And Side Mission Checks | 61 | The nine street races, watersports, the quad, BMX and Sanchez courses, Beach Patrol, Vice Sights, Fire Copter, Skywolf, Crims On Wings, Land, Sea And Air Ace, the PCJ Playgrounds, both hover races, Crash!, the Caddy course, Swinger's Club, Mashin' Up The Mall and Phil's Shooting Range |
| Randomize Red Balloons | 99 | Pop a red balloon in the city |
| Red Balloon Milestone Checks | 10 | Have 10, 20 and so on up to all 99 balloons |
| Rampage Checks | 35 | Finish a rampage |
| Unique Stunt Checks | 36 | Land a unique jump |
| Car And Boat Collection Checks | 32 | Bring each vehicle that is wanted at the docks in Viceport |
| Side Job Checks | 20 or 30 | Taxi, paramedic, firefighter, vigilante and air rescue |
| Randomize Side Job Rewards | 5 of these | What the side jobs give for good becomes items. The long jobs that end in one are checks then, even with Side Job Checks on "some" |
| Empire Checks | 9 or 18 | The titles you earn in the six trades, and owning 5, 10 and so on up to 30 sites |
| Street Weapon Checks | 52 | Pick up a weapon that lies in the city, the first time |
| Street Pickup Checks | 71 | The same for health, body armour and police bribes |
| Randomize Safe House Rewards | 10 | Pick up a weapon in a safe house after you received its item |
| Clothing Checks | 12 | Put on an outfit from the wardrobe for the first time |
| Gun Shop Checks | 23 | Buy something in an Ammu-Nation or at Stonewall J's. The first purchase of each thing only sends its check; from the second one on you get it |
| Vehicle Shop Checks | 13 | Buy a vehicle from a seller on the street for the first time |

**Skywolf** is flown in the Hunter at the airport. That helicopter is an item: it stands there once you have received it.

**The empire** begins with the third part of the story, when the mission at Lance Vance's marker "From Zero to Hero" is
passed. Its checks wait for that. Two story missions asked for a certain number of businesses in the original; here they
do not.

The docks want the cars in three lists of eight, one after the other, and the boats all at once.

The gun shops get new weapons as the story goes on: the Rocket Launcher in Ocean Beach once Lance Vance's ninth marker is
passed, and the Minigun in the Vice Point Mall once Gonzalez's third is.

Nothing asks for a certain outfit any more: Fort Baxter lets you in as you are.

The vehicles that start a job have to be the ones parked at its place.

### How do I see which pickups are checks?

Six coloured balls in a ring, the Archipelago logo, turn above the ground wherever a pickup is still a check. Once it is sent, the
pickup looks as it always did.

A pickup with the logo can always be taken: walk into it and its check is sent, even with full health or armor, with no police after
you, or with the same kind of weapon in your hands. If the game would not have given you the thing itself just then, it stays there.

A check belongs to a **place**. If the street pickups are shuffled, a shotgun may lie where the pistol used to be, and it
sends the pistol's check.

### How do red balloons work?

With **Randomize Red Balloons**, 99 of the items in the multiworld are your red balloons. You can find them yourself, and so can
everybody else: they may lie at any check of any game. The 99 places in Vice City are 99 checks, and each one sends whatever
it holds.

Only the balloons you **receive** count. When one arrives, the game shows it in its own way, "Red Balloon 3 of 99", and
the statistics, Red Balloon Milestone Checks and, without Randomize Safe House Rewards, the weapons in your safe houses go by that
number. Popping a balloon at one of the places does not change it, unless your own balloon was there.

Off: red balloons are as in the original. They count when you pop them, and they are no checks.

## Which items can I receive?

| Item | What it does |
|---|---|
| Progressive Mission | Opens the next locked story marker |
| Progressive Phil Cassidy, Progressive Lance Vance and so on | Opens the next locked marker of that contact |
| Red Balloon | One more of your 99 red balloons |
| Safe House AK, Safe House M249 ... | Makes this weapon appear in your safe houses |
| Outfit: Tracksuit, Outfit: Repo-Man ... | You wear these clothes at once. Only for the looks |
| Hunter at the Airport | Puts the helicopter for Skywolf on its place |
| $50 up to $500,000 | Money, the same amounts the original pays |
| Weapons | With ammunition, straight into your hand. While you carry another loaded weapon of the same kind, the new one waits until that one is empty. Everything the gun shops sell is among them |
| Health, Body Armour | Fill you up. While you have no room for them they wait, and come when you need them |
| Police Bribe | Works at once |
| Upgrade: Never Get Tired | You can run as long as you like. In the original a side job gives this |
| Upgrade: Fireproof | Fire does not hurt you. In the original a side job gives this |
| Upgrade: More Armour, Upgrade: More Health | You can have more of it. In the original a side job gives this |
| Upgrade: Taxi Boost Jump | Your taxi can jump. In the original a side job gives this |
| Vehicle: Banshee, Rhino and others | The vehicle appears beside you |

The traps, of which you can choose any (**Traps**, and **Trap Chance** for how many): Wanted Level Trap, Slow Motion Trap,
Fast Forward Trap, Earthquake Trap, Burning Car Trap, Fog Trap, Hurricane Trap, Riot Trap and Drunk Trap, which makes
your steering answer late.

With **Randomize Money** off, things pay as they always did and there are no money items for them. Races and side jobs always pay.

The game shows each item you receive, and what each check of yours sent, and to whom. After a mission or a side job that is a
subtitle. For everything that you pick up, a red balloon, a rampage or a stunt it stands where the original shows its large "1 out of 100".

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

## When does side content open?

The whole map is open, and with it all red balloons, rampages, stunts and pickups, the taxi, police, ambulance and fire engine
jobs, the PCJ and Caddy courses and Crash! in Viceport. With **Story Locks** on, as it is by default, what the original keeps for
a story mission waits for the marker of that mission:

| Marker | What it opens |
|---|---|
| Sergeant Jerry Martinez 2 | Phil's Shooting Range |
| Sergeant Jerry Martinez 3 | The seller of the bullet-proof Sanchez |
| Marty Jay Williams 4 | Stonewall J's, which sells weapons |
| Louise Cassidy-Williams 1 | The street races, and the quad for sale in Little Havana |
| Louise Cassidy-Williams 3 | The outfit Trailer Trash |
| Louise Cassidy-Williams 4 | The seller of the bullet-proof Ventoso |
| Lance Vance 2 | The car collection at the docks |
| Lance Vance 5 | The third part of the story: the empire, whose businesses bring seven outfits, the boat collection, Mashin' Up The Mall, Beach Patrol, Vice Sights, the Fire Copter, Air Rescue, Skywolf, Crims On Wings, Land, Sea And Air Ace, both hover races, and seven more sellers of vehicles |
| Umberto Robina 4 | The outfit Cuban Style |
| Armando and Diego Mendez 3 | The quad for sale in Washington Beach |
| Reni Wassulmaier 1 | Crash! on Prawn Island |
| Reni Wassulmaier 3 | The seller of the bullet-proof Stretch |
| Reni Wassulmaier 4 | Watersports, and the Wet Suit |
| Lance Vance 6 | The outfit Pastel Suit |
| Lance Vance 10 | The seller of the Bovver '64 |
| Gonzalez 1 | The Swinger's Club |
| Ricardo Diaz 5, the last one | The outfit Winner |

With Story Locks off, all of this is open from the start except for the empire. The logic knows either way.

## How do the progression gates work?

**Mission Progression Gates** locks the story markers:

| Choice | What opens the next marker |
|---|---|
| off | Passing the one before, as in the original |
| in_order | A Progressive Mission as well. It always opens the next locked marker of the story |
| by_contact | An item of that contact as well. The second Progressive Phil Cassidy opens Phil's second marker |

**Starting Missions** says how many are open from the start, and **Spare Progressive Missions** adds more items than are
needed, so that the last ones do not hold you up. A locked marker is not on the map, and says so if you walk to it. In the
client, `/missions` shows what you can start and what the others
wait for.

## All the other settings

### Missions

| Setting | What it does |
|---|---|
| Randomize Missions | Every marker starts a random story mission. Off: its own |
| Story Locks | Side content opens where the original opens it: see [below](#when-does-side-content-open). Off: all of it is open from the start |
| After A Mission | Where you are after passing: at the original ending of that marker, at the marker, or where the mission left you |
| After Wasted Or Busted | Where you respawn when you get wasted: at the hospital near the marker, at the marker, or at the hospital near you. When you get busted, the police stations work the same way |
| Autosave In File 8 | Saves in file 8 after every passed mission. Files 1 to 7 are yours. It works on foot, in cars and on bikes, and waits while you are in a boat or in the air |

### Vehicles

| Setting | What it does |
|---|---|
| Random Mission Vehicles | Missions use other vehicles of a kind that fits. A car with four doors is only swapped for another one with four doors, so everybody fits in |
| Random Sub Mission Vehicles | Races, time trials, courses and side jobs put you into another vehicle of the same type when they start: press R3 in a taxi and it is a Kuruma, for example. Firefighter and Fire Copter keep theirs, because of the water cannon, and so do airplanes, hovercraft and armed helicopters |
| Random Parked Vehicles | Parked vehicles are random |
| Random Traffic | Other vehicles drive around, police and gang cars included |
| Vehicle Colours | New colours for every model, or a rainbow |

With **Random Sub Mission Vehicles** a course starts in its own parking space: get into the vehicle that waits there, or park
one of your own of that type in the same space and get in. Yours is not swapped. After a side job you get your own back.

### Characters

| Setting | What it does |
|---|---|
| Player Model | "other_characters": each outfit in the wardrobe is another character. "every_mission": you are a new random character after every mission start |
| Random Mission Characters | The characters in missions are random: pedestrians, or characters from the cutscenes |
| Random Cutscene Characters | The characters in the cutscenes are random: other cutscene characters, or pedestrians |
| Random Pedestrians | Which pedestrians walk where is random, in every part of the city |
| Random Ped Voices | Pedestrians have random voices |
| Random Voice Lines | The voice lines of the story are shuffled, with their subtitles |

### Weapons and pickups

| Setting | What it does |
|---|---|
| Mission Weapons, Gang Weapons, Police Weapons | "guns" gives everybody a random gun. "anything" adds melee weapons, grenades, Molotovs, flamethrowers and rocket launchers, which is hard |
| Random Rampage Weapons | Another weapon that can do the job |
| Random Weapon Drops | Peds who die drop a random weapon |
| Random Shop Weapons | Ammu-Nation hands over a random weapon each time you buy one. Off: the one you chose |
| Random Street Pickups | What lies in the city trades places |

### Colours and weather

| Setting | What it does |
|---|---|
| HUD Colours, Menu Colours, Marker Colours, Pickup Colours, Explosion Colours, Street Lamp Colours, Laser Dot Colours | normal, static, one_set or rainbow, see below |
| Trails Colours | The colour of the Trails, the blur over the whole screen: one that belongs to the weather, a static one, or a rainbow |
| Rainbow Speed | How fast rainbows change |
| Random Weather | The weather comes in a random order, hurricanes included |
| Riot Weather | Riots are one more kind of weather |
| Random Timecycle | The timecycle is random: wild colours for sky, light and clouds, at every hour and in every weather |
| Random Radar Icons | The icons on the radar are shuffled |
| Random Cheats | The button codes of the cheats are shuffled |

**rainbow** changes all the time. **static** stands still, and is another random colour each time the HUD hides and
comes back, for example after a cutscene. **one_set** is random too but stays the same for the whole game.

## What happens in a riot?

For about a minute all peds fight each other. In the original the riot cheat can never be turned off
again, and a save keeps it for good. Here it ends completely: the old relations between all groups come back, and it is
never saved. Riots do not start during a mission. Riot Weather "sometimes" gives 16 of 256 hours in the game, "often" 48.

If you use one of the two riot cheats yourself, it works as this kind of riot too.

## How do saves work?

- Every seed has its own files on the memory card. Your normal Vice City Stories saves are not touched and do not show up.
- If a save of another seed is loaded anyway, the game starts a new game instead of loading it.
- A save only fits the ISO it was made with. After an update of the world, a seed you already play keeps its disc.

## What does DeathLink do?

If you turn it on, your death is sent to the other DeathLink players, and theirs kills you. If you sit in a vehicle at that
moment, it explodes with you inside.

## What did you fix in the original?

- **NPCs with rocket launchers** aim up and down too. In the original their rockets only fly level.
- **The riot cheats** end, see above.
- **Two missions that would not start** without enough businesses start at once.
- **Widescreen** needs no patch: the game has a 16:9 setting of its own under its display settings. A new game starts in 4:3.
  Switch it on once, and your save keeps it.

## What is in the Rainbomizers and not in here?

| Left out | Why |
|---|---|
| Statistics of weapons, vehicles and handling | They make the game unstable |
| Random particles, objects and animations | The same |
| Random place after getting wasted | You respawn near your marker instead |
| Wanted level rules | There is a Wanted Level Trap instead |
| Number plates, special abilities, character switches | Vice City Stories does not have them |

## Who made the logo?

The Archipelago logo is by Krista Corkos and Christopher Wilson, under
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The model in the game is made after it.
