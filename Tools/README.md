# Model tools

Work on a copy on your own disk, then copy results back here.

## 1. Unpack a Tripo file (only if its name ends in `_meshopt.glb`)

Blender's Python package in the cloud cannot open meshopt files. Unpack first, about 1 second:

```
mkdir -p /tmp/gt && cd /tmp/gt && npm init -y
npm i @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions meshoptimizer
cp Tools/decompress_glb.mjs .
node decompress_glb.mjs INPUT_meshopt.glb /tmp/plain.glb
```

Tested on the first Tripo model: 4,997,708 triangles before and after, and it opens in bpy.

## 2. Make the light versions

```
pip install bpy
python optimize_model.py /tmp/plain.glb OUT_DIR --name bike_sport --tris 10000 --tex 1024
```

Makes `NAME_lod0/1/2.glb` (100%, 40%, 12% of `--tris`), normal, shadow (ao) and edge PNGs, a base colour PNG if the model has a material, and `report.json`. A 4-million-triangle test took 89 seconds.

## Known limits

- The full script has only been run on a made-up test model, not yet on a real Tripo model.
- It joins every part into one mesh. Split off glass, wheels and anything that moves first, and run them separately.
- It only collapses triangles. It does not make clean quads, so faces and joints that bend need a check by eye.
- The edge map picks up fine surface noise. Blur or tune it before using it for edge wear.
- It does not repair holes or damaged glass. Fix those before running it.
