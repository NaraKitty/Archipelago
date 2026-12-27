"""Generate one seed with Grand Theft Auto: Liberty City Stories and a second game, host it locally and prove items travel both ways.

Usage, from an Archipelago source folder: python <this file> <work folder> [second game] [port]
Both players are simulated, so this tests the world and the server, not the emulator client.
"""
import asyncio
import glob
import json
import os
import subprocess
import sys
import zipfile

import websockets

work = os.path.abspath(sys.argv[1])
second = sys.argv[2] if len(sys.argv) > 2 else "APQuest"
port = int(sys.argv[3]) if len(sys.argv) > 3 else 38991
env = dict(os.environ, SKIP_REQUIREMENTS_UPDATE="1")
GAME = "Grand Theft Auto Liberty City Stories PS2"
SLOTS = {"Toni": GAME, "OtherTester": second}


def generate():
    players, out = os.path.join(work, "players"), os.path.join(work, "output")
    os.makedirs(players, exist_ok=True)
    os.makedirs(out, exist_ok=True)
    for old in glob.glob(os.path.join(out, "AP_*")):
        os.remove(old)
    for name, game in SLOTS.items():
        options = {"mission_gates": "in_order", "side_job_checks": "all"} if game == GAME else {}
        with open(os.path.join(players, name + ".yaml"), "w", encoding="utf8") as f:
            json.dump({"name": name, "game": game, game: options}, f)  # JSON is valid YAML
    r = subprocess.run([sys.executable, "-B", "Generate.py", "--player_files_path", players, "--outputpath", out],
                       env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=90)
    files = glob.glob(os.path.join(out, "AP_*.zip"))
    if r.returncode or not files:
        raise SystemExit("generation failed:\n" + (r.stdout + r.stderr)[-2500:])
    return files[0]


def read_choices(seed_file):
    """The choices in the .apgtalcs file, which the server's slot data has to agree with."""
    with zipfile.ZipFile(seed_file) as z:
        patches = [n for n in z.namelist() if n.endswith(".apgtalcs")]
        if len(patches) != 1:
            raise SystemExit(f"expected one .apgtalcs file, found {patches}")
        with z.open(patches[0]) as f, zipfile.ZipFile(f) as patch:
            return json.loads(patch.read("choices-1.json"))


class Player:
    def __init__(self, name):
        self.name, self.game, self.items, self.missing, self.error = name, SLOTS[name], [], [], None
        self.info = None

    async def connect(self):
        for _ in range(60):
            try:
                self.ws = await websockets.connect(f"ws://127.0.0.1:{port}", max_size=None, ping_interval=None)
                break
            except OSError:
                await asyncio.sleep(0.5)
        else:
            raise SystemExit("server did not start")
        self.ready, self.scouted = asyncio.Event(), asyncio.Event()
        self.task = asyncio.create_task(self.listen())
        await self.send(cmd="Connect", password=None, game=self.game, name=self.name, uuid=self.name, tags=[],
                        version={"major": 0, "minor": 6, "build": 8, "class": "Version"}, items_handling=7, slot_data=True)
        await asyncio.wait_for(self.ready.wait(), 20)
        if self.error:
            raise SystemExit(f"{self.name} refused: {self.error}")
        await self.send(cmd="LocationScouts", locations=self.missing, create_as_hint=0)
        await asyncio.wait_for(self.scouted.wait(), 20)

    async def send(self, **packet):
        await self.ws.send(json.dumps([packet]))

    async def listen(self):
        async for message in self.ws:
            for p in json.loads(message):
                if p["cmd"] == "Connected":
                    self.slot, self.slot_data = p["slot"], p.get("slot_data", {})
                    self.missing = p["missing_locations"] + p["checked_locations"]
                    self.ready.set()
                elif p["cmd"] == "ConnectionRefused":
                    self.error = p.get("errors")
                    self.ready.set()
                elif p["cmd"] == "LocationInfo":
                    self.info = p["locations"]
                    self.scouted.set()
                elif p["cmd"] == "ReceivedItems":
                    self.items += p["items"]


async def play(choices):
    a, b = Player("Toni"), Player("OtherTester")
    await a.connect()
    await b.connect()
    print(f"{a.game}: {len(a.missing)} checks, mission order starts with {list(a.slot_data['mission_order'].values())[:3]}")
    print(f"{b.game}: {len(b.missing)} checks")
    order = {int(marker): mission for marker, mission in a.slot_data["mission_order"].items()}
    if a.slot_data["seed_key"] != choices["seed"] or order != {int(m): n for m, n in choices["order"].items()}:
        raise SystemExit("slot data and .apgtalcs file disagree")
    print("slot data and .apgtalcs file agree, seed", choices["seed"])
    for sender, receiver in ((a, b), (b, a)):
        want = sorted((i["item"], i["location"]) for i in sender.info if i["player"] == receiver.slot)
        await sender.send(cmd="LocationChecks", locations=sender.missing)
        got = []
        for _ in range(40):
            got = sorted((i["item"], i["location"]) for i in receiver.items if i["player"] == sender.slot)
            if len(got) >= len(want):
                break
            await asyncio.sleep(0.25)
        print(f"{sender.game} -> {receiver.game}: expected {len(want)} items, received {len(got)}, match={got == want}")
        if not want or got != want:
            raise SystemExit("FAILED")
    for p in (a, b):
        p.task.cancel()
        await p.ws.close()


seed = generate()
print("generated", os.path.basename(seed), "with", " + ".join(SLOTS.values()))
server = subprocess.Popen([sys.executable, "-B", "MultiServer.py", seed, "--host", "127.0.0.1", "--port", str(port), "--disable_save"],
                          env=env, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    asyncio.run(asyncio.wait_for(play(read_choices(seed)), 60))
    print("PASSED")
finally:
    server.kill()
    server.wait()
