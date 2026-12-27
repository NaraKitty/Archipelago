from dataclasses import dataclass

from Options import (Choice, DeathLink, DefaultOnToggle, OptionGroup, OptionSet, PerGameCommonOptions, Range,
                    StartInventoryPool, Toggle)

from . import names


# ---------------------------------------------------------------- the game
class Goal(Choice):
    """What finishes your game.

    last_mission: pass the mission at the last marker of the story, Ricardo Diaz's Last Stand.
    all_missions: pass the missions at all 59 story markers."""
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
    """Last Stand is always played at the last marker, even with random missions."""
    display_name = "Keep The Last Mission Last"


class MissionGates(Choice):
    """Locks story markers behind items that can be anywhere in the multiworld.

    off: passing a mission opens the next one, as in the original game.
    in_order: every item is a Progressive Mission and opens the next locked marker of the story.
    by_contact: every contact has items of their own. The second Progressive Phil Cassidy opens Phil's second mission."""
    display_name = "Mission Progression Gates"
    option_off = 0
    option_in_order = 1
    option_by_contact = 2
    default = 1


class StartingMissions(Range):
    """How many story markers are not locked at the start. Only for mission progression gates."""
    display_name = "Starting Missions"
    range_start = 1
    range_end = 20
    default = 3


class SpareProgressiveMissions(Range):
    """More Progressive Mission items than needed, so that the last ones do not hold you up. Only for gates in order."""
    display_name = "Spare Progressive Missions"
    range_start = 0
    range_end = 20
    default = 3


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

    Phil's Shooting Range: Cleaning House. Street races: When Funday Comes. Car Collection: The Audition.
    Everything of the third act: From Zero to Hero. That is Mashin' Up The Mall, Beach Patrol, Vice Sights, Fire Copter, Skywolf,
    Crims On Wings, Land Sea And Air Ace, both hover races, Air Rescue, Boat Collection and the businesses.
    Crash! on Prawn Island: Accidents Will Happen. Watersports: Say Cheese. Swinger's Club: Home's on the Range.
    Stonewall J's: O, Brothel, Where Art Thou? The vehicles for sale and the outfits come one by one.
    The whole map is open from the start, and with it balloons, rampages, stunts, pickups, the other side missions and the side jobs.

    Off: all side content is open from the start. Only the businesses wait for the third act."""
    display_name = "Story Locks"


class AfterDeath(Choice):
    """Where you respawn when you get wasted in a story mission. When you get busted, the same goes for the police stations.

    hospital_near_marker: in the hospital closest to the marker where you started it, that is the one on its island.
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
    """The money that story missions, red balloons, rampages and stunts pay becomes items in the multiworld, and they no
    longer pay it themselves. This goes for everything that is a check in your game. Races and side jobs still pay.

    Off: they pay as always."""
    display_name = "Randomize Money"


class RandomizeSafeHouseRewards(DefaultOnToggle):
    """The weapons that red balloons bring to your safe houses become items. Each one appears there once you receive its item,
    and picking it up for the first time is a check. (10 checks)

    Off: they appear as in the original game."""
    display_name = "Randomize Safe House Rewards"


class SideMissionChecks(DefaultOnToggle):
    """Races and other missions outside the story are checks: street races, watersports, the quad, BMX and Sanchez courses, Beach
    Patrol, Vice Sights, Crims On Wings, the PCJ Playgrounds, hover races, Crash!, the shooting range and more. The Hunter
    you need for Skywolf is an item. (61 checks)"""
    display_name = "Race And Side Mission Checks"


class RandomizeRedBalloons(DefaultOnToggle):
    """The red balloons are in the item pool, so you or anybody else can find and send them. Popping one in the city
    sends what is hidden at that place, and only the balloons you receive count. (99 checks, 99 items)

    Off: red balloons are as in the original game, and no checks."""
    display_name = "Randomize Red Balloons"


class BalloonMilestoneChecks(DefaultOnToggle):
    """Having 10, 20, 30 and so on up to all 99 red balloons is a check. With Randomize Red Balloons, the ones you
    receive count. (10 checks)"""
    display_name = "Red Balloon Milestone Checks"


class RampageChecks(DefaultOnToggle):
    """Every rampage is a check. (35 checks)"""
    display_name = "Rampage Checks"


class StuntChecks(DefaultOnToggle):
    """Every unique stunt jump is a check. (36 checks)"""
    display_name = "Unique Stunt Checks"


class ImportChecks(DefaultOnToggle):
    """Every car, motorcycle, helicopter and boat that is wanted at the docks in Viceport is a check. (32 checks)"""
    display_name = "Car And Boat Collection Checks"


