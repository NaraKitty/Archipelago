from dataclasses import dataclass

from Options import (Choice, DeathLink, DefaultOnToggle, OptionGroup, OptionSet, PerGameCommonOptions, Range,
                    StartInventoryPool, Toggle)

from . import names


# ---------------------------------------------------------------- the game
class Goal(Choice):
    """What finishes your game.

    last_mission: pass the mission at the last marker of the story, the third part of End Of The Line.
    all_missions: pass the missions at all 99 story markers."""
    display_name = "Goal"
    option_last_mission = 0
    option_all_missions = 1
    default = 0


class RandomizeMissions(DefaultOnToggle):
    """Every story marker starts a random story mission, the very first one included. The markers stay where they are and
    come up in their normal order.

    Off: every marker starts its own mission."""
    display_name = "Randomize Missions"


class KeepLastMission(Toggle):
    """The third part of End Of The Line is always played at the last marker, even with random missions."""
    display_name = "Keep The Last Mission Last"


class MissionGates(Choice):
    """Locks story markers behind items that can be anywhere in the multiworld.

    off: passing a mission opens the next one, as in the original game.
    in_order: every item is a Progressive Mission and opens the next locked marker of the story.
    by_contact: every contact has items of their own. The second Progressive Cesar Vialpando opens Cesar's second mission.
    The three parts of End Of The Line count as one mission: one item opens all three.

    Whatever you choose, three markers also wait until you have bought a property, as in the original game: Zero's RC Shop,
    Wang Cars and the airstrip at Verdant Meadows."""
    display_name = "Mission Progression Gates"
    option_off = 0
    option_in_order = 1
    option_by_contact = 2
    default = 1


class StartingMissions(Range):
    """How many story markers are not locked at the start. Only for mission progression gates."""
    display_name = "Starting Missions"
    range_start = 1
    range_end = 40
    default = 5


class SpareProgressiveMissions(Range):
    """More Progressive Mission items than needed, so that the last ones do not hold you up. Only for gates in order."""
    display_name = "Spare Progressive Missions"
    range_start = 0
    range_end = 30
    default = 5


class AfterMission(Choice):
    """Where you are after passing a mission.

    original_ending: where the original mission of that marker would have ended.
    at_marker: at the marker where you started it.
    stay: wherever the mission left you."""
    display_name = "After A Mission"
    option_original_ending = 0
    option_at_marker = 1
    option_stay = 2
    default = 0


class StoryLocks(DefaultOnToggle):
    """Side content opens where the original game opens it. These markers have to be passed first:

    Restaurants, barbers and tattoo parlors: Ryder. Gyms: Drive-thru. Binco, ProLaps and Sub Urban: Nines and AK's.
    Ammu-Nation with its shooting range: Doberman. Denise: Burning Desire. Helena: The Green Sabre. Trucking: Tanker Commander.
    Zip and the houses of San Fierro: Are you going to San Fierro? Zero's shop: Wear Flowers in your Hair.
    Driving, boat and bike school: Deconstruction. Valet parking: 555 WE TIP. Import and export: Customs Fast Track.
    Wang Cars: Yay Ka-Boom-Boom, and the driving school. The airstrip and the pilot school: Verdant Meadows.
    Races: Verdant Meadows, and the driving school. Victim and the houses of Las Venturas: the pilot school.
    The quarry: Explosive Situation. Didier Sachs: Saint Mark's Bistro.
    The whole map is open from the start, and with it tags, snapshots, horseshoes, oysters, stunts, pickups, the other side jobs,
    the stadiums, the challenges and everything that only waits for another part of the state in the original.

    Off: all side content is open from the start."""
    display_name = "Story Locks"


