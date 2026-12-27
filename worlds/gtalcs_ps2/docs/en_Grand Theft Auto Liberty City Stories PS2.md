# Grand Theft Auto: Liberty City Stories (PlayStation 2)

A randomizer in the style of the Rainbomizers, with Archipelago checks and items.

## Where is the options page?

The [player options page for this game](../player-options) contains all the options you need to configure and export a
config file. Every single thing below is a setting of its own.

## What does randomization do to this game?

The game plays its intro and then starts a random mission. After that the mission markers appear in their normal places
and in their normal order, but each one starts a random story mission. When you pass it, you stand where the marker's own
mission would have ended. If you fail, the marker comes back with the same mission. The very first mission starts
again by itself until you pass it.
While a mission from another part of the map is loaded, the screen stays black with a small "Loading" in the corner.

The whole map is open from the start: Portland, Staunton Island and Shoreside Vale, with everything that connects
them. A mission can start on one island and send you to another one.

What the original pays you for missions, hidden packages, rampages and so on are items now, spread over the multiworld.
So are the hidden packages themselves, and the weapons that packages and rampages bring to your safe houses. What you pick up in
the city is sent to somebody, and your packages, your weapons and your money come from you or from anybody else.

## What is the goal?

| Goal | You win when |
|---|---|
| last_mission | you pass the mission at Salvatore Leone's last marker, The Sicilian Gambit, the last one of the story |
| all_missions | you have passed the missions at all 70 story markers |

With **Keep The Last Mission Last** the last marker always has its own mission, The Sicilian Gambit. When you pass the last marker,
whatever its mission is, the screen fades to black, the closing cutscenes and the credits play, and then you are free to go on. The
Sicilian Gambit on any other marker simply ends with "Mission Passed".

## What is a check?

There are up to 504 of them. The full list with all places is in `checks.md`, which comes with the world file. Each line
is a setting:

| Setting | Checks | What you do |
|---|---|---|
| Story missions (always on) | 70 | Pass the mission at a marker |
| Race And Side Mission Checks | 34 | The six street races, the ten Bumps & Grinds courses, the RC missions, Slash TV, Scrapyard Challenge, 9mm Mayhem, Avenging Angels, AWOL Angel, Scooter Shooter, GO GO Faggio, Wong Side of the Tracks and Karmageddon's rampage |
| Randomize Hidden Packages | 100 | Pick up what lies where the original hides a package |
| Hidden Package Milestone Checks | 10 | Have 10, 20 and so on up to 100 packages |
| Rampage Checks | 21 | Finish a rampage, and all of them |
| Unique Stunt Checks | 27 | Land a unique jump, and all of them |
| Love Media Car List Checks | 16 | Bring each vehicle that Love Media wants |
| Side Job Checks | 28 or 47 | Taxi, paramedic, firefighter, vigilante, tour guide, the car and bike salesman, noodles, pizza and Trash Dash |
| Randomize Side Job Rewards | 3 of these | What the side jobs give for good becomes items. The long jobs that end in one are checks then, even with Side Job Checks on "some" |
| Street Weapon Checks | 48 | Pick up a weapon that lies in the city, the first time |
| Street Pickup Checks | 94 | The same for health, body armour, police bribes and the like |
| Randomize Safe House Rewards | 11 | Pick up a weapon in a safe house after you received its item |
| Clothing Checks | 14 | Put on an outfit from the wardrobe for the first time |
| Gun Shop Checks | 12 | Buy something in an Ammu-Nation or from Phil. The first purchase of each thing only sends its check; from the second one on you get it |

The gun shops get new weapons as the story goes on. In the Red Light District the Pistol is for sale once Vincenzo's fourth
marker is passed, and the Micro SMG once JD O'Toole's second is. Phil opens with Donald Love's fourth, and sells the minigun
once Toshiko's first is passed.

Slash TV and the Avenging Angels do not ask for an outfit.

Some places keep their hours, as in the original: the car and the bike salesman are open from 8:00 to 18:00, and Slash TV
runs from 18:00 to 5:00. The bikes and vans that start a job have to be the ones parked at its place.

### How do I see which pickups are checks?

Six coloured balls in a ring, the Archipelago logo, turn above the ground wherever a pickup is still a check. Once it is sent, the
pickup looks as it always did.

A pickup with the logo can always be taken: walk into it and its check is sent, even with full health or armor, with no police after
you, or with the same kind of weapon in your hands. If the game would not have given you the thing itself just then, it stays there.

A check belongs to a **place**. If the pickups are shuffled, a shotgun may lie where the original has a police bribe, and it
sends that place's check.

### How do hidden packages work?

With **Randomize Hidden Packages**, 100 of the items in the multiworld are your hidden packages. You can find them yourself, and so can
everybody else: they may lie at any check of any game. The 100 places in Liberty City are 100 checks, and each one sends whatever
it holds.

Only the packages you **receive** count. When one arrives, the game shows it in its own way, "Hidden Package 3 of 100", and
the statistics, Hidden Package Milestone Checks and, without Randomize Safe House Rewards, the weapons in your safe houses go by that
number. Picking something up at one of the places does not change it, unless your own package was there.

Off: hidden packages are as in the original. They count when you pick them up, and they are no checks.

## Which items can I receive?

