import hashlib
import json
import os
import tempfile
import zipfile
from argparse import Namespace
from collections import Counter

from BaseClasses import CollectionState, ItemClassification, MultiWorld
from Fill import distribute_items_restrictive
from test.bases import WorldTestBase
from worlds.AutoWorld import call_all

from .. import catalogue, names, patchfile, story
from ..options import PATCH_CHOICES, PATCH_TOGGLES, Goal, option_groups
from ..patching import program
from ..patching.build import Settings
from ..world import CHECK_OPTIONS, LOGIC_OPTIONS, PASSED, VICTORY

EVERY_CHECK_OFF = {option: 0 for option in CHECK_OPTIONS.values()}
ORDER = list(story.STORY_ORDER)
FIRST = ORDER[0]


class GtaSaTestBase(WorldTestBase):
    game = names.GAME

    def here(self, category=None):
        """The names of the checks of this game."""
        return {spot.name for spot in self.multiworld.get_locations(self.player) if spot.address is not None
                and category in (None, catalogue.CHECK_BY_NAME[spot.name].category)}

    def pool(self):
        return Counter(item.name for item in self.multiworld.itempool if item.player == self.player)

    def open_markers(self):
        return [n for n in ORDER if self.can_reach_region(catalogue.story_check(n))]


class TestDefault(GtaSaTestBase):
    def test_counts(self):
        found = Counter(c.category for c in catalogue.CHECKS)
        self.assertEqual(found, {
            catalogue.STORY: 99, catalogue.SIDE_MISSION: 17, catalogue.RACE: 22, catalogue.SCHOOL: 33, catalogue.SCHOOL_GOLD: 33,
            catalogue.PROPERTY: 32, catalogue.IMPORT: 30, catalogue.SIDE_JOB: 58, catalogue.TAG_CHECK: 100, catalogue.SNAPSHOT: 50,
            catalogue.HORSESHOE: 50, catalogue.OYSTER: 50, catalogue.COLLECTION: 32, catalogue.STUNT: 70, catalogue.STASH: 12,
            catalogue.STREET_WEAPON: 252, catalogue.STREET_ITEM: 95, catalogue.GUN_SHOP: 16, catalogue.FOOD_SHOP: 12, catalogue.CLOTHES: 322,
            catalogue.GIRLFRIEND: 10, catalogue.TERRITORY: 10})
        # the last marker is the goal; gold medals, clothes, girlfriends, territories and 25 long side jobs that end in
        # no upgrade are off unless somebody wants them
        self.assertEqual(len(self.here()), 1405 - 1 - 33 - 322 - 10 - 10 - 25)
        self.assertNotIn(names.FINALE_CHECK, self.here())

    def test_ids_never_change(self):
        """Seeds that are being played depend on these numbers. New ones may only be added."""
        facts = json.dumps([sorted(names.ITEM_IDS.items()), sorted(names.LOCATION_IDS.items())])
        self.assertEqual(hashlib.sha256(facts.encode()).hexdigest()[:16], "43d2c3f26ee74d44")    # version 0.4.0

    def test_groups_cover_everything(self):
        spots = set().union(*(g for n, g in self.world.location_name_groups.items() if n != "Everywhere"))
        items = set().union(*(g for n, g in self.world.item_name_groups.items() if n != "Everything"))
        self.assertEqual(spots, set(names.LOCATION_IDS))
        self.assertEqual(items, set(names.ITEM_IDS))

    def test_every_option_has_a_group(self):
        def is_ours(option):
            return option.__module__ == Goal.__module__ and option is not Goal   # Archipelago shows the goal first
        grouped = [option for group in option_groups for option in group.options if is_ours(option)]
        ours = {option for option in self.world.options_dataclass.type_hints.values() if is_ours(option)}
        self.assertEqual(set(grouped), ours)
        self.assertEqual(len(grouped), len(ours))

    def test_missions_are_mixed(self):
        order = self.world.mission_order
        self.assertEqual(sorted(order), sorted(story.SLOT))
        self.assertEqual(sorted(order.values()), sorted(story.SLOT))
        self.assertNotEqual(list(order), list(order.values()))

    def test_first_mission_is_random_too(self):
        first = set()
        for seed in range(30):
            self.world_setup(seed)
            first.add(self.world.mission_order[FIRST])
        self.assertGreater(len(first), 15)

    def test_no_place_is_left_over(self):
        self.assertEqual(len(self.multiworld.itempool), len(self.multiworld.get_unfilled_locations(self.player)))


