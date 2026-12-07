# K-NOV2 part B: Macaulay2 PieriMaps vs our lift v_a (2026-12-06)

## Outcome (short)
On every case tested, Macaulay2 `PieriMaps` `pieri(λ,{a},P)` and our v_a (Def. `def:lift`, `writeup/N5-v2/paper_src.tex`) give the same vector up to a scalar, once the new tensor factor is mirrored (Sam prepends, we append).
- **The scalar is λ_a** when the HW vectors are taken to be Sam's highest-weight tableaux T_λ and T_μ in his own basis.
- **The scalar is exactly 1** when the HW vectors are normalised as plain products of column wedges.
- Sam's map is GL-equivariant on all of S_λ in our tensor model (checked on every case with dim S_λ ≤ 80).
- Our v_a(h) is highest weight in every case.
- Negative controls (flipping the sign, shifting D by 1, no mirroring) break the proportionality, so the test does discriminate.
- No disagreement was found.

## Installation (private prefix only)
- No Macaulay2 on the system. conda-forge has no `macaulay2` package (api.anaconda.org returned 404).
- Ubuntu 26.04's `macaulay2` 1.25.11+ds-4 and its missing library dependencies were fetched with `apt-get download`, which needs no root. They were unpacked with `dpkg-deb -x` into `env/root/`. Packages already present on the system were not downloaded again.
- No system, global or conda environment was changed. Script: `scripts/install_m2_private.sh`; log: `logs/install_m2.log`.
- Three further libraries were needed: libgf2x3, libtcmalloc-minimal4t64, libcliquer1. `singular-data` (Factory gftables) was also unpacked privately.
- One patch was made inside the private copy: `env/root/usr/share/Macaulay2/Core/factor.m2` now prepends the private gftables directory to `gfdirs`, because the packaged path is the absolute `/usr/share/singular/factory/`.
- Wrapper: `scripts/m2.sh`, which sets LD_LIBRARY_PATH and runs `M2-binary`. `version#"VERSION"` = 1.25.11. PieriMaps is v1.0 (Sam 2009, JSAG).
- Total install time was about 10 minutes.

## Method
1. `scripts/gen_pieri.m2` dumps `pieri(λ,{a},QQ[x_0..x_{n-1}])` to `logs/pieri_dump.txt`. It covers n = 3 and n = 5, every λ with 2 ≤ |λ| ≤ 5 and ℓ(λ) ≤ n, and every row a for which removing a box leaves a partition: 46 cases in total. For each case it writes the source basis (`standardTableaux(n,λ)`), the target basis (`standardTableaux(n,μ)`) and the nonzero coefficients of each x_v.
2. `scripts/compare_pieri.py` compares the two maps in exact rationals. Our side is implemented directly from the paper's definition; no production code is imported.
   - **Common model.** V^{⊗m}, words over 1..n.
   - **Sam's tableau basis.** Rows are weakly increasing and columns strictly increasing. This is a quotient of Sym^{μ_1}⊗…⊗Sym^{μ_r} by straightening relations.
   - **Map φ to tensors.** φ sums each row over *all* permutations of its entries; this is the GL-map Sym^k → V^{⊗k} compatible with E_ij = x_i∂_j, which is how `pieriHelper` moves entries. It then antisymmetrises the columns. Boxes are read column-major.
   - **Why φ is well defined.** The image of φ is the irreducible L(μ), and Sym^{μ_1}⊗…⊗Sym^{μ_r} contains L(μ) exactly once. So φ factors through Sam's quotient. If it did not, check (ii) below would fail.
   - **Sam's image.** The image of a source tableau s is Σ_t Σ_v M[s,t,v] x_v ⊗ t. It is mirrored to φ(t) ⊗ x_{v+1}.
   - **Our image.** Take h = φ(T_μ), set u_a = h, solve D(b)u_b = −Σ_{c>b} E_cb u_c with D(b) = λ_b − λ_a + a − b, and form v_a(h) = Σ_b u_b ⊗ x_b.
   - **Check (i).** mirror(Sam(T_λ)) = c · v_a(φ(T_μ)), with c reported. This needs equal supports and a constant ratio.
   - **Check (ii).** Sam's map, transported by φ, commutes with every E_ik (i ≠ k) on all of S_λ. This is run when dim S_λ ≤ 80.
   - **Check (iii).** e_i v_a(h) = 0 for every raising operator e_i.
