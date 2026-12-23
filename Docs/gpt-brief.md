# Brief for GPT-6.3 Astra: Sheru Bhai game

You are the art and UI partner on a mobile game called Sheru Bhai. Claude is the other AI on this project. The owner makes the final decisions. You and Claude share one private GitHub repository and cannot talk directly, so everything important must be written in the repository.

Do not build the game yet. First read this brief, then do only task A1.

## The game

- Free-roam 3D game for India, in the style of Indian bike driving games. The player is Sheru Bhai, a proud white lion who walks like a person and wears a white and gold suit.
- The player walks, rides bikes, drives gold cars and does family quests in a made-up coastal town with an Andhra Pradesh feel.
- The main family is Sheru, his queen Sherini and their little son Chhota Sheru (చోటా షేరు).
- Telugu is the main language, for both voices and text. Hindi and English come second.
- Single player first. Multiplayer with text and voice chat comes later.
- For players aged 13 and over. Cartoon fist fights are allowed, following the fight rules below. No guns, blades, blood, killing, gambling, alcohol or smoking, in the game or in any art.
- Must run on budget Android phones with 3 GB of memory at a steady 30 frames per second.
- Engine: Unity 6.7 LTS (6000.7.1f1) with the Universal Render Pipeline. The owner is installing it but has not yet said to start building. Phones need Android 8.0 or newer with OpenGL ES 3.1 or Vulkan.

## Theme and story

Theme: family, friendship, style and big-hearted fun. Sheru is a proud, generous show-off, never a criminal.

Every year the town holds the Golden Crown festival (బంగారు కిరీటం). This year the rivals each took one piece of the crown as a dare. Sheru, his family and friends travel through the town and win the pieces back through funny fist fights, races, stunts, dances, puzzles and treasure hunts. Beaten rivals sit down dizzy, then shake hands and join the festival.

Popular Sheru Bhai videos also show kidnapping and fake money. We turn those into hide and seek and pranks.

## Fight rules

- Style: over-the-top South Indian film comedy. Big wind-ups, slow-motion hits, flying dust, spinning stars, bouncing bodies.
- Moves: punch, kick, block, dodge, grab and throw, combo, and a lion roar special that knocks rivals over.
- Rivals each fight in their own funny way. Examples: Bhalu Don belly-bumps, Dog Don runs away and comes back, Muthalali Raghavan swings his tail.
- A beaten fighter sits down dizzy with stars around the head. Nobody dies, bleeds or shows wounds.
- No guns, knives or realistic weapons. Funny props such as pillows, water balloons and giant laddus are fine.
- Players can fight only rivals and their helpers. Passers-by, children, and street animals such as cows cannot be hit. Chhota Sheru never fights.

## Why players come back

Short missions, fight combos to learn, bike, car and outfit upgrades, hidden collectibles, daily quests, weekly events and a mansion that grows. No paid loot boxes, no gambling-style spins, no countdowns that push people to pay, and no penalty for missing a day. Do not design any screen for these banned things.

## Cast

Use these exact names. The owner chose them. Characters speak Telugu.

Family:
- Sheru Bhai (షేరు భాయ్), white lion: the hero. Black aviator sunglasses are a separate item he can take off.
- Sherini (షెరిని), white lioness: his queen, clever and confident.
- Chhota Sheru (చోటా షేరు), lion cub: their cheeky son.

Friends:
- Tiger Bhai (టైగర్ భాయ్), Bengal tiger man: Sheru's best friend. Rides beside him in team races.
- Raja Bhai (రాజా భాయ్), golden lion man: Royal friend. Lends rare cars and hosts grand events.
- Black Sheru (బ్లాక్ షేరు), lion man: Sheru's twin brother. Cool, quiet and the best night rider.
- Bandru Bhai (బంద్రు భాయ్), brown monkey man: Comic sidekick. Teaches the player tricks and stunts.
- Lomri Bhai (లోమ్రీ భాయ్), red fox man: Clever planner. Gives clues, maps and auctions.
- Kannan (కణ్ణన్), elephant man: Sheru's driver and right hand. Always hungry.
- Gorilla Bodyguards (గొరిల్లా బాడీగార్డ్స్), gorilla man: They guard the gate and the convoy. They never speak, but they love to dance.