class TestInOrder(GtaSaTestBase):
    options = {"mission_gates": "in_order", "starting_missions": 1, "spare_progressive_missions": 0}

    def test_every_item_opens_the_next_marker(self):
        items = self.get_items_by_name(names.PROGRESSIVE)
        self.assertEqual(len(items), len(ORDER) - 1 - len(story.ONE_GATE))      # the parts of the finale share one
        for position in range(len(items)):
            self.assertEqual(self.open_markers(), ORDER[:position + 1])
            self.assertBeatable(False)
            self.collect(items[position])
        self.assertEqual(self.open_markers(), ORDER)
        self.assertBeatable(True)


class TestInOrderEasyStart(GtaSaTestBase):
    options = {"mission_gates": "in_order", "starting_missions": 40, "spare_progressive_missions": 30}

    def test_counts(self):
        self.assertEqual(self.open_markers(), ORDER[:40])
        self.assertEqual(self.pool()[names.PROGRESSIVE], 97 - 40 + 30)


class TestByContact(GtaSaTestBase):
    options = {"mission_gates": "by_contact", "starting_missions": 1}

    def test_every_contact_has_items_of_their_own(self):
        pool = self.pool()
        self.assertEqual(pool[names.PROGRESSIVE], 0)
        for key, item in names.CONTACT_ITEMS.items():
            self.assertEqual(pool[item], len(set(names.contact_order(key)) - {FIRST, *story.ONE_GATE}), item)

    def test_only_the_first_marker_is_open(self):
        self.assertEqual(self.open_markers(), [FIRST])

    def test_a_contact_waits_for_who_sends_you_there(self):
        """All of Catalina's items do not help as long as the marker that leads to her is locked."""
        first = names.contact_order("catalina")[0]
        self.collect(self.get_items_by_name(names.CONTACT_ITEMS["catalina"]))
        self.assertNotIn(first, self.open_markers())
        for n in story.everything_before(first):
            self.collect(self.get_items_by_name(names.CONTACT_ITEMS[story.SLOT[n].contact]))
        self.assertIn(first, self.open_markers())
        self.assertNotIn(names.FINALE, self.open_markers())


class TestByContactStart(GtaSaTestBase):
    options = {"mission_gates": "by_contact", "starting_missions": 6}

    def test_start(self):
        self.assertLessEqual(set(ORDER[:6]), set(self.open_markers()))
        self.assertEqual(len(self.multiworld.precollected_items[self.player]), 5)


class TestGatesOff(GtaSaTestBase):
    options = {"mission_gates": "off"}

    def test_nothing_is_locked(self):
        self.assertEqual(self.open_markers(), ORDER)
        self.assertFalse([n for n in self.pool() if names.ITEMS[n].group == names.GATES])


class TestStoryOnly(GtaSaTestBase):
    """The smallest game there can be: 98 markers and nothing else."""
    options = {**EVERY_CHECK_OFF, "mission_gates": "in_order", "starting_missions": 1}

    def test_small(self):
        self.assertEqual(self.here(), self.here(catalogue.STORY))
        self.assertEqual(self.pool()[names.PROGRESSIVE], 98)      # 96 that are needed and two spare ones


class TestStoryOnlyByContact(GtaSaTestBase):
    options = {**EVERY_CHECK_OFF, "mission_gates": "by_contact", "starting_missions": 1}

    def test_always_finds_a_way(self):
        for seed in range(25):
            self.world_setup(seed)
            call_all(self.multiworld, "pre_fill")
            distribute_items_restrictive(self.multiworld)
            self.assertBeatable(True)


class TestAllMissions(GtaSaTestBase):
    options = {"goal": "all_missions", "mission_gates": "by_contact", "side_job_checks": "all", "school_gold_checks": True,
               "clothing_shop_checks": True, "girlfriend_checks": True, "territory_checks": True}

    def test_everything(self):
        self.assertEqual(self.here(), set(names.LOCATION_IDS))

    def test_one_missing_mission_is_too_few(self):
        zero = names.CONTACT_ITEMS["zero"]
        self.collect_all_but([zero, PASSED, VICTORY])
        self.multiworld.state.sweep_for_advancements()
        self.assertTrue(self.multiworld.state.has(VICTORY, self.player))
        self.assertBeatable(False)
        self.collect_by_name(zero)
        self.multiworld.state.sweep_for_advancements()
        self.assertBeatable(True)


