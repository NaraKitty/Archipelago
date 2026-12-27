# Grand Theft Auto: Liberty City Stories (PlayStation 2) for Archipelago

An [Archipelago](https://archipelago.gg) world for the USA version of Grand Theft Auto: Liberty City Stories on PS2 (SLUS-21423), in the
style of the Rainbomizers: random missions at the normal markers, random vehicles, characters, weapons and colours, and up to
504 checks. It needs Archipelago 0.6.8, PCSX2 2.x and your own ISO. There are no game files in here.

**Just want to play?** You need one file, `dist/gtalcs_ps2.apworld`. Follow the [setup guide](../worlds/gtalcs_ps2/docs/setup_en.md).
What gets randomized is explained in the [game page](<../worlds/gtalcs_ps2/docs/en_Grand Theft Auto Liberty City Stories PS2.md>), and every check is
in the [check list](docs/checks.md).

## What is where

| Folder | What it holds |
|---|---|
| `dist` | The world file to install and a template with every option |
| `../worlds/gtalcs_ps2` | The source of the world: items, checks and logic, the client, and the patcher |
| `runtime` | The small C program that runs inside the game: checks, items, messages, colours, saves, riots |
| `tools` | Programs for working on the world. Each explains itself in its first lines |
| `tests` | Tests for the client and the logic. The tests for the world are in `worlds/gtalcs_ps2/test` |
| `docs` | [All checks and items](docs/checks.md) and [how it works](docs/how-it-works.md), and what differs from GTA III |

## Working on it

This branch is Archipelago 0.6.8 with the world in its `worlds` folder. In its main folder:

| To do | Command |
|---|---|
| Test the world | `python -m unittest discover -s worlds/gtalcs_ps2/test -t .` |
| Try thousands of random seeds | `python gtalcs-ap/tools/stress_generate.py 1 60` |
| Build the files of many random seeds from your ISO | `python gtalcs-ap/tools/stress_build.py <image> 1 60` |
| Host Liberty City Stories and a second game and exchange items | `python gtalcs-ap/tools/two_game_test.py <work folder>` |
| Build the world file | `python Launcher.py "Build APWorlds" -- "Grand Theft Auto Liberty City Stories PS2"` |

After a change in `runtime`, run `python gtalcs-ap/tools/build_addon.py` (it needs `pip install ziglang`) and build again.
After a change in the checks, run `python gtalcs-ap/tools/list_checks.py`.

This is a fan project. It has no connection with Rockstar Games or Take-Two Interactive.
It was written from scratch. The [Rainbomizers](https://github.com/Parik27) and other Archipelago worlds were studied for
their ideas, and none of their code is in here.

The Archipelago logo, after which the model on the pickups is made, is by Krista Corkos and Christopher Wilson, under
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
