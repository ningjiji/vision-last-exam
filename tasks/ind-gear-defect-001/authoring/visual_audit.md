# Where to look in the unchanged photographs

Coordinates are reviewer aids in pixels from the upper left, x right and y
down. Inspect the regular openings, ribs, scallops and slots first. Track
irregular interruptions relative to these landmarks as the face turns.
A feature can move relative to a different depth plane, become clipped or
disappear. No locations or markers are supplied to the solver.

## Count by complementary views

Each row starts with complete instances in one crop. The next column lists
only sites missing from that starting image. The ledger gives every repeat.

| Specimen | Start | Additional sites by view | Total |
|---|---|---|---:|
| Four-spoke wheel | [V37](../environment/assets/V37.png) × 12 | V21 adds 9–11 along the outer wall | 15 |
| Tall red bracket | [V28](../environment/assets/V28.png) × 13 | V09 adds 29 on the outer arm and 30 near the base | 15 |
| Slotted face with cuts | [V10](../environment/assets/V10.png) × 15 | None | 15 |
| Toothed end and grooved neck | [V34](../environment/assets/V34.png) × 16 | V36 adds 62–63 and V25 adds 64–65 | 20 |
| Short red bracket | [V19](../environment/assets/V19.png) × 12 | V16 adds 78–82, V22 adds 83 and 85, V24 adds 84 | 20 |
| Helical gear | [V04](../environment/assets/V04.png) × 7 | None | 7 |
| Total | 75 | 17 | 92 |

The starting views alone give a lower bound independent of pose fitting
under the source instance convention. Checking the additions requires
cross-view evidence. See the [2D tests](projection.md) and [3D audit](repro.md).

## Three checks on the pixels

1. **Rotation and depth.** In V21 and V37, the four regular openings on the
   upper rim admit four cyclic alignments. Compare dark texture inside the
   common rim using four homographies. Correlations in cyclic order were
   0.0276, 0.0244, 0.5263 and 0.1713. The winning shift survived 100/100
   seeded trials at each of ±1 and ±2 pixels per coordinate of the opening
   centers. Sites 1, 2, 5 and 8 fall within 1.8 px of their counterparts.
   The recessed spokes have parallax. Using the hub to estimate its direction
   makes the eight shared sites mutual nearest matches transverse to that
   direction among the annotated candidates.
2. **Truncated repeat.** Only four pixels of site 34 remain in V23 at its
   left boundary. Match eight endpoints of four long grooves to V18.
   The local affine fit at red < 200 has a 1.01 px landmark RMS and maps
   all four pixels into the V18 annotation. Across 14 thresholds from 198
   to 224 in steps of two, 12 place all four inside. The remaining two miss
   by at most one pixel. Five other crops show this mark fully.
3. **Adjacent marks.** V34 has pits at (165,248) and (164,261) on adjacent
   grooves. They move to (213,155) and (198,155) in V36. They occur together
   in all six views of that part. The same logic keeps nearby cuts 67 and
   68, and 71 and 72, separate on the short bracket.

Reproduce the first two checks from the task root. The first uses NumPy
and OpenCV. The second uses NumPy, Pillow, SciPy and the source masks.
View pairs, openings and search windows were chosen during the audit.
Fitting uses image pixels and visual landmarks. Testing uses annotations.

~~~sh
python3 authoring/rim.py .
python3 authoring/check_local_registration.py . /path/to/3D-ADAM
~~~

## Singletons and crop boundaries

| Site | Only observation | Retained / original pixels | Visual check |
|---|---|---:|---|
| 13 | V37 (111,323) | 140 / 140 | Outer wall below the rim, distinct from 1 in the same image |
| 30 | V09 (185,500) | 391 / 391 | Low on the outside of the bracket, below 19 and 28 |
| 62 | V36 (424,266) | 135 / 135 | Far right of the toothed perimeter near the crop boundary |
| 64 | V25 (230,249) | 144 / 144 | Near the triangular opening, separate from 65 at (251,235) |
| 84 | V24 (272,54) | 528 / 772 | Upper-right edge of the bracket, separate from 77 at (231,37) |
| 85 | V22 (163,21) | 215 / 215 | Faint mark below 73 at (159,7) in the same crop |

