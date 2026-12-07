# K-NOV: methodological prior-art comparison (2026-12-06)

Scope: is there a precedent for the **recursive certified Pieri-lifted kernel tower** of `writeup/N5-v2/paper_src.tex`? That tower consists of Def. `def:lift`, Prop. `prop:hw`, Prop. `prop:pieri`, Theorem L, Lemma `lem:tower`, Lemma `lem:wit` and the final modular rank certificates.

The core claim tested: explicit one-box lifts v_a of *certified containing* highest-weight kernels N_μ at degree d−1 become the actual coordinates of the degree-d rank problem. New valid identities are imposed in those coordinates. The resulting kernel, with its rank witness, is certified to contain every true survivor. This repeats degree by degree and ends with modular rank certificates.

Equivalent formulations count as prior art: the S_m side, quotient instead of annihilator, or different terminology.

Searches used only generic terms and author or title names. No contact, uploads or git. Downloads are in `downloads/<name>/`, one directory each. No downloaded code was executed.

Legend for the six questions:
- (1) transfers only numerical multiplicity bounds
- (2) transfers explicit identity vectors
- (3) builds explicit lifted bases of surviving or complementary spaces
- (4) uses them to reduce the columns of the next rank computation
- (5) repeats across several degrees
- (6) certifies containment or completeness of the intermediate kernels

---

## Summary table

| # | Reference | (1) | (2) | (3) | (4) | (5) | (6) | Overlap verdict |
|---|---|---|---|---|---|---|---|---|
| 1 | Schützer, *Matrix Algebras Identity Tables* (web + Zenodo 23807359/23807360); Schützer–Talpo 2026 manuscript (not public) | **yes** (one-box Pieri rule and "degree-growth" interval implications) | no evidence ("positive candidates not lifted") | no | no | yes, for bounds | bounds are certified (modular minors, superset principle); intermediate kernels are **not** certified as containing spaces | **partial**: shares the certification discipline (HW evaluation, modular minor = rank witness, "dropping equations only enlarges the kernel") and numerical Pieri propagation. Not the coordinate lift. |
| 2 | Hunziker–Miller–Sepanski 2021, *Explicit Pieri inclusions* | – | – | the explicit inclusion itself (tableau model) | – | – | – | **equivalent for the operator v_a only** (proportional images; different normalization and path set). No PI use. |
| 3 | Olver's construction as given in Sam–Weyman 2011, §1.2; Sam 2009 / Macaulay2 `PieriMaps` | – | – | the explicit inclusion itself | – | – | – | **equivalent for v_a: term-by-term the same formula on highest-weight vectors** (mirror convention). No PI use. |
| 4 | Goel 2026 (arXiv 2611.26641; Zenodo 24488431 ancillary files; GitHub `david44hello/papers_supporting_materials`) | no | no | no | no | no | no (direct full-rank test at two primes) | **none** for the tower. It shares only "Specht isotypic rank mod p, done directly". |
| 5 | Bremner–Madariaga–Peresi 2016 (CMUC 57(4)) | no | **yes** (consequences in degree n+1 of identities of degree n) | no | no | yes (degree by degree) | no (pseudorandom evaluation, fill until the rank stabilises) | **partial**: lifts identities, not surviving spaces. Computations stay in the full t·d_λ coordinates. |
| 6 | Vaughan-Lee 1993 (JSC 16), 1998 (IJAC 8); Eick 2011 (IJAC 21) | – | – | **yes, on the quotient side** (inferred) | **yes, on the quotient side** (inferred) | yes | completeness by exact construction, not superset certificates | **partial (closest structural precedent)**: nilpotent-quotient / graded-algebra algorithms build degree d of the relatively free algebra from a basis of degree d−1 times generators, modulo the identities. This is the quotient dual of J_d^⊥ ⊆ J_{d−1}^⊥ ⊗ V. It works on whole graded (or weight) components, not on highest-weight multiplicity spaces with Pieri lifts. **Full texts not accessed**; the verdict rests on zbMATH reviews and standard knowledge of NQ algorithms. |
| 8 | Romano 2022; Boumova–Drensky 2011; Drensky–Kostadinov 2011; Benanti et al. 2012; Bremner–Hentzel 2004 (Exp. Math. 13 and J. Algebra 277) | – | – | – | – | – | – | **none** (abstract-level check only) |

