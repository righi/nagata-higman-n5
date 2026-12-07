# K-HARD negative-test table

Generated from `tests/results.jsonl` (written by `tests/run_corrupt.py`; per-case verifier output in `tests/logs/<case>.out`, console log `logs/test_suite.out`). Verifier: `verify_certs_v2.py` sha256 689d60e0d53b9903f44b46574068f89e8a1e5b4797955369240658f8b8c286d4.

**63/63 cases behaved as expected.** Corrupted copies live in `tests/tmp/<case>/p<P>/` (copies of K-LCHK/data/p65521 or data/reg_n4_65521; originals untouched).

Expected: `E-XXX` = rejected by input validation with that code, exit 2; `FAIL` = validation passes, verification fails, exit 1; `PASS` = accepted, exit 0; `REJECT` = exit 1 or 2 (legacy tamper criterion).

| # | case | corruption | expected | observed | exit | as expected | message (truncated) |
|---|---|---|---|---|---|---|---|
| 1 | baseline_copy | unmodified copy of p65521 (cert 11-4 re-checked) | PASS | PASS | 0 | yes |  |
| 2 | cert_letter_16 | cert 11-4 row 0, letter := 16 | E-LETTER | E-LETTER | 2 | yes | cert_11-4.json: row 0: letter out of range [0,2): word [16, 0, 0, 1, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 1] |
| 3 | cert_letter_-1 | cert 11-4 row 0, letter := -1 | E-LETTER | E-LETTER | 2 | yes | cert_11-4.json: row 0: letter out of range [0,2): word [-1, 0, 0, 1, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 1] |
| 4 | cert_letter_5 | cert 5-4-3-2-1 (5 rows) row 0, letter := 5 | E-LETTER | E-LETTER | 2 | yes | cert_5-4-3-2-1.json: row 0: letter out of range [0,5): word [5, 1, 0, 3, 0, 2, 1, 1, 4, 0, 2, 0, 3, 0, 2] |
| 5 | kernel_letter_16 | deg12.npz shape 6-4-2 specs[0,0] := 16 | E-LETTER | E-LETTER | 2 | yes | deg12.npz 6-4-2: row 0: letter out of range [0,3): word [16, 0, 0, 1, 0, 2, 0, 1, 2, 1, 1, 0] |
| 6 | kernel_letter_-1 | deg9.npz shape 5-4 specs[0,3] := -1 | E-LETTER | E-LETTER | 2 | yes | deg9.npz 5-4: row 0: letter out of range [0,2): word [0, 1, 0, -1, 1, 0, 0, 1, 1] |
| 7 | cert_wrong_weight | cert 9-3-3 row 0: one letter changed to another valid letter | E-WEIGHT | E-WEIGHT | 2 | yes | cert_9-3-3.json: row 0: word [2, 1, 2, 1, 0, 0, 0, 0, 0, 1, 0, 0, 2, 1, 0] has 8 copies of letter 0, weight lam needs 9 |
| 8 | kernel_wrong_weight | deg10.npz shape 4-3-2-1 specs[0]: letter 0 -> 1 | E-WEIGHT | E-WEIGHT | 2 | yes | deg10.npz 4-3-2-1: row 0: word [2, 1, 0, 3, 2, 1, 0, 1, 0, 1] has 3 copies of letter 0, weight lam needs 4 |
| 9 | cert_cut_zero | cert 11-4 row 0: c1 := 0 (empty first block) | E-CUT | E-CUT | 2 | yes | cert_11-4.json: row 0: cut points [0, 9, 11, 12] not 0 < c1 < ... < c4 < 15 |
| 10 | cert_cut_eq_d | cert 11-4 row 0: c4 := 15 (empty last block) | E-CUT | E-CUT | 2 | yes | cert_11-4.json: row 0: cut points [5, 9, 11, 15] not 0 < c1 < ... < c4 < 15 |
| 11 | cert_cut_ge_d | cert 11-4 row 0: c4 := 99 | E-CUT | E-CUT | 2 | yes | cert_11-4.json: row 0: cut points [5, 9, 11, 99] not 0 < c1 < ... < c4 < 15 |
| 12 | cert_cut_nonincr | cert 11-4 row 0: c2 := c1 (non-increasing) | E-CUT | E-CUT | 2 | yes | cert_11-4.json: row 0: cut points [5, 5, 11, 12] not 0 < c1 < ... < c4 < 15 |
| 13 | kernel_cut_bad | deg11.npz shape 5-3-2-1 specs[0]: c1 := 0 | E-CUT | E-CUT | 2 | yes | deg11.npz 5-3-2-1: row 0: cut points [0, 2, 3, 6] not 0 < c1 < ... < c4 < 11 |
| 14 | cert_lam_nonpartition | cert_11-4.json: lam field := "4-11" (increasing) | E-PART | E-PART | 2 | yes | cert_11-4.json: shape (4, 11) is not a partition (parts must be positive, weakly decreasing) |
| 15 | cert_lam_mismatch | cert_11-4.json: lam field := "10-5" (valid partition, wrong file) | E-PART | E-PART | 2 | yes | cert_11-4.json: lam field '10-5' does not match file name |
| 16 | cert_file_nonpartition | extra file certs/cert_4-5-6.json (non-partition name) | E-EXTRA | E-EXTRA | 2 | yes | certs/cert_4-5-6.json is not a certificate for a partition of 15: [E-PART] certs/cert_4-5-6.json: shape (4, 5, 6) is not |
| 17 | cert_corner_dropped | cert 9-3-3: first corner removed | E-CORNER | E-CORNER | 2 | yes | cert_9-3-3.json: corners [2] != removable corners [0, 2] (increasing) |
| 18 | cert_corner_order | cert 9-3-3: corners reversed | E-CORNER | E-CORNER | 2 | yes | cert_9-3-3.json: corners [2, 0] != removable corners [0, 2] (increasing) |
| 19 | kernel_corner_wrong | deg11.npz shape 5-3-2-1: corners reversed | E-CORNER | E-CORNER | 2 | yes | deg11.npz 5-3-2-1: stored corners [3, 2, 1, 0] != removable corners [0, 1, 2, 3] (increasing) |
| 20 | cert_wrong_children | cert 9-3-3: children[0] := "9-3-2" | E-CHILD | E-CHILD | 2 | yes | cert_9-3-3.json: children ['9-3-2', '9-3-2'] != lam minus corners ['8-3-3', '9-3-2'] |
| 21 | cert_wrong_child_dim | cert 9-3-3: child_dims[0] += 1 | E-DIM | E-DIM | 2 | yes | cert_9-3-3.json: child_dims [5, 7] != stored kernel dims [4, 7] |
| 22 | cert_D_mismatch | cert 9-3-3: D += 1 (rows unchanged) | E-DIM | E-DIM | 2 | yes | cert_9-3-3.json: D = 12 != sum of child dims 11 |
| 23 | cert_rows_ne_D | cert 9-3-3: last row deleted (D unchanged) | E-DIM | E-DIM | 2 | yes | cert_9-3-3.json: 10 rows != D = 11 |
| 24 | cert_dup_row | cert 9-3-3: rows[1] := rows[0] | E-DUPROW | E-DUPROW | 2 | yes | cert_9-3-3.json: duplicated row spec |
| 25 | cert_det_changed | cert 11-4: det_mod_p := det+1 (still in [0,p)) | FAIL | FAIL | 1 | yes | verification summary: result FAIL (see log) |
| 26 | cert_det_out_of_range | cert 11-4: det_mod_p := p | E-RANGE | E-RANGE | 2 | yes | cert_11-4.json: det_mod_p = 65521 outside [0,p) |
| 27 | cert_wrong_p | cert 11-4: p := 65519 in a p65521 directory | E-PMISMATCH | E-PMISMATCH | 2 | yes | cert_11-4.json: stated p = 65519 != 65521 |
| 28 | tower_wrong_p | tower.jsonl start line: p := 65519 | E-PMISMATCH | E-PMISMATCH | 2 | yes | tower.jsonl line 1: p = 65519 != 65521 |
| 29 | dir_p_mismatch | --p 65519 given for directory p65521 | E-PMISMATCH | E-PMISMATCH | 2 | yes | directory name 'p65521' does not match p = 65519 (expected p65519) |
| 30 | p_nonprime | --p 65523 (= 3 * 21841), directory p65523 | E-PRIME | E-PRIME | 2 | yes | p = 65523 is not prime |
| 31 | p_le_15 | --p 13, directory p13 | E-PRIME | E-PRIME | 2 | yes | p = 13 must be > 15 and > top degree 15 |
| 32 | p_ge_2^16 | --p 65537 (prime >= 2^16), directory p65537 | E-PRIME | E-PRIME | 2 | yes | p = 65537 >= 2^16 (outside the proved arithmetic bounds of K-AUDIT) |
| 33 | cert_float_det | cert 11-4: det_mod_p written as 65520.0 | E-JSON | E-JSON | 2 | yes | cert_11-4.json: float 65520.0 in JSON where integers expected |
| 34 | cert_nan_entry | cert 11-4: a row letter replaced by NaN | E-JSON | E-JSON | 2 | yes | cert_11-4.json: non-finite constant NaN in JSON |
| 35 | cert_bool_entry | cert 11-4: a row letter replaced by true | E-SHAPE | E-SHAPE | 2 | yes | cert_11-4.json: row 0 is not a list of 19 integers |
| 36 | cert_str_D | cert 11-4: D written as the string "1" | E-JSON | E-JSON | 2 | yes | cert_11-4.json: field D = '1' is not an integer |
| 37 | kernel_K_float | deg10.npz shape 4-3-2-1: K stored as float64 | E-DTYPE | E-DTYPE | 2 | yes | deg10.npz 4-3-2-1 K: dtype float64 is not an integer dtype |
| 38 | kernel_K_nan | deg10.npz shape 4-3-2-1: K float64 with one NaN | E-DTYPE | E-DTYPE | 2 | yes | deg10.npz 4-3-2-1 K: dtype float64 is not an integer dtype |
| 39 | kernel_specs_float | deg9.npz shape 5-4: specs stored as float64 | E-DTYPE | E-DTYPE | 2 | yes | deg9.npz 5-4 specs: dtype float64 is not an integer dtype |
| 40 | kernel_K_eq_p | deg9.npz first non-empty K: entry := p | E-KRANGE | E-KRANGE | 2 | yes | deg9.npz 2-1-1-1-1-1-1-1: K entry outside [0,p): min 0 max 65521 |
| 41 | kernel_K_gt_p | deg9.npz first non-empty K: entry := p + 7 | E-KRANGE | E-KRANGE | 2 | yes | deg9.npz 2-1-1-1-1-1-1-1: K entry outside [0,p): min 0 max 65528 |
| 42 | kernel_K_negative | deg9.npz first non-empty K (as int64): entry := -1 | E-KRANGE | E-KRANGE | 2 | yes | deg9.npz 2-1-1-1-1-1-1-1: K entry outside [0,p): min -1 max 49140 |
| 43 | kernel_K_shape | deg12.npz shape 6-4-2: last row of K deleted | E-DIM | E-DIM | 2 | yes | deg12.npz 6-4-2: K shape (358, 113) inconsistent with #cols 359 (lift) |
| 44 | kernel_witness_dup | deg10.npz shape 4-3-2-1: wit_rows[1] := wit_rows[0] | E-WITNESS | E-WITNESS | 2 | yes | deg10.npz 4-3-2-1: witness indices not distinct |
| 45 | kernel_witness_range | deg10.npz shape 4-3-2-1: wit_cols[0] := #cols | E-WITNESS | E-WITNESS | 2 | yes | deg10.npz 4-3-2-1: witness index out of range (rows < 460, cols < 444) |
| 46 | kernel_extra_key | deg9.npz: extra array "5-4/K2" | E-KEYS | E-KEYS | 2 | yes | deg9.npz: unexpected arrays ['5-4/K2'] |
| 47 | kernel_missing_key | deg9.npz: array "5-4/specs" removed | E-KEYS | E-KEYS | 2 | yes | deg9.npz 5-4: missing array specs |
| 48 | kernel_truncated | deg13.npz truncated to half its size | E-READ | E-READ | 2 | yes | <dev>/K-HARD/tests/tmp/kernel_truncated/p65521/deg13.npz: canno |
| 49 | kernel_missing_file | deg11.npz deleted from the copy | E-MISSING | E-MISSING | 2 | yes | <dev>/K-HARD/tests/tmp/kernel_missing_file/p65521/deg11.npz mis |
| 50 | cert_truncated | cert_9-3-3.json truncated to half its size | E-READ | E-READ | 2 | yes | cert_9-3-3.json: cannot parse JSON (JSONDecodeError: Expecting value: line 1 column 479 (char 478)) |
| 51 | cert_missing | cert_10-5.json deleted from the copy | E-MISSING | E-MISSING | 2 | yes | 1 certificate(s) missing: ['10-5'] |
| 52 | cert_extra_wrong_degree | extra certificate certs/cert_14.json (partition of 14) | E-EXTRA | E-EXTRA | 2 | yes | certs/cert_14.json is not a certificate for a partition of 15: [E-PART] certs/cert_14.json: shape (14,) has size 14 != s |
| 53 | cert_extra_duplicate | extra file certs/cert_11-4.json.bak | E-EXTRA | E-EXTRA | 2 | yes | unexpected entry certs/cert_11-4.json.bak |
| 54 | cert_extra_noncanonical | extra certificate certs/cert_011-4.json (non-canonical duplicate of 11-4) | E-EXTRA | E-EXTRA | 2 | yes | certs/cert_011-4.json is not a certificate for a partition of 15: [E-PART] certs/cert_011-4.json: shape string '011-4' n |
| 55 | engine_guard_letter | GuardedEngine.rows_from_specs called directly with a letter 16 (bypassing validate_dir) | E-LETTER | E-LETTER | 2 | yes | rows_from_specs 3-2: row 0: letter out of range [0,2): word [16, 0, 0, 1, 1] |
| 56 | engine_guard_table | GuardedEngine.add_base called 4100 times (C table MAXS=4096) | E-TABLE | E-TABLE | 2 | yes | shape table full (4095 >= 4095) |
| 57 | engine_guard_child | GuardedEngine.add_lift with a child id of the wrong shape | E-CHILD | E-CHILD | 2 | yes | add_lift 2-1: child id 0 invalid for corner 0 |
| 58 | n4_baseline | unmodified copy of the n=4 regression tower (full verification) | PASS | PASS | 0 | yes |  |
| 59 | tamper_cert_det | tamper.py #1: cert[20] det_mod_p += 1 | REJECT | FAIL | 1 | yes | verification summary: result FAIL (see log) |
| 60 | tamper_cert_dup_row | tamper.py #2: first cert with D>=2: rows[1] := rows[0] | REJECT | E-DUPROW | 2 | yes | cert_3-1-1-1-1-1-1-1.json: duplicated row spec |
| 61 | tamper_cert_corner | tamper.py #3: first cert with >=2 corners: first corner removed | REJECT | E-CORNER | 2 | yes | cert_2-1-1-1-1-1-1-1-1.json: corners [8] != removable corners [0, 8] (increasing) |
| 62 | tamper_kernel_entry | tamper.py #4: deg8.npz, 4th K with rows>cols: one entry += 1 mod p | REJECT | FAIL | 1 | yes | verification summary: result FAIL (see log) |
| 63 | tamper_kernel_col_dropped | tamper.py #5: deg9.npz, first K with >=2 cols: first column dropped | REJECT | E-WITNESS | 2 | yes | deg9.npz 6-2-1: witness size 6x6 != #cols - dim = 7 |
