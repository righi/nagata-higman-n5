# K-LOW: which checks make the stored lower-degree data sufficient

Notation as in `writeup/N5-v2/paper_src.tex` (§§3–7). p = 65521 (prime, > 15). Letters 0..ℓ−1 (0-indexed rows).
J_d = F_p-span of all a·s_5(u_1,…,u_5)·b of degree d. HW_μ(·) = weight-μ vectors killed by all e_i.

## 1. What the stored data define (interpretation fixed once, used everywhere)
For each μ ⊢ d, 8 ≤ d ≤ 14, the file `deg{d}.npz` gives K_μ ∈ F_p^{c_μ × d_μ} and witness spec rows.
Define vectors ξ^μ_1..ξ^μ_{d_μ} ∈ W_d ⊗ F_p recursively ("raw coordinates" η^μ_1..η^μ_{c_μ}, then ξ^μ = η^μ·K_μ):
- **base kind** (all μ ⊢ 8, and the 34 degree-14 shapes with `kind = base`): η^μ_j = e_{T_j}, where T_1, T_2, … are the
  standard tableaux of shape μ sorted by increasing code (code = row word of T, base 16, entry 1 most significant).
- **lift kind** (all other shapes, degrees 9–14): with a_1 < … < a_r **all** removable corners of μ and ν_t = μ − ε_{a_t},
  η^μ = ( v_{a_1}(ξ^{ν_1}_1), …, v_{a_1}(ξ^{ν_1}_{d_{ν_1}}), v_{a_2}(ξ^{ν_2}_1), … ),  so c_μ = Σ_t d_{ν_t};
  v_a is the right-append lift of paper Definition 5.2 (`def:lift`), D(b) = (ν_b − b) − (ν_a − a) − 1.
- N_μ := span(ξ^μ_k) = η^μ(col K_μ).

The degree-15 certificate for λ uses exactly these ξ^{μ_j} (μ_j = λ − ε_{a_j}, all corners, increasing) as the
h_{j,k} of Theorem L.

## 2. Checks performed by K-LOW for every stored shape μ (8 ≤ d ≤ 14; 463 shapes)
Let W ⊂ {stored spec rows of μ} be the stored witness rows, |W| = c_μ − d_μ.
- **C0 (rows are relations).** Each spec in W is a word of length d with letters in [0, ℓ(μ)) and weight μ, and cut
  points 0 < c_1 < c_2 < c_3 < c_4 < d. Hence r = s_5(w[0:c_1], …, w[c_4:d]) ∈ J_d (a = b = empty).
- **C1 (corners/dimensions).** The stored corner list equals the list of all removable corners of μ, increasing
  (recomputed); c_μ = Σ_t d_{ν_t} (= number of rows of K_μ), with d_ν the number of columns of the stored K_ν;
  for base kind, c_μ = f_μ = |SYT(μ)| (own enumeration).
- **C2 (entries).** A_W[i, j] = ⟨r_i, η^μ_j⟩ mod p, computed by the K-LOW evaluator from the spec of r_i and the
  stored K_ν of all shapes below (recursively, through the interpretation of §1).
- **C3.** A_W · K_μ ≡ 0 (mod p), exactly.
- **C4.** Some d_μ rows of K_μ form the identity matrix (so rank K_μ = d_μ).
- **C5.** The (c_μ − d_μ)-square submatrix A_W[:, wit_cols] has nonzero determinant mod p (computed by K-LOW's own
  elimination; cross-checked by a second, library eliminator), so rank A_W ≥ c_μ − d_μ.

## 3. Lemma (what C0–C5 imply)
**Claim (★_d).** If C0–C5 hold for every shape of degrees 8..d, then HW_μ(J_d^⊥) ⊆ N_μ for every μ ⊢ d.