**Overall verdict.** We found **no equivalent prior algorithm**. The two ends of the method are each known:
- the lifting operator v_a is Olver's one-box Pieri inclusion, term by term;
- certified modular-minor upper bounds for PI multiplicities, valid on sampled rows because dropping rows only enlarges the kernel, appear in Schützer's 2026 tables.

The recursive principle "degree-d survivors lie in (degree-(d−1) survivors) ⊗ V" is the dual of the classical degree-by-degree construction of relatively free / nilpotent quotient algebras (Vaughan-Lee, Eick). Schützer uses it numerically through the one-box Pieri rule.

We did **not** find anywhere the following combination:
- the multiplicity space of each isotypic component is represented by a certified *containing* space of highest-weight vectors;
- explicit Pieri lifts of these spaces are used as the *coordinates* of the next degree's rank problem;
- this is iterated across degrees with a containment certificate at each level.

A qualified "to our knowledge, not previously applied" claim for this combination is supported. It must name the NQ / graded-algebra recursion and the Schützer certification discipline as closest prior work.

---

## 1. Schützer (highest priority)

**Accessed:**
- web page https://www.dm.ufscar.br/profs/waldeck/pi/, saved to `downloads/schutzer-web/index.html` and `index.txt`;
- Zenodo API record 23807360 (concept DOI 10.5281/zenodo.23807359), title "Certified multiplicities of polynomial identities and central polynomials of matrix algebras", published 2026-10-30, creator W. Schützer (UFSCar);
- `matrix-algebras.txt` (schema and changelog) and `certificates.zip` (74 JSON audit reports), in `downloads/schutzer-zenodo/` and `downloads/schutzer-certs/`.

**Not accessible:**
- the Schützer–Talpo manuscript *Certified computation of low-degree polynomial identities of matrix algebras*. The site lists it as "Manuscript, 2026". It is not on arXiv (API author search returned nothing) or on Zenodo (creator search), and the web search found no copy.
- the source code. The Zenodo record names the site as `code:codeRepository`, but the site publishes only data. The audit JSONs list SHA-256 hashes of `source/scripts/*.py`, `source/research/proper_first/pieri.py` and `bin/family-rank`, but not the files themselves.

So "Pieri transform" and "degree propagation" were read from the site's prose and the audit metadata only.

**Evidence quotes:**
- Method, upper bound (index.txt l.106–108): "Evaluate generic highest-weight polynomials on matrix units. The multiplicity of S^λ among the identities is the nullity of the evaluation matrix. A minor that is nonzero modulo a prime is a nonzero integer minor, so it is a valid rank witness in characteristic zero, and it bounds m_λ from above."
- Theory tab (l.292–293): "any subset gives a valid upper bound because dropping equations can only enlarge the kernel." This is our superset principle (Remark `rem:L`(3), Lemma `lem:wit`) in the one-level setting.
- Lower bounds (l.317–318): "degree-to-degree propagation: multiplying by a new variable is injective, which transports lower bounds from degree d to d+1." This is numerical, and it runs in the identity (lower-bound) direction.
- Families table (l.131): "Proper p: Exact Pieri transforms between ordinary and proper multiplicities, and finite interval propagation." This is the classical ordinary↔proper multiplicity relation; it is not a vector lift.
- `results/standard-s-consequences-db-update-20261018.json`: "Induction by multiplying on the right by a fresh variable and applying the one-box Pieri rule; M4 degree 13 additionally uses the complete p=251 consequence-rank lower-bound certificate."
- `results/proper-identity-bounds-20261019.json`: "Exact integer ordinary-to-proper Pieri interval propagation using certified type=f bounds".
- `results/growth-checkpoint-audit-20261021.json`, field `method`: "Frozen validated binaries/sources, retained evidence hashes, rank history and batch metadata audited; all interval implications replayed. **Positive candidates not lifted or verified.**" Its `bounds` entries are (key, dimension, lower_bound, upper_bound) integers only.
- `matrix-algebras.txt` l.~430–434: "No sampled positive kernel alone proves sharpness. … sampled kernels supply modular candidates, not new independent positive identity certificates."
- The site's own novelty claim (l.428): "What the project adds is the certification discipline, the even-support reduction with its parity split, exact tableau recovery, the degree-to-degree propagation of bounds, and the new exact results".

