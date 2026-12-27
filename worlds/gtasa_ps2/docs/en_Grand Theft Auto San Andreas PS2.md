# Grand Theft Auto: San Andreas (PlayStation 2)

A randomizer in the style of the Rainbomizers, with Archipelago checks and items.

## Where is the options page?

The [player options page for this game](../player-options) contains all the options you need to configure and export a
config file. Every single thing below is a setting of its own.

## What does randomization do to this game?

The game plays its intro, and you ride the bicycle home as usual. The marker at the Johnson House is the first one. From there on
the mission markers appear in their normal places and in their normal order, but each one starts a random story mission. When you pass it, you stand where the marker's own
mission would have ended. If you are falling or gliding with a parachute then, you keep your height and land by yourself. If you fail, the marker comes back with the same mission. With a jetpack on, markers do nothing, as in
the original: take it off first.

End Of The Line is three missions, and each of them can be at any marker. The last three markers in Grove Street run back to back, as
in the original: when you pass one, you stay where you are, and the next one starts by itself a few seconds later. If you fail one, its
marker comes back, and the same mission starts there. For the progression gates below the three count as one mission.
The closing cutscenes and the credits come after the last marker, whichever mission you played there.
While a mission from another part of the map is loaded, the screen stays black with a small "Loading" in the corner.