class AfterDeath(Choice):
    """Where you respawn when you get wasted in a story mission. When you get busted, the same goes for the police stations.

    hospital_near_marker: in the hospital closest to the marker where you started it, whichever city that is.
    at_marker: at that marker.
    hospital_near_you: in the hospital closest to the place where you died, wherever the random mission has led you."""
    display_name = "After Wasted Or Busted"
    option_hospital_near_marker = 0
    option_at_marker = 1
    option_hospital_near_you = 2
    default = 0


class Autosave(DefaultOnToggle):
    """The game saves itself in file 8 after every passed mission. Files 1 to 7 are yours. All files of this seed are
    apart from those of the normal game and of other seeds."""
    display_name = "Autosave In File 8"


# ---------------------------------------------------------------- checks and items
class RandomizeMoney(DefaultOnToggle):
    """The money that story missions, unique stunts, snapshots, horseshoes and oysters pay becomes items in the multiworld,
    and they no longer pay it themselves. This goes for everything that is a check in your game. Races, side jobs,
    burglaries, casinos and your businesses still pay.

    Off: they pay as always."""
    display_name = "Randomize Money"


class PropertyPrices(Range):
    """What the 3 businesses and 29 houses cost, in percent of their price in the original game. The story needs the three
    businesses, which cost 160,000 dollars there. 0 makes them all free."""
    display_name = "Property Prices"
    range_start = 0
    range_end = 100
    default = 50


class RandomizeStashWeapons(DefaultOnToggle):
    """The weapons that wait for who has all gang tags, snapshots or horseshoes become items: in the Johnson house, the
    garage in Doherty and in front of the Four Dragons Casino. Each one appears once you receive its item, and picking it up
    for the first time is a check. (12 checks)

    Off: they appear as in the original game."""
    display_name = "Randomize Stash Weapons"


class SideMissionChecks(DefaultOnToggle):
    """Missions outside the story are checks: the gyms' trainers, the two stadiums, the BMX, NRG-500 and Chiliad challenges,
    the triathlon and the shooting range. (17 checks)"""
    display_name = "Side Mission Checks"


class RaceChecks(DefaultOnToggle):
    """Every street, air and off-road race is a check when you win it. (22 checks)"""
    display_name = "Race Checks"


class SchoolChecks(DefaultOnToggle):
    """Every lesson of the driving, pilot, boat and bike schools is a check when you pass it. (33 checks)"""
    display_name = "School Checks"


class SchoolGoldChecks(Toggle):
    """A gold medal in a lesson of the four schools is a check of its own. That is hard. (33 checks)"""
    display_name = "School Gold Medal Checks"


class PropertyChecks(DefaultOnToggle):
    """Every business and house is a check when you buy it. (32 checks)"""
    display_name = "Property Checks"


class RandomizeGangTags(DefaultOnToggle):
    """The gang tags are in the item pool, so you or anybody else can find and send them. Spraying over one in Los Santos
    sends what is hidden at that place, and only the tags you receive count. (100 checks, 100 items)

    Off: gang tags are as in the original game, and no checks."""
    display_name = "Randomize Gang Tags"


class RandomizeSnapshots(DefaultOnToggle):
    """The snapshots are in the item pool, so you or anybody else can find and send them. Photographing the Archipelago logo
    that turns at a snapshot's place in San Fierro sends what is hidden there, and only the snapshots you receive count.
    (50 checks, 50 items)

    Off: snapshots are as in the original game, and no checks."""
    display_name = "Randomize Snapshots"


class RandomizeHorseshoes(DefaultOnToggle):
    """The horseshoes are in the item pool, so you or anybody else can find and send them. Picking one up in Las Venturas
    sends what is hidden at that place, and only the horseshoes you receive count. (50 checks, 50 items)

    Off: horseshoes are as in the original game, and no checks."""
    display_name = "Randomize Horseshoes"


class RandomizeOysters(DefaultOnToggle):
    """The oysters are in the item pool, so you or anybody else can find and send them. Picking one up in the waters of San
    Andreas sends what is hidden at that place, and only the oysters you receive count. (50 checks, 50 items)

    Off: oysters are as in the original game, and no checks."""
    display_name = "Randomize Oysters"


