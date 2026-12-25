# Light bikes and the McLaren P1

Makes the light versions of the four models from the owner's `alex_models` folder (task G310).
Needs Python with `bpy numpy scipy trimesh embreex meshoptimizer xatlas pillow`. Work in an empty folder outside the repository, with `cache` and `out` in it, and set `ALEX_MODELS` to the folder with the originals. The originals are only read.

| Step | Bikes (`zx10r`, `h2`, `cbr`) | McLaren (`p1`) |
|---|---|---|
| Read the original | `prep.py NAME`, `seg.py NAME` | `prep.py p1` |
| Shape, paint, save | `run.sh NAME LOD` with LOD 0, 1, 2 | `car.py LOD`, `bake.py p1 LOD out`, `bake.py p1 LOD ins`, `export_car.py p1 LOD` |
| Seat, grips, axles, doors | `seats.py` | `seats.py` |
| Pictures | `look.py FILE OUT.jpg side,f34 900`, `turn.py NAME` | `look.py`, `pose.py` (doors open, wheels turned) |

`cfg.py` holds the colours, sizes and the places where names were taken off. `simp.py` simplifies by what can be seen, and builds tyres, discs and chains as clean rings.
Only the ZX-10R may be in this repository. The other three stay in `Art/Private` on the owner's PC.
