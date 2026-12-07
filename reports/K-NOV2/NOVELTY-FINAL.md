# K-NOV2: final novelty check for the N5 manuscript (2026-12-06)

Scope: a fresh literature check of (1) N(5) = 15 itself, (2) the explicit Pieri lift v_a, (3) the recursive lifted-kernel algorithm, (4) the certificate architecture, and (5) the combination. It builds on `../K-NOV/METHOD-NOVELTY.md` (with its VL93 and Eick 2011 full-text addenda) and `writeup/N5/NOVELTY-STAGE4.md`. Those are not repeated here except where re-checked.

Rules followed:
- Every query used plain literature keywords or author names only. Nothing about our result or method went into any query.
- Nothing was posted, uploaded, or sent to anyone.
- Raw API responses are in `logs/raw/`, one file per query. Timestamps and HTTP codes are in `logs/api_search.log`, parsed hit lists in `logs/api_summary.txt`, GitHub results in `logs/github_search.log` and `logs/github_hits_check.log`.
- Times are UTC on 2026-12-06, 20:12–20:30.

## Verdicts

| Question | Verdict | Confidence |
|---|---|---|
| (1) N(5) = 15 itself | **No prior or concurrent proof or claim found.** No published bound below 21 was found either. The aiXiv problem tracker still says "Not resolved on aiXiv". The only public mention found frames it as open and suggests the direct computation (bmscomp survey, Oct 2026). | Medium-high. Gaps: OpenAlex and Semantic Scholar were rate-limited again; Google Scholar is behind a JS wall; private or unannounced work is invisible. |
| (2) The explicit Pieri lift v_a | **Not novel.** It is Olver's one-box Pieri inclusion: Olver 1982 (unpublished), as given in Sam–Weyman 2011 §1.2. It is implemented in Macaulay2 `PieriMaps` (Sam 2009), generalised by Maliakas–Olver 1992 (*Explicit generalized Pieri maps*, J. Algebra 148, doi 10.1016/0021-8693(92)90237-g), and given non-recursively by HMS21. In the multiplicity-free one-box case the inclusion is unique up to a scalar, so any equivalent formula is prior art. Verified computationally against PieriMaps on 46 cases (GL_3 and GL_5, 2 ≤ |λ| ≤ 5): after mirroring, PieriMaps = λ_a · v_a in Sam's tableau normalisation, and = v_a exactly with column-wedge HW vectors (`PIERIMAPS.md`). | High |
| (3) The recursive lifted-kernel algorithm | **Partially precedented.** Degree-by-degree construction in coordinates inherited from the previous degree is classical on the quotient side: VL93 §2 (graded / nilpotent-quotient algorithm) and Eick 2011 §3–4. BMP16 lifts *identities* (not survivors) degree by degree. Schützer 2026 propagates only integer multiplicity intervals via the one-box Pieri rule. **Not found anywhere:** per-isotypic, highest-weight multiplicity-space recursion in which the lifted surviving spaces are the *coordinates* of the next degree's rank problem. | Medium. VL98 full text and the Schützer–Talpo manuscript remain unread. |
| (4) The certificate architecture | **Not novel in its components.** These are standard: modular-minor rank witnesses that are valid over Q, the observation that a sampled subset of relations gives a valid upper bound (dropping equations only enlarges the kernel), and highest-weight evaluation. They appear explicitly in Schützer 2026 (UFSCar tables, Zenodo 23807359). The rank-mod-p-implies-rank-over-Q argument is classical (VL93 uses it for mod 7). **Not found:** the use of these certificates for *intermediate containing spaces* chained across degrees. Schützer explicitly states that "positive candidates [are] not lifted". | Medium-high |
| (5) The combination | **To our knowledge not previously used.** The combination is: explicit HW Pieri lifts of recursively certified containing kernels, used as the coordinates of the next degree, closing with modular rank certificates, applied to (5,15). This was not found in any source checked. The computational synthesis, not any single ingredient, is the defensible contribution. | Medium (qualified; see gaps) |

## Changes since K-NOV / NOVELTY-STAGE4