class CollectionMilestoneChecks(DefaultOnToggle):
    """Having 10, 20, 30 and so on up to all of the gang tags, snapshots, horseshoes, oysters and unique stunts is a check.
    With Randomize Gang Tags, Randomize Snapshots, Randomize Horseshoes and Randomize Oysters, the ones you receive count.
    (32 checks)"""
    display_name = "Collection Milestone Checks"


class StuntChecks(DefaultOnToggle):
    """Every unique stunt jump is a check. (70 checks)"""
    display_name = "Unique Stunt Checks"


class ExportChecks(DefaultOnToggle):
    """Every vehicle on the three export lists at the docks of San Fierro is a check. (30 checks)"""
    display_name = "Export Car Checks"


class SideJobChecks(Choice):
    """Steps of the side jobs are checks: taxi, paramedic, firefighter, vigilante, burglary, pimping, trucking, quarry, valet
    parking, freight trains and the couriers.

    some: the first steps of each, like 20 fares and level 6 of the emergency jobs. (28 checks)
    all: everything up to the end of each job, like 50 fares and level 12 of the emergency jobs. (58 checks)"""
    display_name = "Side Job Checks"
    option_off = 0
    option_some = 1
    option_all = 2
    default = 1


class RandomizeJobRewards(DefaultOnToggle):
    """What the side jobs give for good becomes items: never getting tired, being fireproof, more armor, more health and nitro in every taxi.
    The jobs no longer give it themselves. Finishing such a job sends a check instead, also when Side Job
    Checks is on "some": like level 12 of the emergency jobs and 50 fares.

    Off: the jobs give it as in the original game."""
    display_name = "Randomize Side Job Rewards"


class StreetWeaponChecks(DefaultOnToggle):
    """Every weapon that lies around in the state is a check the first time you pick it up. (252 checks)"""
    display_name = "Street Weapon Checks"


class StreetPickupChecks(DefaultOnToggle):
    """Every body armor and police bribe that lies around in the state is a check the first time. (95 checks)"""
    display_name = "Street Pickup Checks"


class GunShopChecks(DefaultOnToggle):
    """Everything that Ammu-Nation sells is a check. The first time you buy a thing, you pay for it and only send the check.
    From the second time on you get the weapon. The same weapons are also items that others can send you: they are junk,
    but useful. (16 checks)"""
    display_name = "Gun Shop Checks"


class RestaurantChecks(DefaultOnToggle):
    """Every meal of the three restaurants is a check the first time you buy it. You have to pay for it, and you eat it. The same
    meals are also items that others can send you: they heal. (12 checks)"""
    display_name = "Restaurant Checks"


class ClothingShopChecks(Toggle):
    """Everything the clothes shops, barbers and tattoo parlors sell is a check the first time you buy it. You have to pay for it,
    and it is a lot. The same clothes, haircuts and tattoos are also items: they are junk, but you wear them as soon as they
    arrive. (322 checks)"""
    display_name = "Clothing Shop Checks"


class GirlfriendChecks(Toggle):
    """50 and 100 percent with each girlfriend you can meet on the street are checks. That takes many dates. (10 checks)"""
    display_name = "Girlfriend Checks"


class TerritoryChecks(Toggle):
    """Taking over territories in Los Santos is a check up to 30 of them. Gang wars start when the mission at the marker of
    Doberman is passed. (10 checks)"""
    display_name = "Territory Checks"


class TrapChance(Range):
    """How many percent of the filler items are traps."""
    display_name = "Trap Chance"
    range_start = 0
    range_end = 100
    default = 10


class Traps(OptionSet):
    """Which traps can be in the game."""
    display_name = "Traps"
    valid_keys = names.TRAP_ITEMS
    default = frozenset(names.TRAP_ITEMS)


