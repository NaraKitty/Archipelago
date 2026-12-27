from dataclasses import dataclass

from Options import (Choice, DeathLink, DefaultOnToggle, OptionGroup, OptionSet, PerGameCommonOptions, Range,
                    StartInventoryPool, Toggle)

from . import names


# ---------------------------------------------------------------- the game
class Goal(Choice):
    """What finishes your game.

    last_mission: pass the mission at the last marker of the story, the fourth of the Vercetti Estate.
    all_missions: pass the missions at all 57 story markers."""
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
    """Keep Your Friends Close is always played at the last marker, even with random missions."""
    display_name = "Keep The Last Mission Last"


class MissionGates(Choice):
    """Locks story markers behind items that can be anywhere in the multiworld.

    off: passing a mission opens the next one, as in the original game.
    in_order: every item is a Progressive Mission and opens the next locked marker of the story.
    by_contact: every contact has items of their own. The second Progressive Ricardo Diaz opens Diaz' second mission.

    Whatever you choose, Cap The Collector also waits until seven businesses earn money, as in the original game."""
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
    """The money that story missions, hidden packages, rampages and stunts pay becomes items in the multiworld, and they no
    longer pay it themselves. This goes for everything that is a check in your game. Races, side jobs, robberies and your
    businesses still pay.

    Off: they pay as always."""
    display_name = "Randomize Money"


class PropertyPrices(Range):
    """What the eight businesses and seven houses cost, in percent of their price in the original game. The story needs
    seven of the businesses, which cost 380,000 dollars there. 0 makes them all free."""
    display_name = "Property Prices"
    range_start = 0
    range_end = 100
    default = 50


class RandomizeHideoutRewards(DefaultOnToggle):
    """The weapons that hidden packages bring to your hideouts, and the parked Sea Sparrow, Rhino and Hunter, become items.
    Each one appears once you receive its item, and picking up a weapon for the first time is a check. (7 checks)

    Off: they appear as in the original game."""
    display_name = "Randomize Hideout Rewards"


class SideMissionChecks(DefaultOnToggle):
    """Races and other missions outside the story are checks: the stadium, the shooting range, chopper checkpoints, street
    races, RC and off-road missions. (22 checks)"""
    display_name = "Race And Side Mission Checks"


class PropertyChecks(DefaultOnToggle):
    """Every business and house is a check when you buy it. (15 checks)"""
    display_name = "Property Checks"


class RandomizeHiddenPackages(DefaultOnToggle):
    """The hidden packages are in the item pool, so you or anybody else can find and send them. Picking one up in the city
    sends what is hidden at that place, and only the packages you receive count. (100 checks, 100 items)

    Off: hidden packages are as in the original game, and no checks."""
    display_name = "Randomize Hidden Packages"


class PackageMilestoneChecks(DefaultOnToggle):
    """Having 10, 20, 30 and so on up to 100 hidden packages is a check. With Randomize Hidden Packages, the ones you
    receive count. (10 checks)"""
    display_name = "Hidden Package Milestone Checks"


class RampageChecks(DefaultOnToggle):
    """Every rampage is a check, and so are all of them together. (36 checks)"""
    display_name = "Rampage Checks"


class StuntChecks(DefaultOnToggle):
    """Every unique stunt jump is a check, and so are all of them together. (37 checks)"""
    display_name = "Unique Stunt Checks"


class RobberyChecks(DefaultOnToggle):
    """Every store you can rob is a check, and so are all of them together. (16 checks)"""
    display_name = "Store Robbery Checks"


class ImportChecks(DefaultOnToggle):
    """Every vehicle on the four lists of Sunshine Autos is a check. (24 checks)"""
    display_name = "Sunshine Autos Checks"


class SideJobChecks(Choice):
    """Steps of the taxi, paramedic, firefighter, vigilante, pizza and ice cream jobs are checks, and so is money spent on a
    dancer in the Pole Position Club.

    some: up to 25 fares and sales, level 6 of the emergency jobs and level 4 for pizza. (16 checks)
    all: up to 100 fares, 50 sales, level 12 of the emergency jobs and level 10 for pizza. (32 checks)"""
    display_name = "Side Job Checks"
    option_off = 0
    option_some = 1
    option_all = 2
    default = 1


