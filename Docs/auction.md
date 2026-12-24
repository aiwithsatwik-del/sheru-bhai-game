# The auction

The owner, 2026-12-24: auction scenes with aura, for custom cars and antiques. Built by Claude on the owner's request.

## Playing it

The hall stands between the villa and the café, open to the beach road, at (-76, 56). Sheru walks to the gold ring and presses AUCTION (F). Four things are sold in each auction: two custom cars and two antiques, and nothing he already owns.

- **BID** (F) goes one step higher. **PASS** (X) leaves a thing to the others. **SKIP** (Space) ends a film.
- Each rival has his own limit, so waiting is a real risk.
- **Aura** grows when he waits: a little for a quick bid, more after "going once", most after "going twice". When it is full, **AURA** (R) makes one bid ten times too high, and the room goes silent.
- What he wins is paid from his bank and stays his after the game is closed. Cars stand beside the hall, ready to drive. Antiques stand in the row on the other side.
- Only the game's own rupees. Everything for sale is shown first, with a price. No surprise boxes, and nothing that can be bought with real money.

## Files

| File | What |
|---|---|
| `Game/Assets/Scripts/Auction/AuctionBook.cs` | Things for sale, prices, and every line |
| `Auction.cs` | Rules, bidding, what he owns |
| `AuctionScenes.cs` | The films: arrival, each thing, the aura bid, sold, leaving |
| `AuctionHud.cs`, `Resources/Auction/Auction.uss` | The screen |
| `Game/Assets/Editor/Auction/AuctionPart.cs` | The hall, the antiques and the people |
| `Dialogue/Telugu/auction_lines.csv` | 26 lines for the voices. A sound goes in `Resources/Voices/ID` |

It needs the bank (branch `chatgpt/money`) and the workshop's `CustomLook` (branch `claude/project-thread-67fnmt`).

## Changing it

- **A new body for a rival:** put the model in as `tiger_bhai`, `kaal_bhai`, `black_panther`, `auctioneer`, or `guest_0` to `guest_5`, like every character. The hall takes it by itself. Until then they are bodyguards in another colour.
- **A new thing:** one line in `AuctionBook.Lots`. An antique also needs its model under the same id in `AuctionPart.Antique` and in `names`.
- `car_roadster` must never be sold here. It is for the test version only.

## To look at in the first build

1. The hall: letters readable, nothing overlaps, no palm in it, colours by day and at night.
2. All ten things on the table. Two bids after "going twice", then the aura bid.
3. Skip in every film. Open and close the phone in the middle of one.
4. After the end he walks, the buttons are back, a won car can be driven down the slope, and all of it is still his after a restart.
5. Triangles and FPS in the hall: ten characters and a car are close together.
6. A native speaker reads the lines.
