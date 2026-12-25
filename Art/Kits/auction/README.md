# Auction house

Built by `Tools/build_auction.py` (parts in `Tools/auction_parts.py`), lamp light by `Tools/bake_inside_light.py`, both by Claude.
145,890 triangles inside (48,140 from far away), 21,204 / 6,157 / 514 outside. Surfaces are the game's own pictures.

    python Tools/build_auction.py DIR && python Tools/bake_inside_light.py DIR --glb && python Tools/bake_inside_light.py DIR
    copy auction.json, auction_inside.glb, auction_lod*.glb and light_auctionhall.png here, then python Tools/to_unity.py auction auction_inside

`auction.json` names every chair, stand and parking place. `../auction_props` has the antiques, the desk, the hammer, the turning table,
the curtains and the bidding boards (`Tools/build_auction_props.py DIR`). The people are dressed by `Tools/auction_people.py`.