# ---------------------------------------------------------------- what is random: vehicles
class RandomMissionVehicles(DefaultOnToggle):
    """Vehicles that missions use are random ones of a kind that fits. A car with four doors is only swapped for another one
    with four doors, so everybody fits in."""
    display_name = "Random Mission Vehicles"


class RandomSubMissionVehicles(DefaultOnToggle):
    """Races, the stadium events, the courier, stunt and mountain bike courses and the side jobs put you into another vehicle of the
    same type the moment they start: press R3 in a taxi and it is a Merit. It is a new one every time, and after a side job you
    get yours back. Nothing asks for a certain vehicle while they run. Firefighter keeps its fire truck, because of the water
    cannon, and airplanes stay as well. A course starts in its own parking space: get into the bike that waits there, or park
    any bike of your own in the same space and get on. Your own one is not swapped, and no course asks for cycling skill."""
    display_name = "Random Sub Mission Vehicles"


class RandomParkedVehicles(DefaultOnToggle):
    """Parked vehicles are random. The ones that belong to a mission or a side job stay."""
    display_name = "Random Parked Vehicles"


class RandomTraffic(DefaultOnToggle):
    """Which vehicles drive where is random, gang cars included."""
    display_name = "Random Traffic"


class VehicleColours(Choice):
    """The colours of all vehicles.

    new: every model has new colours to choose from.
    rainbow: all vehicles run through the colours of the rainbow."""
    display_name = "Vehicle Colours"
    option_normal = 0
    option_new = 1
    option_rainbow = 2
    default = 1


# ---------------------------------------------------------------- people
class PlayerLook(Choice):
    """What CJ, the player's character, looks like.

    normal: as in the original.
    random_clothes: random clothes, with random hair and tattoos.
    random_peds: he is a random ped, a random story character or a random character from the cutscenes.
    both: sometimes random clothes, sometimes a random ped.
    In the cutscenes, and inside shops and houses once he changes his clothes, CJ is himself, in the clothes he wears."""
    display_name = "Player Look"
    option_normal = 0
    option_random_clothes = 1
    option_random_peds = 2
    option_both = 3
    default = 3


class PlayerLookChanges(Choice):
    """When Player Look changes CJ.

    at_the_start: once, when the game begins. He keeps that look.
    every_mission: with every mission he starts."""
    display_name = "Player Look Changes"
    option_at_the_start = 0
    option_every_mission = 1
    default = 1


class RandomMissionCharacters(DefaultOnToggle):
    """The characters in missions are random: pedestrians, or characters from the cutscenes."""
    display_name = "Random Mission Characters"


class RandomCutsceneCharacters(DefaultOnToggle):
    """The characters in the cutscenes are random: other cutscene characters, or pedestrians."""
    display_name = "Random Cutscene Characters"


class RandomPedestrians(DefaultOnToggle):
    """Which pedestrians walk where is random, in every part of the state."""
    display_name = "Random Pedestrians"


class RandomPedVoices(DefaultOnToggle):
    """Pedestrians have random voices."""
    display_name = "Random Ped Voices"


class RandomRadioSongs(DefaultOnToggle):
    """The songs of the ten music stations are shuffled across all of them: K-Rose can play what belongs to Radio Los Santos. A
    song keeps its own opening and ending, so the DJ who talks over it moves along. WCTR and the news stay as they are."""
    display_name = "Random Radio Songs"


class RandomVoiceLines(Toggle):
    """The voice lines of the story are shuffled, together with their subtitles. Instructions stay readable."""
    display_name = "Random Voice Lines"


# ---------------------------------------------------------------- weapons and pickups
class WeaponChoice(Choice):
    option_normal = 0
    option_guns = 1
    option_anything = 2
    default = 1


