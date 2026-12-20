# Archerfish-style eyes and finer detail for the creature towers

`python run.py ../../../Content/ATDModels out` (needs numpy and scipy) rewrites the Jelly, Puffer, Eel, Mantis, Octopus, Lionfish, Sawfish,
Humpback and Acid Vent towers and their forms:

- `apply.py` / `eyes.py`: takes out each old cartoon eye (every part lying wholly inside a sphere round it, on every level of detail) and adds an
  archerfish eye in its place: socket ring in the skin colour, cream eyeball, gold iris, black pupil and two glowing catch lights. It sits on the
  skin where a ray from the head centre through the old eye meets it. `configs.py` lists the eyes per tower, with per-form changes.
- `detail.py`: splits the biggest skin and rock surfaces once (each triangle into four) until the finest level has 135k triangles
  (or 22% more, up to 160k), with fine pebbly relief and colour grain. The coarser levels are left as they were.
