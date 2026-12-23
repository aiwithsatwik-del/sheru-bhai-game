# Texture kit: sheru

Sheru Bhai at 11,769 triangles with chain, watch and sunglasses. All parts share one 2048 x 2048 texture set, so he costs one material in the game. The model files are in `Art/Models/sheru`.

## What to paint

Paint five square pictures and save them in `Art/Textures/sheru/painted/` as `front.png`, `back.png`, `left.png`, `right.png` and `face.png`.

- Start from the same-named picture in `guides_color`. Use `guides_clay` to see the shapes and `guides_id` to see the materials.
- Keep the framing, pose and outline exactly the same as the guide. Claude puts the pictures back onto the model by position, so anything that moves lands in the wrong place.
- Keep them square, at 2048 px if possible, on plain white.
- Paint colour only: no strong light, cast shadows or shine. The game adds those.
- Do not paint the chain, watch or sunglasses on the body. They are separate and already have starter materials.
- Start with `face.png`. It matters most, and it overrides the other pictures where they overlap.
- "Left" means Sheru's own left side.

Match `Art/Concepts/final_sheru.png`, `sheru_front.png` and `sheru_back.png`.

| Material | Colour in guides_id | Paint |
|---|---|---|
| Fur | #C8A060 | Cream white mane with soft strand detail, darker towards the roots |
| Face | part of fur | Amber eyes with dark rims, brown nose, dark lip line, whisker dots. Fine whiskers can be painted flat |
| Shirt | #E8E8FF | Clean white cotton |
| Waistcoat | #40B060 | Cream cloth |
| Jacket | #E05050 | Cream cloth with a fine weave |
| Gold embroidery | #FFA000 | Rich gold thread. The front and cuffs are raised in the model |
| Gold buttons | #FF6000 | Polished gold |
| Trousers | #4060E0 | Cream cloth with a centre crease |
| Shoes | #804020 | Cream leather with a gold bar |
| Soles | #303030 | Dark brown |
| Hands | #30D0D0 | Short pale fur, soft nails |

**Back of the jacket:** the Tripo model has no raised embroidery there. Paint the gold pattern from `sheru_back.png` onto `back.png`, and Claude will make it metallic.

The material borders at the neck and on the cuffs are a little rough. Paint them where they should be; your pictures win.

## Files

- `guides_color`, `guides_clay`, `guides_id`: the five views
- `sheru_uv_layout.png`, `sheru_id.png`: flat layout and material map
- `sheru_basecolor_starter.png`: the plain starter colours, replaced by the painted `sheru_basecolor.png` in `Art/Models/sheru/maps`
- `views.json`, `texels.npz`: used by `Tools/project_views.py`
- Normal, shadow, edge and cavity maps: `Art/Models/sheru/maps`

The UVs were redone on 23 December 2026: 40 pieces, and `Tools/check_uv.py` prints PASS. Repainted views can go straight back on with `Tools/project_views.py`, then `Tools/sheru/paint.py` adds metal, roughness and edge wear. The hands and shoes are not mirrored, because the left and right sides of the Tripo model differ.
