# Grand Theft Auto: San Andreas PS2 Setup Guide

## What you need

- [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases/latest) 0.6.8
- The world file, `gtasa_ps2.apworld`
- [PCSX2](https://pcsx2.net) 2.x, already set up and able to run games
- Your own ISO of the USA version of Grand Theft Auto: San Andreas for PlayStation 2, SLUS-20946, version 1.03.
  Other versions and regions do not work
- About 5 GB of free disk space for each seed

Nothing here needs administrator rights. Do not start Archipelago or PCSX2 as administrator.

No game files are shared. The world only changes a copy of your own ISO, and your original is never touched.

## Set up once

Double-click `gtasa_ps2.apworld` to install it, then restart the Archipelago Launcher.

The client talks to the game through PINE, a function of PCSX2. Once the client knows where your PCSX2 is, it turns
PINE on for the ISO it makes, and only for that one. Your other games keep their settings.

## Make a seed

1. In the Launcher choose Generate Template Options and open `Grand Theft Auto San Andreas PS2.yaml` from the Players/Templates
   folder, or make your options with the Options Creator.
2. Set your name and options and give the file to whoever hosts the game.
3. The host generates the game and sends you your `.apgtasa` file. It is inside the zip that Archipelago made.

## Play

1. Double-click your `.apgtasa` file. If Windows asks for a program, choose `ArchipelagoLauncher.exe`. You can also use
   Open Patch in the Launcher.
2. The first time, choose your Grand Theft Auto: San Andreas ISO. It must be unchanged, so not one made for an earlier seed.
3. Type `/pcsx2` in the client and choose your PCSX2 program (`pcsx2-qt.exe` on Windows). This is needed only once.
   Without it you open the ISO in PCSX2 yourself, and turn on PINE yourself as described at the end of this page.
4. Wait while the game is made. This happens once for each seed. The new ISO and a small `.iso.json` file are saved
   beside your `.apgtasa` file. PCSX2 then starts with it.
5. Enter the server address in the GTA San Andreas PS2 Client if it is not filled in, and connect.
6. The game shows its intro. Ride home on the bicycle: the marker at the house starts your first random mission.

Keep the client open while you play. If it was closed, open it again: the game remembers what you did, and the client
sends everything the server does not know yet. Items you receive are shown by the game itself.

When you are done with a seed you can delete its ISO. The client makes it again from the `.apgtasa` file.

## Commands in the client

| Command | What it does |
|---|---|
| `/missions` | Shows which story markers you can start now, and which item the others wait for |
| `/pine` | Shows whether the client reaches PCSX2 and which game it sees. A number changes the PINE slot |
| `/patch` | Makes the ISO for your seed again |
| `/pcsx2` | Asks for your PCSX2 program |

## Saves

- Every seed has files of its own on the memory card, apart from your normal saves.
- After every passed mission the game saves in file 8 by itself, if you left the autosave on. Use files 1 to 7 in your
  safe houses as usual.
- A save of another seed is not loaded: a new game starts instead.
- If you go on from an older save, everything you already sent stays sent, and the items you received come back.
- A save only fits the disc it was started with. If you update the world while you play a seed, the disc you have stays as it is,
  and after a small update you can go on. After a big one, such as from 0.2 to 0.3, the client says that another version made the
  disc. To go on with it, install that version again. Or type `/patch` for a new disc and start a new game on it: what you sent
  stays sent and your items come back, but the missions have to be passed again.

## If something goes wrong

- **The client does not find the game:** start the ISO made for your seed, not the original. If that does not
  help, turn PINE on yourself: in PCSX2 turn on Tools > Show Advanced Settings, open Settings > Advanced, turn on
  Enable under PINE Settings, leave Slot at 28011 and restart PCSX2. Only one program can use PINE at a time, so close
  other PCSX2 tools and trackers. Type `/pine` in the client to see what it finds.
- **The ISO is not accepted:** it must be an unchanged .iso of the USA version. Compressed files such as .chd or
  .cso have to be converted to .iso first. Type `/patch` in the client to choose again.
- **The client says that your .apgtasa file has the wrong world version:** the seed was made with another version of this
  world. Install that `gtasa_ps2.apworld`. Everybody who plays GTA San Andreas PS2 in the seed needs the same version.
- **There is no marker on the radar:** the next one is locked. Type `/missions` to see which item it needs, and do other
  checks meanwhile.
- **The picture is stretched or has black bars:** the client tells PCSX2 to show this image in 16:9. If you opened it
  yourself, set the aspect ratio in PCSX2 to 16:9, or turn the widescreen patch off when you make the seed.
- **PCSX2 patches:** turn off other people's patches for this game, above all widescreen ones. They change the same places.

## Two San Andreas players on one computer

Each player needs a PCSX2 of their own, for example a portable copy, and a PINE slot of their own. Start the second
client from a command line with both:

```
ArchipelagoLauncher.exe "GTA San Andreas PS2 Client" -- --pine-slot 28012 --pcsx2 "C:/PCSX2-second/pcsx2-qt.exe" "C:/seeds/second.apgtasa"
```