3. `scripts/negative_controls.py` repeats check (i) for the n = 3, a ≥ 2 cases with three corrupted versions of v_a: the opposite sign, D(b)+1, and no mirroring.
4. `logs/phi_normalisation.log` confirms φ(T_μ) = (Π_i μ_i!) · h_std, where h_std is the column-wedge HW tensor. Hence

   c = λ_a  ⇔  mirror∘Sam(h_std,λ) = (λ_a Π μ_i! / Π λ_i!) · v_a(h_std,μ) = v_a(h_std,μ).

## Results
Full table: `logs/compare_pieri.log`. Summary:

- **46 of 46 cases pass** ("ALL OK"): 21 cases for GL_3 (every λ with 2 ≤ |λ| ≤ 5 and ℓ(λ) ≤ 3, every removable a) and 25 for GL_5 (every λ with 2 ≤ |λ| ≤ 5, every removable a).
- Check (i): the scalar c is **exactly λ_a in every case**. Examples: (5),a=1 → 5; (3,2),a=2 → 2; (2,2,1),a=2 → 2; (1^5),a=5 → 1.
- Check (iii): our v_a(h) is highest weight in all 46 cases.
- Check (ii), equivariance of Sam's map on the whole module: passes in all 37 cases with dim S_λ ≤ 80. It was skipped in 9 cases for size: GL_5 with λ ∈ {(3,1),(5),(4,1),(3,2),(3,1,1)}, dim 105–224. The largest checked was dim 75, for (2,2,1).
- An earlier run had a float-division bug on *our* side (`-x/D` with integer x). It showed up as a spurious non-HW result for (2,1,1), a=3 at GL_3. It was fixed to exact `Fraction` arithmetic, and the complete run was repeated. The reported log is from the fixed run.

Negative controls (`logs/negative_controls.log`):
- With the sign flipped, none of the 11 cases is proportional.
- With D(b)+1, none of the 11 is proportional.
- Without mirroring, 9 of 11 fail. The two that pass are the exterior powers (1,1) and (1,1,1), where prepending and appending differ only by the sign (−1)^{|μ|}. Their scalars are −1 and +1, as expected.

## Formula-level comparison (from the PieriMaps source; paper-level reading)
`pieriHelper(mu,k,P)` (PieriMaps.m2) has the following structure:
- Sam's `mu` is the *larger* partition, our λ, and k is our a.
- The chains are A = {(0, s…, k)}, where s ranges over the subsets of {1..k−1}.
- The coefficient is `(-1)^#J / cJ` with `cJ = Π_{q=1}^{#J-2} (mu_(J_q) - mu_k + k - J_q)` = Π_t D(j_t). The sign (−1)^{#J} equals (−1)^{s+2} = (−1)^s.
- Each step moves an entry from row J_{i+1} to row J_i, summed over positions. Row 0 is the V factor, which is *prepended*.
- The result is straightened into standard tableaux.

So on the HW tableau this is term by term the chain sum of Def. `def:lift`, with the same signs and denominators. There are two differences:
- the new letter is on the left rather than the right;
- Sam's tableau normalisation sums over the λ_a equal entries of row a for the chain J = (0,k), so the x_a ⊗ T_μ coefficient is λ_a instead of 1.

This explains the measured scalar λ_a. The term-by-term match with SW11 (1.4)–(1.5) recorded in K-NOV holds for the code as well.

## Caveats
- The tests cover small cases only: n ≤ 5 and |λ| ≤ 5. They confirm the conventions; they are not a proof. The proof of equality is the uniqueness argument: the HW space of weight λ in L(μ)⊗V is one-dimensional, and the x_a-components match.
- The equivariance check (ii) was skipped for dim S_λ > 80. Check (i), at the highest weight, was run for every case.
- Running Sam's code in characteristic 0 (QQ) uses `pierizero`. The char-p branch `pierip` (Smith normal form rescaling) was not tested. It is irrelevant to the comparison.