*Proof (induction on d).* Let X_μ = span(η^μ_j) and N^W_μ = {x ∈ X_μ : ⟨r, x⟩ = 0 ∀ r ∈ W}.
1. N^W_μ = η^μ(ker A_W): an element of X_μ is x = Σ_j g_j η^μ_j, and ⟨r_i, x⟩ = (A_W g)_i. (No injectivity of η^μ is needed.)
2. By C3, col K_μ ⊆ ker A_W; by C5, dim ker A_W ≤ c_μ − (c_μ − d_μ) = d_μ; by C4, dim col K_μ = d_μ. Hence
   ker A_W = col K_μ and N^W_μ = η^μ(col K_μ) = N_μ.
3. Base kind: X_μ = span{e_T} = HW_μ(W_d ⊗ F_p) (paper Lemma 4.2(d) `lem:G2`, p > d). By C0, W ⊂ J_d, so
   HW_μ(J_d^⊥) ⊆ X_μ ∩ W^⊥ = N^W_μ = N_μ.
4. Lift kind: by C1 the corner list is complete, so by the tower lemma (paper Lemma 7.1 `lem:tower`, with S_d = W and the
   children N_ν, which satisfy (★_{d−1}) by induction), HW_μ(J_d^⊥) ⊆ {x ∈ Σ_t v_{a_t}(N_{ν_t}) : x ⊥ W} = N^W_μ = N_μ.
   (Σ_t v_{a_t}(N_{ν_t}) = X_μ by the definition of η^μ.) ∎

Remarks. (a) Only the witness rows are needed: the other stored rows cut N further but are irrelevant for (★).
(b) The stored kernels need not be the *exact* kernels of all stored rows; only "col K ⊇ ker A_W" is used, and it is
proved by C3–C5 with independently computed entries. (c) The ordering conventions (SYT codes, corners increasing,
child order) are labellings; soundness needs only that the SAME interpretation (§1) is used at every degree and in the
degree-15 reconstruction. This is checked by (i) K-LOW using one evaluator for all degrees, and (ii) agreement of the
K-LOW evaluator with K-AUDIT `indep_eval.py` on sampled rows at every degree 9–15 (the degree-15 minors were rebuilt
with `indep_eval.py`), and identical input bytes (sha256).

## 4. Final implication for the 176 partitions λ ⊢ 15
Hypotheses:
- (H1) C0–C5 hold for all 463 shapes of degrees 8–14 (K-LOW, this probe) ⇒ (★_14) for all 135 μ ⊢ 14.
- (H2) For every λ ⊢ 15: the certificate's corners are all removable corners of λ, D_λ = Σ_j d_{μ_j} (from the same
  stored deg14.npz), the D_λ certificate specs are valid s_5 specs (C0 at degree 15), and the D_λ × D_λ matrix
  B[r, (j,k)] = ⟨r, v_{a_j}(ξ^{μ_j}_k)⟩ has det ≠ 0 mod p (K-AUDIT 135 + K-REC41 41, independent evaluator; D_λ = 0
  for 7 partitions, where the statement is vacuous: rank B = 0 = D).
- (H3) Same input bytes for H1 and H2 (sha256 of deg8..deg14.npz and certs/).
- (H4) The mathematics: paper Lemma 3.5 `lem:modp` (from F_p to Q), Lemma 3.3 `lem:poly`, Lemma 4.1 `lem:Jmodule`, Lemma 4.2 `lem:G2`,
  Prop. 5.3 `prop:hw` (lift is HW), Prop. 6.1 `prop:pieri`, Theorem 6.2 `thm:L`, Lemma 7.1 `lem:tower`, Lemma 2.2/Cor. 2.3
  (reduction), Kuzmin's lower bound.

Then Theorem L applies to each λ ⊢ 15 with N_j = N_{μ_j}, giving m_λ = 0 for all 176 λ, hence N(5) = 15 (paper Cor. 2.3 `cor:goal`).
No step uses lift.c. The remaining trusted base is (H4), the K-LOW and K-AUDIT evaluators and eliminators
(Python/numpy/C code written from the specification, cross-validated against literal polytabloid and explicit forward-lift
constructions), and the compiler/interpreter/hardware.