Only site 84 lacks a complete observation. All other partially retained masks
refer to sites with complete evidence elsewhere. For a singleton, check
possible mergers against both visible neighbors and the disjoint-pair tests
in [projection.md](projection.md). A complete mask by itself does not
establish how readily the mark can be recognized.

## Full ledger

Each site appears on one row. A dagger means that the crop truncates the
source mask. The first entry is an inspection starting point. Coordinates
are representative foreground pixels.

### 1M2_B_Hole

[V21](../environment/assets/V21.png) · [V13](../environment/assets/V13.png) · [V37](../environment/assets/V37.png) · [V05](../environment/assets/V05.png) · [V11](../environment/assets/V11.png) · [V31](../environment/assets/V31.png) · [V01](../environment/assets/V01.png)

| Site | Start | Other observations |
|---:|---|---|
| 1 | V37 (146,324) | V21 (231,57), V05 (22,77), V11 (397,94), V01 (72,63) |
| 2 | V37 (64,214) | V21 (370,84), V11 (383,245), V05 (144,2)† |
| 3 | V37 (224,261) | V21 (251,195), V05 (126,168), V11 (290,115), V31 (35,303), V01 (180,123) |
| 4 | V37 (129,238) | V21 (363,188), V05 (184,91), V11 (341,212) |
| 5 | V37 (451,234) | V21 (54,285), V05 (90,358), V31 (255,351) |
| 6 | V37 (292,187) | V21 (254,292), V13 (211,121), V05 (206,231), V11 (184,133), V31 (105,224), V01 (257,199) |
| 7 | V37 (336,173) | V21 (224,323), V13 (177,94), V05 (214,272), V11 (145,111), V31 (151,219), V01 (261,243) |
| 8 | V37 (245,13) | V21 (382,339), V13 (96,205), V11 (103,290), V31 (60,77), V01 (411,196) |
| 9 | V21 (405,378) | V13 (87,249), V31 (65,42) |
| 10 | V21 (142,459) | V05 (249,426) |
| 11 | V21 (91,421) | V05 (182,437) |
| 12 | V37 (362,80) | V13 (76,137), V11 (58,171), V31 (180,121), V01 (363,284) |
| 13 | V37 (111,323) | — |
| 14 | V37 (283,86) | V11 (116,232) |
| 15 | V37 (438,328) | V05 (23,359) |

### 3M1_D_Hole

[V28](../environment/assets/V28.png) · [V17](../environment/assets/V17.png) · [V32](../environment/assets/V32.png) · [V09](../environment/assets/V09.png) · [V03](../environment/assets/V03.png) · [V29](../environment/assets/V29.png)

| Site | Start | Other observations |
|---:|---|---|
| 16 | V28 (122,98) | V09 (69,242), V17 (163,56), V32 (185,116), V03 (166,16), V29 (318,356) |
| 17 | V28 (78,173) | V09 (102,324), V17 (86,98), V32 (269,95), V29 (394,310) |
| 18 | V28 (108,292) | V09 (190,404), V17 (64,214), V29 (416,217) |
| 19 | V28 (141,348) | V09 (196,454) |
| 20 | V28 (214,212) | V17 (287,210), V03 (301,89), V29 (246,379) |
| 21 | V28 (324,256) | V09 (203,295), V32 (67,228), V03 (255,206), V29 (175,275) |
| 22 | V28 (321,344) | V09 (278,351), V32 (130,156), V03 (154,214), V29 (224,184) |
| 23 | V28 (420,126) | V09 (313,69), V17 (359,226), V03 (136,336), V29 (67,156) |
| 24 | V28 (440,218) | V09 (384,124), V17 (326,315), V03 (65,357), V29 (97,78) |
| 25 | V28 (441,375) | V17 (341,466) |
| 26 | V28 (362,401) | V09 (346,366), V17 (280,447), V32 (122,121) |
| 27 | V28 (338,459) | V09 (329,445), V17 (262,485) |
| 28 | V28 (246,406) | V09 (262,451), V17 (192,387) |
| 29 | V09 (77,397) | V32 (248,247) |
| 30 | V09 (185,500) | — |