- **New prior art for (2):** Maliakas–Olver 1992, *Explicit generalized Pieri maps* (J. Algebra 148), found via Crossref. It is the published general (skew) version of Olver's maps. It should be cited next to Ol82, SW11, HMS21 and Sa09. Only the metadata was seen; the text was not read.
- **Concurrency signal for (1):** the GitHub survey page `bmscomp/bmscomp.github.io/state-of-art/algebra/easiest-open-problem.md` (last commit 2026-10-01) lists "Kuzmin's conjecture, n = 5" as a still-open runner-up. It states the reduction to 176 rank computations with largest dimension 292,864 for (5,4,3,2,1), and says "the survey gives no reason why nobody has run it". So the direct approach has been publicly suggested. This is not a claim of a result, but it raises concurrency risk.
- **Goel:** no change. arXiv 2611.26641 is still v1. Zenodo 24488431 (2026-11-24) is still the latest record. Hexagon 2611.00527v2 (updated 2026-11-24). aiXiv 2611.01504. All give d(n) ≤ n²−2. That is 23 at n = 5, weaker than Higman's 21, so no N(5) claim.
- **Schützer:** Zenodo still has only record 23807360 (2026-10-30) and a row-reducer app (23815983). zbMATH lists a new Schützer preprint, arXiv:2609.04507, *Degree-one Pieri rule for non-symmetric Jack polynomials* (math.CO). From its abstract it is about combinatorics of Jack polynomials and is not relevant to PI kernels. The UFSCar site (fetched 2026-12-06) still lists the Schützer–Talpo manuscript as "Manuscript, 2026" with no URL and no code repository. Its only degree-to-degree statement is the transport of lower bounds by multiplying by a new variable.
- **Drensky–Kostadinov 2026** (arXiv:2601.07750v2, read in HTML):
  - it uses HWVs evaluated on generic matrices, in 2 variables, degrees 10–12;
  - each degree is handled separately ("no explicit lifting of kernels");
  - there is no rank witness or certificate and no statement of modular or exact arithmetic.
  - Verdict: no overlap with (3), (4) or (5).