**Answers:**
- (1) Yes. Propagation is of integer intervals, via the one-box Pieri rule and the injectivity of multiplication.
- (2) No evidence that identity vectors are transported.
- (3) and (4) No. Each rank problem is posed in the f^λ-dimensional Bondari/HW slice; the site gives "largest slice … 69,498 in degree 14". There is no sign that columns are reduced by lifted kernels.
- (5) Yes, for bounds.
- (6) Bounds are certified. Intermediate kernels are explicitly *not* used as certified objects.

**Verdict: partial.** Closest in certification discipline: HW evaluation, modular minor as rank witness, superset validity of sampled rows, two-sided status bookkeeping. It must be cited, because our Lemma `lem:wit` and Remark `rem:L`(3) use the same principle. The numerical one-box-Pieri degree propagation is the (1)-level shadow of our Lemma `lem:tower`. It does not anticipate the coordinate lift.

Caveat: the manuscript and code may contain more. This should be re-checked when they appear.

## 2. Hunziker–Miller–Sepanski 2021

**Accessed:** arXiv:1911.11045v1, in `downloads/hms21/`; Crossref metadata for 10.37236/9216 (EJC 28(3), P3.49, 2021-09-10).

**Their construction.** Φ_1: S_λ(V) ↪ V ⊗ S_{λ∖X}(V), Φ_1(T) = Σ_P (−1)^P/H(P) · P(T), summed over "1-paths" with evacuation routes (§3.5–3.7). H(P) = ∏_b H_b(P), with block hook sums H(b) = Σ_{j=b_1+1}^{b} h(j) and h(b) = w_b − w_{b−1} + h_{b−1}. §9.1–9.2 give the image of the highest-weight tableau: a sum over paths hitting first-column rows r_1 < … < r_k (the removal row), with multiplicity |[P_0]| = ∏ λ_{r_i}, and "the last entry in row r_i of (T_λ)_{P_0} is r_{i+1}".

