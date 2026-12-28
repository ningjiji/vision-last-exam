# Surface refit and correspondence sensitivity

From the task directory, run the raw audit in [repro.md](repro.md) first.
With the same source tree, reproduce [the full output](refit_pose.txt) using

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python3 authoring/refit_pose.py --raw /path/to/3D-ADAM
```

The recorded run used Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0 and Pillow
13.0.0. Seeds and sampling rules are fixed. Floating-point results may vary
across builds. All analyses below are supplementary. The submitted reference
and grader use the original measurement procedure.

## What was fit independently

[The refit](refit_pose.py) starts from the 37 hashed, organized PLYs.
Only the specimen, scan number and raw geometry with support colors enter
the pose estimation. For each specimen, all five poses per scan are computed
before masks, saved poses or site assignments are used for validation.
It shares the turntable assumption, scan order and approximate placement
cues with the original fit. This is a second estimate from the same sensors.

1. Re-estimate the green support plane with a fresh random sample. Estimate
   its orientation by minimizing trimmed square extent within 11 degrees
   of the nominal 45-degree scan step. For the repositioned bracket, add
   180 degrees for scans 17 and 20 and use a coarse 22 mm lateral correction
   on scan 17. For the gear scans 0 and 5, use the bore region and the
   nominal turn plus 3 degrees because the mat is sparsely observed.
2. Split the object surface into five sets of 12 by 12 pixel tiles. For each
   rotation of the split, exclude one set plus a guard pixel from fitting
   correspondences. The initial support estimate is common to the splits.
3. Start with in-plane registration to a different anchor for **each**
   specimen, then run two simultaneous rounds of robust 6-DOF point-to-plane
   alignment. Each view fits against the other views of its specimen.
   No defect points are selected as landmarks. Unlabelled surfaces can
   contain defects.
4. For each sampled held-out point measure Euclidean distance to the nearest
   training point from **another** scan. Evaluate the coarse, submitted and
   refitted poses on exactly the same pairs of point sets. These tiles were
   withheld from the new ICP. The original fit could have used them.
   Sampling density, occlusion and non-overlap contribute to the distances.
   The 2 mm summary measures coverage only. It is neither a pose error
   bound nor a scoring tolerance.

The 855,929 held-out surface samples across the six specimens give the
following pooled results.

| Geometry | Median (mm) | 90th percentile (mm) | Within 2 mm |
|---|---:|---:|---:|
| Support initialization | 0.486 | 2.591 | 86.4% |
| Submitted poses | 0.359 | 1.279 | 93.8% |
| Second fit | 0.361 | 1.296 | 93.8% |

## Do the identities survive a different fit?

After pose estimation, verify the hashes of 428 mask files, check crop
intersection and recompute the full-mask 3D medians of all 385 visible
observations from raw points. Use the same three Ward linkage heights
(8, 8.25 and 8.5) in each of the five fits. The held-out split only concerns
surface registration. No mask observations are dropped from the comparison.

The script reports the number of sites and the number of unordered pairs
whose same-site status differs from the submitted partition. A successful
count alone can conceal changed links.

- Ordinary Ward preserves the total in all 15 settings and every link in
  nine. In splits 2 and 4 at every height it assigns two separate V34
  observations to one site. There are 11 changed pair decisions in each of
  those settings.
- A diagnostic that greedily vetoes merges with repeated views can strand
  one observation and give one extra site in the same six settings.
- A simultaneous one-to-one assignment recovers all links in all 15
  settings. For each photo, estimate each Ward site's centroid from other
  photos, using its own center only for a site seen exclusively there.
  Minimize total squared 3D distance by assigning the photo's masks to
  distinct sites. This consumes the number of clusters obtained by Ward,
  without supplying the expected count or the submitted labels.

In V34 the two complete masks numbered 9 and 10 have 159 and 230 pixels.
Their representative pixels are (165, 248) and (164, 261). The same pair
is jointly annotated in V36, V25, V07, V20 and V12. Joint visibility gives
a direct check against assigning both observations to one site under the
dataset's instance interpretation.

For each one-to-one assignment, forbidding each selected edge in turn
and re-solving gives the cost of the next best assignment. The smallest
gap across views and settings was 21.779 mm² in total squared distance.
This establishes a strict optimum for the fixed candidate centroids in
each tested assignment. Alternative site inventories are outside that
calculation.

These are retrospective robustness checks with shared raw data and
registration priors. They do not certify absolute pose accuracy, establish
the completeness of the upstream annotations or guarantee identification
of all sites from unmarked RGB crops.
