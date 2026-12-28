# Cross-view defect inventory

D04 Industrial Engineering · II. Hyper-Capacity

The challenge is to maintain one inventory of physical sites across unordered
partial views. Several
observations can describe the same defect even when a different part
of the cut is visible. The historical task ID is retained for branch continuity.

## Solvability reason

Align the four regular rim holes in V21 and V37 by their surrounding texture, use the hub offset to account for depth, and compare local surface breaks relative to those landmarks. The two pits on adjacent grooves in V34 and V36 appear together and must stay separate, while the V23 edge fragment maps onto a longer cut in V18. Given the annotated 2D candidates and fitted image projections, a set of pairwise incompatible observations and a feasible cover of every observation give matching lower and upper bounds on the minimum number of sites. The verifier allows no count error, and the minimum stays fixed under simultaneous shifts of up to 0.4 px per candidate with the documented cameras and radii held fixed.

The pixel margin is a local sensitivity result. It does not bound the error of
a detector operating on the unmarked crops.

## Review guide

- [Visual walkthrough and per-site inventory](visual_audit.md) locates each mark in the original crops, including all single-view and edge cases.
- [Image-plane checks and minimum-cover proof](projection.md) state the conditions for a unique minimum, even if individual matches are uncertain.
- [Measurement provenance and reconstruction](repro.md) explains the original fit, source inventory, full-record replay and 3D bounds.
- [Alternative registrations](refit_pose.md) report held-out errors and a same-image check on a problematic pair.
- [Astra trial and its limitations](astra/README.md)

The reference uses scan-local expert labels and sensor measurements.
Only the RGB crops reach the solver. The 2D checks test the proposed observations
and camera models. They do not prove that an observer will independently locate
all unmarked defects or that no alternative interpretation of a faint mark is
possible. The oracle tests grading by replaying the frozen per-specimen totals.

ChatGPT and Codex assisted with task preparation, analysis, code and documentation.
No upstream acceptance is claimed.
