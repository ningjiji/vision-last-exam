# Reconcile the inspection reports

Eight camera views in `/workspace/A.png` through `/workspace/H.png` show the same face of a single rigid, 11-tooth printed spur gear. The fixture rotated in 45-degree steps between indexed poses and was photographed at two inclinations. The order is shuffled, some poses are omitted and the views have not been mirrored.

Each cyan arrow singles out **one tooth** for a damage report. The tip of the arrow points inward from outside the rim. Count only the teeth indicated by the arrows, even if you can see other damage. Two reports are duplicates precisely when they mark the same physical tooth. Ignore whether they seem to mark slightly different regions on that tooth.

Partition the reports into groups. Include a one-member group for any tooth reported just once. Give the number of distinct reported teeth.

## Answer

- `count` is an integer equal to the number of groups.
- `groups` is an array of nonempty arrays of uppercase report letters. Each of A through H occurs exactly once. The order of groups and the order of letters in each group do not matter.

## Submission and scoring

Work offline. Write one UTF-8 JSON object to `/workspace/answer.json` (at most 65536 bytes). Use exactly the requested keys with their literal spelling and the specified value types. Omit explanations. Repeated, extra or missing keys, repeated IDs where uniqueness is required, non-finite numbers and invalid JSON fail. Integer answers require JSON integers. Object key order is immaterial. Reward is 1 only for a completely correct response and 0 otherwise. There is no partial credit.