class SideJobChecks(Choice):
    """Steps of the taxi, paramedic, firefighter, vigilante and air rescue jobs are checks.

    some: up to 25 fares and level 6 of the other jobs. (15 checks)
    all: up to 100 fares and level 15. (30 checks)"""
    display_name = "Side Job Checks"
    option_off = 0
    option_some = 1
    option_all = 2
    default = 1


class EmpireChecks(Choice):
    """Your business empire is a check: the first and the highest title in each of the six business types, and owning 5, 10 and so on up
    to all 30 sites. It begins with the third part of the story, after Lance Vance's From Zero to Hero.

    some: the first title in each business type, and up to 15 sites. (9 checks)
    all: every title and all 30 sites, which takes long. (18 checks)"""
    display_name = "Empire Checks"
    option_off = 0
    option_some = 1
    option_all = 2
    default = 1


class RandomizeJobRewards(DefaultOnToggle):
    """What the side jobs give for good becomes items: never getting tired, being fireproof, more armour, more health and the taxis' boost jump.
    The jobs no longer give it themselves. Finishing such a job sends a check instead, also when Side Job
    Checks is on "some": like level 15 of the emergency jobs and 100 fares.

    Off: the jobs give it as in the original game."""
    display_name = "Randomize Side Job Rewards"


class StreetWeaponChecks(DefaultOnToggle):
    """Every weapon that lies around in the city is a check the first time you pick it up. (52 checks)"""
    display_name = "Street Weapon Checks"


class StreetPickupChecks(DefaultOnToggle):
    """Every health, body armour and police bribe pickup in the city is a check the first time. (71 checks)"""
    display_name = "Street Pickup Checks"


class GunShopChecks(DefaultOnToggle):
    """Everything that the Ammu-Nation shops and Stonewall J's sell is a check. The first time you buy a thing, you pay for it and only send the check.
    From the second time on you get the weapon. The same weapons are also items that others can send you: they are junk,
    but useful. (23 checks)"""
    display_name = "Gun Shop Checks"


class VehicleShopChecks(DefaultOnToggle):
    """Every vehicle that is for sale on the streets is a check the first time you buy it. You have to pay for it, and you keep it.
    (13 checks)"""
    display_name = "Vehicle Shop Checks"


class ClothingChecks(DefaultOnToggle):
    """Twelve outfits can hang in the wardrobes of your safe houses, and wearing each one for the first time is a check. With Story
    Locks they come as in the original, otherwise all are there from the start. The same outfits are also items: they are junk,
    but you wear them as soon as they arrive. The army fatigues and the casual clothes belong to the story. (12 checks)

    Off: you get the outfits as in the original game."""
    display_name = "Clothing Checks"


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
    """Races, time trials, courses and side jobs put you into another vehicle of the same type the moment they start: press R3 in
    a taxi and it is a Kuruma. It is a new one every time, and after a race or a side job you get yours back. Nothing asks for
    a certain vehicle while they run. Firefighter and Fire Copter keep their vehicles, because of the water cannon, and
    airplanes, hovercraft and armed helicopters stay as well. A course starts in its own parking space: get into the vehicle
    that waits there, or park one of your own of that type in the same space and get in. Your own one is not swapped."""
    display_name = "Random Sub Mission Vehicles"


class RandomParkedVehicles(DefaultOnToggle):
    """Parked vehicles are random. The ones that start side missions stay."""
    display_name = "Random Parked Vehicles"


class RandomTraffic(DefaultOnToggle):
    """Which vehicles drive where is random, police and gang cars included."""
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
class PlayerModel(Choice):
    """What Vic, the player's character, looks like.

    other_characters: each outfit in the wardrobe is another character.
    every_mission: a new random character after every mission start."""
    display_name = "Player Model"
    option_normal = 0
    option_other_characters = 1
    option_every_mission = 2
    default = 1


class RandomMissionCharacters(DefaultOnToggle):
    """The characters in missions are random: pedestrians, or characters from the cutscenes."""
    display_name = "Random Mission Characters"


class RandomCutsceneCharacters(DefaultOnToggle):
    """The characters in the cutscenes are random: other cutscene characters, or pedestrians."""
    display_name = "Random Cutscene Characters"


class RandomPedestrians(DefaultOnToggle):
    """Which pedestrians walk where is random, in every part of the city."""
    display_name = "Random Pedestrians"


