# K-LCHK certificate format (KLCHK-cert-1) and what the verifier checks

One tower directory per prime: `data/p65521/` and `data/p65519/`.

## Files
| File | Contents |
|---|---|
| `deg8.npz` | base degree d_0 = 8. Per λ ⊢ 8 (key prefix `lam|`): `K` (f × d, e_T coordinates; column order = SYT codes in increasing order, code = row word in base 16), `specs` (rows × (8+4) int32: the word, then the 4 cut points), `wit_rows`, `wit_cols` (the witness minor) |
| `deg9.npz … deg14.npz` | per μ ⊢ d: `K` = G (D × d) in lifted coordinates, `corners` (removable corners, 0-indexed rows, increasing), `specs`, `wit_rows`, `wit_cols`. Lifted coordinate order: corners in increasing order, and within corner a the basis of the child μ − ε_a in its own order |
| `certs/cert_<λ>.json` | for each λ ⊢ 15: `p`, `n`, `deg`, `corners`, `children`, `child_dims`, `D`, `rows` (D explicit row specs: 15-letter word + 4 cut points), `det_mod_p`, `base` |
| `tower.jsonl` | production log: one line per shape, with dims, ranks, witness det, sha of K, timing |

**Row spec semantics.** A spec (w_1..w_d, c_1<c_2<c_3<c_4) denotes the integer relation s_5(u_1,…,u_5), with u_1 = w[0:c_1], u_2 = w[c_1:c_2], …, u_5 = w[c_4:d]: the sum over all 120 orders of the five blocks (with multiplicity), letters 0-indexed. Every spec is therefore an element of R_d ⊂ I_d. The row is ⟨relation, basis vector⟩ mod p for each column.

## verify_certs.py
**Recomputes:**
1. **Every row of every stored kernel**, at every degree 8..14, from its explicit spec. The lifted rows are evaluated through the whole tower below, using the stored lower-degree K matrices.
2. For each shape:
   - rows·K = 0 exactly;
   - K contains an identity block (rank K = d);
   - the stored witness rows × cols minor of size (#cols − d) has det ≠ 0 mod p, computed by plain numpy Gaussian elimination (no FFPACK).
   - Together these prove span K = ker(rows). This is the full-kernel witness required by K-LREV item 4b.
3. That the corner list is exactly the set of removable corners (recomputed), and that #lifted columns = Σ child dims.
4. For each λ ⊢ 15:
   - corners = all removable corners;
   - D = Σ child dims;
   - the D × D matrix B of the certificate's rows is rebuilt, and det(B) ≠ 0 mod p by numpy elimination AND by FFPACK, equal to the stored value.
5. That p is a prime > 15.
6. All 176 λ ⊢ 15 have a certificate. Missing ones are listed.
7. Spot checks: random rows at every level, and at least one row per certificate, are re-evaluated by an **independent pure-Python chain-form evaluator** (`lchk/pyeval.py`, base pairing = K-CHK's pure-Python `pair_word`), and must equal the C engine's values.

**Trusts:**
- the mathematics (DERIVATION-L.md);
- the C engine `lchk/lift.c` for the full row evaluation (validated by gates T1, T2, the regressions, and the spot checks of item 7);
- numpy int64 arithmetic.

It does **not** trust the eliminator that produced K (kernels come from our own numpy Gauss–Jordan, and the witness is checked separately), nor any RNG: rows are explicit.

**Not re-derived by the verifier:** the choice of rows. Any rows are sound.
