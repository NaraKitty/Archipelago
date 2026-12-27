from functools import cached_property
from typing import Any, ClassVar, Dict, List, TextIO

from BaseClasses import CollectionState, Item, ItemClassification, Location, Region, Tutorial
from worlds.AutoWorld import WebWorld, World

from . import catalogue, names, patchfile, story
from .options import GtaVcOptions, option_groups
from .settings import GtaVcSettings

# what decides which checks there are and what they need; Universal Tracker makes the world again from these
LOGIC_OPTIONS = ("goal", "mission_gates", "starting_missions", "spare_progressive_missions", "randomize_hideout_rewards",
                 "side_mission_checks", "property_checks", "randomize_hidden_packages", "package_milestone_checks",
                 "rampage_checks", "stunt_checks", "robbery_checks", "import_checks", "side_job_checks", "randomize_job_rewards",
                 "street_weapon_checks", "street_pickup_checks", "gun_shop_checks", "tool_shop_checks", "clothing_shop_checks")
CHECK_OPTIONS = {
    catalogue.SIDE_MISSION: "side_mission_checks", catalogue.PROPERTY: "property_checks",
    catalogue.PACKAGE: "randomize_hidden_packages", catalogue.PACKAGE_REWARD: "package_milestone_checks",
    catalogue.RAMPAGE: "rampage_checks", catalogue.STUNT: "stunt_checks", catalogue.ROBBERY: "robbery_checks",
    catalogue.IMPORT: "import_checks", catalogue.SIDE_JOB: "side_job_checks",
    catalogue.STREET_WEAPON: "street_weapon_checks", catalogue.STREET_ITEM: "street_pickup_checks",
    catalogue.HIDEOUT: "randomize_hideout_rewards", catalogue.GUN_SHOP: "gun_shop_checks",
    catalogue.TOOL_SHOP: "tool_shop_checks", catalogue.OUTFIT: "clothing_shop_checks",
}
VICTORY, PASSED = "Victory", "Mission Passed"
ROOM = 25   # with more open places than this Archipelago has no trouble to place the items of the contacts


class GtaVcItem(Item):
    game = names.GAME


class GtaVcLocation(Location):
    game = names.GAME


class GtaVcWeb(WebWorld):
    theme = "partyTime"
    option_groups = option_groups
    tutorials = [Tutorial("Multiworld Setup Guide", "How to set up Grand Theft Auto: Vice City for PlayStation 2.", "English",
                          "setup_en.md", "setup/en", [])]