**Term-by-term comparison with Def. `def:lift`:**
- Same chain structure. Ours sums over chains b = j_0 < … < j_s = a; theirs over rows r_1 < … < r_k = removal row. The V-letter is the top row in both (our x_b; their y_1 = α_1^P). Each step replaces one letter j_t by j_{t+1}: our E_{j_{t+1} j_t}, their "last entry in row r_i … is r_{i+1}". The counting factor ∏ λ_{r_i} is the derivation action of the E's on the HW tableau.
- Signs: ours (−1)^s; theirs (−1)^{h^P} = (−1)^{#rows}. They differ by an overall −1, a normalization only.
- Denominators. Ours: ∏_{t<s} D(j_t), with D(j) = λ_j − λ_a + (a−j), over all intermediate rows. Theirs: ∏ H(b) over the blocks met. For j the lowest row of block b, a − j = h_{b_1} + … + h_{b−1} and λ_j − λ_a = w_b − w_{b_1}, so **D(j) = H(b)**. Their routes may not skip rows inside a block, and their result is reduced modulo straightening relations. Ours sums over all chains with no straightening, since h is an arbitrary HW vector in tensor space.
- So the formulas are **not identical term by term**. They do give **proportional vectors**:
  - v_a(h) ∈ (U(n⁻)h) ⊗ V ≅ L(μ) ⊗ V (Prop. `prop:hw`).
  - The weight-λ HW space of L(μ) ⊗ V is one-dimensional (Pieri, multiplicity-free).
  - Hence v_a(h) and the HMS image of the HW vector agree up to a nonzero scalar.

**Verdict: equivalent for the operator v_a**, up to normalization. They have no PI, kernel or recursion content.

## 3. Olver / Sam–Weyman / PieriMaps

**Accessed:**
- Sam–Weyman arXiv:0907.4505v5 §1.2, in `downloads/sw11/`;
- Crossref for Sam 2009 (JSAG 1(1), 5–10) and SW11 (J. Algebra 329(1), 222–259);
- the Macaulay2 `PieriMaps` documentation index page.

Olver's report [Olv82] itself was not seen. The JSAG paper text was not read (arXiv 0810.4666 metadata only).

**Quote (SW11 §1.2, eqs. (1.4)–(1.5)):** "Let B_k be the set of strictly increasing sequences j_1 < j_2 < ··· < j_r (of all lengths r) such that j_1 = 0 and j_r = k. For J ∈ B_k, define the coefficients c_J = ∏_{i=2}^{#J−1} (β_{j_i} − β_k + k − j_i) … Then the Pieri inclusion is Σ_{J∈B_k} (−1)^{#J} τ_J / c_J." τ_J moves a box from column j_{i+1} to column j_i, and the box from j_2 goes to column 0 (the V factor). SW11 use the transposed diagram convention.

**Term-by-term comparison** (transposed columns = our rows; β = λ, k = a; our chain (j_0, …, j_s) = their (j_2, …, j_r)):
- Sign: (−1)^{#J} = (−1)^{s+2} = (−1)^s.
- Denominators: c_J = ∏_{i=2}^{r−1}(β_{j_i} − β_k + k − j_i) = ∏_{t<s}(λ_{j_t} − λ_a + a − j_t) = ∏_{t<s} D(j_t). **Identical.**
- On the HW tableau, τ_{j_i j_{i+1}} is the lowering E_{j_{i+1} j_i} summed over positions. The letter sent to V is x_{j_2} = our x_b.
- Normalization: the term J = (0, k) has coefficient +1 and gives x_k ⊗ T_α, matching u_a = h.
- Rigorous version: both are HW vectors of weight λ in L(μ) ⊗ V with the same x_a-component h, and that space is one-dimensional, so they are **equal**.
- The only difference is the side: Olver prepends (V ⊗ S_α); we append (W_{d−1} ⊗ V). Remark `rem:L`(1) already notes the mirror version.

**Verdict: equivalent for v_a.** Def. `def:lift` is Olver's one-box Pieri inclusion evaluated on a highest-weight vector, transported to an arbitrary module through U(n⁻)h ≅ L(μ). There is no PI content.

**Manuscript consequence.** The Remark after Prop. `prop:hw` says "We have not checked whether Definition `def:lift` agrees term by term with any of those formulas". That sentence is now out of date, and it lies outside K-NOV's edit scope. See CHANGES-v2.md.

## 4. Goel 2026

**Accessed:**
- arXiv:2611.26641v1, in `downloads/goel/`;
- Zenodo record 24488431 (v1.96) metadata and `P11_ancillary_files.zip`, in `downloads/goel-zenodo-anc/`;
- GitHub API tree of `david44hello/papers_supporting_materials`. That repository is public (HTTP 200). The link `david44hallo/...` relayed in EXTERNAL-REVIEWS returns 404 because it is a typo: the arXiv PDF gives `david44hello`.

**Evidence:**
- arXiv abstract: "Formanek's criterion reduces d(n) ≤ m to the statement that no nonzero linear combination of (m+1)-cycles lies in one particular isotypic block … For m = n²−1 this statement follows from the branching rule; for m = n²−2 we prove it using the Jucys–Murphy elements".
- Ancillary README: "Appendix A, p. 208 (d(4) <= 10) … wordside_fullrank_check.py, wordside_isotypic.py".
- `wordside_isotypic.py` header: "a_mu = mult of S^mu in W = rank of the stacked rho_mu(g_c) … Young's seminormal form, mod p"; PRIMES = (2147483629, 2147483587).
- `wordside_fullrank_check.py` header: "for each mu: add rho_mu(g_c) blocks until the row space is all of S^mu (rank f^mu), mod 2 primes".
- These headers were read; the code was not run.

**Answers.** (1)–(6): no. Each degree-10 block is tested directly in f^μ coordinates, with no transfer from degree 9. The GitHub Lean repository has no rank code for x^n = 0 other than `modelcheck_youngsystem.py`, which runs small-N sanity checks.

**Verdict: none** for the tower. This confirms the manuscript's existing sentence about isotypic ranks mod p for (4,10). The code is in the Zenodo ancillary files, not on arXiv or GitHub.

## 5. Bremner–Madariaga–Peresi 2016

**Accessed:** arXiv:1407.3810v1, in `downloads/bmp16/`; Crossref for 10.14712/1213-7243.2015.188 (CMUC 57(4), 413–452); zbMATH 1438.17001.

**Quotes:**
- Def. 2.13 / Lemma 2.14 (pp. 19–20): "There are n+2 consequences of this polynomial in degree n+1, namely n substitutions obtained by replacing x_i by x_i x_{n+1} … and two multiplications of I by x_{n+1} … Every multilinear polynomial of degree n+1 in the T-ideal generated by I(x_1,…,x_n) … is a linear combination of permutations of the n+2 consequences".
- §2.6 (p. 22): "We repeat this fill-and-reduce process until the rank of M stabilizes; at this point, the nullspace of M contains the coefficient vectors of the polynomial identities satisfied by A in the component … corresponding to partition λ … We construct a matrix of size ℓd_λ × td_λ … the representation matrix for the consequences of known identities from lower degrees … oldmat(λ) … allmat(λ) … new identities".

**Answers:**
- (2) Yes: explicit identity vectors are lifted from degree n to n+1. The internal substitutions are included; these correspond to our relation class s_5(u_1, …, u_5).
- (3) and (4) No: all matrices are t·d_λ wide.
- (5) Yes.
- (6) No: "rank stabilizes" under pseudorandom evaluation is heuristic.

**Verdict: partial.** BMP lift identities (the J side). We lift survivors (the J^⊥ side) and change coordinates.

## 6. Vaughan-Lee 1993, 1998; Eick 2011

**Not accessed in full text.** ScienceDirect and zbMATH web returned 403. The zbMATH API reviews were read.

**Quotes:**
- VL93, Zbl 0801.16025: "The author presents an algorithm to compute a weighted product representation of A/A^d … from one of A. … The author gives a proof of this conjecture for n=4".
- VL98, Zbl 0923.16023: "We show how to extend these techniques [representation theory of symmetric groups and superalgebras] to facilitate the computation of the dimensions of relatively free algebras, and we prove two general theorems which formalize the techniques."
- Eick 2011, Zbl 1239.16026: "an effective algorithm to determine a basis and the multiplication rules of the nilpotent factor-algebra A/A^{c+1} … As an application the author studies the d-generated relatively free algebra A(d,n,F) … x^n=0 … (d,n)=(2,4) and (2,5)."
- Related, Zbl 0976.17001 (LIENQ): "A weighted nilpotent presentation can be computed recursively. Suppose we are given a consistent weighted nilpotent presentation for L/L^ℓ … Then this can be extended to L/L^{ℓ+1}".

**Inference.** This is standard for nilpotent-quotient algorithms but was not verified in the VL or Eick full texts. Degree c+1 of the relatively free algebra is spanned by products of a degree-c basis with generators, and the identities are imposed there. That is the quotient-side analogue of using J_{d−1}^⊥ ⊗ V as containing space and cutting it down by new relations. Questions (3)–(5) are answered yes on the quotient side.

The differences from our method:
- VL and Eick work with whole multigraded components (VL98: superalgebra reduction to few generators), not with highest-weight multiplicity spaces and Pieri lifts.
- Completeness comes from exact consistency (all consequences imposed), not from superset certificates with sampled rows plus a closing rank minor.
- Eick reports (2,5) only, i.e. 2 generators, which is far from detecting all λ ⊢ 15.

**Verdict: partial, structurally the closest.** It must be cited as such.

## 7–8. Other items (abstract-level only)

- **Romano 2022** (arXiv:2212.05994v1): structural theorems on W_{n,n+K} via GL_k representations; no computational tower.
- **Boumova–Drensky 2011** (1101.4503) and **Drensky–Kostadinov 2011** (1112.0792): generating functions of cocharacters of (block) upper triangular matrices.
- **Benanti–Boumova–Drensky–Genov–Koev 2012** (1201.4448): MacMahon partial-fraction method for multiplicity series.
- None of these is a kernel recursion.
- **Bremner–Hentzel 2004:** Exp. Math. 13(2), 231–256, "Invariant nonassociative algebra structures on irreducible representations of simple Lie algebras". This is the actual Exp. Math. 13 paper, a Lie-theoretic HW computation unrelated to PI kernels. J. Algebra 277 (2004) 73–95 is octonion matrix identities (zbMATH review unavailable). Neither was read beyond metadata.
- **Eick 2011:** see §6.

## What could not be accessed

- Schützer–Talpo manuscript (not public)
- Schützer source code (hashes only)
- Vaughan-Lee 1993 and 1998, and Eick 2011 full texts (paywall / 403)
- Olver 1982 report
- Sam 2009 JSAG text (metadata and the PieriMaps doc only)
- Bremner–Hentzel 2004 texts

## Recommended positioning (applied to the intro)

- No novelty for v_a (Olver; HMS).
- No novelty for modular-minor certificates or the sampled-row superset principle (Schützer 2026; also implicit in fill-and-reduce).
- Degree-by-degree construction is classical on the quotient side (Vaughan-Lee; Eick).
- Lifting identities is classical (BMP).
- The claim, qualified with "to our knowledge", is limited to this combination: certified containing HW kernels, with their explicit Pieri lifts used as coordinates of the next degree, iterated.

## Addendum (orchestrator, 2026-12-06): Vaughan-Lee 1993 read in full (PDF supplied by the user; not stored in the repo)
- §2: graded-algebra algorithm = variant of the Canberra nilpotent quotient algorithm. A/A^{c+1} from A/A^c via a covering algebra B: new generators a_k := a_i a_j for wt(a_i)+wt(a_j)=c (associative case: only a_j of weight 1, p. 350); then substitute basis elements into all partial linearizations of the identical relations; the values span C ⊆ B^c; A/A^{c+1} = B/C. Computed over Z_p, p < 2^15.
- vs our six questions: (1) no, it transfers explicit bases; (2) yes (identities evaluated at substituted basis elements = our R_d); (3) yes on the quotient side (basis of A/A^c is carried forward); (4) yes in the sense that degree c is computed in coordinates inherited from degree c−1 (covering algebra); (5) yes; (6) not applicable: exhaustive substitution gives exact quotients, nothing sampled, no certificates.
- Difference: whole homogeneous components; no highest-weight/isotypic compression; no Pieri lifts; no containing-space certification. §3 (N(4)=10): Young-symmetrizer idempotents + tensoring with commutative (f_i²=0) and Grassmann-type algebras → 8 computations in 3- and 4-generator (super)algebras, done mod 7, transferred to char 0 by a Z-module argument.
- Verdict change: VL93 is PARTIAL but closer than K-NOV judged from reviews. Degree-to-degree propagation of explicit coordinates is precedented. Our novelty narrows to doing it per highest-weight multiplicity space via Pieri lifts, with sampled identities + certified containing kernels. The manuscript intro is updated accordingly (backup paper_src.pre-vl93.tex).

## Addendum: Eick 2011 read in full (PDF supplied by the user; not stored)
- §3: nilpotent quotient algorithm generalising VL93 (covering algebra B*, tails, multiplicator M(B), U ≤ M(B) from relator evaluations; exact). §4.1: A(d,n,F) = F/⟨φ(x_1^n)⟩; U = span of Aut(B_c)-images of b_1^n in M(B_c) — exact, whole d-generator algebra, no isotypic/highest-weight compression, no Pieri lifts, no sampling/certificates. Six questions: like VL93 (2–5 yes on quotient side, 6 n/a).
- Result relevant to priority: A(2,5,F), char 0 (and 7): dim 988, degree 15 (Thm 2 table; §4.6) ⇒ Kuzmin's conjecture for d=2, n=5 (§1). This is the ≤2-row part of our n=5 statement (already inside SZ04's k ≤ 2).
- Cross-check (scripts/eick_check.py, eick_check.out): our 2-row multiplicities reproduce Eick's weight vector exactly in degrees 8–14 at p=65521 and 65519 (104,140,168,172,137,76,21), and 0 in degree 15.
- Manuscript updated (backup paper_src.pre-eick.tex).
