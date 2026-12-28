# Cross-view defect inventory

D04 Industrial Engineering · II. Hyper-Capacity

The challenge is to maintain one inventory of physical sites across unordered
partial views. In contrast to independent per-image defect classification,
several observations can describe the same defect even when a different part
of the cut is visible. The historical task ID is retained for branch continuity.

## Solvability reason

The images show local surface discontinuities together with openings, ribs,
tooth patterns and part contours. These landmarks allow a solver to orient
each specimen and compare the relative position, shape and extent of a defect
across views. Distinct defects visible simultaneously must stay separate,
while repeated views of a single physical mark contribute once. The target is
an integer with no tolerance, and the independent 3D audit checks the proposed
correspondences against sensor measurements.

## Evidence and limits

- [Source data, grouping, sensitivity and lower bound](repro.md)
- [Astra trial and its limitations](astra/README.md)

The input contains only the original RGB crops. The graded target is derived
from the dataset's per-view annotations and registered depth measurements.
The oracle replays the verified per-specimen totals. Its score tests the
pipeline and does not demonstrate an RGB-only solution. Establishing
uniqueness from RGB alone and testing trained humans remain open.
The author used ChatGPT and Codex for preparation, correspondence analysis,
packaging and verification. No upstream acceptance is claimed.