class MissionWeapons(WeaponChoice):
    """The weapons of enemies and friends in missions.

    guns: everybody has a random gun, and in some missions one of them has a rocket launcher, a flamethrower or a
    minigun.
    anything: melee weapons, grenades and Molotovs are possible too, which is hard."""
    display_name = "Mission Weapons"


class GangWeapons(WeaponChoice):
    """The weapons of the gangs in the streets.

    guns: each gang has a random gun.
    anything: melee weapons and Molotovs are possible too, which is hard."""
    display_name = "Gang Weapons"


class PoliceWeapons(WeaponChoice):
    """The weapons of the police, the FBI and the army.

    guns: everybody has a random gun.
    anything: melee weapons, grenades, Molotovs, flamethrowers, rocket launchers and miniguns are possible too, which
    is hard."""
    display_name = "Police Weapons"
    default = 0


class RandomWeaponDrops(DefaultOnToggle):
    """Peds who die drop a random weapon instead of their own."""
    display_name = "Random Weapon Drops"


class RandomShopWeapons(DefaultOnToggle):
    """Ammu-Nation hands over a random weapon every time you buy one there. With the checks for what they sell, the first
    purchase of each thing still only sends its check."""
    display_name = "Random Shop Weapons"


class RandomStreetPickups(DefaultOnToggle):
    """The pickups in the state are shuffled: weapons, body armor and bribes trade places. Parachutes, spray cans and the
    camera in Ganton stay."""
    display_name = "Random Street Pickups"


# ---------------------------------------------------------------- looks
class ColourChoice(Choice):
    option_normal = 0
    option_static = 1
    option_one_set = 2
    option_rainbow = 3
    default = 3


class HudColours(ColourChoice):
    """The colours of the HUD.

    static: random colours that stand still. When the HUD hides and comes back (after a cutscene, a scripted scene in a mission or
    the pause menu) it has other ones.
    one_set: random colours that stay the same for the whole game.
    rainbow: they run through the colours of the rainbow all the time."""
    display_name = "HUD Colours"


class MenuColours(ColourChoice):
    """The colours of the texts, the bars and what is selected in the pause menu. Pictures, backgrounds and shadows stay as they
    are. The choices are the same as for the HUD; static colours change every time you open the menu."""
    display_name = "Menu Colours"


class MarkerColours(ColourChoice):
    """The colours of mission markers and of the blips on the radar. The choices are the same as for the HUD."""
    display_name = "Marker Colours"


class PickupColours(ColourChoice):
    """The glow of pickups. The choices are the same as for the HUD."""
    display_name = "Pickup Colours"


class StreetLampColours(ColourChoice):
    """The street lamps and the other lights of the city, with the light they throw on the ground. Every lamp has a colour of its own.
    The choices are the same as for the HUD."""
    display_name = "Street Lamp Colours"


class TrailsColours(Choice):
    """The colour filter over the whole screen. San Andreas has no Trails setting like the older games, but this filter, which
    changes with the weather and the time of day.

    weather: every weather has a random colour of its own that stands still, like the random colours of the sky.
    static: a random colour, and another one every time the HUD hides and comes back.
    rainbow: they run through the colours of the rainbow all the time."""
    display_name = "Trails Colours"
    option_normal = 0
    option_weather = 1
    option_static = 2
    option_rainbow = 3
    default = 1


class RainbowSpeed(Range):
    """How fast rainbow colours change. 12 takes about four seconds for a full round."""
    display_name = "Rainbow Speed"
    range_start = 1
    range_end = 60
    default = 12


class RandomWeather(DefaultOnToggle):
    """The weather comes in a random order, the same in every part of the state, sandstorms included."""
    display_name = "Random Weather"


class RiotWeather(Choice):
    """Riots are one more kind of weather: for about a minute all peds fight each other, and then it is
    over. They come with normal and with random weather, but not while a mission is running.

    sometimes: 4 of 64 hours in the game. often: 12 of 64."""
    display_name = "Riot Weather"
    option_never = 0
    option_sometimes = 1
    option_often = 2
    default = 1


