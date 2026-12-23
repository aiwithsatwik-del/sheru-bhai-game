# Gorilla bodyguard build scripts

Order: `slices.py` (reads Sheru's body), `head.py head.npz .25`, `body.py .004`, `finish.py`. They need `bpy`, `libigl`, `scikit-image`, `scipy` and `pillow`. Paths point to `/tmp/g`, so copy the scripts and `sheru_body_300k.glb` there first. `seams.py` picks the seams, `slim.py` flattens each piece and `pack2.py` packs them.
