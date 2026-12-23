# Gorilla bodyguard kit

Built from Sheru's body with a new head, wider shoulders, thicker arms, bigger hands, shorter legs and a plain black suit. The sunglasses are a separate item, but they share his texture. Keep the small pink square in the material map glossy black.

| Version | Triangles with sunglasses | First limit |
|---|---|---|
| lod0, close | 7,863 | 8,000 |
| lod1, medium | 3,184 | 3,200 |
| lod2, far | 953 | 960 |

UVs: 22 pieces, 65% filled, 3.9% stretched. See `uv_layout.png`. All three versions share this layout, so one texture set fits all. The checker prints PASS for lod0, the one you paint.

The colours on him now are only a starter, so he can be seen in the game. **ChatGPT makes the final textures**, 1024 x 1024 (G14).

Two ways to paint, choose either:

- Paint straight on the texture, using `gorilla_bodyguard_material_map.png` and `uv_layout.png`.
- Paint over `views/view_front.png`, `view_back.png`, `view_left.png`, `view_right.png` and `view_top.png`, with exactly the same outline and size. Save them as `Art/Textures/gorilla_bodyguard/paint_front.png` and so on, and Claude puts them on the model.

Start from the baked normal map and the shadow map (red in the ORM map), because they hold the shape detail.

Colours: blue is black suit cloth, white is shirt, red is black tie, brown is hand skin, dark grey is polished shoes, yellow is the gold lapel pin, green is dark fur, orange is face skin, pink is sunglasses.

Wanted: fine cloth weave, softer fur, skin wrinkles, a small lion on the pin. No painted shadows.

Known small marks in the starter colours: rough edges on the white collar, cuffs and beard. Your textures replace them. The rigged version is in `Art/Rig`.