- **Dotsenko–Lopatin 2026** (arXiv:2610.36638, *Young's lattice, invariant ideals, and weak identities*): from the abstract, a classification of GL-stable ideals via filters in Young's lattice, plus weak identities. Not a computational kernel tower. No overlap (abstract-level).
- **Bremner–Hentzel 2004, Boumova–Drensky, Drensky–Kostadinov 2011, Benanti et al., Romano 2022, Goel ancillary code:** not re-read. The K-NOV verdicts stand (none or partial, as stated there).

## Per-question evidence

### (1) N(5) = 15
- arXiv API, all fields, newest first:
  - "Nagata-Higman": 3 hits (Goel 2611.26641v1; NIP nilrings 2610.03845v3; Köthe 2110.12128).
  - Nagata AND Higman: 3 hits, the same.
  - Kuzmin AND nilpotent: 2 hits (sub-Laplacian index paper; 1705.01039).
  - abs "nil algebras" AND nilpotency: 6 hits, none relevant (Gubarev "New results on nil rings", 1805.07664, …).
  - math.RA AND "nilpotency index": 28 hits, none relevant.
  - math.RA AND nil, newest 50 of 182: none relevant; recent nil-ring items checked by title or abstract.
  - abs "relatively free" AND nil: 0 hits.
- Zenodo:
  - "Nagata-Higman": 2 hits (Goel 24488431, 23965418). Kuzmin AND nilpotency: 2 hits, the same.
  - "nilpotency index" AND nil: 4 hits (2 Goel; 2 Yu, Köthe).
  - "nil algebras": 6 hits, none relevant.
  - "x^5=0" AND nil: 0 hits.
- Hexagon:
  - all:Kuzmin: 3 hits (Goel 2611.00526v1, 2611.00527v2; 2612.00134v2 is about the Euler–Mascheroni constant, unrelated).
  - all:Higman: 5 hits (Goel ×2; the rest unrelated). all:nilpotency: 8 hits (Goel ×2; the rest unrelated).
- aiXiv API v1:
  - The frontier for "Kuzmin" and "Nagata-Higman" shows problem `kuzmin-conjecture-on-nagata-higman-index` as "Not resolved on aiXiv". Its only result on record is 2611.01504 (Goel bound, 2026-11-16).
  - papers?q=Kuzmin and papers?q=Nagata-Higman: 2 hits each, both Goel.
  - papers?q=nil algebra: 7 hits, none relevant.
- zbMATH Open API:
  - Nagata-Higman: 41 hits (newest: Goel 2026; NIP nilrings 2026; then 2022 and older).
  - Kuzmin nil: 7 hits (Goel 2026; Domokos–Mátyás 2018; SZ04; …).
- Crossref: "Nagata-Higman" gave 44,124 relevance hits, sorted by date, all noise in the top 40. "Kuzmin conjecture nil algebras" gave 110,927 noisy hits; none relevant in the top 40.
- Semantic Scholar: "Kuzmin conjecture nilpotency" returned 330 hits; the top 50 include SZ04 and nothing newer on N(5). The citations of arXiv:2611.26641 returned 0. All other S2 queries got HTTP 429.
- MathOverflow / MSE (StackExchange API): "Nagata-Higman" 0 (MO) and 0 (MSE); "Kuzmin nil" 0; "nilpotency index nil" 0.
- GitHub code search:
  - "Nagata-Higman": 9 hits, all RSS dumps, news digests, citation lists or seminar pages. They were checked; the cxy0714 digest lists Goel only.
  - NagataHigman: 4 hits, DeepMind formal-papers (classical 2^n−1 bound, as at stage 4).
  - "Kuzmin conjecture": 3 hits (bmscomp survey ×2, which says open; TIB catalogue record).
  - Repository search "nagata higman" and "kuzmin conjecture": 0 each.
- Web search (general engine; Google Scholar itself not reachable):
  - "Kuzmin conjecture Nagata-Higman index n=5 proved 15" (extended mode): Goel, ESI trace-relations slides, Domokos–Drensky 1512.01578, Drensky math/0506614, pith.science and globalresearchspace mirrors of Goel. No claim.
  - "nil algebras" "x^5=0" … 2025 OR 2026: SZ04 mirrors, Lopatin 1106.0950, Dotsenko et al. 2306.11362 (nonassociative), Köthe counterexample 2609.07996. No claim.
  - "nilpotency index" OR "Nagata-Higman" … superalgebras five generators 2026: nothing new.
- Papex (papex.org): the records listing (page 0, 19 records) and the problems listing were read through WebFetch. They contain nothing on Nagata–Higman, Kuzmin, nil algebras or PI. The only nearby entry is "Bounded Burnside problem". The site has no public search API; curl gets a client-side shell. Coverage is partial: only the first records page was checked.

### (2) Pieri lift
- Crossref "explicit Pieri inclusions": HMS21 (10.37236/9216) and **Maliakas–Olver 1992** (10.1016/0021-8693(92)90237-g) are the top two.
- arXiv abs "Pieri inclusion(s)": 1 hit (HMS 1911.11045). abs Pieri AND "polynomial identities": 1 hit (1307.0733, ZS_n-modules and integer-coefficient identities; no lift).
- zbMATH "Pieri inclusion": 8 hits, none on explicit inclusions for PI.
- Zenodo "Pieri" AND "polynomial identities": 1 hit (18233553, a generic framework, not relevant).
- MO "Pieri inclusion": 3 hits, including Q512995 "Orthogonal projections onto irrep in Pieri inclusion". It is a question about the same classical object and has no PI content.
- GitHub "Pieri inclusion": 38 hits, mostly copies of the Macaulay2 PieriMaps package and one GCT project's notes. None is a PI application.
- Source read: `PieriMaps.m2` (v1.0, Sam 2009, shipped with Macaulay2 1.25.11). `pieriHelper` cites Olver via Daszkiewicz. Its coefficient is `cJ = Π (mu_(J_q) − mu_k + k − J_q)` with sign `(−1)^#J`. That is our D(j) and (−1)^s, with Sam's `mu` being our λ (see `PIERIMAPS.md`).

### (3)–(5) Algorithm, certificates, combination
- Searches: arXiv (math.RA or math.RT) AND abs cocharacter, 55 hits, newest 50 scanned by title. They are all cocharacter or codimension studies (central cocharacters, graded involutions, M_2 with superinvolution, …). None is a recursive kernel tower.
- arXiv math.RA AND "highest weight" AND identities: 1 hit (Lie superalgebra primitive spectrum, not relevant).
- Web search for "polynomial identities highest weight vectors rank modulo prime certificate degree-by-degree kernel lifting": no source combines these. The hits were Drensky–Kostadinov (separate degrees, no certificates) and unrelated certified-rank papers in other areas.
- Zenodo "matrix algebras" AND certified AND identities: 3 hits (Schützer 23807360; 2 unrelated).
- zbMATH au:Schutzer: 18 hits. They include gradings papers, Talpo–Schützer 2021 (graded identities of incidence algebras), Gonçalves–Schützer–Talpo 2016 (A-identities of M_2) and the 2026 Jack–Pieri preprint. None is a kernel-lifting tower.
- zbMATH au:Vaughan-Lee 1990–2026: 58 hits. The recent ones are on Engel Lie algebras, p-groups and free Lie superalgebras. Nothing on nil algebras after VL98.
- VL98 full text is still **inaccessible**. The ORA Oxford record (uuid:04d3272d-…) has no downloadable file, and the publisher DOI is paywalled. Its abstract is as before: representation theory of symmetric groups plus superalgebras, used to compute dimensions of relatively free algebras.

## Inaccessible or unchecked sources (not counted as checked)
1. OpenAlex API: HTTP 429 "Insufficient budget" on all 6 attempts (20:12 and 20:21).
2. Semantic Scholar: HTTP 429 on 6 of 8 queries. Only "Kuzmin conjecture nilpotency" (200) and the Goel citations call (200, 0 citing) succeeded.
3. Google Scholar: returned a JavaScript "Verifying…" wall (`logs/raw/gs_nh`). Not checked.
4. mathnet.ru citing list for SZ04 (adm331): the page shows "cited in 7 articles", but the list loads client-side and did not render. curl got 0 bytes. Not checked.
5. elibrary.ru: no usable response. Not checked.
6. Vaughan-Lee 1998 (IJAC 8) full text: paywalled; ORA has no file.
7. Schützer–Talpo manuscript and Schützer's source code: not public.
8. Olver 1982 report: not seen. Maliakas–Olver 1992 and Sam 2009 JSAG text: metadata only. The PieriMaps *source code* was read and run.
9. Papex: only the first records page and the problems page were checked.
10. arXiv full-text search: not available; only metadata and abstracts were searched.
11. Private repositories, journal submissions under review, and unannounced work are invisible. Goel, Vaughan-Lee, Eick, Lopatin and Shestakov remain plausible concurrent actors. The bmscomp survey shows the direct approach is publicly suggested.

## Recommended wording for the manuscript's novelty paragraph

The current intro paragraph (paper_src.tex, the paragraph beginning "We combine explicit highest-weight Pieri inclusions…") is consistent with these findings. Suggested edits:

1. Add Maliakas–Olver 1992 to the Pieri prior art. Replace "Up to normalization, the same inclusion is computed by the nonrecursive formulas of \cite{HMS21} and by the Macaulay2 package \texttt{PieriMaps} \cite{Sa09}." with:

   > Explicit Pieri maps, including the general skew case, go back to Olver \cite{Ol82} and Maliakas–Olver \cite{MO92}. Non-recursive formulas are given in \cite{HMS21}, and Olver's formula is implemented in the Macaulay2 package \texttt{PieriMaps} \cite{Sa09}. We compared $v_a$ with \texttt{PieriMaps} on all one-box additions with $2\le|\lambda|\le5$ for $GL_3$ and $GL_5$ (46 cases). After mirroring the tensor factors, the two maps agree exactly when highest-weight vectors are normalized as products of column wedges. In \texttt{PieriMaps}' own tableau basis the scalar is $\lambda_a$. We claim no novelty for $v_a$.

   Bib entry: `\bibitem{MO92} M.~Maliakas and P.~J.~Olver, \emph{Explicit generalized Pieri maps}, J.\ Algebra \textbf{148} (1992), 68--85. doi:10.1016/0021-8693(92)90237-g.` Verify the page numbers before use; only DOI-level metadata was seen.

2. Keep the qualified claim, and state it as a computational synthesis:

   > To our knowledge, certified containing highest-weight kernels, lifted one box at a time to serve as the coordinates of the next degree's rank problem, have not previously been used for polynomial identities. Each ingredient is known: explicit Pieri inclusions \cite{Ol82,MO92,SW11,HMS21,Sa09}; modular rank witnesses and the validity of sampled equations for upper bounds \cite{Sch26}; and degree-by-degree construction in inherited coordinates on the quotient side \cite{VL93,Ei11}. Our contribution is their combination into a recursive certified tower, and its application to $(n,m)=(5,15)$. This statement is qualified: we did not consult the full text of \cite{VL98} or the manuscript accompanying \cite{Sch26}.

3. For N(5) itself, avoid "first proof". Suggested: "To our knowledge, no proof of $N(5)=15$, and no upper bound below $21$, has previously appeared (literature search of 6 December 2026)". Re-run this gate immediately before any release request. The retry list is OpenAlex, Semantic Scholar, Google Scholar, the mathnet citing list, Goel's versions, the aiXiv tracker and the Schützer site.
