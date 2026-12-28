# Cross-view checks using 2D image coordinates

Run `python3 authoring/projection_audit.py . --jitter 10` from the task folder
with NumPy, SciPy and Pillow. The JSON on stdout lists every per-view
assignment, every non-coincident pair test and the perturbation results.
Values below use NumPy 2.3.5 and SciPy 1.17.0.

## Scope and inputs

The question here is whether the proposed links agree with the geometry
of the 2D landmarks. This is conditional on the specimen groupings, the
visible candidate locations (`xy`), track memberships and visibility recorded
in `scans.json`. The program reads crop dimensions and does no automated
defect detection. The coarse yaw and tilt seeds are exploratory estimates
based on the photos and track layouts. They were chosen with the annotations
available. Camera fitting uses no depth, registered centers or stored poses.

For each specimen, the camera model is a scaled orthographic projection of
one latent point per repeated track. Fit by minimizing the sum of squared
pixel residuals, plus squared changes of rotation vectors from the seeds
weighted at 6 pixels per radian and scale departures from unity weighted at
200 pixels per unit. These regularizers stabilize sparsely observed views.
Pixel centers approximate visible marks. They need not follow an exact
rigid point, especially on elongated cuts and at crop boundaries.

## Cross-checks

| Specimen | Repeated observations | Nearest match | One-to-one match | Smallest assignment gap (px) | Co-visible pairs | Disjoint pairs | Max separate / min merged RMS (px) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1M2_B_Hole | 59 | 59 | 59 | 9.02 | 96 | 9 | 1.99 / 27.70 |
| 3M1_D_Hole | 55 | 55 | 55 | 25.18 | 101 | 4 | 2.58 / 51.59 |
| 3M2_C_Cut | 73 | 72 | 73 | 13.02 | 105 | 0 | — |
| 3M2C_D_Hole | 85 | 85 | 85 | 20.12 | 180 | 10 | 3.58 / 13.90 |
| 4M1_D_Cut | 67 | 65 | 67 | 2.39 | 150 | 40 | 3.02 / 14.29 |
| HelicalGear2_A_Hole | 40 | 40 | 40 | 81.78 | 21 | 0 | — |

**Reassignment.** Exclude the entire tested track from the camera fit.
For each of its target views, use its other observations to predict a point
or, with only one source view, an epipolar line. Score every candidate in
the target view, including singletons, by distance to this point or line.
Three independent nearest matches disagree with the audit (V23 site 34
prefers 36, V19 site 73 prefers 77, V24 site 76 prefers 77). The minimum
sum of distances with no shared detections recovers all 379 repeated
observations in 37 views. Forbid each winning edge in turn and re-solve.
The smallest gap to a competing assignment is 2.39 summed pixels at V24.
Each row has its own fit using other tracks, including their target-view
links. This tests local consistency given which tracks appear in a view.

**Could two tracks represent one site?** Of 716 within-specimen pairs,
653 co-occur in at least one view and would violate the one-distinct-site
per annotated instance assumption if merged. For each of the other 63
pairs, refit cameras excluding both tracks. Compare the best fit of two
separate points with the best fit of one shared point on the same cameras.
RMS is the square root of summed squared Euclidean pixel residuals divided
by observation count. The largest separate RMS is 3.576 px (sites 52 and
62), while the smallest merged RMS is 13.899 px (48 and 64). These checks
include the singleton sites.

For fixed cameras and fixed memberships, each RMS is distance to the linear
projection model with offsets, normalized by the square root of observation
count. The triangle inequality bounds its change by 5 px if every input
point moves at most 5 px in Euclidean distance. The two ranges thus remain
disjoint under that conditional perturbation. This is a sensitivity bound,
not a measurement of actual localization error.

