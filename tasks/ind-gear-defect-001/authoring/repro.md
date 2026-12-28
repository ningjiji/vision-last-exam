# How to audit the physical defect count

This is reviewer material. Keep it outside the solver's workspace. The script
runs offline with Python 3.10+, NumPy, SciPy and Pillow. From the task folder,
run either command below.

```bash
python3 authoring/recompute.py
python3 authoring/recompute.py --raw /path/to/3D-ADAM
```

The first command checks the 37 supplied PNGs by SHA-256 and repeats the
clustering from registered 3D centers. It compares the resulting partition to
the saved links without reading the test key. The second command also verifies
all 502 original source files and recomputes crop membership and 3D centers.
For that mode, place the files listed under each `path` in `scans.json` in their
original directories under the given root. The [dataset revision](https://huggingface.co/datasets/pmchard/3D-ADAM/tree/ed7530023e03173d304b7d6ab51a6ee4796ba7f7)
contains the 37 RGB images, 37 organized point clouds and 428 instance masks
used here. See [the paper](https://arxiv.org/abs/2507.07838) for how the
authors annotated the MechMind Nano scans. See [NOTICE](../NOTICE) for
attribution and license terms.

## What was measured

Each dataset part instance represents one specimen. A mask contributes an
observation when at least one foreground pixel falls inside the crop.
The crop bounds are left, top, right exclusive and bottom exclusive in
original image pixels. The optional raw audit checks that the supplied RGB
pixels match that rectangle exactly. In the manifest, `area` and `inside`
are full and retained foreground pixel counts. Each visible mask has a
representative pixel `xy` in the crop, zero-based from the upper left.

For each specimen, the support plane and rotation of the support square
provided an initial camera alignment. The registration used the nominal
scan angle and manual corrections for some views, including reorientation
of the smaller bracket and bore centering on the gear. Point-to-plane
iterative closest point refinement used a reference scan for each specimen.
The audit holds these fitted poses fixed. For a camera point in meters,
its registered row vector in millimeters is `(point * 1000) @ R + T`.
The script takes the coordinate-wise median of the valid transformed
points in the complete original mask. Using the full mask keeps a cropped
sliver of a longer cut from shifting its estimated location. The manifest
stores these medians in `xyz_mm` to four decimal places.

Within each specimen, Ward clustering of these points gives the same
groups at linkage heights 8, 8.25 and 8.5. With raw data the script also
checks that expanding the measurement region by one or two pixels leaves
all links unchanged. These are sensitivity checks on the selected poses
and cut heights. Each `group` is a derived physical identity. The dataset
supplies scan-local instance masks. The audit does not establish that a
solver using RGB alone can uniquely reproduce every identity.

| Specimen | Visible observations | Distinct sites | One view | Full masks there |
|---|---:|---:|---|---:|
| 1M2_B_Hole | 60 | 15 | V37 | 12 |
| 3M1_D_Hole | 56 | 15 | V28 | 13 |
| 3M2_C_Cut | 73 | 15 | V10 | 15 |
| 3M2C_D_Hole | 87 | 20 | V34 | 16 |
| 4M1_D_Cut | 69 | 20 | V19 | 12 |
| HelicalGear2_A_Hole | 40 | 7 | V04 | 7 |
| Total | 385 | 92 | Six specimens | 75 |

Of 428 scan-local masks, 374 fall entirely inside their crop, 11 partly
intersect it and 43 fall outside. Of the 92 derived sites, 91 have at least
one complete mask in the supplied crops. Group 84 appears only in V24,
where mask 5 retains 528 of 772 pixels. It counts once under the visible
defect rule. Even without any cross-view alignment, the six views above
give a lower bound of 75 because each depicts a different specimen and
each complete mask in a single view identifies a distinct defect.

## Ground truth provenance and validation from the full selected records

The source is the [pinned 3D-ADAM dataset](https://huggingface.co/datasets/pmchard/3D-ADAM/tree/ed7530023e03173d304b7d6ab51a6ee4796ba7f7).
[McHard et al., sections 3.1–3.2](https://arxiv.org/html/2507.07838v1#S3.SS2)
describe the organized Nano scans, pixel-to-point correspondence and manual
annotation of defects on the Nano images by an expert. The source labels
are per-view judgments made on RGB. Depth is a separate sensor measurement.
The source gives neither the fitted task poses nor the cross-view identity
groups. These are derived here. No model prediction defines the reference.

The first script above checks the fixed-pose calculation. The supplementary
[pose replay](replay_poses.py) reconstructs those poses directly from raw
scans. The [alternative fit](refit_pose.md) changes the estimation method
and tests it against object surfaces withheld from that fit. None of these
scripts reads the grader, solution or answer file.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python3 authoring/replay_poses.py --raw /path/to/3D-ADAM --index /path/to/dataset-info.json
python3 authoring/refit_pose.py --raw /path/to/3D-ADAM
~~~

The optional index is the [dataset API response](https://huggingface.co/api/datasets/pmchard/3D-ADAM/revision/ed7530023e03173d304b7d6ab51a6ee4796ba7f7)
with the revision SHA and file list under siblings. The audit used the
cached release listing, which includes all six relevant directory prefixes.
It is limited to the 37 selected scans. Omitting the index still checks
the local mask directories against the manifest, but skips the upstream
listing comparison. The raw files and dataset index are reviewer inputs
and are never supplied at evaluation time.

### From sensors to the frozen totals

1. **Inventory.** For each selected specimen and scan number, match the
   image, cloud and the entire set of filenames with its exact Nano prefix
   in defect_masks. The listing, manifest and local mask sets agreed.
   All 37 images, 37 clouds and 428 masks passed SHA-256 checks. The original
   RGB rectangles match the supplied images pixel for pixel. The fixed-pose
   audit also checks mask sizes, crop areas, visible non-overlap and that
   each representative pixel lies on its own foreground.
2. **Original camera fit.** Use the green support in each colored PLY,
   robust plane estimation, the trimmed square outline and nominal 45°
   steps. The original reference scans in table order were 10, 0, 10,
   12, 4 and 12. The replay explicitly supplies the original manual seeds
   for the repositioned bracket, gear bore and lateral offsets in its
   initial function. It rounds the plane normal to four decimals and the
   support origin to three as in the original fit. Point-to-plane ICP uses
   sampled surface points and normals, with yaw and planar translation only
   on short-bracket scans 0 and 17. No masks, stored pose matrices or site
   assignments enter the fit. On the recorded run all 37 reconstructed
   rotations and translations matched the saved entries exactly. This
   establishes reproducibility, not absolute camera accuracy.
3. **Mask measurements.** Use the organized PLY sample at each original
   foreground pixel, excluding invalid points and zeros. Every mask had
   at least 36 valid samples. The medians of transformed points matched
   every saved visible center within 0.00006 mm per coordinate, a check
   on stored precision. This small number is not physical sensor error.
4. **Reconstruction in both orders.** Ward linkage at 8.25 on the 385
   retained observations recovers the six totals in the table above.
   Comparing every within-specimen pair for shared membership reproduces
   the stored partition without using those labels to cluster. Clustering
   **all 428 masks first** gives 94 groups, two seen only outside the crops.
   Restricting these groups to the released crops recovers exactly the same
   385-observation partition and 92 visible sites. The separate fixed-pose
   replay tests three margins at each of three linkage heights.

See [recorded output](replay_poses.txt) and the [independent surface checks](refit_pose.md).
Five alternative fits times three heights preserve the count in every
case. Six settings change a local assignment on V34. Enforcing the
one-instance-per-site constraint in each photo recovers all submitted
links in all 15 settings. The alternative fit uses the same captures and
approximate acquisition priors. It supplies a sensitivity test rather
than new physical labels.

### Count bound without a clustering threshold

Use measured centers in millimeters. Assume distinct annotations within
one photo denote different sites, and bound the diameter of the observations
of one site by D. For every D between 7 and 15 mm the minimum feasible
inventory is 92. This claim can be checked independently of the saved IDs.

- **At least 92.** Connect same-specimen observations no farther than
  15 mm apart. A site cannot cross connected components. In each component,
  count the largest number of observations coming from a single photo.
  Adding these lower bounds gives 15, 15, 15, 20, 20 and 7. Smaller D
  can only make the constraints stricter.
- **At most 92 needed.** The reconstructed groups cover all observations
  without a same-photo collision. Their largest measured diameter is
  under 6.88 mm. This gives a feasible cover already at 7 mm.
- **Error margin.** Fix D at 11 mm. Even if every measured center moves by
  up to 2 mm in Euclidean distance, pair distances change by at most 4 mm.
  The cover remains feasible and the perturbed graph cannot connect
  different original 15 mm components. Thus the minimum stays the same.
  This is a conditional stability bound. Held-out surface distances are
  empirical checks and cannot guarantee a 2 mm bound on every center.

The diameter interval was checked retrospectively. It is distinct from
the Ward linkage heights and the verifier has zero count tolerance.
This argument establishes a minimum consistent inventory given the stated
observations. It does not preclude arbitrarily splitting tracks, prove
source annotation completeness or assume access to depth at solve time.
The [separate 2D proof](projection.md) uses image coordinates, and the
[visual ledger](visual_audit.md) identifies the decisive regions.