The whole map is open from the start: Los Santos, San Fierro, Las Venturas and everything between them, without the police
coming after you for it. A mission can start in one city and send you to another one. Shops, gyms, schools, races and garages open
with the story, as in the original (see [below](#when-does-side-content-open)). Nobody has to call you first: the telephone calls
between missions are gone.

What the original pays you for missions, stunts, snapshots, horseshoes and oysters are items now, spread over the
multiworld. So are the gang tags, snapshots, horseshoes and oysters themselves, and the weapons that wait at home for who has all
tags, snapshots or horseshoes. What you spray over, photograph and pick up is sent to somebody, and your tags, your weapons and
your money come from you or from anybody else.

## What is the goal?

| Goal | You win when |
|---|---|
| last_mission | you pass the mission at the last marker of the story, the third part of End Of The Line |
| all_missions | you have passed the missions at all 99 story markers |

With **Keep The Last Mission Last** the last marker always has its own mission.

As in the original, three markers also wait until you have bought a property: Air Raid waits for Zero's RC Shop, Zeroing In
for Wang Cars (for sale once you have passed the driving school) and N.O.E. for the airstrip at Verdant Meadows. **Property Prices** makes them cheaper or free.

## What is a check?

There are up to 1,405 of them. The full list with all places is in `checks.md`, which comes with the world file. Each line
is a setting. The last four are off unless you turn them on, because they take very long:

| Setting | Checks | What you do |
|---|---|---|
| Story missions (always on) | 99 | Pass the mission at a marker |
| Side Mission Checks | 17 | The three gym trainers, both stadiums, the BMX, NRG-500 and Chiliad challenges, the triathlon and the shooting range |
| Race Checks | 22 | Win a street, off-road or air race |
| School Checks | 33 | Pass a lesson of the driving, pilot, boat or bike school |
| Property Checks | 32 | Buy a business or a house |
| Export Car Checks | 30 | Bring each vehicle on the three lists to the docks of San Fierro |
| Side Job Checks | 33 or 58 | Taxi, paramedic, firefighter, vigilante, burglary, pimping, trucking, quarry, valet parking, freight trains and couriers |
| Randomize Side Job Rewards | 5 of these | What the side jobs give for good becomes items. The long jobs that end in one are checks then, even with Side Job Checks on "some" |
| Randomize Gang Tags | 100 | Spray over a tag |
| Randomize Snapshots | 50 | Take a snapshot in San Fierro: photograph the logo that turns there |
| Randomize Horseshoes | 50 | Pick up a horseshoe |
| Randomize Oysters | 50 | Pick up an oyster |
| Collection Milestone Checks | 32 | Have 10, 20 and so on up to all tags, snapshots, horseshoes, oysters and stunts |
| Unique Stunt Checks | 70 | Land a unique jump |
| Street Weapon Checks | 252 | Pick up a weapon that lies around, the first time |
| Street Pickup Checks | 95 | The same for body armor and police bribes |
| Randomize Stash Weapons | 12 | Pick up a weapon of the three stashes after you received its item |
| Gun Shop Checks | 16 | Buy something in Ammu-Nation. The first purchase of each thing only sends its check; from the second one on you get it |
| Restaurant Checks | 12 | Buy a meal for the first time |
| Clothing Shop Checks | 322 | The same for clothes, haircuts and tattoos |
| School Gold Medal Checks | 33 | Get gold in a lesson |
| Girlfriend Checks | 10 | Reach 50 and 100 percent with a girlfriend |
| Territory Checks | 10 | Take over up to 30 territories |

Ammu-Nation gets new weapons as the story goes on. Six things are there from its first day: 9mm, Tec9, Micro SMG, Shotgun,
Grenades and Body Armor. The others come once a marker is passed: the SMG with Ryder's fourth, the Sawnoff Shotgun with Big
Smoke's fourth, the Silenced 9mm with OG Loc's fourth, Remote Explosives with Catalina's fourth, the Rifle with The Truth's
first, the AK47 with Wu Zi Mu's first, the Sniper rifle and the M4 with the Doherty Garage's sixth and eighth, the Desert
Eagle with Mike Toreno's eighth and the Combat Shotgun with the Four Dragons Casino's third.

The Johnson house always has a spray can and a camera.

### How do I see which pickups are checks?

Six coloured balls in a ring, the Archipelago logo, turn above the ground wherever a pickup is still a check. Once it is sent, the
pickup looks as it always did.

A pickup with the logo can always be taken: walk into it and its check is sent, even with full health or armor, with no police after
you, or with the same kind of weapon in your hands. If the game would not have given you the thing itself just then, it stays there.

A check belongs to a **place**. If the pickups are shuffled, a shotgun may lie where the original has a police bribe, and it
sends that place's check.

### How do gang tags, snapshots, horseshoes and oysters work?

With **Randomize Gang Tags**, 100 of the items in the multiworld are your gang tags. You can find them yourself, and so can
everybody else: they may lie at any check of any game. The 100 tags on the walls of Los Santos are 100 checks, and each one
sends whatever it holds. **Randomize Snapshots**, **Randomize Horseshoes** and **Randomize Oysters** do the same with 50 of each.

Only the ones you **receive** count. When one arrives, the game shows it in its own way, "Gang Tag 3 of 100", and the
statistics, Collection Milestone Checks and everything they bring go by that number:

| Items | What they bring |
|---|---|
| Gang Tag | Respect with each one. All of them give the Families better guns |
| Snapshot | Nothing of its own |
| Horseshoe | Luck with each one |
| Oyster | All of them give you full lung capacity and make you more attractive to women |

Without Randomize Stash Weapons, all tags, snapshots or horseshoes bring the weapons of their stash too. Spraying over a tag,
photographing or picking something up at one of the places does not change the number, unless your own tag, snapshot, horseshoe
or oyster was there.

Off: they are as in the original. They count when you find them, and they are no checks.

## Which items can I receive?

| Item | What it does |
|---|---|
| Progressive Mission | Opens the next locked story marker |
| Progressive Sweet, Progressive Cesar Vialpando and so on | Opens the next locked marker of that contact |
| Gang Tag | One more of your 100 gang tags |
| Snapshot, Horseshoe, Oyster | One more of your 50 |
| Johnson House AK-47, Four Dragons Casino M4 ... | Makes this weapon appear at that stash |
| $100 up to $1,000,000 | Money, the same amounts the original pays |
| Weapons | With ammunition, straight into your hand. While you carry another loaded weapon of the same kind, the new one waits until that one is empty. Everything Ammu-Nation sells is among them |
| Meals | They heal you |
| Clothes, haircuts and tattoos | You wear them at once. Only for the looks |
| Health, Body Armor | Fill you up. While you have no room for them they wait, and come when you need them |
| Police Bribe | Works at once |
| Upgrade: Never Get Tired | You can run as long as you like. In the original a side job gives this |
| Upgrade: Fireproof | Fire does not hurt you. In the original a side job gives this |
| Upgrade: More Armor, Upgrade: More Health | You can have more of it. In the original a side job gives this |
| Upgrade: Taxi Nitro | Every taxi has nitro. In the original a side job gives this |
| Jetpack | You wear it as soon as you stand on foot under the open sky |
| More Stamina, More Muscle, More Lung Capacity, More Driving Skill, More M4 Skill and others | A step up in that skill |
| Vehicle: Infernus, Rhino, Monster and others | The vehicle appears on the road beside you |

The traps, of which you can choose any (**Traps**, and **Trap Chance** for how many): Wanted Level Trap, Slow Motion Trap,
Fast Forward Trap, Earthquake Trap, Burning Car Trap, Flat Tires Trap, Fast Food Trap, which makes CJ fat, Fog Trap,
Thunderstorm Trap, Sandstorm Trap, Riot Trap and Drunk Trap.

With **Randomize Money** off, things pay as they always did and there are no money items for them. Races, side jobs,
burglaries, casinos and your businesses always pay.

The game shows each item you receive, and what each check of yours sent, and to whom. After a mission or a side job that is a
subtitle. For everything that you pick up, a tag, a snapshot, an export or a stunt it stands where the original shows its large
"1 out of 100".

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

The whole map is open, and with it all tags, snapshots, horseshoes, oysters, stunts and pickups, the taxi, police, ambulance and
fire engine jobs, burglary, pimping, couriers and trains, the stadiums, the BMX, NRG and Chiliad challenges, every safe house, and
the houses for sale in Los Santos and the countryside. With **Story Locks** on, as it is by default, what the original keeps for a
story mission waits for the marker of that mission:

| Marker | What it opens |
|---|---|
| Ryder 1 | Restaurants, barbers and tattoo parlors |
| Sweet 3 | The three gyms |
| Sweet 4 | Binco, ProLaps and Sub Urban |
| Sweet 7 | The garages Loco Low Co. and TransFender in Los Santos |
| Sweet 8 | Ammu-Nation, its shooting range, and the gang wars |
| C.R.A.S.H. 1 | Denise |
| Sweet 11 | Helena |
| Catalina 3 | Trucking |
| The Truth 2 | Zip, the garages TransFender and Wheel Arch Angels in San Fierro, and six houses there |
| The Doherty Garage 1 | Zero's RC Shop is for sale |
| The Doherty Garage 2 | The driving, boat and bike schools |
| C.R.A.S.H. 4 | Valet parking |
| The Doherty Garage 8 | Wang Cars is for sale, once you have passed the driving school too |
| Wang Cars 3 | The export lists at the docks |
| Mike Toreno 4 | The airstrip is for sale and the pilot school begins. So do all races, once you have passed the driving school too |
| Mike Toreno 4, and the pilot school passed | Victim, the TransFender in Las Venturas, and nine houses and hotels in Las Venturas |
| The Four Dragons Casino 2 | The quarry |
| Salvatore Leone 4 | Didier Sachs |

With Story Locks off, all of this is open from the start except for the gang wars. The logic knows either way.

## How do the progression gates work?

**Mission Progression Gates** locks the story markers:

| Choice | What opens the next marker |
|---|---|
| off | Passing the one before, as in the original |
| in_order | A Progressive Mission as well. It always opens the next locked marker of the story |
| by_contact | An item of that contact as well. The second Progressive Cesar Vialpando opens Cesar's second marker |

**Starting Missions** says how many are open from the start, and **Spare Progressive Missions** adds more items than are
needed, so that the last ones do not hold you up. A locked marker is not on the map, and says so if you walk to it. In the
client, `/missions` shows what you can start and what the others wait for.

## All the other settings

### Missions

| Setting | What it does |
|---|---|
| Randomize Missions | Every marker starts a random story mission. Off: its own |
| Story Locks | Side content opens where the original opens it: see [below](#when-does-side-content-open). Off: all of it is open from the start |
| After A Mission | Where you are after passing: at the original ending of that marker, at the marker, or where the mission left you |
| After Wasted Or Busted | Where you respawn when you get wasted: at the hospital near the marker, at the marker, or at the hospital near you. When you get busted, the police stations work the same way |
| Autosave In File 8 | Saves in file 8 after every passed mission. Files 1 to 7 are yours. It works on foot, in cars and on bikes, and waits while you are in a boat, a train or in the air |

### Vehicles

| Setting | What it does |
|---|---|
| Random Mission Vehicles | Missions use other vehicles of a kind that fits. A car with four doors is only swapped for another one with four doors, so everybody fits in |
| Random Sub Mission Vehicles | Races, stadium events, courses and side jobs put you into another vehicle of the same type when they start: press R3 in a taxi and it is a Merit, for example. Firefighter keeps its fire truck, because of the water cannon, and airplanes stay as well |
| Random Parked Vehicles | Parked vehicles are random |
| Random Traffic | Other vehicles drive around, gang cars included |
| Vehicle Colours | New colours for every model, or a rainbow |

With **Random Sub Mission Vehicles** a course starts in its own parking space: get into the vehicle that waits there, or park
one of your own of that type in the same space and get in. Yours is not swapped. After a side job you get your own back.

### Characters and sound

| Setting | What it does |
|---|---|
| Player Look | What CJ looks like: "random_clothes" (clothes, hair, chains, watch, glasses and hat), "random_peds" (anybody from the street, the story or the cutscenes), or "both" in turn. In the cutscenes, and in shops once he tries something on, he is himself |
| Player Look Changes | Once at the start, or with every mission |
| Random Mission Characters | The characters in missions are random: pedestrians, or characters from the cutscenes |
| Random Cutscene Characters | The characters in the cutscenes are random: other cutscene characters, or pedestrians |
| Random Pedestrians | Which pedestrians walk where is random, in every part of the state |
| Random Ped Voices | Pedestrians have random voices |
| Random Voice Lines | The voice lines of the story are shuffled, with their subtitles |
| Random Radio Songs | The songs of the ten music stations are shuffled across all of them. Each keeps its own opening and ending, DJ included |

### Weapons and pickups

| Setting | What it does |
|---|---|
| Mission Weapons, Gang Weapons, Police Weapons | "guns" gives everybody a random gun. "anything" adds melee weapons, grenades and Molotovs, and for the police flamethrowers, rocket launchers and miniguns, which is hard |
| Random Weapon Drops | Peds who die drop a random weapon |
| Random Shop Weapons | Ammu-Nation hands over a random weapon each time you buy one. Off: the one you chose |
| Random Street Pickups | What lies around in the state trades places |

### Colours and weather

| Setting | What it does |
|---|---|
| HUD Colours, Menu Colours, Marker Colours, Pickup Colours, Street Lamp Colours | normal, static, one_set or rainbow, see below |
| Trails Colours | The colour filter over the whole screen: one that belongs to the weather, a static one, or a rainbow |
| Rainbow Speed | How fast rainbows change |
| Random Weather | The weather comes in a random order |
| Riot Weather | Riots are one more kind of weather |
| Random Timecycle | The timecycle is random: wild colours for sky, light and clouds, at every hour and in every weather |
| Random Radar Icons | The icons on the radar are shuffled |
| Random Cheats | The button codes of the cheats are shuffled |
| Widescreen Patch | Makes the game's own Wide Screen setting real 16:9: more at the sides, nothing cut off, and the HUD keeps its shape. A new game starts in 4:3; switch it on in the display settings, and your save keeps it |

**rainbow** changes all the time. **static** stands still, and is another random colour each time the HUD hides and
comes back, for example after a cutscene. **one_set** is random too but stays the same for the whole game.

## What happens in a riot?

For about a minute all peds fight each other, and the city burns. In the original the riot cheat stays in the
save. Here a riot ends completely and is never saved. Riots do not start during a mission. Riot Weather "sometimes" gives 4 of
64 hours in the game, "often" 12. The last four missions of the story always play in a burning city, whichever marker has them.

## How do saves work?

- Every seed has its own files on the memory card. Your normal San Andreas saves are not touched and do not show up.
- If a save of another seed is loaded anyway, the game starts a new game instead of loading it.
- A save only fits the ISO it was made with. After an update of the world, a seed you already play keeps its disc.

## What does DeathLink do?

If you turn it on, your death is sent to the other DeathLink players, and theirs kills you: if you are in a vehicle, it explodes.

## What did you change that is not a setting?

- **High Stakes, Low-rider** gives you a lowrider if you come without one. **Amphibious Assault** wants lung
  capacity, as in the original: if Woozie sends you away, the marker comes back. Swim underwater for a while, or receive More Lung
  Capacity, and try again. No mission is ever locked because CJ is fat.
- **Missions that need two recruits** give CJ the respect for them.
- **Grove Street** is not lost to the Ballas in the middle of the story, which would end the gang wars for good.

## What is in the Rainbomizers and not in here?

| Left out | Why |
|---|---|
| Statistics of weapons, vehicles and handling | They make the game unstable |
| Random particles, objects and animations | The same |
| Another person in place of CJ | He is put together from his clothes, so those are random |
| Random place after getting wasted | You respawn near your marker instead |
| Wanted level rules | There is a Wanted Level Trap instead |

## Who made the logo?

The Archipelago logo is by Krista Corkos and Christopher Wilson, under
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The model in the game is made after it.
