# Aquatic Tower Defense

A maze-building tower defense game set on the seabed, written in C++ on Unreal Engine 5.9 (built with AI assistance). Wall off a path and line it with sea-creature towers to stop creatures reaching your reef. Survive 100 waves, then keep going in Endless mode.

![Gameplay](docs/screenshots/gameplay.jpg)

## Features

- 11 sea-creature towers that level up, learn skills, hold items and evolve into stronger forms
- 10 kinds of creatures, plus bosses such as the Kraken and the Megalodon
- 8 maps, some with two entrances, two reefs, currents or warm vents
- Item drops in four rarities, plus unique legendaries
- Boons, mutators and Abyss difficulty tiers to change each run
- 100 waves, then Endless mode

## Screenshots

| | |
|---|---|
| ![Main menu](docs/screenshots/main-menu.jpg) | ![New game](docs/screenshots/new-game.jpg) |
| ![Items](docs/screenshots/tower-items.jpg) | ![Skills](docs/screenshots/tower-skills.jpg) |
| ![Ranges](docs/screenshots/ranges.jpg) | ![Boon](docs/screenshots/boon.jpg) |
| ![Endless](docs/screenshots/endless-abyss.jpg) | ![Controls](docs/screenshots/controls.jpg) |
| ![Bosses](docs/screenshots/bosses.jpg) | ![Evolved towers](docs/screenshots/tower-forms.jpg) |

## Towers

| Key | Tower | Cost | Role |
|---|---|---|---|
| 1 | Coral Wall | 4 | Blocks a tile to shape the maze |
| 2 | Archerfish | 22 | Long-range water jet, hits swimmers |
| 3 | Jellyfish | 28 | Area pulse that slows |
| 4 | Puffer Mortar | 40 | Splash, crawlers only |
| 5 | Electric Eel | 65 | Chain lightning that ignores armor |
| 6 | Mantis Shrimp | 30 | Short-range heavy punch that stuns |
| 7 | Octopus | 15 | Very fast, light damage |
| 8 | Lionfish | 20 | Poison |
| 9 | Thresher Shark | 30 | Bleed |
| 0 | Humpback | 30 | Aura: faster attacks for nearby towers |
| - | Acid Vent | 40 | Aura: lowers creature armor |

## Controls

| Action | Key |
|---|---|
| Build / select, cancel | Left click, right click |
| Build tower | 1-9, 0, - |
| Send next wave | Space |
| Show ranges (hold) | Alt |
| Items, skills, storage | Q, E, I |
| Pause | P / Esc |
| Pan, zoom | WASD / screen edge, mouse wheel |

You can rebind keys in Settings > Controls.

## Building

Requires Windows, **Unreal Engine 5.9** and Visual Studio 2026 with C++ game development.

1. Open `AquaticTowerDefense.uproject` (or generate the project files and build **Development Editor / Win64**).
2. Press Play.

Command-line build:

```powershell
& "C:\Program Files\Epic Games\UE_5.9\Engine\Build\BatchFiles\Build.bat" AquaticTowerDefenseEditor Win64 Development -Project="$PWD\AquaticTowerDefense.uproject" -WaitMutex
```

Tests:

```powershell
& "C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\AquaticTowerDefense.uproject" -ExecCmds="Automation RunTests ATD; Quit" -nullrhi -unattended
```

## Project structure

```
Config/                      Engine, game and input settings
Content/ATDModels/           Model data and icon pictures
Content/AquaticTowerDefense/ Level, materials, audio
Source/AquaticTowerDefense/TowerDefense/
  TDGameMode, TDGrid         Run flow, board and pathfinding
  TDTower, TDEnemy           Towers and creatures
  TDItems, TDRun             Items, skills, boons, mutators, Abyss tiers
  TDHUD*, TDIcons*           Canvas HUD and icons
  TDModel*, TDAudio          Mesh building and sound
  TDDevTools, Tests/         Dev commands and automation tests
Tools/                       Sound and model tools
Scripts/                     Editor script for the model materials
docs/screenshots/            README images
```