class RandomTimecycle(DefaultOnToggle):
    """The timecycle is random: wild colours for sky, light and clouds, at every hour and in every weather."""
    display_name = "Random Timecycle"


class RandomRadarIcons(Toggle):
    """The icons on the radar are shuffled: Sweet's could stand for a barber. They stay the same for the whole game."""
    display_name = "Random Radar Icons"


class RandomCheats(Toggle):
    """The button codes of the cheats are shuffled, so a code does what another one did."""
    display_name = "Random Cheats"


class Widescreen(DefaultOnToggle):
    """The game's widescreen setting shows more at the sides instead of cutting off above and below, and the HUD keeps
    its shape. A new game starts in the original 4:3. Switch Wide Screen on in the game's display settings if you want it: the save
    keeps it, and the client has PCSX2 show the disc in 16:9 from its next start on.

    Off: the original widescreen setting."""
    display_name = "Widescreen Patch"


@dataclass
class GtaSaOptions(PerGameCommonOptions):
    start_inventory_from_pool: StartInventoryPool
    goal: Goal
    randomize_missions: RandomizeMissions
    keep_last_mission: KeepLastMission
    mission_gates: MissionGates
    starting_missions: StartingMissions
    spare_progressive_missions: SpareProgressiveMissions
    after_mission: AfterMission
    after_death: AfterDeath
    story_locks: StoryLocks
    autosave: Autosave
    death_link: DeathLink

    randomize_money: RandomizeMoney
    property_prices: PropertyPrices
    randomize_stash_weapons: RandomizeStashWeapons
    side_mission_checks: SideMissionChecks
    race_checks: RaceChecks
    school_checks: SchoolChecks
    school_gold_checks: SchoolGoldChecks
    property_checks: PropertyChecks
    export_checks: ExportChecks
    side_job_checks: SideJobChecks
    randomize_job_rewards: RandomizeJobRewards
    randomize_gang_tags: RandomizeGangTags
    randomize_snapshots: RandomizeSnapshots
    randomize_horseshoes: RandomizeHorseshoes
    randomize_oysters: RandomizeOysters
    collection_milestone_checks: CollectionMilestoneChecks
    stunt_checks: StuntChecks
    street_weapon_checks: StreetWeaponChecks
    street_pickup_checks: StreetPickupChecks
    gun_shop_checks: GunShopChecks
    restaurant_checks: RestaurantChecks
    clothing_shop_checks: ClothingShopChecks
    girlfriend_checks: GirlfriendChecks
    territory_checks: TerritoryChecks
    trap_chance: TrapChance
    traps: Traps

    random_mission_vehicles: RandomMissionVehicles
    random_sub_mission_vehicles: RandomSubMissionVehicles
    random_parked_vehicles: RandomParkedVehicles
    random_traffic: RandomTraffic
    vehicle_colours: VehicleColours

    player_look: PlayerLook
    player_look_changes: PlayerLookChanges
    random_mission_characters: RandomMissionCharacters
    random_cutscene_characters: RandomCutsceneCharacters
    random_pedestrians: RandomPedestrians
    random_ped_voices: RandomPedVoices
    random_voice_lines: RandomVoiceLines
    random_radio_songs: RandomRadioSongs

    mission_weapons: MissionWeapons
    gang_weapons: GangWeapons
    police_weapons: PoliceWeapons
    random_weapon_drops: RandomWeaponDrops
    random_shop_weapons: RandomShopWeapons
    random_street_pickups: RandomStreetPickups

    hud_colours: HudColours
    menu_colours: MenuColours
    marker_colours: MarkerColours
    pickup_colours: PickupColours
    street_lamp_colours: StreetLampColours
    trails_colours: TrailsColours
    rainbow_speed: RainbowSpeed
    random_weather: RandomWeather
    riot_weather: RiotWeather
    random_timecycle: RandomTimecycle
    random_radar_icons: RandomRadarIcons
    random_cheats: RandomCheats
    widescreen: Widescreen