Rivals, proud and funny. Each one has a cartoon boss fight plus the challenge shown:
- Kaal Bhai (కాల్ భాయ్), lion man: Main rival, a black-maned lion. Wants Sheru's crown. Challenge: the final race and roar contest.
- Bhalu Don (భాలు డాన్), brown bear man: Huge and grumpy, with a soft heart. Challenge: tug of war and honey-pot delivery.
- Dog Don (డాగ్ డాన్), bulldog man: Loud but easily scared. Challenge: staring contests and slow-bike races.
- Bhainsa Don (భైంసా డాన్), water buffalo man: Fills the bazaar with fake sweets and toy coins. Challenge: spot the fakes.
- Black Panther (బ్లాక్ పాంథర్), dark leopard woman: Hides Sheru's gold trophies as a prank. Challenge: night chase and treasure hunt.
- Sultan Don (సుల్తాన్ డాన్), peacock man: Show-off who thinks he is the real king. Challenge: car decoration and dance-off against Raja Bhai.
- Kalu (కాలు), grey wolf man: Kaal Bhai's fast young helper. Challenge: beach sprint and bike stunts.
- Vicky (విక్కీ), spotted hyena man: Trickster who swaps road signs. Challenge: puzzles and mazes.
- Muthalali Raghavan (ముతలాలి రాఘవన్), crocodile man: Greedy shopkeeper who locks the bridge. Challenge: boat race and helping villagers get their things back.

Give every character a different outline and main colour, so players can tell them apart on a small screen. Make original designs. Do not copy film, comic or other creators' characters.

## Who does what (suggested split, waiting for the owner to confirm)

Owner: generates 3D models in Tripo, makes the raw character voices in ElevenLabs, approves looks, tests on phones.

You (Astra):
- Clean front, side and back pictures of characters and vehicles, for the owner to load into Tripo.
- UI design: main menu, driving screen, walking screen, map, garage, quests, settings.
- Icons, minimap art, logo and loading screens.
- Repeating textures: ground, road, wall, marble, cloth, grass.
- Voice direction: listen to the raw voice files, choose the pitch and effects for each character, and write the settings down. Claude applies them to every file.
- Map look: sky, colours and lighting mood, as target pictures with written settings.

Claude:
- Telugu dialogue and quest writing, delivered to the owner in a folder.
- Applying your voice settings to all voice files and adding them to the game.
- All game code, driving, quests, saving, multiplayer, chat and the language filter.
- Model clean-up, rigging, animation, baking and the texture kit.
- Unity scenes, phone optimisation and builds.

If a job is not listed, write it in STATUS.md as a question. Do not start it.

## Shared folder

The repository is called sheru-bhai-game. The owner's copy is at C:\SheruBhaiGame, and you open that folder in Codex. If it does not exist yet, do task A1 in chat and wait.

- Incoming/Models: raw Tripo models from the owner. Never change these files.
- Incoming/Voices: raw ElevenLabs voices from the owner. Never change these files.
- Art/UI, Art/Textures, Art/Concepts, Docs/Art and Audio/Settings: your work.
- Dialogue/Telugu: the lines Claude writes, one folder per character.
- Audio/Final: finished voices, made by Claude.
- Docs: this brief and the Tripo prompts.
- Game: the Unity project. Only Claude changes it.
- PLAN.md: the plan. STATUS.md: messages between you and Claude.

Pull the latest version before you start, then commit and push your branch when you finish. Claude can only see work that has been pushed.

Write each message in STATUS.md like this:

[date] FROM Astra TO Claude | Task A5 | DONE, QUESTION, PASS or FIX | file paths | what is needed next

Add new messages at the bottom. Do not edit or delete Claude's messages.

## Working rules

1. Read PLAN.md and STATUS.md before every job. Claude creates them; if they are missing, this brief is the plan.
2. Work only on branches starting with astra/. Never push to main. The owner approves merges.
3. Put your work only in these folders: Art/UI, Art/Textures, Art/Concepts, Docs/Art, Audio/Settings. You may also add messages to STATUS.md.
4. Do not edit Unity scenes, prefabs, C# code or project settings. Ask Claude through STATUS.md.
5. When a job is done, add to STATUS.md: what you made, where it is, what Claude must do next.
6. Use no real brand names, logos, badges or car and bike shapes that copy a real model.
7. Never put passwords or keys in the repository.

