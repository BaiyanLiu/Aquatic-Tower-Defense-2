# Realistic models

Sculpts the 77 animal models (towers, their forms, creatures and bosses) in `Content/ATDModels`. Run everything from this folder.

- `python -B rig.py <out folder> <Model> ...` writes `<Model>.atdm` (three zoom levels, split into moving parts) and `<Model>.json` (where the parts turn). Each animal has its own script; `forms.py` holds the tower forms' colours and extras.
- `python -B pivots.py <out folder> <file>` writes the joints. Copy it over `Source/AquaticTowerDefense/TowerDefense/TDModelPivots.inl` when a joint moved, then rebuild.
- After making `EelCapacitor` again, run `python -B ../atdm_tweaks/capacitor_rods.py <out folder>/EelCapacitor.atdm`: it keeps the lightning rods still and gives their arcs the joints the game moves. After making any eel tower, run `python -B ../atdm_tweaks/eel_lights.py <folder>` over all seven: it sets how bright their lights are.
- `python -B icons.py <out folder> <icon folder>` makes `Icons.bin`, every icon in the game (copy it to `Content/ATDModels`), `Application.ico`, the program's icon (copy it to `Build/Windows`), and `Splash.bmp`, the start-up picture (copy it to `Content/Splash`). The logo is in `logo.py`, and the water and lettering around it on the start-up picture are in `splashscreen.py`. `iconkit.py` is the studio and its props; the scenes are in `icons_skills.py`, `icons_items.py` and `icons_boons.py`.
- `python -B iconparts.py <icon folder>` lists the icons with parts that do not touch, to check none came loose by accident.
- `python -B pose.py <out folder> <picture> 0 <Model> ...` draws models at rest and in both extreme poses.

Needs Python with numpy, scipy, Pillow and scikit-image, and `decim.exe` (built from `decim.cpp`: `cl /O2 /EHsc /std:c++17 decim.cpp`).

The tower bases and some decorations are taken from the models before this rework, read from `Saved/RealisticPreview/original_models`. If that folder is gone, restore them from git: they are `Content/ATDModels/*.atdm` as of commit e787faa.

`python -B coralwall.py <out folder> [picture]` makes the Coral Wall's pieces (`WallCore`, `WallArm` and `WallCorner`), which the game joins for each layout (`PickWallPieces` in `TDTower.cpp`). Copy them to `Content/ATDModels`. `icons.py` also needs `WallCore0.atdm` in its input folder for the wall's icon.

`python -B vent.py <picture folder or -> <out folder> [Name ...]` makes the Acid Vent and its six forms. The smoke, bubbles and hinges are taken from the old models in `Saved/RealisticPreview/original_models`. Copy the `.atdm` files to `Content/ATDModels`. `icons.py` also needs `AcidVent.atdm` and `AcidVent.json` in its input folder.

`python -B world.py <out folder> [picture folder or -] [Name ...]` makes everything around the animals: kelp, boulders, seabed rocks, the spawn trench, the goal clam, the background fish and manta, what the towers throw, the puffer's spikes and the item drops. Some small parts (the goal's pearl, the spikes' disc, the shell and charm drops) come from the old models in `Saved/RealisticPreview/original_models`. The puffer's bomb comes in the plain colours (`ShotBomb`) and in each form's (`ShotBombCluster` and so on, with the palettes in `forms.py`), so make those again when a puffer form's colours change. Copy the `.atdm` files to `Content/ATDModels`; no rebuild is needed.