class RandomPedVoices(DefaultOnToggle):
    """Pedestrians have random voices."""
    display_name = "Random Ped Voices"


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

    guns: everybody has a random gun, sometimes a minigun.
    anything: melee weapons, grenades, Molotovs, flamethrowers and rocket launchers are possible too, which is hard."""
    display_name = "Mission Weapons"


class GangWeapons(WeaponChoice):
    """The weapons of the gangs in the streets.

    guns: each gang has a random gun, sometimes a minigun.
    anything: melee weapons, grenades, Molotovs, flamethrowers and rocket launchers are possible too, which is hard."""
    display_name = "Gang Weapons"


class PoliceWeapons(WeaponChoice):
    """The weapons of the police, the FBI and the army.

    guns: everybody has a random gun, sometimes a minigun.
    anything: melee weapons, grenades, Molotovs, flamethrowers and rocket launchers are possible too, which is hard."""
    display_name = "Police Weapons"
    default = 0


class RandomRampageWeapons(DefaultOnToggle):
    """Every rampage gives you a random weapon that can do the job."""
    display_name = "Random Rampage Weapons"


class RandomWeaponDrops(DefaultOnToggle):
    """Peds who die drop a random weapon instead of their own."""
    display_name = "Random Weapon Drops"


class RandomShopWeapons(DefaultOnToggle):
    """Ammu-Nation hands over a random weapon every time you buy one there. With the checks for what they sell, the first
    purchase of each thing still only sends its check."""
    display_name = "Random Shop Weapons"


class RandomStreetPickups(DefaultOnToggle):
    """The pickups in the city are shuffled: weapons, health, body armour and bribes trade places."""
    display_name = "Random Street Pickups"


# ---------------------------------------------------------------- looks
class ColourChoice(Choice):
    option_normal = 0
    option_static = 1
    option_one_set = 2
    option_rainbow = 3
    default = 3


class HudColours(ColourChoice):
    """The colours of the HUD: bars, stars, clock, money and the large texts, "mission passed" too.

    static: random colours that stand still. When the HUD hides and comes back (after a cutscene, a scripted scene in a mission or
    the pause menu) it has other ones.
    one_set: random colours that stay the same for the whole game.
    rainbow: they run through the colours of the rainbow all the time."""
    display_name = "HUD Colours"


class MenuColours(ColourChoice):
    """The colours of the pause menu: its texts, titles, bars and what is selected. The choices are the same as for the HUD;
    static colours change every time you open the menu."""
    display_name = "Menu Colours"


class MarkerColours(ColourChoice):
    """The colours of mission markers and of the blips on the radar. The choices are the same as for the HUD."""
    display_name = "Marker Colours"


class PickupColours(ColourChoice):
    """The glow of pickups. The choices are the same as for the HUD."""
    display_name = "Pickup Colours"


class ExplosionColours(ColourChoice):
    """The light of explosions. The choices are the same as for the HUD."""
    display_name = "Explosion Colours"


class StreetLampColours(ColourChoice):
    """The street lamps and the other lights of the city, with the light they throw on the ground. Every lamp has a colour of its own.
    The choices are the same as for the HUD."""
    display_name = "Street Lamp Colours"


class LaserColours(ColourChoice):
    """The colour of the dot of guns with a laser scope. The choices are the same as for the HUD."""
    display_name = "Laser Dot Colours"


class TrailsColours(Choice):
    """The colour of the Trails, the blur over the whole screen. It has a switch in the display settings of the game's menu:
    Trails.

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
    """The weather comes in a random order, hurricanes included."""
    display_name = "Random Weather"


class RiotWeather(Choice):
    """Riots are one more kind of weather: for about a minute all peds fight each other, and then it is
    over. They come with normal and with random weather, but not while a mission is running.

    sometimes: 16 of 256 hours in the game. often: 48 of 256."""
    display_name = "Riot Weather"
    option_never = 0
    option_sometimes = 1
    option_often = 2
    default = 1


class RandomTimecycle(DefaultOnToggle):
    """The timecycle is random: wild colours for sky, light and clouds, at every hour and in every weather."""
    display_name = "Random Timecycle"


class RandomRadarIcons(Toggle):
    """The icons on the radar are shuffled: Phil's could stand for a safe house. They stay the same for the whole game."""
    display_name = "Random Radar Icons"


class RandomCheats(Toggle):
    """The button codes of the cheats are shuffled, so a code does what another one did."""
    display_name = "Random Cheats"