class RandomizeJobRewards(DefaultOnToggle):
    """What the side jobs give for good becomes items: never getting tired, being fireproof, more armour, more health, the taxis' boost jump and the fast reload.
    The jobs no longer give it themselves. Finishing such a job sends a check instead, also when Side Job
    Checks is on "some": like level 12 of the emergency jobs and 100 fares.

    Off: the jobs give it as in the original game."""
    display_name = "Randomize Side Job Rewards"


class StreetWeaponChecks(DefaultOnToggle):
    """Every weapon that lies around in the city is a check the first time you pick it up. (41 checks)"""
    display_name = "Street Weapon Checks"


class StreetPickupChecks(DefaultOnToggle):
    """Every health, body armour, adrenaline and police bribe pickup in the city is a check the first time. (74 checks)"""
    display_name = "Street Pickup Checks"


class GunShopChecks(DefaultOnToggle):
    """Everything that Ammu-Nation and Phil sell is a check. The first time you buy a thing, you pay for it and only send the check.
    From the second time on you get the weapon. The same weapons are also items that others can send you: they are junk,
    but useful. (21 checks)"""
    display_name = "Gun Shop Checks"


class ToolShopChecks(DefaultOnToggle):
    """Everything that the hardware stores sell is a check. The first time you buy a thing, you pay for it and only send the
    check. From the second time on you get it. The same tools are also items that others can send you: they are junk, but
    useful. (15 checks)"""
    display_name = "Tool Shop Checks"


class ClothingShopChecks(DefaultOnToggle):
    """Every outfit that lies ready in the shops and houses is a check the first time you put it on. The same outfits are also
    items: they are junk, but you wear them as soon as they arrive. (12 checks)"""
    display_name = "Clothing Shop Checks"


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
    """Races, the courses for cars, motorcycles, boats and helicopters, the stadium events and the side jobs put you into another
    vehicle of the same type the moment they start: press R3 in a taxi and it is a Kuruma. It is a new one every time, and
    after a race or a side job you get yours back. Nothing asks for a certain vehicle while they run, and in the ice cream job
    every horn is a jingle. Firefighter keeps its fire truck, because of the water cannon. A course starts in its own parking
    space: get into the vehicle that waits there, or park one of your own of that type in the same space and get in. Your own
    one is not exchanged."""
    display_name = "Random Sub Mission Vehicles"


class RandomRcCars(DefaultOnToggle):
    """The remote-controlled vehicles of the three RC missions are random: other RC vehicles, or a full-size car in the car race.
    The story mission Demolition Man keeps its helicopter."""
    display_name = "Random RC Vehicles"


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
    """What Tommy, the player's character, looks like.

    one_character: like one random character of the story for the whole game.
    every_mission: a new random character after every mission start.
    With both, every outfit that you pick up gives you a new random character."""
    display_name = "Player Model"
    option_normal = 0
    option_one_character = 1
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
    """The pickups in the city are shuffled: weapons, health, body armour, adrenaline and bribes trade places."""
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
    """The colours of the texts, the bars and what is selected in the pause menu, and of the bar on loading screens. Pictures,
    backgrounds and shadows stay as they are. The choices are the same as for the HUD; static colours change every time you open
    the menu or the game loads."""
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
    """The colour of the Trails, if Trails is on in the display settings of the game.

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
    """The icons on the radar are shuffled: Diaz' could stand for a hideout. They stay the same for the whole game."""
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
class GtaVcOptions(PerGameCommonOptions):
    start_inventory_from_pool: StartInventoryPool
    goal: Goal
    randomize_missions: RandomizeMissions
    keep_last_mission: KeepLastMission
    mission_gates: MissionGates
    starting_missions: StartingMissions
    spare_progressive_missions: SpareProgressiveMissions
    after_mission: AfterMission
    after_death: AfterDeath
    autosave: Autosave
    death_link: DeathLink

    randomize_money: RandomizeMoney
    property_prices: PropertyPrices
    randomize_hideout_rewards: RandomizeHideoutRewards
    side_mission_checks: SideMissionChecks
    property_checks: PropertyChecks
    randomize_hidden_packages: RandomizeHiddenPackages
    package_milestone_checks: PackageMilestoneChecks
    rampage_checks: RampageChecks
    stunt_checks: StuntChecks
    robbery_checks: RobberyChecks
    import_checks: ImportChecks
    side_job_checks: SideJobChecks
    randomize_job_rewards: RandomizeJobRewards
    street_weapon_checks: StreetWeaponChecks
    street_pickup_checks: StreetPickupChecks
    gun_shop_checks: GunShopChecks
    tool_shop_checks: ToolShopChecks
    clothing_shop_checks: ClothingShopChecks
    trap_chance: TrapChance
    traps: Traps

    random_mission_vehicles: RandomMissionVehicles
    random_sub_mission_vehicles: RandomSubMissionVehicles
    random_rc_cars: RandomRcCars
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
    widescreen: Widescreen