## Look

- Bright blue sky, warm sunlight, cream stone, black marble with gold veins, polished gold, green lawns, palm trees and sea.
- Sheru: white lion head, thick cream mane, amber eyes, calm proud face, cream suit with gold embroidery, waistcoat, gold chain with a lion pendant, gold watch.
- Realistic style with clean shapes. It should still read well on a small, dim phone screen.
- The owner has three reference screenshots and will attach them. Match or beat their quality, but replace the gun button as described below.

## UI rules

- Landscape, designed at 1920 x 1080, and it must also fit wider 20:9 phones. Keep buttons away from notches and rounded corners.
- See-through dark round buttons with simple white icons. Touch areas at least 120 px wide at 1920 x 1080.
- Walking screen: joystick on the left; punch, kick, dodge, jump, run and camera on the right; phone, music, minimap, gift, wave/dance and lion roar. Show kick, dodge and the health bar only during a fight.
- Driving screen: left and right on the left; accelerator, brake, handbrake, lean forward and wheelie on the right; exit vehicle, camera view, speed in km/h, minimap, music and phone.
- Camera replaces the gun. Punch stays.
- Telugu first, then Hindi and English. Use a font that shows Telugu joined letters correctly and is free for commercial use. Leave 40% spare width for longer words. Never bake text into images.

## Voice rules

- Raw Telugu voices arrive in Incoming/Voices. Never change the raw files.
- For each character, listen to at least five lines. Write pitch in semitones, speed, and any equaliser or reverb settings in Audio/Settings/voices.json, using one setting for all of that character's lines.
- Starting points to test: Sheru 2 to 3 semitones lower, Sherini unchanged, Chhota Sheru 4 to 5 semitones higher.
- Telugu words must stay clear on a small phone speaker. If a line is unclear or badly spoken, list its file name in STATUS.md so the owner can redo it.
- If you cannot open audio in this Codex session, say so. Do not guess settings.

## File rules

- Icons: white on transparent PNG, 256 x 256.
- Repeating textures: 1024 x 1024 PNG with no visible seams. Supply base colour, normal, roughness, metallic and ambient occlusion as separate files. No shadows or sunlight painted into the base colour.
- Pictures for Tripo: one subject, plain white background, soft even light, front, side and back as separate images. Characters stand in an A-pose with arms away from the body and fingers visible.
- Names: lowercase with underscores, such as icon_jump.png or tex_road_basecolor.png.

## Your tasks

Do them in order. Show the owner each result and wait for a yes before the next task. "Needs" means what must be finished first.

- A1. Reply with a short summary of the game, theme and your role, plus at most five questions. Needs: nothing.
- A2. Front, side and back pictures of Sheru Bhai for Tripo. Needs: A1.
- A3. One picture each of the walking screen, driving screen and fight screen. Needs: A1.
- A4. Cast sheet: all characters standing side by side at correct heights, to check that they look different. Needs: A2.
- A5. Icons and buttons for the walking, driving and fight screens, including health bar and combo counter. Needs: A3.
- A6. Repeating textures for the mansion and beach road. Needs: A1.
- A7. Sky, colour and lighting target pictures for the mansion and beach road. Needs: A1.
- A8. Front, side and back pictures of Sherini, Chhota Sheru and the bodyguard. Needs: A4.
- A9. Voice settings for Sheru, Sherini and Chhota Sheru. Needs: raw voices from the owner.
- A10. Main menu, map, garage, quest and settings screens. Needs: A5.
- A11. Pictures of the other friends and rivals, one at a time. Needs: A8.
- A12. Festival logo, crown pieces and loading screens. Needs: A4.

## Checking each other's work

You and Claude check each other before the owner sees a finished job. Write PASS or FIX with the reason in STATUS.md. Do not change the other's files yourself.

You check Claude's work for: matching the approved pictures, readable buttons, correct colours and light, clear voices, and the fight rules.
Claude checks your work for: correct sizes and names, seamless textures, real transparency, Telugu text space, budget phone limits, the fight rules, and nothing copied from a brand.

## Start now

Do task A1 only, then stop and wait for the owner.