class GtaVcWorld(World):
    """Grand Theft Auto: Vice City for PlayStation 2. Every mission marker of Vice City starts a random mission, and hidden
    packages, rampages, stunts, pickups, properties and side jobs all send something to somebody."""
    game = names.GAME
    web = GtaVcWeb()
    options_dataclass = GtaVcOptions
    options: GtaVcOptions
    settings_key = "gtavc_ps2_options"   # its name in host.yaml
    settings: ClassVar[GtaVcSettings]
    item_name_to_id = names.ITEM_IDS
    location_name_to_id = names.LOCATION_IDS
    item_name_groups = {
        **{group: {n for n, d in names.ITEMS.items() if d.group == group} for group in {d.group for d in names.ITEMS.values()}},
        "Contact Missions": set(names.CONTACT_ITEMS.values()),
    }
    location_name_groups = {
        **{names.GROUP_NAMES[c]: {x.name for x in catalogue.CHECKS if x.category == c} for c in catalogue.CATEGORIES},
        **{name: {x.name for x in catalogue.CHECKS if x.island == i} for i, name in story.ISLANDS.items()},
        "Long Side Jobs": {x.name for x in catalogue.CHECKS if names.is_long_job(x)},
    }
    ut_can_gen_without_yaml = True
    origin_region_name = "Vice City"     # with the whole map open, everything outside the story can be reached at once
    mission_order: Dict[int, int]           # marker -> the mission that is played there
    money_fits = True                       # False: there is no place left for a money item, so everything pays as always

    @staticmethod
    def interpret_slot_data(slot_data: Dict[str, Any]) -> Dict[str, Any]:
        return slot_data

    # ------------------------------------------------------------ choices
    def generate_early(self) -> None:
        tracked = getattr(self.multiworld, "re_gen_passthrough", {}).get(self.game)
        if tracked:
            for name in LOGIC_OPTIONS:
                getattr(self.options, name).value = tracked[name]
            self.mission_order = {int(marker): mission for marker, mission in tracked["mission_order"].items()}
        else:
            self.mission_order = self.roll_missions()
        if self.options.mission_gates == self.options.mission_gates.option_by_contact:
            for number in story.STORY_ORDER[1:self.options.starting_missions.value]:
                self.multiworld.push_precollected(self.create_item(names.CONTACT_ITEMS[story.SLOT[number].contact]))

    def roll_missions(self) -> Dict[int, int]:
        markers = sorted(story.SLOT)
        missions = list(markers)
        if self.options.randomize_missions:
            if self.options.keep_last_mission:
                missions.remove(names.FINALE)
            self.random.shuffle(missions)
            if self.options.keep_last_mission:
                missions.insert(markers.index(names.FINALE), names.FINALE)
        return dict(zip(markers, missions))

    @property
    def free_slots(self) -> int:
        """Markers the game itself leaves open. With gates by contact only the first one: the others open with items that
        everybody starts with."""
        in_order = self.options.mission_gates == self.options.mission_gates.option_in_order
        return self.options.starting_missions.value if in_order else 1

    def has_check(self, check: catalogue.Check) -> bool:
        if check.category == catalogue.STORY:
            # passing the last marker finishes the game, unless everything else has to be passed as well
            return check.number != names.FINALE or self.options.goal == self.options.goal.option_all_missions
        chosen = getattr(self.options, CHECK_OPTIONS[check.category])
        if check.category == catalogue.SIDE_JOB:
            return bool(chosen) and (chosen == chosen.option_all or not names.is_long_job(check)
                                     or bool(self.options.randomize_job_rewards) and check.name in names.UPGRADE_CHECKS)
        return bool(chosen)

    @cached_property
    def checks(self) -> List[catalogue.Check]:
        return [c for c in catalogue.CHECKS if self.has_check(c)]

    @cached_property
    def collectibles(self) -> List[catalogue.Collectible]:
        """What is an item in this game: only the received ones count, no matter how many places the player has been to."""
        return [c for c in catalogue.COLLECTIBLES if getattr(self.options, CHECK_OPTIONS[c.category])]

    @property
    def shop_checks(self) -> List[str]:
        """The shops whose goods are checks. There the first purchase of each thing only sends the check."""
        return [c for c in (catalogue.GUN_SHOP, catalogue.TOOL_SHOP) if getattr(self.options, CHECK_OPTIONS[c])]

    @property
    def pickup_checks(self) -> List[str]:
        """The checks that lie around: each of them looks like the Archipelago logo until it was found."""
        return sorted({c.category for c in self.checks if c.places})

    @property
    def paid_categories(self) -> List[str]:
        """Categories whose money is in the item pool."""
        if not self.options.randomize_money or not self.money_fits:
            return []
        return [c for c in catalogue.CATEGORIES if any(x.category == c and x.reward for x in self.checks)]

    @cached_property
    def seed_key(self) -> str:
        """Only to be asked for when all items are placed."""
        return patchfile.make_seed_key(self)

    # ------------------------------------------------------------ the city
    def create_regions(self) -> None:
        player, gates = self.player, self.options.mission_gates.value
        city = Region(self.origin_region_name, player, self.multiworld)
        self.multiworld.regions.append(city)
        for check in self.checks:
            if check.category != catalogue.STORY:
                spot = GtaVcLocation(player, check.name, self.location_name_to_id[check.name], city)
                rule = self.check_rule(gates, check)
                if rule:
                    spot.access_rule = rule
                city.locations.append(spot)
        here = {check.number for check in self.checks if check.category == catalogue.STORY}
        for number in story.STORY_ORDER:
            name = catalogue.story_check(number)
            marker = Region(name, player, self.multiworld)
            self.multiworld.regions.append(marker)
            city.connect(marker, f"Start {name}", self.marker_rule(gates, number))
            if number in here:
                marker.locations.append(GtaVcLocation(player, name, self.location_name_to_id[name], marker))
            event = GtaVcLocation(player, f"{name} Passed", None, marker)
            event.place_locked_item(GtaVcItem(VICTORY if number == names.FINALE else PASSED, ItemClassification.progression,
                                             None, player))
            marker.locations.append(event)

    def marker_rule(self, gates: int, number: int):
        """The same function that writes the conditions into the game's script says what the logic asks for."""
        player = self.player
        found = [{names.PROGRESSIVE if kind == "story" else names.CONTACT_ITEMS[kind]: count for kind, count in way.items()}
                 for way in story.gate_needs(gates, number, self.free_slots)]
        if not all(found):
            return None
        if len(found) == 1:
            return lambda state, needs=found[0]: state.has_all_counts(needs, player)
        return lambda state: any(state.has_all_counts(needs, player) for needs in found)

    def check_rule(self, gates: int, check: catalogue.Check):
        """A check outside the story can wait for an item, or for a marker whose mission has to be passed first: things on
        sale and places that open. A mission that can be started can also be passed, and money can always be earned."""
        if check.collects in [c.item for c in self.collectibles]:
            return lambda state: state.has(check.collects, self.player, check.amount)
        if check.needs_item:
            return lambda state: state.has(check.needs_item, self.player)
        after = check.after or (story.PROPERTY[check.owned].needs if check.owned else 0)
        return self.marker_rule(gates, after) if after else None

    def set_rules(self) -> None:
        player, others = self.player, len(story.SLOTS) - 1
        if self.options.goal == self.options.goal.option_all_missions:
            def done(state: CollectionState) -> bool:
                return state.has(VICTORY, player) and state.has(PASSED, player, others)
        else:
            def done(state: CollectionState) -> bool:
                return state.has(VICTORY, player)
        self.multiworld.completion_condition[player] = done

    # ------------------------------------------------------------ the items
    def create_item(self, name: str) -> GtaVcItem:
        data, kind = names.ITEMS[name], ItemClassification.filler
        if data.group == names.GATES:
            kind = ItemClassification.progression
        elif name in names.FREE_CARS:
            kind = ItemClassification.useful
        elif data.group == names.REWARDS:       # each one opens a single check
            kind = ItemClassification.progression_deprioritized_skip_balancing
        elif data.group == names.COLLECTIBLES:
            if any(c.collects == name for c in self.checks):    # enough of them open a check
                kind = ItemClassification.progression_deprioritized_skip_balancing
            elif not self.options.randomize_hideout_rewards:    # or bring a weapon to the hideouts
                kind = ItemClassification.useful
        elif data.group == names.TRAPS:
            kind = ItemClassification.trap
        elif data.group == names.CASH and data.value >= 100000:
            kind = ItemClassification.useful
        return GtaVcItem(name, kind, self.item_name_to_id[name], self.player)

    def gate_items(self) -> List[str]:
        gates = self.options.mission_gates
        if gates == gates.option_in_order:
            return [names.PROGRESSIVE] * (len(story.STORY_ORDER) - self.free_slots)
        if gates == gates.option_by_contact:
            needed = [names.CONTACT_ITEMS[s.contact] for s in story.SLOTS if s.number != story.FIRST]
            for item in self.multiworld.precollected_items[self.player]:
                if item.name in needed:
                    needed.remove(item.name)
            return needed
        return []

    def create_items(self) -> None:
        pool = self.gate_items()
        if self.options.randomize_hideout_rewards:
            pool += names.HIDEOUT_ITEMS
        for collectible in self.collectibles:
            pool += [collectible.item] * collectible.count
        spots = self.multiworld.get_unfilled_locations(self.player)
        junk = sum(s.name in self.options.exclude_locations.value for s in spots)       # nothing else may lie there
        for name in names.FREE_CARS[:max(len(pool) - len(spots), 0)]:   # no check comes with them: the smallest games have no room for them
            pool.remove(name)
            self.multiworld.push_precollected(self.create_item(name))
        free = max(0, len(spots) - len(pool) - junk)
        if self.options.mission_gates == self.options.mission_gates.option_in_order:
            spare = min(self.options.spare_progressive_missions.value, free)
            pool += [names.PROGRESSIVE] * spare
            free -= spare
        if self.options.randomize_job_rewards:
            upgrades = list(names.UPGRADE_ITEMS) if free >= len(names.UPGRADE_ITEMS) else self.random.sample(names.UPGRADE_ITEMS, free)
            pool += upgrades
            free -= len(upgrades)
        goods = self.goods(free)
        pool += goods
        free -= len(goods)
        money = self.money_items(free * 2 // 3)
        pool += money
        pool += [self.get_filler_item_name() for _ in range(len(spots) - len(pool))]
        self.multiworld.itempool += [self.create_item(name) for name in pool]

    def goods(self, room: int) -> List[str]:
        """What is on sale in the shops that have checks: everything is somewhere in the multiworld as well."""
        found = [names.GOODS[c.name] for c in self.checks if c.name in names.GOODS]
        return found if len(found) <= room else self.random.sample(found, room)

    def pre_fill(self) -> None:
        """With gates by contact and hardly any check outside the story, almost every place has to hold the one item that
        leads on, and Archipelago's own way of placing items gives up. Then they are placed here one after the other, in
        the order in which the player will find them."""
        if self.options.mission_gates != self.options.mission_gates.option_by_contact:
            return
        placed: List[Item] = []
        self.place_gates(placed)
        gone = {id(item) for item in placed}
        self.multiworld.itempool[:] = [i for i in self.multiworld.itempool if id(i) not in gone]

    def place_gates(self, placed: List[Item]) -> None:
        state = CollectionState(self.multiworld)
        state.sweep_for_advancements()
        spots = self.multiworld.get_unfilled_locations()
        if sum(s.can_reach(state) for s in spots) > ROOM:
            return
        mine = [s for s in spots if s.player == self.player and s.name not in self.options.exclude_locations.value]
        here = {c.number for c in self.checks if c.category == catalogue.STORY}     # the finale may have no check
        gates = [i for i in self.multiworld.itempool if i.player == self.player and names.ITEMS[i.name].group == names.GATES
                 and i.name not in self.options.non_local_items]
        needs = {n: [{names.CONTACT_ITEMS[kind]: count for kind, count in way.items()}
                     for way in story.gate_needs(story.GATE_CONTACT, n)] for n in story.SLOT if n in here}
        while gates:
            open_now = [s for s in mine if s.can_reach(state)]
            if not open_now:
                return
            closed = [need for ways in needs.values() if not any(state.has_all_counts(need, self.player) for need in ways)
                      for need in ways]
            leads_on = {name for name in {i.name for i in gates} for need in closed if name in need
                        and all(state.has(n, self.player, count - (n == name)) for n, count in need.items())}
            choice = gates
            if leads_on and (len(open_now) == 1 or self.random.random() < 0.5):
                choice = [i for i in gates if i.name in leads_on]
            item, spot = self.random.choice(choice), self.random.choice(open_now)
            spot.place_locked_item(item)
            gates = [i for i in gates if i is not item]
            mine.remove(spot)
            placed.append(item)
            state.sweep_for_advancements()     # takes the item from there

    def money_items(self, room: int) -> List[str]:
        """What the checks of this game would have paid. If there is less room than payments, small ones are put
        together."""
        paid = self.paid_categories
        sums = sorted(c.reward for c in self.checks if c.reward and c.category in paid)
        if not room:
            self.money_fits = False
            return []
        while len(sums) > room:
            sums = sorted(sums[2:] + [sums[0] + sums[1]])
        return [names.cash(max((a for a in names.AMOUNTS if a <= amount), default=names.AMOUNTS[0])) for amount in sums]

    def get_filler_item_name(self) -> str:
        traps = sorted(self.options.traps.value)
        if traps and self.random.randrange(100) < self.options.trap_chance.value:
            return self.random.choice(traps)
        return self.random.choices(names.FILLERS, [names.ITEMS[n].weight for n in names.FILLERS])[0]

    # ------------------------------------------------------------ what comes out
    def generate_output(self, output_directory: str) -> None:
        patchfile.write_patch(self, output_directory)

    def fill_slot_data(self) -> Dict[str, Any]:
        return {
            "world_version": self.world_version.as_simple_string(),
            "seed_key": self.seed_key,
            "mission_order": {str(marker): mission for marker, mission in self.mission_order.items()},
            **self.options.as_dict(*LOGIC_OPTIONS, "death_link", "randomize_missions"),
        }

    def write_spoiler(self, spoiler_handle: TextIO) -> None:
        if not self.options.randomize_missions:
            return
        spoiler_handle.write(f"\n\nMissions of {self.player_name}:\n\n")
        for number in story.STORY_ORDER:
            played = story.SLOT[self.mission_order[number]].name
            spoiler_handle.write(f"{catalogue.story_check(number)}: {played}\n")

    def extend_hint_information(self, hint_data: Dict[int, Dict[int, str]]) -> None:
        """A hint for a story check also says which mission is played there."""
        if self.options.randomize_missions:
            hint_data[self.player] = {
                self.location_name_to_id[c.name]: f"plays {story.SLOT[self.mission_order[c.number]].name}"
                for c in self.checks if c.category == catalogue.STORY}