option_groups = [
    OptionGroup("Missions", [RandomizeMissions, KeepLastMission, MissionGates, StartingMissions,
                             SpareProgressiveMissions, AfterMission, AfterDeath, Autosave]),
    OptionGroup("Checks And Items", [RandomizeMoney, PropertyPrices, RandomizeHideoutRewards, SideMissionChecks,
                                     PropertyChecks, RandomizeHiddenPackages, PackageMilestoneChecks, RampageChecks,
                                     StuntChecks, RobberyChecks, ImportChecks, SideJobChecks, RandomizeJobRewards, StreetWeaponChecks,
                                     StreetPickupChecks, GunShopChecks, ToolShopChecks, ClothingShopChecks, TrapChance,
                                     Traps]),
    OptionGroup("Random Vehicles", [RandomMissionVehicles, RandomSubMissionVehicles, RandomRcCars, RandomParkedVehicles, RandomTraffic,
                                    VehicleColours]),
    OptionGroup("Random Characters", [PlayerModel, RandomMissionCharacters, RandomCutsceneCharacters, RandomPedestrians,
                                  RandomPedVoices, RandomVoiceLines]),
    OptionGroup("Random Weapons And Pickups", [MissionWeapons, GangWeapons, PoliceWeapons, RandomRampageWeapons,
                                               RandomWeaponDrops, RandomShopWeapons, RandomStreetPickups]),
    OptionGroup("Random Colours And Weather", [HudColours, MenuColours, MarkerColours, PickupColours, ExplosionColours, StreetLampColours, LaserColours, TrailsColours,
                                 RainbowSpeed, RandomWeather, RiotWeather, RandomTimecycle,
                                 RandomRadarIcons, RandomCheats, Widescreen]),
]

# option -> what it is called in the settings of the patcher (patching/build.py)
PATCH_TOGGLES = {
    "random_mission_vehicles": "mission_cars", "random_sub_mission_vehicles": "job_cars", "random_rc_cars": "rc_cars",
    "random_parked_vehicles": "parked_cars", "random_traffic": "traffic",
    "random_mission_characters": "mission_peds", "random_cutscene_characters": "film_people", "random_pedestrians": "street_people",
    "random_ped_voices": "ped_voices", "random_voice_lines": "voice_lines",
    "random_rampage_weapons": "rampage_weapons", "random_weapon_drops": "weapon_drops", "random_shop_weapons": "shop_weapons",
    "random_street_pickups": "street_pickups",
    "random_weather": "weather", "random_timecycle": "sky",
    "widescreen": "widescreen", "randomize_hideout_rewards": "hideout_items",
    "random_radar_icons": "radar_icons", "random_cheats": "cheats",
    "randomize_job_rewards": "job_rewards",
    "autosave": "autosave",
}
PATCH_CHOICES = {
    "vehicle_colours": "car_colours", "player_model": "player_model", "mission_weapons": "mission_weapons",
    "gang_weapons": "gang_weapons", "police_weapons": "police_weapons", "hud_colours": "hud_colours", "menu_colours": "menu_colours",
    "marker_colours": "marker_colours", "pickup_colours": "pickup_colours", "trails_colours": "trail_colours",
    "explosion_colours": "explosion_colours", "street_lamp_colours": "lamp_colours", "laser_colours": "laser_colours", "riot_weather": "riots",
    "after_death": "wake_up",
}
# Archipelago keeps the word "random" for itself in option files
PATCH_VALUES = {"new": "random", "one_character": "random", "one_set": "random", "weather": "random", "static": "random_on_reload",
                "hospital_near_marker": "hospital", "at_marker": "marker", "hospital_near_you": "nearest"}
