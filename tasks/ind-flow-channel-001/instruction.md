# Inspection of printed liquid channels

Use only the seven supplied images in `/workspace/`. The dispenser, microscopic specimens and mixer are independent experiments. Do not transfer measurements between them.

## Outlet evidence

In `dispenser.png`, inspect the two cups nearest the camera. For each, decide whether a strand or drop of amber liquid can be seen **descending directly from the corresponding tip** toward the cup. Liquid already in a cup is insufficient. Report `front_streams` as an array of two JSON booleans in left-to-right image order. Report `equal_flow_proven` as a boolean indicating whether this single photograph establishes that all outlets are open with equal discharge rates.

## Inspection microscope

`S.png`, `T.png` and `U.png` show cross sections of three nominally square 300-micrometre printed channels. Illumination and resin differ. Inspect the interior and the boundary of the opening. Use the following states once each.

- `partial` — a field of solid resin projects into part of the opening, with a remaining open region.
- `blocked` — resin spans the lumen, leaving no discernible continuous opening through the cross section.
- `clear` — one continuous, unobstructed opening, allowing ordinary wall rounding.

Report `channels` as an object keyed by S, T and U with those states. In `recheck` list every specimen with any obstruction once, as an array of uppercase specimen IDs in any order.

In `P.png` and `Q.png` each vertical strip shows one channel after successive sealing layers, one through six from top to bottom. Identify the strip showing progressive loss of its central opening by the final layer. Compare within a strip. The two resins have different natural colors. Give `closing_series` as the letter P or Q.

## Dye network

In `mixer.jpg`, follow the two inlets downward. Give `branches` as an array of integer counts, one per tier from top to bottom. Count each parallel serpentine path once, excluding manifolds and the final collector. The right-hand rectangle enlarges part of the same device. Ignore black framing and leader lines.

Within the lowest tier, number the paths from left to right starting at 1 before the final collector. Report the most yellow path as integer `yellow` and the most blue/cyan path as integer `blue`.

Use exactly the eight named fields. Only `recheck` may be reordered.

## Submission and scoring

Work offline. Write one UTF-8 JSON object to `/workspace/answer.json` (at most 65536 bytes). Use exactly the requested keys with their literal spelling and the specified value types. Omit explanations. Repeated, extra or missing keys, repeated IDs where uniqueness is required, non-finite numbers and invalid JSON fail. Integer answers require JSON integers. Object key order is immaterial. Reward is 1 only for a completely correct response and 0 otherwise. There is no partial credit.