### 3M2_C_Cut

[V10](../environment/assets/V10.png) · [V23](../environment/assets/V23.png) · [V08](../environment/assets/V08.png) · [V06](../environment/assets/V06.png) · [V18](../environment/assets/V18.png) · [V30](../environment/assets/V30.png)

| Site | Start | Other observations |
|---:|---|---|
| 31 | V10 (148,352) | V08 (149,88), V06 (207,322), V18 (106,154), V30 (333,80) |
| 32 | V10 (94,355) | V08 (190,122), V06 (167,358), V18 (115,102), V30 (375,118) |
| 33 | V10 (93,335) | V08 (179,140), V06 (150,347), V18 (136,102), V30 (362,135) |
| 34 | V10 (149,318) | V08 (126,109), V06 (187,294), V18 (140,164), V30 (308,102), V23 (0,129)† |
| 35 | V10 (144,277) | V23 (33,150), V08 (103,145), V06 (147,269), V18 (186,160), V30 (282,138) |
| 36 | V10 (159,296) | V08 (105,119), V06 (183,274), V18 (162,176), V30 (287,116), V23 (12,165)† |
| 37 | V10 (150,251) | V23 (60,154), V08 (81,162), V06 (128,247), V18 (214,170), V30 (260,156) |
| 38 | V10 (179,235) | V23 (78,179), V08 (49,154), V06 (150,218), V18 (226,202), V30 (228,149) |
| 39 | V10 (148,155) | V23 (171,146), V06 (60,181), V18 (321,177), V30 (192,244), V08 (20,239)† |
| 40 | V10 (194,135) | V23 (193,188), V06 (86,137), V18 (336,230) |
| 41 | V10 (247,128) | V23 (203,240), V06 (116,104), V30 (106,199) |
| 42 | V10 (255,92) | V23 (255,247), V06 (89,73), V30 (63,224) |
| 43 | V10 (82,70) | V23 (277,80), V18 (440,121), V30 (172,365) |
| 44 | V10 (121,53) | V23 (295,115), V18 (453,164), V30 (128,354) |
| 45 | V10 (42,130) | V30 (242,353) |

### 3M2C_D_Hole

[V34](../environment/assets/V34.png) · [V36](../environment/assets/V36.png) · [V25](../environment/assets/V25.png) · [V07](../environment/assets/V07.png) · [V20](../environment/assets/V20.png) · [V12](../environment/assets/V12.png)

| Site | Start | Other observations |
|---:|---|---|
| 46 | V34 (253,86) | V36 (409,232), V25 (83,267), V07 (375,124) |
| 47 | V34 (238,116) | V36 (372,219), V25 (119,253), V07 (339,139) |
| 48 | V34 (224,224) | V36 (268,225), V20 (56,303), V12 (124,6) |
| 49 | V34 (224,269) | V36 (207,221), V20 (52,250), V12 (168,51) |
| 50 | V34 (201,288) | V36 (174,191), V25 (285,156), V07 (179,252), V20 (73,223), V12 (174,92) |
| 51 | V34 (222,320) | V36 (165,228), V12 (200,76) |
| 52 | V34 (83,212) | V25 (297,321), V20 (200,324) |
| 53 | V34 (144,225) | V36 (241,135), V25 (277,228), V07 (179,169), V20 (129,292), V12 (89,90) |
| 54 | V34 (165,248) | V36 (213,155), V25 (282,197), V07 (178,204), V20 (107,264), V12 (120,94) |
| 55 | V34 (164,261) | V36 (198,155), V25 (293,189), V07 (168,212), V20 (108,250), V12 (130,103) |
| 56 | V34 (118,261) | V36 (202,117), V25 (322,219), V07 (137,181), V20 (152,253), V12 (100,132) |
| 57 | V34 (127,307) | V36 (152,125), V25 (351,179), V07 (108,224), V20 (143,201), V12 (143,160) |
| 58 | V34 (79,297) | V36 (174,90), V25 (373,231), V07 (89,172), V20 (196,220), V12 (98,176) |
| 59 | V34 (58,380) | V25 (447,186), V07 (19,223), V20 (214,131) |
| 60 | V34 (86,394) | V36 (63,95), V25 (442,144), V07 (21,264), V20 (185,110), V12 (187,249) |
| 61 | V34 (188,411) | V36 (42,183), V25 (384,78), V20 (84,90), V12 (266,190) |
| 62 | V36 (424,266) | — |
| 63 | V36 (259,94) | V25 (320,306), V07 (142,98), V12 (32,120) |
| 64 | V25 (230,249) | — |
| 65 | V25 (251,235) | V07 (212,167) |