| Item | What it does |
|---|---|
| Progressive Mission | Opens the next locked story marker |
| Progressive Vincenzo Cilli, Progressive JD O'Toole and so on | Opens the next locked marker of that contact |
| Hidden Package | One more of your 100 hidden packages |
| Safe House M4, Safe House M60 ... | Makes this weapon appear in your safe houses |
| Outfit: Overalls, Outfit: The King ... | You wear these clothes at once. Only for the looks |
| $50 up to $500,000 | Money, the same amounts the original pays |
| Weapons | With ammunition, straight into your hand. While you carry another loaded weapon of the same kind, the new one waits until that one is empty. Everything the gun shops sell is among them |
| Health, Body Armour | Fill you up. While you have no room for them they wait, and come when you need them |
| Police Bribe | Works at once |
| Upgrade: Never Get Tired | You can run as long as you like. In the original a side job gives this |
| Upgrade: Fireproof | Fire does not hurt you. In the original a side job gives this |
| Upgrade: More Armour, Upgrade: More Health 1 and 2 | You can have more of it. In the original a side job gives this |
| Upgrade: Keep Money When Busted | An arrest takes no money and no weapons from you. In the original a side job gives this |
| Vehicle: Banshee, Rhino and others | The vehicle appears beside you |

The traps, of which you can choose any (**Traps**, and **Trap Chance** for how many): Wanted Level Trap, Slow Motion Trap,
Fast Forward Trap, Earthquake Trap, Burning Car Trap, Fog Trap, Hurricane Trap, Riot Trap and Boomshine Trap, which makes
your steering answer late.

With **Randomize Money** off, things pay as they always did and there are no money items for them. Races and side jobs always pay.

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

## When does side content open?

The whole map is open, and with it all hidden packages, rampages, stunts and pickups, the taxi, police, ambulance and fire
engine jobs, the time trials and most side missions. With **Story Locks** on, as it is by default, what the original keeps for
a story mission waits for the marker of that mission:

| Marker | What it opens |
|---|---|
| Vincenzo Cilli 3 | The car salesman |
| Vincenzo Cilli 7 | Slash TV |
| Salvatore Leone 2 | Avenging Angels |
| Ma Cipriani 3 | The street races Low-Rider Rumble, Deimos Dash and Wi-Cheetah Run |
| Maria Latore 3 | The motorbike races Red Light Racing, Torrington TT and Gangsta GP |
| Ned Burner 3 | Karmageddon as a rampage you can repeat |
| The marker that gives you an outfit in the original | That outfit in the wardrobe |

With Story Locks off, all of this is open from the start, the wardrobe included. The logic knows either way.

## How do the progression gates work?

**Mission Progression Gates** locks the story markers:

| Choice | What opens the next marker |
|---|---|
| off | Passing the one before, as in the original |
| in_order | A Progressive Mission as well. It always opens the next locked marker of the story |
| by_contact | An item of that contact as well. The second Progressive JD O'Toole opens JD's second marker |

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
| Autosave In File 8 | Saves in file 8 after every passed mission. Files 1 to 7 are yours. It works on foot, in cars and on bikes, and waits while you are in a boat or a helicopter |

### Vehicles

| Setting | What it does |
|---|---|
| Random Mission Vehicles | Missions use other vehicles of a kind that fits. A car with four doors is only swapped for another one with four doors, so everybody fits in |
| Random Sub Mission Vehicles | Races, time trials, stunt courses and side jobs put you into another vehicle of the same type when they start: press R3 in a taxi and it is a Kuruma, for example. Firefighter keeps its fire truck, because of the water cannon |
| Random Parked Vehicles | Parked vehicles are random |
| Random Traffic | Other vehicles drive around, police and gang cars included |
| Vehicle Colours | New colours for every model, or a rainbow |

With **Random Sub Mission Vehicles** a course starts in its own parking space: get into the vehicle that waits there, or park
one of your own of that type in the same space and get in. Yours is not swapped. After a side job you get your own back.

### Characters

| Setting | What it does |
|---|---|
| Player Model | You look like one random character, or like another one after every mission start |
| Random Mission Characters | The characters in missions are random: pedestrians, or characters from the cutscenes |
| Random Cutscene Characters | The characters in the cutscenes are random: other cutscene characters, or pedestrians. The mouths of pedestrians stay shut, because their models have none that move |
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
never saved. Riots do not start during a mission. Riot Weather "sometimes" gives 4 of 64 hours in the game, "often" 12.

If you use one of the two riot cheats yourself, it works as this kind of riot too.

## How do saves work?

- Every seed has its own files on the memory card. Your normal Liberty City Stories saves are not touched and do not show up.
- If a save of another seed is loaded anyway, the game starts a new game instead of loading it.
- A save only fits the ISO it was made with. After an update of the world, a seed you already play keeps its disc.

## What does DeathLink do?

If you turn it on, your death is sent to the other DeathLink players, and theirs kills you. If you sit in a vehicle at that
moment, it explodes with you inside.

## What did you fix in the original?

- **NPCs with rocket launchers** aim up and down too. In the original their rockets only fly level.
- **The riot cheats** end, see above.
- **A crash**: a rocket that hits after its shooter is gone made the game read memory it should not.
- **Widescreen** needs no patch: the game has a 16:9 setting of its own under its display settings. A new game starts in 4:3.
  Switch it on once, and your save keeps it.

## What is in the Rainbomizers and not in here?

| Left out | Why |
|---|---|
| Statistics of weapons, vehicles and handling | They make the game unstable |
| Random particles, objects and animations | The same |
| Random place after getting wasted | You respawn near your marker instead |
| Wanted level rules | There is a Wanted Level Trap instead |
| Number plates, special abilities, character switches | Liberty City Stories does not have them |

## Who made the logo?

The Archipelago logo is by Krista Corkos and Christopher Wilson, under
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The model in the game is made after it.
