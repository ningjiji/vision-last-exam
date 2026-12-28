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