class TestKeepLast(GtaSaTestBase):
    options = {"keep_last_mission": True}

    def test_the_finale_is_last(self):
        for seed in range(10):
            self.world_setup(seed)
            self.assertEqual(self.world.mission_order[names.FINALE], names.FINALE)


class TestOriginalOrder(GtaSaTestBase):
    options = {"randomize_missions": False}

    def test_order(self):
        self.assertTrue(all(a == b for a, b in self.world.mission_order.items()))


class TestStashWeapons(GtaSaTestBase):
    def test_each_pickup_needs_its_item(self):
        for item in names.STASH_ITEMS:
            check = next(c.name for c in catalogue.CHECKS if c.needs_item == item)
            self.assertFalse(self.can_reach_location(check))
            self.collect_by_name(item)
            self.assertTrue(self.can_reach_location(check))
        self.assertEqual(sum(self.pool()[item] for item in names.STASH_ITEMS), 12)


class TestStashWeaponsOff(GtaSaTestBase):
    options = {"randomize_stash_weapons": False}

    def test_nothing(self):
        self.assertFalse(self.here(catalogue.STASH))
        self.assertFalse([n for n in self.pool() if names.ITEMS[n].group == names.REWARDS])


class TestCollectibles(GtaSaTestBase):
    def test_everyone_is_an_item(self):
        for collectible in catalogue.COLLECTIBLES:
            places = {c.name for c in catalogue.CHECKS if c.category == collectible.category}
            self.assertEqual((self.pool()[collectible.item], self.here(collectible.category)), (collectible.count, places))
            self.assertEqual(len(places), collectible.count)

    def test_only_received_ones_open_a_milestone(self):
        for collectible in catalogue.COLLECTIBLES:
            milestones = [c for c in catalogue.CHECKS if c.collects == collectible.item]
            self.assertEqual([c.amount for c in milestones], list(range(10, collectible.count + 1, 10)))
            for i in range(collectible.count + 1):
                self.assertEqual([c.name for c in milestones if c.amount <= i], [c.name for c in milestones if self.can_reach_location(c.name)])
                self.collect(self.world.create_item(collectible.item))

    def test_places_are_open_from_the_start(self):
        for collectible in catalogue.COLLECTIBLES:
            for name in self.here(collectible.category):
                self.assertTrue(self.can_reach_location(name))

    def test_the_patcher_knows(self):
        self.assertEqual(patchfile.make_choices(self.world).collectible_items, [c.category for c in catalogue.COLLECTIBLES])
        self.assertEqual(len(program.NOT_COUNTED), len(catalogue.COLLECTIBLES))


class TestCollectiblesOff(GtaSaTestBase):
    options = {CHECK_OPTIONS[c.category]: False for c in catalogue.COLLECTIBLES}

    def test_as_in_the_original(self):
        """They count when they are picked up, so a milestone needs nothing."""
        self.assertFalse([n for n in self.pool() if names.ITEMS[n].group == names.COLLECTIBLES])
        for collectible in catalogue.COLLECTIBLES:
            self.assertFalse(self.here(collectible.category))
            for check in catalogue.CHECKS:
                if check.collects == collectible.item:
                    self.assertTrue(self.can_reach_location(check.name))
        self.assertEqual(patchfile.make_choices(self.world).collectible_items, [])


class TestCollectiblesWithoutMilestones(GtaSaTestBase):
    options = {"collection_milestone_checks": False}

    def test_nobody_waits_for_them(self):
        for collectible in catalogue.COLLECTIBLES:
            self.assertFalse(self.world.create_item(collectible.item).advancement)
            self.assertEqual(self.pool()[collectible.item], collectible.count)


class TestMoney(GtaSaTestBase):
    def test_as_much_as_the_original_pays(self):
        paid = sum(c.reward for c in self.world.checks)
        pool = sum(names.ITEMS[n].value * count for n, count in self.pool().items() if names.ITEMS[n].group == names.CASH)
        self.assertGreater(pool, paid * 0.8)
        self.assertLessEqual(pool, paid)

    def test_nobody_is_paid_twice(self):
        self.assertEqual(set(self.world.paid_categories),
                         {catalogue.STORY, catalogue.SNAPSHOT, catalogue.HORSESHOE, catalogue.OYSTER, catalogue.STUNT, catalogue.COLLECTION})


