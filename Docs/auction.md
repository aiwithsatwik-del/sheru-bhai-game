# The auction

The owner, 2026-12-24: auction scenes with aura, for custom cars and antiques. Built by Claude on the owner's request. On 2026-12-25 the owner asked for a much better film, animations and models, so the hall, the things, the people and all scenes were made again.

## Playing it

The auction house stands between the villa and the café, with its front door to the beach road, at (-76, 70). Sheru walks to the gold ring in front of the door and presses AUCTION (F). Four things are sold in each auction: two custom cars and two antiques, and nothing he already owns.

- **BID** (F) goes one step higher. **PASS** (X) leaves a thing to the others. **SKIP** (Space) ends a film.
- Each rival has his own limit, so waiting is a real risk.
- **Aura** grows when he waits: a little for a quick bid, more after "going once", most after "going twice". When it is full, **AURA** (R) makes one bid ten times too high, and the room goes silent.
- What he wins is paid from his bank and stays his after the game is closed. Cars stand beside the house, ready to drive. Antiques stand on the six black stands inside.
- Only the game's own rupees. Everything for sale is shown first, with a price. No surprise boxes, and nothing that can be bought with real money.

## Files

| File | What |
|---|---|
| `Game/Assets/Resources/Auction/films.json` | **All 11 films**: every camera, and who does what and when. Also the 14 guests, their seats and suits |
| `Game/Assets/Resources/Auction/*.ogg` | Sounds and music, made by `Tools/auction_sounds.py` |
| `Game/Assets/Scripts/Auction/AuctionFilm.cs` | Plays the films: cameras, acting, light, sound, gold dust, what is in their hands |
| `Auction.cs` | Rules, bidding, what he owns |
| `AuctionBook.cs` | Things for sale, prices, and every line |
| `AuctionHud.cs`, `Resources/Auction/Auction.uss` | The screen |
| `AuctionTest.cs` | Records all films when the game is started with `-auctiontest FOLDER`. `Tools/auction_video.py` makes the video |
| `Game/Assets/Editor/Auction/AuctionPart.cs` | Puts people, things and lights into the house |
| `Tools/build_auction.py`, `build_auction_props.py`, `auction_parts.py` | The house and its things, in Blender. Kits in `Art/Kits/auction` and `auction_props` |
| `Tools/auction_people.py` | Evening clothes for the auctioneer and nine guest looks, on copies in `Art/Kits` |
| `Art/Animations/auction/auction_clips.py` | The 23 body clips |
| `Tools/auction_preview.py` | Shows a film as a rough video without Unity: `python Tools/auction_preview.py aura out.mp4` |
| `Dialogue/Telugu/auction_lines.csv` | The 26 lines. Their sounds are in `Resources/Voices/ID.ogg` |
| `Dialogue/Telugu/voices_cast.csv`, `Tools/auction_voices.py` | Which ElevenLabs voice each character has, and the script that cuts the takes into lines |

It needs the bank (branch `chatgpt/money`) and the workshop's `CustomLook` (branch `claude/project-thread-67fnmt`).

## Changing it

- **A camera or the timing:** only `films.json`. Look at it with `auction_preview.py` first. A place has x to the right, y up and z forward, counted from the thing in `on` (`hall`, `seat`, `table`, `sheru`, `host`, a rival, `$bidder` or `$lover`). Six numbers mean from and to.
- **A new thing:** one line in `AuctionBook.Lots`. An antique also needs a model `prop_ID` in `build_auction_props.py` and its name in `AuctionPart.Antiques`. There are six stands.
- **A new clip:** in `auction_clips.py`. A clip that goes round must also be in `AuctionFilm.Loops`.
- `car_roadster` must never be sold here. It is for the test version only.

## To look at in the first build

1. The house by day and at night, and the hall when the lights go down.
2. All ten things on the table. Two bids after "going twice", then the aura bid.
3. Skip in every film. Open and close the phone in the middle of one.
4. After the end he walks, the buttons are back, a won car can be driven away, and all of it is still his after a restart.
5. Triangles and FPS in the hall: twenty characters and a car are close together.
6. A native speaker reads the lines.

Seen in Unity 6.7 in a test copy (2026-12-25): the whole demo film with 15 of the voices, no errors in the log, 115 to 304 FPS on the owner's PC at 1280x720, at most about 1.2 million triangles, which is **over the limit of 600,000**. Points 1 (from outside), 2 (played by hand), 3, 4 and 6 are still open.

Small faults left: thin red edges on the auctioneer's sleeves, grey glass on the desk, blotchy lions on the curtain, an angular tyre in the close-up, a thin line of daylight between the shut front doors.
