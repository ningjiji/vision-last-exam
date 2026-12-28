# Which edges close together?

A flexible print consists of 20 equilateral triangular panels. The photograph `/workspace/net.png` shows the flat part. Each cyan number and short stroke marks one free boundary edge. All shared interior edges are permanent hinges. The photograph `/workspace/folded.png` shows the intended convex regular icosahedron.

A fabricator needs to fit matching clips to **every** pair of free edges that will coincide over their entire length after folding. Recover all of those pairs. Edges that only meet at a vertex do not qualify. Do not detach, stretch or exchange panels. Ignore perspective distortion, hinge width and manufacturing deviations. Solve for the ideal regular solid.

## Answer

Submit a single key `pairs`. Its value is an array of exactly 11 arrays, each containing two distinct integer edge numbers. Use every integer from 1 through 22 exactly once. The order within a pair and the order of the pairs have no effect on the result.

## Submission and scoring

Work offline. Write one UTF-8 JSON object to `/workspace/answer.json` (at most 65536 bytes). Use exactly the requested keys with their literal spelling and the specified value types. Omit explanations. Repeated, extra or missing keys, repeated IDs where uniqueness is required, non-finite numbers and invalid JSON fail. Integer answers require JSON integers. Object key order is immaterial. Reward is 1 only for a completely correct response and 0 otherwise. There is no partial credit.