class TestMoneyWithoutOysters(GtaSaTestBase):
    options = {"randomize_oysters": False}

    def test_oysters_still_pay(self):
        """What is no check keeps its own money."""
        self.assertNotIn(catalogue.OYSTER, self.world.paid_categories)


class TestMoneyOff(GtaSaTestBase):
    options = {"randomize_money": False}

    def test_no_money(self):
        self.assertEqual(self.world.paid_categories, [])
        self.assertFalse([n for n in self.pool() if names.ITEMS[n].group == names.CASH])


class TestNoRoomForMoney(GtaSaTestBase):
    options = {**EVERY_CHECK_OFF, "collection_milestone_checks": 1, "mission_gates": "in_order", "starting_missions": 1,
               "spare_progressive_missions": 30}

    def test_the_game_pays(self):
        """Money that is no item has to come from the game itself."""
        self.assertFalse([n for n in self.pool() if names.ITEMS[n].group == names.CASH])
        self.assertEqual(self.world.paid_categories, [])


class TestExcludedPlaces(GtaSaTestBase):
    options = {**EVERY_CHECK_OFF, "randomize_gang_tags": 1, "collection_milestone_checks": 1, "mission_gates": "in_order",
               "starting_missions": 1, "spare_progressive_missions": 30, "exclude_locations": ["80 Gang Tags", "90 Gang Tags", "100 Gang Tags"]}

    def test_there_is_junk_for_them(self):
        """Hardly anything but collectibles and gates in the pool, and neither of them may lie at such a place."""
        self.assertGreaterEqual(sum(not i.advancement and not i.useful for i in self.multiworld.itempool), 3)


class TestEachCategory(GtaSaTestBase):
    run_default_tests = False

    def test_one_setting_for_each(self):
        for category, option in CHECK_OPTIONS.items():
            with self.subTest(option):
                self.options = {**EVERY_CHECK_OFF, option: 1, "mission_gates": "off"}
                self.world_setup()
                self.assertEqual({catalogue.CHECK_BY_NAME[n].category for n in self.here()}, {catalogue.STORY, category})


class TestThingsThatOpenLater(GtaSaTestBase):
    """Gang wars start with the marker of Doberman; everything else outside the story is open from the beginning, if so wanted."""
    options = {"story_locks": False, "mission_gates": "by_contact", "starting_missions": 1, "territory_checks": True, "clothing_shop_checks": True,
               "school_gold_checks": True, "girlfriend_checks": True, "side_job_checks": "all"}

    def test_territories(self):
        wars, doberman = self.here(catalogue.TERRITORY), 21
        self.assertEqual({c.name for c in catalogue.CHECKS if c.after and c.category != catalogue.GUN_SHOP}, wars)
        self.assertFalse([n for n in wars if self.can_reach_location(n)])
        for n in (*story.everything_before(doberman), doberman):
            self.collect_by_name(names.CONTACT_ITEMS[story.SLOT[n].contact])
        self.assertFalse([n for n in wars if not self.can_reach_location(n)])

    def test_the_rest_is_open(self):
        closed = {n for n in self.here() if not self.can_reach_location(n)}
        self.assertEqual({catalogue.CHECK_BY_NAME[n].category for n in closed}, {catalogue.STORY, catalogue.STASH, catalogue.TERRITORY, catalogue.GUN_SHOP,
                                                                                 catalogue.COLLECTION})

    def test_goods_come_with_the_story(self):
        """Ammu-Nation puts new things on sale after certain markers."""
        later = [catalogue.CHECK_BY_NAME[n] for n in self.here(catalogue.GUN_SHOP) if catalogue.CHECK_BY_NAME[n].after]
        self.assertEqual(sorted(c.after for c in later), sorted(catalogue.IN_STOCK.values()))
        self.assertFalse([c.name for c in later if self.can_reach_location(c.name)])
        for slot in story.SLOT:
            self.collect_by_name(names.CONTACT_ITEMS[story.SLOT[slot].contact])
        self.assertFalse([c.name for c in later if not self.can_reach_location(c.name)])