@dataclass
class GtaVcsOptions(PerGameCommonOptions):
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
    randomize_safe_house_rewards: RandomizeSafeHouseRewards
    side_mission_checks: SideMissionChecks
    randomize_red_balloons: RandomizeRedBalloons
    balloon_milestone_checks: BalloonMilestoneChecks
    rampage_checks: RampageChecks
    stunt_checks: StuntChecks
    import_checks: ImportChecks
    side_job_checks: SideJobChecks
    randomize_job_rewards: RandomizeJobRewards
    empire_checks: EmpireChecks
    street_weapon_checks: StreetWeaponChecks
    street_pickup_checks: StreetPickupChecks
    gun_shop_checks: GunShopChecks
    vehicle_shop_checks: VehicleShopChecks
    clothing_checks: ClothingChecks
    trap_chance: TrapChance
    traps: Traps

    random_mission_vehicles: RandomMissionVehicles
    random_sub_mission_vehicles: RandomSubMissionVehicles
    random_parked_vehicles: RandomParkedVehicles
    random_traffic: RandomTraffic
    vehicle_colours: VehicleColours

    player_model: PlayerModel
    random_mission_characters: RandomMissionCharacters
    random_cutscene_characters: RandomCutsceneCharacters
    random_pedestrians: RandomPedestrians
    random_ped_voices: RandomPedVoices
    random_voice_lines: RandomVoiceLines

    mission_weapons: MissionWeapons
    gang_weapons: GangWeapons
    police_weapons: PoliceWeapons
    random_rampage_weapons: RandomRampageWeapons
    random_weapon_drops: RandomWeaponDrops
    random_shop_weapons: RandomShopWeapons
    random_street_pickups: RandomStreetPickups

    hud_colours: HudColours
    menu_colours: MenuColours
    marker_colours: MarkerColours
    pickup_colours: PickupColours
    explosion_colours: ExplosionColours
    street_lamp_colours: StreetLampColours
    laser_colours: LaserColours
    trails_colours: TrailsColours
    rainbow_speed: RainbowSpeed
    random_weather: RandomWeather
    riot_weather: RiotWeather
    random_timecycle: RandomTimecycle
    random_radar_icons: RandomRadarIcons
    random_cheats: RandomCheats


option_groups = [
    OptionGroup("Missions", [RandomizeMissions, KeepLastMission, MissionGates, StartingMissions,
                             SpareProgressiveMissions, StoryLocks, AfterMission, AfterDeath, Autosave]),
    OptionGroup("Checks And Items", [RandomizeMoney, RandomizeSafeHouseRewards, SideMissionChecks,
                                     RandomizeRedBalloons, BalloonMilestoneChecks, RampageChecks, StuntChecks, ImportChecks,
                                     SideJobChecks, RandomizeJobRewards, EmpireChecks, StreetWeaponChecks, StreetPickupChecks, GunShopChecks,
                                     VehicleShopChecks, ClothingChecks, TrapChance, Traps]),
    OptionGroup("Random Vehicles", [RandomMissionVehicles, RandomSubMissionVehicles, RandomParkedVehicles, RandomTraffic, VehicleColours]),
    OptionGroup("Random Characters", [PlayerModel, RandomMissionCharacters, RandomCutsceneCharacters, RandomPedestrians,
                                  RandomPedVoices, RandomVoiceLines]),
    OptionGroup("Random Weapons And Pickups", [MissionWeapons, GangWeapons, PoliceWeapons, RandomRampageWeapons,
                                               RandomWeaponDrops, RandomShopWeapons, RandomStreetPickups]),
    OptionGroup("Random Colours And Weather", [HudColours, MenuColours, MarkerColours, PickupColours, ExplosionColours,
                                 StreetLampColours, LaserColours, TrailsColours, RainbowSpeed, RandomWeather, RiotWeather, RandomTimecycle,
                                 RandomRadarIcons, RandomCheats]),
]

# option -> what it is called in the settings of the patcher (patching/build.py)
PATCH_TOGGLES = {
    "random_mission_vehicles": "mission_cars", "random_sub_mission_vehicles": "job_cars", "random_parked_vehicles": "parked_cars", "random_traffic": "traffic",
    "random_mission_characters": "mission_peds", "random_cutscene_characters": "film_people", "random_pedestrians": "street_people",
    "random_ped_voices": "ped_voices", "random_voice_lines": "voice_lines",
    "random_rampage_weapons": "rampage_weapons", "random_weapon_drops": "weapon_drops", "random_shop_weapons": "shop_weapons",
    "random_street_pickups": "street_pickups", "random_weather": "weather", "random_timecycle": "sky",
    "randomize_safe_house_rewards": "hideout_items", "clothing_checks": "open_wardrobe",
    "random_radar_icons": "radar_icons", "random_cheats": "cheats",
    "randomize_job_rewards": "job_rewards",
    "autosave": "autosave", "story_locks": "story_locks",
}
PATCH_CHOICES = {
    "vehicle_colours": "car_colours", "player_model": "player_model", "mission_weapons": "mission_weapons",
    "gang_weapons": "gang_weapons", "police_weapons": "police_weapons", "hud_colours": "hud_colours",
    "marker_colours": "marker_colours", "pickup_colours": "pickup_colours", "trails_colours": "trail_colours",
    "explosion_colours": "explosion_colours", "street_lamp_colours": "lamp_colours",
    "laser_colours": "laser_colours", "menu_colours": "menu_colours", "riot_weather": "riots",
    "after_death": "wake_up",
}
# Archipelago keeps the word "random" for itself in option files
PATCH_VALUES = {"new": "random", "other_characters": "random", "one_set": "random", "weather": "random", "static": "random_on_reload",
                "hospital_near_marker": "hospital", "at_marker": "marker", "hospital_near_you": "nearest"}