option_groups = [
    OptionGroup("Missions", [RandomizeMissions, KeepLastMission, MissionGates, StartingMissions,
                             SpareProgressiveMissions, StoryLocks, AfterMission, AfterDeath, Autosave]),
    OptionGroup("Checks And Items", [RandomizeMoney, PropertyPrices, RandomizeStashWeapons, SideMissionChecks, RaceChecks,
                                     SchoolChecks, SchoolGoldChecks, PropertyChecks, ExportChecks, SideJobChecks, RandomizeJobRewards,
                                     RandomizeGangTags, RandomizeSnapshots, RandomizeHorseshoes, RandomizeOysters,
                                     CollectionMilestoneChecks, StuntChecks, StreetWeaponChecks, StreetPickupChecks,
                                     GunShopChecks, RestaurantChecks, ClothingShopChecks, GirlfriendChecks, TerritoryChecks, TrapChance, Traps]),
    OptionGroup("Random Vehicles", [RandomMissionVehicles, RandomSubMissionVehicles, RandomParkedVehicles, RandomTraffic, VehicleColours]),
    OptionGroup("Random Characters And Sound", [PlayerLook, PlayerLookChanges, RandomMissionCharacters, RandomCutsceneCharacters, RandomPedestrians,
                                  RandomPedVoices, RandomVoiceLines, RandomRadioSongs]),
    OptionGroup("Random Weapons And Pickups", [MissionWeapons, GangWeapons, PoliceWeapons, RandomWeaponDrops, RandomShopWeapons,
                                               RandomStreetPickups]),
    OptionGroup("Random Colours And Weather", [HudColours, MenuColours, MarkerColours, PickupColours, StreetLampColours, TrailsColours, RainbowSpeed,
                                 RandomWeather, RiotWeather, RandomTimecycle, RandomRadarIcons,
                                 RandomCheats, Widescreen]),
]

# option -> what it is called in the settings of the patcher (patching/build.py)
PATCH_TOGGLES = {
    "random_mission_vehicles": "mission_cars", "random_sub_mission_vehicles": "job_cars", "random_parked_vehicles": "parked_cars", "random_traffic": "traffic",
    "random_mission_characters": "mission_peds", "random_cutscene_characters": "film_people", "random_pedestrians": "street_people",
    "random_ped_voices": "ped_voices", "random_voice_lines": "voice_lines", "random_radio_songs": "radio_songs",
    "random_weapon_drops": "weapon_drops", "random_shop_weapons": "shop_weapons",
    "random_street_pickups": "street_pickups",
    "random_weather": "weather", "random_timecycle": "sky",
    "widescreen": "widescreen", "randomize_stash_weapons": "stash_items",
    "random_radar_icons": "radar_icons", "random_cheats": "cheats",
    "randomize_job_rewards": "job_rewards",
    "autosave": "autosave", "story_locks": "story_locks",
}
PATCH_CHOICES = {
    "vehicle_colours": "car_colours", "player_look": "player_look", "player_look_changes": "player_look_changes", "mission_weapons": "mission_weapons",
    "gang_weapons": "gang_weapons", "police_weapons": "police_weapons", "hud_colours": "hud_colours", "menu_colours": "menu_colours",
    "marker_colours": "marker_colours", "pickup_colours": "pickup_colours", "street_lamp_colours": "lamp_colours", "trails_colours": "trail_colours",
    "riot_weather": "riots",
    "after_death": "wake_up",
}
# Archipelago keeps the word "random" for itself in option files
PATCH_VALUES = {"new": "random", "random_peds": "random_people", "one_set": "random", "weather": "random", "static": "random_on_reload",
                "hospital_near_marker": "hospital", "at_marker": "marker", "hospital_near_you": "nearest"}