class TestStoryLocks(GtaSaTestBase):
    """Side content opens where the original opens it."""
    options = {"mission_gates": "by_contact", "starting_missions": 1, "clothing_shop_checks": True, "gun_shop_checks": True,
               "restaurant_checks": True, "school_gold_checks": True, "girlfriend_checks": True, "side_job_checks": "all"}

    def test_side_content_waits_for_its_marker(self):
        for name, slot in (("Barber:", 12), ("Burger Shot:", 12), ("Ganton Gym", 15), ("Binco:", 16), ("Shooting Range", 21),
                           ("Girlfriend: Denise", 22), ("Girlfriend: Helena", 38), ("Trucking", 43), ("Zip:", 47),
                           ("Bought: Zero's RC Shop", 49), ("Driving School:", 50), ("Boat School:", 50), ("Bike School:", 50),
                           ("Valet Parking", 51), ("Bought: Wang Cars", 63), ("Export List", 69), ("Pilot School:", 78),
                           ("Bought: Verdant Meadows Airstrip", 78), ("Race: ", 78), ("Victim:", 78), ("Quarry", 85), ("Didier Sachs:", 92)):
            with self.subTest(name):
                self.world_setup()
                checks = [c for c in catalogue.CHECKS if c.name.startswith(name)]
                self.assertTrue(checks)
                self.assertEqual({c.story for c in checks}, {slot})
                self.assertFalse(any(self.can_reach_location(c.name) for c in checks))
                for n in (*story.everything_before(slot), slot):
                    self.collect_by_name(names.CONTACT_ITEMS[story.SLOT[n].contact])
                self.assertTrue(all(self.can_reach_location(c.name) for c in checks))

    def test_licences_come_first(self):
        """Wang Cars and the races ask for the driving school as well, Victim and Las Venturas for the pilot school."""
        for slot in (63, 78):
            self.assertIn(50, story.everything_before(slot))
        self.assertEqual({c.story for c in catalogue.CHECKS if c.name.startswith((f"{catalogue.DRIVING}:", f"{catalogue.PILOT}:"))}, {50, 78})

    def test_ammu_nation_asks_twice(self):
        """The shop opens with Doberman, and some goods wait for another marker that may come before it."""
        for c in catalogue.CHECKS:
            if c.category == catalogue.GUN_SHOP:
                self.assertEqual(c.story, 21)
                self.assertFalse(self.can_reach_location(c.name), c.name)

    def test_the_state_is_open(self):
        """Everything that lies around, and what the original only keeps for another part of the state."""
        for c in catalogue.CHECKS:
            if c.category in (catalogue.TAG_CHECK, catalogue.SNAPSHOT, catalogue.HORSESHOE, catalogue.OYSTER, catalogue.STUNT, catalogue.STREET_WEAPON,
                              catalogue.STREET_ITEM) or c.name.startswith(("Taxi", "Paramedic", "Chiliad", "NRG-500", "Girlfriend: Katie",
                                                                           "Bought: Fort Carson", "Bought: El Corona")):
                self.assertTrue(self.can_reach_location(c.name), c.name)


class TestShops(GtaSaTestBase):
    options = {"gun_shop_checks": True, "restaurant_checks": True, "clothing_shop_checks": True}

    def test_goods_are_items(self):
        """Everything that is on sale is an item as well."""
        wanted = Counter(names.GOODS.values())
        self.assertTrue(set(wanted) <= set(names.ITEMS))
        self.assertFalse(wanted - self.pool())

    def test_clothes_are_junk(self):
        clothes = [i for i in self.multiworld.itempool if names.ITEMS[i.name].group == names.CLOTHES]
        self.assertEqual(len(clothes), len(self.here(catalogue.CLOTHES)))
        self.assertEqual({i.classification for i in clothes}, {ItemClassification.filler})


class TestNoShops(GtaSaTestBase):
    options = {"gun_shop_checks": False, "restaurant_checks": False, "clothing_shop_checks": False, "trap_chance": 100, "traps": ["Riot Trap"]}

    def test_nothing(self):
        self.assertFalse(self.here() & set(names.GOODS))
        self.assertFalse(set(self.pool()) & set(names.GOODS.values()))


class TestTraps(GtaSaTestBase):
    options = {"trap_chance": 100, "traps": ["Riot Trap", "Fog Trap"]}

    def test_only_the_chosen_ones(self):
        filler = {i.name for i in self.multiworld.itempool if i.classification == ItemClassification.trap}
        self.assertEqual(filler, {"Riot Trap", "Fog Trap"})
        self.assertFalse([n for n in self.pool() if names.ITEMS[n].weight and n not in names.GOODS.values()])


