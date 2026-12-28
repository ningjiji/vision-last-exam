# Inspection after two assembly runs

Use the silent video `/workspace/runs.mp4` (877 frames at 10 fps, zero-based) and the six supplied photographs or reference images. All paths below are relative to `/workspace/`. The wheel assembly next to the bright pink transverse wing is at the front. Orient the car upright with its nose to the right. The side facing the viewer in this orientation is the near side.

## Two run reports

The clip contains two separate physical cars. X has frames 0–329 and 330–433. Y has frames 434–763 and 764–876. There is an edit between each excerpt. Make no claims about events in the omitted footage. `parts.png` identifies the parts of a complete car. `pins.jpg` establishes the correct orientation of just the **two adjacent horizontal pins through the rear chassis**. These are distinct from the wheel axles. A complete car has four wheels.

For each of `X` and `Y`, submit an object with these four fields.

- `wheels` is the integer number of installed black wheels in the final view of this run. Exclude loose wheels on the bench.
- `pins` is a two-string array reporting the visible near-side ends of the two pins, rearward pin first, then the pin closer to the nose. Use `head` for a grey pin head and `nut` for a pink nut. Inspect the final orientation, checking earlier views where useful.
- `issue` identifies the observed assembly discrepancy in the pins or installed wheels. Use `pin_front_reversed` or `pin_rear_reversed` for the forward or rearward member of this pair, `front_near_missing`, `front_far_missing`, `rear_near_missing`, or `rear_far_missing` for a missing wheel. Use `none` if neither discrepancy occurs. Both runs may use the same code. Only count a missing wheel after the car is presented for inspection. An absent wheel during normal partial assembly does not count.
- `fixed` is a JSON boolean. Use true if the discrepancy was corrected by the last view of the same car, false if it persists. Use null if there was no discrepancy.

## Separate photo records

Match the four independent inspections `A.png`, `B.png`, `C.png`, `D.png` to these records. Each code must occur once. Match the visible state, without trying to associate a still with X or Y.

| Code | Work record |
|---|---|
| 01 | Front wheel fitted but the outer washer and nut have yet to be fitted completely. |
| 02 | The pink pulley between the rear wheels is missing. |
| 03 | The front wheel assembly is visibly skewed. The required parts are present. |
| 04 | A regular nut occupies the front brace position that requires the specified screw. |

Use exactly three top-level fields, `X`, `Y` and `photos`. The value of `photos` is an object keyed by uppercase letters A through D, each mapped to a two-character code string. Array order matters.

## Submission and scoring

Work offline. Write one UTF-8 JSON object to `/workspace/answer.json` (at most 65536 bytes). Use exactly the requested keys with their literal spelling and the specified value types. Omit explanations. Repeated, extra or missing keys, repeated IDs where uniqueness is required, non-finite numbers and invalid JSON fail. Integer answers require JSON integers. Object key order is immaterial. Reward is 1 only for a completely correct response and 0 otherwise. There is no partial credit.
