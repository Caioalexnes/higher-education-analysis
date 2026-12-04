# Paper A (the IDD method and course ratings, 2016–2021): implementation notes

Dated entries, oldest first. Each entry says what was done, with which code commit, and what it changed.

## 16–18/11/2026 — what was known before this paper

- Scripts 13–15 recomputed the IDD of 2016–2023 from INEP's student-level microdata with both definitions (commits 8dbe4eb and 92acc19, 16/11/2026) for "Selection or Teaching?"; results public on Zenodo (doi:10.5281/zenodo.24328157) on 18/11/2026. The federal–private gaps under both definitions were therefore seen before this paper; the IDD bands and the CPC under the current definition were not.

## 04/12/2026 — design, predictions and plan

- Design approved by the author with predictions P1–P3 and their measures (commit c5a3453); implementation plan (commit dcd8fa7). Both pushed to GitHub by the author on 04/12/2026, before any counterfactual count.
- Course-by-course check of the recomputed raw IDD against the published one: 2016, 2017, 2018, 2022 and 2023 match to at most 0.0009. 2019 matches in every area except Biomedicina (area 55): 295 of 297 courses differ, the published value is about 0.84 times the recomputed one, by up to 1.73 points; the cause is unknown. 2021 matches to 0.001 (values published with 3 decimals), with small constant offsets in Letras-Português (up to 0.017), Física (0.031) and História (0.042) and up to 0.004 in ADS and Pedagogia.
- Correction owed by paper B: "Selection or Teaching?" (`paper/paper_efp.tex`, Computation paragraph) and this README (script 15) say the recomputed IDD reproduces the published values in every edition; Biomedicina 2019 is the exception.
- ter Haar (2021, Avaliação 26(2):568–586, doi:10.1590/S1414-40772021000200012), read in full on 04/12/2026: Enade 2019 only; reproduces the published IDD (Medicine 231 of 232 courses within 0.01) without mentioning the mean over all graduates; no closed form (1−λ)r̄ / λr̄ (equations 1–7, pp. 574–576); Table 1 (p. 582) counts moves between bands 1–2 and 3+ in four areas (Veterinary Medicine 214 courses: 18 up, 16 down; Dentistry 237: 25, 9; Medicine 232: 9, 33; Civil Engineering 715: 4, 231); split-sample reliability INEP vs intercept 0.60/0.822, 0.65/0.880, 0.74/0.851, 0.703/0.834; describes the CPC (IDD 35%, bands 1–2 lead to an on-site visit, p. 580) but does not recompute it.

## 04/12/2026 — CPC spreadsheets

- The author downloaded the CPC spreadsheets of 2016, 2017, 2019, 2021 and 2022 on 04/12/2026; the 2018 `.xlsx` would not download, so INEP's CSV of the same table is used (`portal_CPC_edicao2018.csv`). SHA-256 in `DATA_SHA256SUMS.txt`, sources in the README.
- The 2016 and 2017 sheets name columns differently ('Nota Contínua do Enade', 'CPC Contínuo', 'CPC Faixa'): patterns added (commit 6e4a981). Reader for the 2018 CSV (commit 643f7a2).

## 04/12/2026 — first run of script 22 (code 643f7a2): stopped on reproduction

The run stopped at 2016 (IDD band of course 1100006). Diagnosis on all editions, reported to the author, who approved the fixes and the exclusion below on 04/12/2026:

1. Bands are computed by INEP on the value as published with all its decimals: 6 decimals in 2016, 2018 and 2023, where rounding to 4 changed 1, 2 and 3 bands (e.g. 1.944978 is band 2). Fixed (commit 7ad03f6).
2. In the 2018 CSV, '-' marks a missing value; columns containing it were read as text and their decimal commas never parsed, so the 2018 CPC came out empty. Fixed (63b80e1).
3. In the 2018 IDD sheet, 111 courses have band 1 and a blank standardized IDD; the reproduction gives exactly 0 for all of them, so INEP exported zeros as blanks. They are read as 0 and checked (63b80e1).
4. Courses whose IDD is not published (band 'SC') show a standardized IDD of 0 in some CPC sheets (1,365 courses with a CPC in 2022), but INEP computed their CPC without the IDD (Enade weight 55%). The CPC-sheet IDD is ignored where the IDD sheet publishes none: 110 courses in 2016, 454 in 2017, 2,322 in 2022 (63b80e1).
5. A missing input other than the IDD blocks band 5 (one course in 2021); a missing IDD alone does not (courses with CPC ≥ 3.945 and no IDD get band 5 in every edition). Fixed (7ad03f6).
6. Comparisons at the tolerance limit get a 1e-9 margin: in 2019 the CPC sheet gives the standardized IDD with 3 decimals and the IDD sheet with 4, and they differ by exactly 0.001 (63b80e1, 92fac05).
7. Standardized IDD tolerance derived from the published precision (63b80e1, 92fac05, 33f78fe): tol = max(0.001, u_nidd + 10·u_raw/(b − a)), u the unit of the last published decimal, a and b the lowest and highest raw IDD of the area among courses with |z| ≤ 3 (NIDD = 5(x − a)/(b − a); the weights on a and b sum to 1). A first version used half units (rounding); the second run (code 92fac05) excluded 29 of the 30 areas of 2021 because INEP truncated, not rounded, the 2021 values to 3 decimals: the published raw IDD equals the recomputed value truncated in 75% of courses (rounded: 47%), the published standardized IDD equals the reproduced value truncated in 89% (rounded: 46%). Full units cover both (33f78fe).
8. Excluded, like Biomedicina 2019: Letras-Português 2021 (area 904). Its published standardized IDD is about 0.99 × the reproduced value + 0.053 (254 of 309 courses off, up to 0.058): INEP standardized it with a different set of courses. An area-edition whose standardized IDD is not reproduced within the tolerance of item 7 is out of the counts.
9. Validation editions only (2022–2023, not counted): in 2023, 15 courses have band 5 although a student-questionnaire input is ≤ 0.945; the technical note of the CPC 2022 (NT 4/2023, §8.6a) still requires every input above 0.945 and the 2023 note has not been found yet; these 15 are counted and listed, not failures (only when the continuous value alone gives band 5). In 2023, area 6410 has τ = 0.03 and published IDD values of about 1e-7, below the 4 decimals stored by script 15; validation skips areas with τ < 0.05 (no area of 2016–2021 has τ below 1.1).