class TestNoTraps(GtaSaTestBase):
    options = {"trap_chance": 0}

    def test_none(self):
        self.assertFalse([n for n in self.pool() if n in names.TRAP_ITEMS])


class TestPatchFile(GtaSaTestBase):
    options = {"hud_colours": "static", "trails_colours": "weather", "riot_weather": "often", "police_weapons": "anything",
               "widescreen": False, "property_prices": 35}

    def test_choices_reach_the_patcher(self):
        choices = patchfile.make_choices(self.world)
        self.assertEqual((choices.hud_colours, choices.trail_colours, choices.riots, choices.police_weapons, choices.widescreen,
                          choices.property_prices), ("random_on_reload", "random", "often", "anything", False, 35))
        self.assertEqual(choices.order, self.world.mission_order)
        self.assertEqual(Settings.from_json(choices.to_json()), choices)

    def test_every_value_is_known_to_the_patcher(self):
        hints = self.world.options_dataclass.type_hints
        for name in PATCH_CHOICES:
            option = getattr(self.world.options, name)
            before = option.value
            for value in hints[name].name_lookup:
                option.value = value
                Settings.from_json(patchfile.make_choices(self.world).to_json())
            option.value = before

    def test_looks_do_not_change_the_game(self):
        """Everything that is only for the patcher stays out of the slot data, and what the client needs is in it."""
        data = json.loads(json.dumps(self.world.fill_slot_data()))
        self.assertFalse((set(PATCH_CHOICES) | set(PATCH_TOGGLES)) - {"randomize_stash_weapons", *LOGIC_OPTIONS} & set(data))
        self.assertLessEqual(set(LOGIC_OPTIONS), set(data))

    def test_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = patchfile.write_patch(self.world, folder)
            self.assertTrue(path.endswith(".apgtasa"))
            self.assertLess(os.path.getsize(path), 20000)
            with zipfile.ZipFile(path) as z:
                self.assertEqual(set(z.namelist()), {"archipelago.json", patchfile.CHOICES})


class TestTracker(GtaSaTestBase):
    """Universal Tracker makes a world from the slot data alone. Its logic has to be the seed's."""
    options = {"goal": "all_missions", "mission_gates": "by_contact", "starting_missions": 5, "side_job_checks": "all",
               "stunt_checks": False, "randomize_stash_weapons": False}
    run_default_tests = False

    def test_same_logic(self):
        real = self.world
        facts = json.loads(json.dumps(real.interpret_slot_data(real.fill_slot_data())))
        self.multiworld = MultiWorld(1)
        self.multiworld.game[1], self.multiworld.player_name = real.game, {1: "Tester"}
        self.multiworld.set_seed(99)
        self.multiworld.re_gen_passthrough = {real.game: facts}
        hints = type(real).options_dataclass.type_hints
        self.multiworld.set_options(Namespace(**{k: {1: o.from_any(o.default)} for k, o in hints.items()}))
        self.multiworld.state = CollectionState(self.multiworld)
        for step in ("generate_early", "create_regions", "create_items", "set_rules"):
            call_all(self.multiworld, step)
        other = self.multiworld.worlds[1]
        self.assertEqual(other.mission_order, real.mission_order)
        self.assertEqual({spot.name for spot in self.multiworld.get_locations()},
                         {spot.name for spot in real.multiworld.get_locations()})
        self.assertEqual([i.name for i in self.multiworld.precollected_items[1]],
                         [i.name for i in real.multiworld.precollected_items[1]])
        for name in LOGIC_OPTIONS:
            self.assertEqual(getattr(other.options, name).value, getattr(real.options, name).value, name)


class TestGuides(GtaSaTestBase):
    run_default_tests = False

    def test_page_is_complete(self):
        """The game page has to name every setting. The list of all checks is made by tools/list_checks.py."""
        page = os.path.join(os.path.dirname(os.path.dirname(__file__)), "docs", f"en_{names.GAME}.md")
        with open(page, encoding="utf8") as f:
            text = f.read()
        for option in self.world.options_dataclass.type_hints.values():
            if option.__module__ == Goal.__module__:
                self.assertIn(option.display_name, text)
        for item in (*names.TRAP_ITEMS, names.PROGRESSIVE):
            self.assertIn(item, text)
