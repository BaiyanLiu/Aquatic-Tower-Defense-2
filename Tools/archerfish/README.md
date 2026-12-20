# Archerfish tower models

The Archerfish tower (`ETDTowerType::Archerfish`, value 1, so old saves still load) and its models
`Archerfish`, `ArcherfishTwin`, `ArcherfishDeadeye` and `ShotArcherfish` in `Content/ATDModels`.

- `build.mjs` builds them in three.js and writes raw JSON for `pack.mjs` (from the sculpted-models tools):
  `node build.mjs raw [all|base|forms] && node pack.mjs raw out Archerfish ArcherfishTwin ArcherfishDeadeye ShotArcherfish`.
  - Archerfish: the stone-pile base (pivot 0) and a banded archerfish (pivot 1, turns to aim).
  - ArcherfishTwin (Twin Archers form): the same base with two smaller banded archerfish side by side.
  - ArcherfishDeadeye (Deadeye Archer form): the same base with one bigger, spotted, bronze archerfish and an ember eye.
  - ShotArcherfish: the water jet.
  It prints each fish's mouth: those are the Muzzle pivots (and the Twin Archers' Muzzle2) in TDModelDataTowers1.cpp and TDModelDataForms1.cpp.
- pack.mjs needs the new names in its ORDER list and a budget of 140000 for "Archerfish", "ArcherfishTwin" and "ArcherfishDeadeye"
  in its NOW table, so they get the 110k-triangle budget of the other towers.
- `build_hd.py` is the earlier mangrove-stump version (not used in game). `swap_base.py` is no longer needed: build.mjs builds the forms with the base.
