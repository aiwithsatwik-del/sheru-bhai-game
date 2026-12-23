# Tripo prompts

Make the eight Stage 1 models first and send them before generating the rest. That way we fix any problem once, not twenty times.

## Before you start

- **Use a paid Tripo plan for models that go in the game.** Free models are [public and non-commercial](https://troiana.net/guides/tripo/).
- **Use a picture for Sheru.** Ask Astra for clean front, side and back pictures, then use Tripo's image-to-3D with all three. This keeps his face right. The text prompt is a backup.
- **Paste the "avoid" line** into the negative prompt box. If you don't see that box, add it to the end of the prompt.
- **Turn on PBR textures.** Set style to None. Choose the highest texture quality for characters and vehicles.
- **Make a detailed version first.** Then use Tripo's retopology on it to reach the light size in the tables. Send both, because baking needs the detailed one.
- **Skip Tripo's rigging for now.** Claude will rig one test character first and tell you if Tripo's rig is better.

Avoid line for every model:

```
text, letters, logo, brand badge, watermark, weapon, base, stand, floor, background, extra limbs, fused fingers, floating parts, broken mesh, baked shadows
```

## Stage 1: make these first

| Model | File name | Light size (triangles) |
|---|---|---|
| Sheru Bhai | `sheru` | 12,000 |
| Sports bike | `bike_sport` | 10,000 |
| Gold sports car | `car_gold_sport` | 10,000 |
| Mansion | `mansion` | 15,000 |
| Gate | `gate_lion` | 3,000 |
| Wall piece | `wall_piece` | 500 |
| Fountain | `fountain` | 4,000 |
| Palm tree | `palm` | 1,500 |

### Sheru Bhai

```
Anthropomorphic white lion man, full body, standing upright in a symmetrical A-pose, arms away from body, five separate fingers, calm proud lion face, amber eyes, thick cream mane sculpted as large solid clumps, cream three-piece suit with fine gold embroidery on lapels and cuffs, buttoned waistcoat, thick gold chain with lion head pendant, gold wristwatch, cream trousers with gold side stripe, white leather shoes, realistic, game character, clean topology, PBR materials
```

Sheru's black aviator sunglasses will be a separate item made by Claude, so the player can take them off.

### Sports bike

```
Original fictional sports motorcycle, no rider, full side fairing with smooth flowing curves, silver and dark grey paint, single round headlight with gold ring, low windscreen, two-person black leather seat, thick rear tyre, five-spoke wheels clearly separate from the body, visible front fork and handlebars, single exhaust, upright and symmetrical, realistic, mobile game vehicle, clean hard surface, PBR metal, rubber and paint
```

### Gold sports car

```
Original fictional two-door sports car, low wide body, mirror polished gold paint, black roof, slim horizontal headlights, smooth rounded front with lion-inspired curves, rear wing, black ten-spoke wheels clearly separate from the body, dark tinted windows, closed doors, wheels straight, realistic, mobile game vehicle, clean hard surface, PBR metal, glass and rubber
```

### Mansion

```
Luxury two-storey Indian seaside mansion exterior, cream limestone walls, tall central black marble panel with gold veins, blank with no writing, balcony with gold railing, four round entrance columns, large carved wooden double doors, arched side windows, flat roof, covered car porch on the left, simple closed building with no interior, straight walls, realistic, mobile game building, clean geometry, PBR stone, marble and gold
```

### Gate

```
Grand double entrance gate, closed, black metal vertical bars with gold spear tips, two thick cream stone pillars, one round gold lion head medallion on each pillar, front view symmetrical, realistic, mobile game prop, clean geometry, PBR metal and stone
```

### Wall piece

```
Single straight section of luxury boundary wall, cream limestone, one square pillar at the left end, one recessed black marble panel, flat top cap, flat cut ends so copies can join in a row, realistic, modular mobile game asset, very simple geometry, PBR stone
```

### Fountain

```
Round three-tier garden fountain, cream carved stone, wide low circular pool wall, no water, small lion head spouts, symmetrical, realistic, mobile game prop, clean geometry, PBR stone
```

### Palm tree

```
Single tall coconut palm tree, slightly curved ringed trunk, ten large broad leaves made from simple flat shapes, small bunch of coconuts, realistic, mobile game tree, very low polygon count, PBR bark and leaf
```

## Stage 2: family

Sherini and Chhota Sheru are confirmed. Chinni, Thatha and Ammamma are only ideas, so skip them unless you want them. Light size is 10,000 triangles each, and 8,000 for the children.

### Sherini (`sherini`)

```
Anthropomorphic white lioness woman, full body, standing upright in a symmetrical A-pose, arms away from body, five separate fingers, no mane, graceful confident lioness face, amber eyes, elegant royal cream and gold Indian lehenga with full-length skirt, matching high-neck blouse and neatly pinned dupatta close to the body, gold necklace, earrings and bangles, gold flat sandals, realistic, modest family-friendly game character, clean topology, PBR materials
```

### Chhota Sheru (`chhota_sheru`)

```
Anthropomorphic white lion cub boy, child proportions, large head, full body, standing upright in a symmetrical A-pose, arms away from body, five separate fingers, big mischievous amber eyes, cheeky smile, small fluffy cream mane tuft, small cream suit jacket with gold embroidery over a white t-shirt, thin gold chain with lion pendant, cream trousers, white sneakers, realistic, friendly game character, clean topology, PBR materials
```

### Chinni, daughter (`chinni`)

```
Anthropomorphic white lion cub girl, child proportions, full body, standing upright in a symmetrical A-pose, arms away from body, five separate fingers, bright clever amber eyes, small orange flower behind one ear, yellow and gold knee-length kurta over full-length leggings, white sneakers, realistic, friendly game character, clean topology, PBR materials
```

### Thatha, grandfather (`thatha`)

```
Anthropomorphic elderly lion man, full body, standing upright in a symmetrical A-pose, arms away from body, five separate fingers, long silver grey mane in large solid clumps, kind wrinkled face, round gold glasses, white cotton shirt, white dhoti with gold border, brown sandals, realistic, friendly game character, clean topology, PBR materials
```

### Ammamma, grandmother (`ammamma`)

```
Anthropomorphic elderly lioness woman, full body, standing upright in a symmetrical A-pose, arms away from body, five separate fingers, soft greying fur, warm smile, dark green silk saree with gold border wrapped close to the body, full blouse, simple gold jewellery, sandals, realistic, friendly modest game character, clean topology, PBR materials
```

## Stage 2: friends and bodyguards

Light size is 8,000 triangles each. Make the bodyguard once. Claude copies him to make the whole team, so the phone loads only one model.

### Tiger Bhai (`tiger_bhai`)

```
Anthropomorphic Bengal tiger man, strong build, full body, standing upright in a symmetrical A-pose, arms away from body, five separate fingers, warm grin, bright orange fur with black stripes, emerald green velvet blazer, white buttoned shirt, cream trousers, brown leather shoes, simple gold bracelet, realistic, friendly game character, clean topology, PBR materials
```

### Raja Bhai (`raja_bhai`)

```
Anthropomorphic golden lion man, tall proud build, full body, standing upright in a symmetrical A-pose, arms away from body, five separate fingers, deep golden mane in large solid clumps, noble smile, royal blue knee-length sherwani with silver embroidery, white trousers, blue and silver turban, silver pointed shoes, realistic, friendly game character, clean topology, PBR materials
```

### Black Sheru (`black_sheru`)

```
Anthropomorphic lion man, athletic build, full body, standing upright in a symmetrical A-pose, arms away from body, five separate fingers, dark charcoal fur, thick black mane in large solid clumps, silver eyes, calm half smile, black three-piece suit with silver embroidery, silver chain with lion pendant, black shoes, realistic, friendly game character, clean topology, PBR materials
```

### Bandru Bhai (`bandru_bhai`)

```
Anthropomorphic brown monkey man, short thin build, full body, standing upright in a symmetrical A-pose, arms away from body, five separate fingers, huge cheeky grin, large round ears, long curved tail held away from the legs, bright yellow shirt with red flower pattern, blue shorts, red sneakers, realistic, friendly game character, clean topology, PBR materials
```

### Lomri Bhai (`lomri_bhai`)

```
Anthropomorphic red fox man, slim build, full body, standing upright in a symmetrical A-pose, arms away from body, five separate fingers, clever narrow eyes, sly friendly smile, bushy tail held away from the legs, purple waistcoat over white shirt, small round glasses, grey trousers, polished shoes, realistic, friendly game character, clean topology, PBR materials
```

### Kannan (`kannan`)

```
Anthropomorphic elephant man, large round friendly build, full body, standing upright in a symmetrical A-pose, arms away from body, five separate fingers, short trunk hanging straight down, small tusks with rounded tips, wide happy eyes, sky blue driver's shirt with gold buttons, white trousers, driver's cap with no badge, black shoes, realistic, friendly game character, clean topology, PBR materials
```

### Gorilla Bodyguards (`gorilla_bodyguard`)

```
Anthropomorphic gorilla man, massive wide shoulders and strong arms, full body, standing upright in a symmetrical A-pose, arms away from body, five separate fingers, serious but kind face, short black fur, plain black suit, white shirt, black tie, black sunglasses, small gold lion lapel pin, black shoes, realistic, friendly game character, clean topology, PBR materials
```

## Stage 3: rivals

Light size is 8,000 triangles each. Make Kaal Bhai first, then one rival at a time as each map area opens. They look proud and funny, with no weapons, wounds or blood. Fight moves are animations that Claude adds later, so keep the A-pose.

### Kaal Bhai (`kaal_bhai`)

```
Anthropomorphic lion man, tall imposing build, full body, standing upright in a symmetrical A-pose, arms away from body, five separate fingers, dark brown fur, wild black mane in large solid clumps with one red streak, raised eyebrow and proud smirk, long dark red coat with black embroidery, black trousers, heavy bronze chain, black boots, realistic, friendly game character, clean topology, PBR materials
```

### Bhalu Don (`bhalu_don`)

```
Anthropomorphic brown bear man, massive round build, full body, standing upright in a symmetrical A-pose, arms away from body, five separate fingers, grumpy funny face, thick brown fur, tight orange tracksuit with white stripes, white towel around neck, white sports shoes, realistic, friendly game character, clean topology, PBR materials
```

### Dog Don (`dog_don`)

```
Anthropomorphic bulldog man, short wide build, full body, standing upright in a symmetrical A-pose, arms away from body, five separate fingers, wrinkled grumpy face, droopy cheeks, brown and white fur, mustard yellow checked suit, bow tie, flat cap, two-tone shoes, realistic, friendly game character, clean topology, PBR materials
```

### Bhainsa Don (`bhainsa_don`)

```
Anthropomorphic water buffalo man, very heavy build, full body, standing upright in a symmetrical A-pose, arms away from body, five separate fingers, dark grey skin, wide curved horns with rounded tips, sleepy eyes, bright pink silk shirt, white dhoti with gold border, brown sandals, realistic, friendly game character, clean topology, PBR materials
```

### Black Panther (`black_panther`)

```
Anthropomorphic dark leopard woman, slim athletic build, full body, standing upright in a symmetrical A-pose, arms away from body, five separate fingers, smooth dark navy fur with faint spots, bright green eyes, confident smile, long tail held away from the legs, plain teal and grey riding jacket, full-length grey riding trousers, short boots, no mask, realistic, friendly game character, clean topology, PBR materials
```

### Sultan Don (`sultan_don`)

```
Anthropomorphic peacock man, tall thin build, full body, standing upright in a symmetrical A-pose, arms away from body, five separate fingers, shiny blue feathered head with small crest, hands with five feathered fingers, folded green tail feathers close to the back, long purple royal coat with gold trim, cream trousers, gold pointed shoes, realistic, friendly game character, clean topology, PBR materials
```

### Kalu (`kalu`)

```
Anthropomorphic grey wolf man, lean athletic build, full body, standing upright in a symmetrical A-pose, arms away from body, five separate fingers, young eager face, grey and white fur, bushy tail held away from the legs, dark blue denim jacket, red t-shirt, black jeans, white sneakers, realistic, friendly game character, clean topology, PBR materials
```

### Vicky (`vicky`)

```
Anthropomorphic spotted hyena man, thin build, full body, standing upright in a symmetrical A-pose, arms away from body, five separate fingers, wide laughing grin, spotted tan fur, short messy mohawk mane, lime green blazer over black t-shirt, black trousers, green sneakers, realistic, friendly game character, clean topology, PBR materials
```

### Muthalali Raghavan (`muthalali`)

```
Anthropomorphic crocodile man, wide low build, full body, standing upright in a symmetrical A-pose, arms away from body, five separate fingers, long closed snout with small rounded teeth, green scaled skin, thick tail held behind, gold rimmed glasses, cream silk shirt, white dhoti with green border, brown sandals, small cloth account book tucked under belt, realistic, friendly game character, clean topology, PBR materials
```

## Stage 2 and 3: vehicles and town

| Model | File name | Light size (triangles) |
|---|---|---|
| Auto rickshaw | `auto` | 6,000 |
| Scooter | `scooter` | 7,000 |
| Gold SUV | `suv_gold` | 10,000 |
| Vintage car | `car_vintage` | 9,000 |
| Town bus | `bus` | 7,000 |
| Tractor | `tractor` | 7,000 |
| Tea stall | `tea_stall` | 3,000 |
| Bazaar shop | `shop_01` | 3,000 |
| Village house | `house_village` | 2,500 |
| Fishing boat | `boat` | 2,500 |

### Auto rickshaw

```
Original Indian three-wheel auto rickshaw, yellow and green body, black soft canopy roof, open sides, single front wheel, two rear wheels, wheels clearly separate from the body, passenger bench, slightly worn paint edges, realistic, mobile game vehicle, clean geometry, PBR paint, rubber and fabric
```

### Scooter

```
Original fictional Indian family scooter, no rider, pearl white body with gold trim, rounded front apron, flat footboard, long two-person seat, small wheels clearly separate from the body, realistic, mobile game vehicle, clean hard surface, PBR paint and rubber
```

### Gold SUV

```
Original fictional luxury off-road SUV, tall body with rounded corners, polished gold paint, black roof rack, wide horizontal front grille with no badge, large black wheels clearly separate from the body, dark windows, closed doors, realistic, mobile game vehicle, clean hard surface, PBR metal, glass and rubber
```

### Vintage car

```
Original fictional 1950s style Indian family car, rounded body, cream and maroon two-tone paint, chrome bumpers, round headlights, small wheels clearly separate from the body, light rust and worn edges, closed doors, realistic, mobile game vehicle, clean geometry, PBR paint and chrome
```

### Town bus

```
Original Indian town bus, long boxy body, red and cream paint, open window row, front and rear passenger doors, roof luggage rail, wheels clearly separate from the body, slightly dusty worn edges, blank panels with no writing, realistic, mobile game vehicle, simple clean geometry, PBR paint
```

### Tractor

```
Original Indian farm tractor, blue body, large ribbed rear tyres, small front tyres, wheels clearly separate from the body, open driver seat, steering wheel, vertical exhaust pipe, slightly muddy worn edges, realistic, mobile game vehicle, clean geometry, PBR paint and rubber
```

### Tea stall

```
Small Indian roadside tea stall, blue painted wooden counter, corrugated metal roof on four posts, steel kettle, glass cups, biscuit jars, one wooden bench, blank sign board, worn paint edges, realistic, mobile game prop, simple clean geometry, PBR wood and metal
```

### Bazaar shop

```
Two-storey Indian bazaar shop building, narrow front, pastel yellow plaster, open ground floor shop with half-raised metal shutter, blank sign board, small balcony with simple railing, flat roof with water tank, flat side walls so shops can stand in a row, realistic, modular mobile game building, simple clean geometry, PBR plaster and metal
```

### Village house

```
Small Andhra village house, one storey, white and blue lime-washed walls, sloped red clay tile roof, front veranda with wooden posts, wooden door, two small windows, realistic, mobile game building, simple clean geometry, PBR plaster, clay and wood
```

### Fishing boat

```
Small Indian wooden fishing boat, long curved hull, blue, yellow and red painted stripes, worn paint edges, folded net inside, two wooden oars, no water, realistic, mobile game prop, simple clean geometry, PBR painted wood
```

Don't use Tripo for roads, ground, sea, hills or grass. Claude builds those as repeating pieces so they join neatly and stay light.

## How to send a model

1. Check it from all sides. Look at the hands, face and wheels.
2. Export as GLB with textures.
3. Name it like the table, adding `_high` or `_light`, such as `sheru_high.glb` and `sheru_light.glb`.
4. Put it in `C:\SheruBhaiGame\Incoming\Models` once the shared folder is set up. Until then, send it in the project chat.
5. If it looks wrong, send a screenshot and Claude will change the prompt.
