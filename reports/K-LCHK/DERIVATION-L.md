# K-LCHK: independent re-derivation of Theorem L and the tower lemma

Written by K-LCHK from the mathematics. Read for comparison: K-D14/RESULT-OR-GAP.md (§1–2), K-LIFT1/RESULTS.md §1.3, and (after the coordinator's message) K-LREV/REVIEW.md. No production code was read.
Labels: [PROOF] proof given here. [STD] standard fact (reference). [CHK] also checked by machine in this folder.

## 0. Setting and conventions
- n = 5 is the nil exponent (x^5 = 0). N(5) = 15 means: the degree-15 multilinear part M_15 of the relatively free algebra vanishes. M_15 = ⊕_{λ⊢15} m_λ S^λ over all **176** partitions λ ⊢ 15 (p(15) = 176). (The task's phrase "5 generators" means exponent 5. The 176 set equals K-CHK's coverage_d15.txt.)
- ℓ = ℓ(λ) letters 0..ℓ−1, W_d = V^{⊗d}, words orthonormal for ⟨·,·⟩. E_{ij} = derivation changing one letter j into i. e_i = E_{i,i+1} (raising).
- K-CHK DERIVATION Lemmas 0–5 (re-read and accepted): T-ideal of x^5 = T-ideal of s_5. **I_d is spanned by the T-space elements s_5(u_1..u_5), all u_i nonempty words** (Lemma 1: outer factors unnecessary). And m_λ = f_λ − rank_Q[⟨r, e_T⟩], with r over any spanning set of I_λ (Lemma 5).
- e_T is James's polytabloid. ⟨u, e_T⟩ = sgn π if, for every column with entries q_1<…<q_h, (u_{q_1},…,u_{q_h}) is a permutation π of (0..h−1). Otherwise it is 0. SYT T is encoded by its row word. **Column index = rank of the code in increasing order.** This convention is used everywhere in K-LCHK: base kernels, the C engine, and the verifier.
- R_d := span{s_5(u_1..u_5): u_i nonempty, Σ|u_i| = d}. By K-CHK Lemma 1, R_d = I_d. So the R_d rows alone span the relations. The decomposition I_d = I_{d−1}⊗V + V⊗I_{d−1} + R_d (K-D14 §1) is true but not needed in that form: the rows used are R_d samples. The only thing "built in" is I_{d−1}⊗V ⊂ I_d, used in §3.

## 1. Lemma G2 (highest-weight vectors in characteristic p > d) [STD + PROOF sketch]
Let F have characteristic p > d (or 0), and let M be a polynomial GL_ℓ(F̄)-module of degree d. Equivalently, M is a module for the Schur algebra S(ℓ,d).
1. [STD] S_F(ℓ,d) is semisimple for p > d. The simple modules are L(ν) = Δ(ν), ν ⊢ d, ℓ(ν) ≤ ℓ, with characters as in characteristic 0.
   - References: Green, *Polynomial representations of GL_n*, LNM 830; Doty–Nakano (1998) for the semisimplicity range. Theorem numbers not verified.
2. Define HW_ν(M) = {x ∈ M_ν : e_i x = 0 ∀i}.
   - The hyperalgebra raising elements are e_i^{(k)} = e_i^k/k!. On M only k ≤ d < p occur, so e_i^{(k)} is an F-multiple of e_i^k.
   - Hence ker(all e_i) on M_ν equals the U^+-primitive vectors of weight ν.
   - In L(κ), the only primitive vectors are those of the highest weight κ (a line). By semisimplicity, dim HW_ν(M) = [M : L(ν)].
3. W_d ⊗ F_p ≅ ⊕_ν f_ν L(ν) (Schur–Weyl in the semisimple range). So dim HW_ν(W_d⊗F_p) = f_ν.
   - The f_ν standard polytabloids lie in HW_ν over Z (E_i e_T = 0 via the column-transposition argument, K-CHK Lemma 5.3).
   - They stay independent mod p: the tabloid-to-polytabloid matrix is unitriangular for dominance [STD, James LNM 682 §8].
   - **Therefore span_{F_p}{e_T} = HW_ν(W_d ⊗ F_p).**
4. In this setting, J := F_p-span of the reductions of all a·s_5(u)·b is stable under every linear substitution of letters. So J ⊗ F̄_p is a GL_ℓ(F̄_p)-submodule. J^⊥ is a submodule too, because ⟨gx,y⟩ = ⟨x, g^T y⟩ for the word-orthonormal form.

## 2. The lift operator v_a and its adjoint [PROOF; CHK]
Let λ = μ + ε_a, with a a removable corner of λ (0-indexed row). Let h ∈ HW_μ, with μ padded by zeros to length ℓ. Define

  v_a(h) = Σ_{b ≤ a} u_b ⊗ x_b   (x_b **appended on the right**),   u_a = h,
  D(b)·u_b = − Σ_{c=b+1}^{a} E_{cb} u_c,   D(b) = (μ_b − b) − (μ_a − a) − 1.

- **HW property.** e_i acts as e_i⊗1 + 1⊗e_i. So e_i v = Σ_b (e_i u_b)⊗x_b + u_{i+1}⊗x_i, and it suffices to show (A) e_i u_b = 0 for i ≠ b and (B) e_b u_b = −u_{b+1} (with u_{a+1} := 0).
  - Proof by downward induction on b, using [e_i, E_{cb}] = δ_{i+1,c}E_{ib} − δ_{ib}E_{c,i+1}. For i = b:
    - e_b Σ_{c>b} E_{cb}u_c = (E_{bb} − E_{b+1,b+1})u_{b+1} − Σ_{c>b+1}E_{c,b+1}u_c.
    - u_{b+1} has weight λ − ε_{b+1}. So this equals [(λ_b) − (λ_{b+1} − 1)]u_{b+1} + D(b+1)u_{b+1}·[b+1 < a].
    - With λ = μ + ε_a, both cases give exactly D(b)·u_{b+1}.
  - The cases i < b and i > b cancel as in K-D14 §2.2. **I agree with that proof line by line.**
- **Denominators.** For b < a, D(b) = λ_b − λ_a + (a − b) = (hook length of cell (b, λ_a) in λ) − 1.
  - D(b) ≥ 1. Since λ_b ≥ λ_a, D(b) ≥ a − b ≥ 1. Equivalently, in μ-terms D(a−1) = μ_{a−1} − μ_a ≥ 1, because λ = μ + ε_a must be a partition.
  - D(b) ≤ 14 for |λ| = 15.
  - **Disagreement (cosmetic):** RESULT-OR-GAP says D ∈ {1..15}. The sharp bound is 14 (agrees with K-LREV G4). p > 14 suffices for invertibility; p > 15 is needed for semisimplicity at degree 15.
- **Adjoint (what is computed).** ⟨w'⊗x_b, v_a(h)⟩ = ⟨w', u_b⟩ for b ≤ a, and 0 for b > a. Since E_{cb}^T changes a letter c into b:

  φ_a(u) = ⟨u, h⟩,   φ_b(u) = −D(b)^{−1} Σ_{c=b+1}^{a} Σ_{q: u_q = c} φ_c(u[q := b]).

  This matches K-LIFT1 §1.4 and K-LREV. (I first wrote the weight bookkeeping the wrong way round, then fixed it with a 1-letter example: λ = (1,1), v = x_1x_2 − x_2x_1.)
- [CHK] tests/test_engine.py, gate T2, for every λ ⊢ d ≤ 7:
  - the C engine's lifted vectors (all children, full HW bases) satisfy E_i v = 0 exactly;
  - their span has dimension Σ_a f_{λ−ε_a} = f_λ (branching rule);
  - the same holds for two-level lifts v_{a'}(v_a(·));
  - with the lowering terms removed ("noproj") the HW property fails, as it must.

## 3. Theorem L [PROOF]
**Statement.** Let p > 15 be prime and λ ⊢ 15. For each removable corner a, let μ_a = λ − ε_a. Let N_a ⊂ W_14 ⊗ F_p be any space spanned by HW vectors of weight μ_a with

  (★) HW_{μ_a}(J_14^⊥) ⊆ N_a.

Let h_{a,1..k_a} span N_a, with D = Σ_a k_a. Let S be any finite set of integer relations of weight λ. Set B[r, (a,k)] = ⟨r, v_a(h_{a,k})⟩ mod p. **If rank_p B = D, then m_λ = 0 over Q (hence over every field of characteristic 0).**

**Proof.**
1. Let M_full be the integer matrix ⟨g, e_T⟩, with g over a finite Z-spanning family of the weight-λ relations. rank_p ≤ rank_Q, so it suffices to show ker_p M_full = 0.
2. Take c ∈ ker_p and h = Σ c_T e_T. Then h ∈ HW_λ(W_15⊗F_p) and h ⊥ J_15.
3. J_14⊗V ⊂ J_15 (right multiplication), so h ∈ (J_14⊗V)^⊥ = J_14^⊥ ⊗ V. Put Z = J_14^⊥, a submodule by G2.4.
4. **Pieri decomposition.** HW_λ(Z⊗V) = ⊕_a v_a(HW_{μ_a}(Z)).
   - "⊇": v_a(y) ∈ (U·y)⊗V ⊂ Z⊗V. The u_b are obtained from y by lowering operators, and v_a(y) is HW by §2.
   - Dimensions:
     - Z ≅ ⊕ L(ν)^{z_ν} and L(ν)⊗V ≅ ⊕_{ν+□} L(ν+□). This is semisimple Pieri at degree 15 < p.
     - G2 gives dim HW_λ(Z⊗V) = Σ_a z_{μ_a} = Σ_a dim HW_{μ_a}(Z).
     - The right side has the same dimension, because the sum is direct and each v_a is injective. The x_a-tensor component of v_a(y) is y⊗x_a, and v_{a'} for a' < a has no x_a component (triangularity, K-LREV G3).
5. So h = Σ_a v_a(y_a) with y_a ∈ HW_{μ_a}(Z) ⊆ N_a by (★). Write y_a = Σ_k g_{a,k} h_{a,k}. Then B g = (⟨r,h⟩)_r = 0, since S ⊂ J_15. Full column rank gives g = 0, so h = 0 and c = 0 (e_T independent mod p). ∎

**Remarks.**
- The h_{a,k} need not be independent: dependent columns would make rank B < D. They need not be in e_T coordinates either; they only need to be HW vectors of weight μ_a.
- **Superset soundness.** If N_a := {x ∈ (some space X ⊇ HW_{μ_a}(J_14^⊥) of HW vectors) : ⟨r,x⟩ = 0 ∀ r ∈ S_14}, with S_14 ⊂ J_14 integer relations, then (★) holds.
  - Sampling fewer rows only enlarges N_a. That can make B rank-deficient (an inconclusive test), never a false "full".
  - **The soundness-critical point:** the basis actually used must span the WHOLE kernel of the rows used. That needs rows·K = 0, rank K = d, AND rank(rows) ≥ dim X − d. The last item needs an independent witness (K-LREV item 4b). K-LCHK certifies it per shape with a nonsingular (dim X − d)-minor (§5).
- **p > 15** is used for:
  1. semisimplicity at degrees ≤ 15 (G2, Pieri);
  2. D(b) ≤ 14 invertible;
  3. e_T being a basis of HW mod p.
- **Corners.** Every removable corner is needed. Dropping corner a omits v_a(HW_{μ_a}(Z)), and step 5 fails. [CHK: adversarial control below.]

## 4. Tower lemma (K-LIFT1 §1.3) [PROOF]
For d ≥ 6, apply step 4 with Z = J_{d−1}^⊥:

  HW_μ(J_d^⊥) ⊆ HW_μ(J_{d−1}^⊥⊗V) = ⊕_a v_a(HW_{μ−ε_a}(J_{d−1}^⊥)) ⊆ ⊕_a v_a(N_{μ−ε_a}),

and HW_μ(J_d^⊥) is orthogonal to S_d. So N^tow_μ := {x ∈ ⊕_a v_a(N_{μ−ε_a}) : x ⊥ S_d} satisfies (★) at degree d, provided each child N satisfies (★) at degree d−1.
- By induction from a base degree d_0 (direct kernels in e_T coordinates, (★) by G2.3), every level satisfies (★). The lifted vectors are HW (§2), so they are valid inputs at the next level. Requirement: p > d at each level.
- **Agreement:** the argument is correct.
- **Disagreement (cosmetic, = K-LREV G1):** "Ñ^tow ⊆ Ñ^direct always" (RESULTS §1.3) is not true in general, because the two are cut out by different sampled rows. It is not load-bearing.
- K-LCHK uses base degree **d_0 = 8** (f ≤ 90), so every rank computation in the whole chain is small (≤ a few thousand columns). This follows K-LREV C2.
- **Hybrid levels (used at degree 14 for the shapes with f_μ ≤ 2100).** At any degree a shape may instead carry a DIRECT kernel N_μ = {x ∈ span(e_T) : x ⊥ S_d}. It satisfies (★) by G2.3: HW_μ(J_d^⊥) ⊆ span(e_T) and is orthogonal to S_d ⊂ J_d. Parents treat both kinds identically: they only need ⟨w, basis vector⟩ for words w of weight μ. Reason for using it: for shapes with many parts, the chain recursion branches heavily (up to 2^{a−b−1} paths per word), while f_μ is small.
- **Convention:** one right-append convention at every level. The word split is w = w_{1..d−1}·x_b, and the same C function Ψ is applied recursively.

## 5. What K-LCHK certifies per object
| Object | Stored | Verified by verify_certs.py |
|---|---|---|
| degree-8 base kernel K_ν (e_T coords) | explicit row specs (word + 4 cut points), K, witness rows/cols | rows recomputed from specs; rows·K = 0; identity block (rank K = d); det of the witness minor ≠ 0 (rank ≥ f − d) |
| degree-d lifted kernel G_μ (9 ≤ d ≤ 14), lifted coords over all corners | same | same, with the lifted rows recomputed through the whole tower below |
| degree-15 B for each λ | D_λ explicit row specs | B minor recomputed, det ≠ 0 mod p |

Trusted: the mathematics above; Python/numpy integer arithmetic; FFPACK Det; the C engine (or, in the verifier, the independent Python evaluator, see CERTS.md).