## 04/12/2026 — third run of script 22 (code 33f78fe) and script 23

- Script 22 passes every check in every edition (43 s). Areas out: Biomedicina 2019 and Letras-Português 2021. CPCs not reproduced (another input missing): 2019 1, 2021 3, 2023 9. Blank zeros read: 111 (2018). 2023: 15 band-5 courses without the rule; area 6410 skipped in validation.
- Script 23: main CPC sample 38,042 courses of 2016–2021 (612 in areas out; 1,402 without a reproduced CPC, mostly courses without a published CPC); strict sample 35,778. IDD sample 36,313.
- Registered predictions, as computed: P1 not confirmed (federal saldo −109, for-profit −305); P2 confirmed (saldo per course: distance −0.0388, in-person −0.0184); P3 confirmed (share in IDD bands 1 or 5, published: 1–14 graduates 0.206, 40+ 0.005; current: 0.084, 0.141).
- In script 23's drop report the label 'cpc_nao_reproduz' also counts courses without a published CPC, which fail that filter before the band filter; the counts are unaffected.

## 04/12/2026 — sources (Task 7)

- `refs_verificacao.csv` lists every source looked up on 04/12/2026 and its status; only entries with status `verificado` were added to `paper/refs.bib`. The international works were checked on Crossref (the reference-lookup tool of the author's computer could not reach OpenAlex: TLS verification failed, not bypassed): Kane and Staiger (2002), Chetty, Friedman and Rockoff (2014), Guarino, Reckase and Wooldridge (2015), Koedel, Mihaly and Rockoff (2015), Robinson (1991). From their abstracts, Kane and Staiger support the point that noisy indicators misclassify small units, Guarino et al. that the estimator changes rankings, and Robinson the estimation of random effects (BLUP); Chetty et al. and Koedel et al. do not support these points from the abstract alone.
- Regulation (facts): the "satisfactory" indicator for renewing course recognition without an on-site visit is CPC ≥ 3 in every cycle found: Despacho SERES 44/2017 (2015 cycle), 249/2017 (2016), 90/2018 (2017), Portaria SERES 86/2021 (2019), Despacho SERES 114/2021 (2016–2019 consolidation), Despacho 1 of 06/06/2023 (2021), Despacho SERES 1/2024 (2022), Despacho SERES 2/2025 (2023). The 2018 cycle (Despacho SERES 64/2020) was seen only in a news item: to check. The 2015–2016 acts rest on Portaria Normativa 40/2007; from 2017 on, on Portaria Normativa 23/2017, arts. 37–42.
- FIES: Portaria MEC 209/2018, art. 4 (original text read); the amending ordinances read (535/2020, 35/2021, 839/2021) do not touch art. 4; the consolidated text did not open: partial.
- e-MEC: no public source of each course's CC with its date over 2017–2022 was found (only a university's copy for 2024–2025). As the design foresaw (§2, path 2 only if e-MEC had the series), the FIES extension is not built; the paper reports private courses crossing the 3 line, with the caveat that FIES uses the CC when it exists and is more recent.
- Technical notes found: IDD 2016 (NT 33/2017), IDD 2017 (NT 17/2018), IDD 2019 (NT 34/2020), IDD 2021 (NT 8/2022), CPC 2019 (NT 58/2020), CPC 2022 (NT 4/2023). Not found: CPC 2016, 2018, 2021, 2023 and IDD 2018, 2023; NT 29/2023 (IDD 2022) did not open from here. The CPC 2023 note was not found, so the 15 band-5 courses of 2023 remain counted, not explained (validation edition only).