### 4M1_D_Cut

[V19](../environment/assets/V19.png) · [V16](../environment/assets/V16.png) · [V26](../environment/assets/V26.png) · [V24](../environment/assets/V24.png) · [V22](../environment/assets/V22.png) · [V14](../environment/assets/V14.png)

| Site | Start | Other observations |
|---:|---|---|
| 66 | V19 (275,64) | V16 (57,129), V22 (46,220), V24 (121,276), V26 (242,68), V14 (123,275) |
| 67 | V19 (265,113) | V16 (65,67), V22 (92,199), V24 (79,224), V26 (236,137), V14 (118,332) |
| 68 | V19 (261,126) | V16 (70,56), V22 (102,191), V24 (74,211), V26 (232,150), V14 (116,341) |
| 69 | V19 (92,90) | V22 (192,319), V24 (230,134), V26 (62,104), V16 (238,90)† |
| 70 | V19 (169,267) | V16 (194,134), V22 (237,120), V24 (157,68), V26 (149,132), V14 (66,239) |
| 71 | V19 (198,271) | V16 (166,132), V22 (219,97), V24 (134,84), V26 (178,133), V14 (90,245) |
| 72 | V19 (208,274) | V16 (156,134), V22 (214,87), V24 (129,91), V26 (188,132), V14 (99,244) |
| 73 | V19 (292,297) | V22 (159,7) |
| 74 | V19 (268,327) | V24 (91,94), V22 (206,6)† |
| 75 | V19 (202,322) | V24 (144,52), V22 (244,50)† |
| 76 | V19 (126,310) | V22 (282,100), V24 (202,17) |
| 77 | V19 (112,270) | V24 (231,37) |
| 78 | V16 (166,311) | V14 (102,71) |
| 79 | V16 (191,310) | V14 (74,72) |
| 80 | V16 (213,342) | V14 (74,33) |
| 81 | V16 (134,315) | V14 (138,73) |
| 82 | V16 (190,265) | V14 (57,115) |
| 83 | V22 (21,141) | V26 (297,37), V14 (189,219) |
| 84 | V24 (272,54)† | — |
| 85 | V22 (163,21) | — |

### HelicalGear2_A_Hole

[V04](../environment/assets/V04.png) · [V02](../environment/assets/V02.png) · [V33](../environment/assets/V33.png) · [V35](../environment/assets/V35.png) · [V15](../environment/assets/V15.png) · [V27](../environment/assets/V27.png)

| Site | Start | Other observations |
|---:|---|---|
| 86 | V04 (213,208) | V02 (83,194), V35 (85,206), V15 (61,38), V27 (222,126) |
| 87 | V04 (214,141) | V02 (140,186), V35 (132,182), V15 (55,101), V27 (184,88), V33 (3,62)† |
| 88 | V04 (132,180) | V02 (104,108), V33 (85,76), V35 (44,151), V15 (132,63), V27 (152,174) |
| 89 | V04 (77,151) | V02 (140,60), V33 (101,130), V35 (33,89), V15 (190,95), V27 (88,185)† |
| 90 | V04 (92,102) | V02 (193,74), V33 (53,156), V35 (84,65), V15 (177,148), V27 (63,138) |
| 91 | V04 (170,106) | V02 (178,143), V35 (131,130), V15 (99,140), V27 (127,93), V33 (6,104)† |
| 92 | V04 (145,63) | V02 (240,131), V35 (157,69), V15 (130,189), V27 (68,63) |