**Refitting stress test.** Ten seeded trials add independent uniform offsets
of up to one pixel per axis to every landmark and repeat the camera fits.
The 630 pair tests give separate RMS at most 4.13 px and merged RMS at least
13.36 px. Assignment agrees on 3,778 of 3,790 repeated observations and
364 of 370 views.
All six changed views are V24. Each assigns track 76 to the observed 77
and track 77 to the observed 84. Inspect V24 near (202,17), (231,37) and
(272,54), especially the bore edge, against V19 and V22. Thus geometric
assignment alone can be sensitive even when the merge test is stable.

The pair check challenges whole-track mergers. Neither test excludes
alternative splits and simultaneous reassignments, latent missed defects,
or errors in the supplied candidate inventory. The assignment problem
fixes the number of visible repeated tracks by construction. The scores
therefore cannot by themselves establish an exact count from bare RGB.
None of these pixel diagnostics is a grading tolerance.

## Minimum-cover certificate in a fixed image model

Run `python3 authoring/count_certificate.py .` with the script above alongside
it. The question now is how few sites could explain **all** candidate pixels,
even if associations are changed simultaneously. A cover assigns each
observation to one site of its specimen. Each site projects to within a
specified Euclidean radius of all its observations and can be used at most
once per image. This check freezes one set of cameras per specimen fitted
to the proposed repeated tracks. Its bounds apply only to those cameras.

| Specimen | Candidates | Minimum sites | Sufficient radius interval in px | Limiting pair |
|---|---:|---:|---:|---|
| 1M2_B_Hole | 60 | 15 | 2.32 to 22.68 | 8 and 14 |
| 3M1_D_Hole | 56 | 15 | 2.98 to 17.30 | 20 and 29 |
| 3M2_C_Cut | 73 | 15 | 10.23 and up | All 15 in V10 |
| 3M2C_D_Hole | 87 | 20 | 3.09 to 9.29 | 54 and 56 |
| 4M1_D_Cut | 69 | 20 | 2.79 to 4.04 | 73 and 81 |
| HelicalGear2_A_Hole | 40 | 7 | 1.43 and up | All 7 in V04 |

The interval endpoints are rounded inward. They summarize the data fit,
not independently calibrated camera uncertainty.

**Upper bound.** Fit one point to each reference track by minimizing its
largest projection error. The script evaluates the actual residuals, so
an attained fit suffices even if the optimizer stops short of the minimum.
This yields a cover of all 385 observations by 92 points. The large
radius for 3M2_C_Cut comes from site 34, whose V23 fragment sits at the
crop edge. A representative pixel of an elongated cut can move along
the cut between views.

**Lower bound.** The script lists 92 witnesses indexed by image and
track. These were selected by searching for pairwise incompatibilities.
Once the cameras and witness pixels are fixed, the following test uses
no presumed inequality between track IDs. Different specimens count
separately and two distinct co-visible instances cannot be one site.
For a remaining pair, subtract the fitted image translations from the
pixels to obtain vectors u and v. Let A and B be the two 2-by-3 projection
matrices. Choose 2-vectors a and b satisfying
`aᵀ A + bᵀ B = 0` from the left nullspace of the stacked matrix.
If both observations were projections of the same point to within r
pixels, the triangle inequality would imply
`|aᵀ u + bᵀ v| ≤ r (‖a‖ + ‖b‖)`.
At radii in the table this fails for every such witness pair.
Consequently each witness needs a distinct site. Combined with the
explicit cover, this proves the minimum count in the stated model.
It does not require a unique minimizing assignment.

For example, take 3.5 px on five specimens and 11 px on 3M2_C_Cut.
The certificate still holds with those cameras fixed if each observed
pixel is moved by at most 0.4 px in Euclidean norm. The upper-bound
residuals can rise by at most 0.4 px and the lower-bound exclusion
thresholds can fall by at most 0.4 px. This is a local sensitivity
calculation. A radius of 5 px on 4M1_D_Cut already loses the particular
witness exclusion for 73 and 81. A minimum-cover result cannot prove that
the physical scene realizes that minimum, identify unmarked defects,
rule out an alternative camera fit, or exclude gratuitous splits into
more sites. The raw sensor check and visual inspection remain important.
