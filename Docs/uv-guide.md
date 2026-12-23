# UV guide

For every model in the game. Run `Tools/check_uv.py` before you hand over a model. It must print PASS.

## Rules for every model

1. **One UV map for textures,** named `UVMap`, inside the 0 to 1 square. Buildings with repeating textures are the only exception.
2. **Few, large pieces.** Follow the limits below. Never hand over a raw Smart UV Project, because it makes hundreds of tiny pieces that nobody can paint.
3. **No overlaps,** except copies. Identical or mirrored parts (wheels, bolts, spokes, two equal side panels) lie exactly on top of each other. The checker counts such a stack as one piece and allows it. For textures only: a second map for baked light or shadow (`UV_bake`, `UVLight`) must have no copies on top of each other.
4. **No stretching.** A checker pattern must show even squares everywhere people look.
5. **Fill the square.** Use at least 65% of it. 75% is good. Characters need 60%, because clothes and fur have ragged edges. Check them with `--character`. Machines with many separate parts need 55%. Check them with `--machine`. For a whole building with a second UV map for baking, use `--uv UV_bake --building`.
6. **Leave gaps.** 8 pixels between pieces on a 1024 texture, 16 on a 2048. Smaller gaps make colours bleed together far away.
7. **Keep pieces upright.** Heads, jackets, trousers and car sides point up in the texture. This makes painting much easier.
8. **Straighten long strips.** Belts, cuffs, lapels, rails, pipes and tyres become straight rectangles. They stay sharp at small sizes.
9. **Every seam is a sharp edge,** and hard edges need a seam. This keeps the baked detail clean. A model that has no detailed version to bake from may keep hard edges inside a piece.
10. **Give space to what players see.** Faces get twice the space of the body. Shoe soles, the inside of a jacket and the underside of a car get half.

## Limits

| Model | Texture | Most pieces | Pixels for each metre |
|---|---|---|---|
| Sheru | 2048 | 40 | 500 body, 1,000 face |
| Other characters | 1024 | 40 | 250 body, 500 face |
| Bikes | 1024 | 160, copies count once | 200 to 300 |
| Cars | 2048 | 120, copies count once | 200 to 300 |
| Fountain | 1024 | 40, copies count once | 90 to 150 |
| Palm | two repeating pictures, 256 x 512 | not counted | not counted |
| Small items | 256 | 15 | 500 |

## Where to put the seams

**Animal head:** one seam down the back of the head, from the crown to the neck, and one around the neck. The face, muzzle and forehead stay in one piece, facing front. Ears are cut at their base. The inside of the mouth is its own piece.

**Mane:** cut where the mane meets the face, then down the back. Hair strands run straight up and down in the texture.

**Jacket:** seams at both sides, both shoulders and around each armhole, like a real jacket. You get a front left, a front right and a back. Each sleeve has one seam on the inside of the arm.

**Trousers:** one seam on the inside of each leg and one down the middle of the back. Each leg becomes one long upright piece.

**Hands:** split into palm side and back side, with the seam along the sides of the fingers. Mirror the left hand onto the right.

**Shoes:** one seam around the sole, one down the heel. Mirror left and right.

**Tail:** one straight seam underneath.

**Car:** body side, bonnet, roof, boot, front bumper and back bumper. Cut along real panel gaps. One side can be mirrored when it has no writing.

**Bike:** fairing sides, tank, seat, exhaust, frame. Cut along real panel gaps.

**Wheels:** make one and copy it. The tyre tread is a straight strip. The rim face is a circle.

**Palm:** the trunk is one upright strip. All leaves share one leaf piece.

## Mirroring

Mirror hands, shoes, wheels and plain sides to save space. Never mirror a face, writing, a pocket, a logo or a one-sided pattern.

## Buildings

The mansion, gate and wall use repeating textures. Their UVs go outside the 0 to 1 square on purpose. One repeat covers 4 m for stone and 6 m for marble. Claude adds a second UV map, `UVLight`, for baked light in Unity.

## Texture files for each model

`<name>_basecolor`, `<name>_normal` (OpenGL style, green points up) and `<name>_orm` (red shadow, green roughness, blue metallic). PNG, square, no light or shadow painted into the base colour. Fill the empty gaps with the nearest colour, never with black or white.

## Check it

```
python Tools/check_uv.py Art/Models/bike_sport.glb --tex 1024 --max-islands 160 --machine
```

It counts the pieces, and measures overlap, filled space, stretching and gaps. With `--picture uv.png` it also draws the layout.

## Machines and props: let the tool do it

```
python Tools/make_uvs.py MODEL.blend OUT.blend OUT.glb --tex 1024
```

It cuts every solid part into as few pieces as it can, puts copies on top of each other, and packs the sheet. Only the first UV map changes. Shape, names, pivots, materials, colours and the second UV map stay the same. It takes about a minute. The model must be triangulated. `--larger NAME=1.8` gives one object more detail. Use it for machines and props, not for characters.
