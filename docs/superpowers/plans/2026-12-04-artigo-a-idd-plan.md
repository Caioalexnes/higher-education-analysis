# Paper A (the IDD method and course ratings, 2016–2021) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The reproduction checks, the mechanical counterfactual (IDD bands and CPC of 2016–2021 under the IDD definition INEP adopted in 2022), the registered counts and predictions P1–P3, the tables and figures, and the text of paper A.

**Architecture:** Same repository and layout as "Selection or Teaching?": numbered scripts in `code/` reading INEP files from `DADOS` and writing `results/`. The testable logic lives in two importable modules (`code/indicadores.py`, `code/contagens.py`); scripts 22 and 23 only read, call and write. The paper lives in `paper/idd/` and shares `paper/refs.bib`. Real data are read only on the author's computer; code and tests can run anywhere.

**Tech Stack:** Python 3.10+ with pandas, numpy, openpyxl, xlrd, matplotlib; pytest; XeLaTeX + BibTeX.

**Spec:** `docs/superpowers/specs/2026-12-04-artigo-a-idd-design.md` (commit c5a3453, approved 04/12/2026; it wins over this plan). "Spec §5.3" etc. refer to it.

## Global Constraints

- Commits authored by `Caio A. F. Cunha <22238300+Caioalexnes@users.noreply.github.com>`, no `Co-Authored-By` or other trailer, directly on `main`. Every commit is shown to the author and approved first; before a push, show the list of files. No force-push. No tag or release without the author's explicit order.
- Code is committed before it runs on real data; results go in a separate commit.
- Predictions P1–P3 and their measures are fixed by spec §5.4 (commit c5a3453). Anything not registered there is reported as exploratory, in its own part of the paper.
- Reproduction tolerance (spec §5.3): maximum absolute difference 0.001 for the standardized IDD, the IDD band, the continuous CPC and the CPC band, in every edition.
- Area-edition rule (spec §5.3, step 0): an area-edition enters the main counts only if every course with a published IDD links to the recomputed file and max |recomputed − published raw IDD| ≤ 0.05; strict sample (appendix): ≤ 0.001, and ≤ 0.0015 in 2021. Today only Biomedicina 2019 (area 55) is out.
- Standardization: within area, z = (x − mean)/sd with unweighted mean and sd (ddof = 1) over courses with a published raw IDD; z < −3 → 0; z > 3 → 5; otherwise 5(z − z_min)/(z_max − z_min), with z_min, z_max over |z| ≤ 3.
- CPC weights: nc 0.20, nidd 0.35, doutores 0.15, mestres 0.075, regime 0.075, odp 0.075, infra 0.05, oport 0.025; without nidd, nc 0.55. Bands: 1 if < 0.945; 2 if < 1.945; 3 if < 2.945; 4 if < 3.945; else 5, but 5 only if every input > 0.945 (otherwise 4).
- Counterfactual: cpc_novo = cpc_pub + 0.35 × (nidd_novo − nidd_pub); courses without a published nidd keep cpc_pub.
- If any reproduction fails: stop and report to the author. Never tune a rule to match. A rule from an edition's technical note may be applied only with the note cited and an entry in `paper/idd/implementation_notes.md`.
- Data: public INEP files only. `download.inep.gov.br` fails TLS verification from the author's computer; never disable TLS verification. Files the scripts cannot fetch are sent to the author as links; he downloads them into Downloads. SHA-256 of every file in `DATA_SHA256SUMS.txt`.
- Paper: English (American spelling), XeLaTeX, first person singular, the author's voice (skill `anthropic-skills:my-writing-style`). Descriptive: no causal claims. Body ≤ about 7,000 words, ≤ 4 tables and 2 figures. The federal × private series (`tab_recomputed`, `fig_series`) stays out of A.
- Every reference is verified (reference-lookup tools, Crossref or the original) before it enters `refs.bib`; unverified ones stay out.
- Subagents have no access to the author's computer. Downloads, real-data runs, commits and pushes on the author's computer are done by the controller.
- Code identifiers in Portuguese as in the existing scripts; docstrings, comments and CSV headers of new results in English or Portuguese as in scripts 13–15 (Portuguese column names, English docstrings).

## Review Focus

1. **A course whose new IDD equals the published one** (every course of 2022–2023). Its standardized IDD, CPC and both bands come back unchanged, to the last digit. *Test in Task 2; run check in Task 5.*
2. **A degenerate area** (one course, all raw IDD equal, a missing raw IDD). Standardized values are NaN for that area, the area is listed, nothing crashes. *Test in Task 2.*
3. **Header variants across editions** (leading spaces, "Nº de", "Nota Padronizada - IDD" in 2016 against "IDD (Contínuo)" later, "SC" in band columns, course codes read as floats). The readers return the same columns and integer codes for both layouts. *Test in Task 3.*
4. **Courses without a published CPC or IDD, or whose published CPC the formula does not reproduce** (another input missing). They keep their published values, stay out of the counts and denominators, and are counted in the reproduction table. *Tests in Tasks 3 and 4.*
5. **A value on a band limit after rounding** (2.9449 against 2.945). Bands are computed after rounding to the decimals the edition publishes; the reproduced published band matches exactly. *Test in Task 2; run check in Task 5.*

## File map

- Create: `code/indicadores.py`, `code/22_cpc_contrafactual.py`, `code/contagens.py`, `code/23_contagens.py`, `tests/test_indicadores.py`, `tests/test_cpc_contrafactual.py`, `tests/test_contagens.py`, `paper/idd/build_idd.py`, `paper/idd/paper_idd.tex`, `paper/idd/tables/`, `paper/idd/figures/`, `paper/idd/implementation_notes.md`, `paper/idd/refs_verificacao.csv`.
- Modify: `DATA_SHA256SUMS.txt`, `README.md`, `paper/refs.bib`.

---

### Task 1: CPC spreadsheets and notes

**Files:** Create `paper/idd/implementation_notes.md`; modify `DATA_SHA256SUMS.txt`, `README.md` (data table).

- [ ] **Step 1:** Find on INEP's results pages the CPC spreadsheets of 2016, 2017, 2018, 2019, 2021 and 2022. Send the author the six links (one message) and ask him to save them in Downloads with their published names.
- [ ] **Step 2:** On the author's computer, check that the six files open with pandas and have one course table each (`s12.ler(nome)` from `code/12_serie_historica.py` finds the header). Expected: six tables with a "Código do Curso" column.
- [ ] **Step 3:** Append the SHA-256 of each file to `DATA_SHA256SUMS.txt` in the file's existing format, and one README data-table row per file with its URL.
- [ ] **Step 4:** Create `paper/idd/implementation_notes.md` with dated entries: the spec commit; the file names and dates of download; the reproduction already known (spec §5.2), including Biomedicina 2019, flagged as a correction the "Selection or Teaching?" text and paper B must carry.
- [ ] **Step 5:** Commit `DATA_SHA256SUMS.txt README.md paper/idd/implementation_notes.md`: `CPC spreadsheets of 2016-2022: checksums, sources and notes for paper A`.

### Task 2: Indicator rules (`code/indicadores.py`)

**Files:** Create `code/indicadores.py`, `tests/test_indicadores.py` (tests import with `sys.path.insert(0, <repo>/code)`).

**Interfaces:**
- Produces: `PESOS_CPC: dict[str, float]` (keys `nc, nidd, doutores, mestres, regime, odp, infra, oport`), `PESO_NC_SEM_IDD = 0.55`, `LIMITES = (0.945, 1.945, 2.945, 3.945)`;
  `nota_padronizada(x: pd.Series, area: pd.Series) -> pd.Series` (0–5, NaN where x is NaN or the area has fewer than 2 values or z_max == z_min);
  `casas_publicadas(s: pd.Series) -> int` (decimals of the published values, 0–4);
  `faixa(x: pd.Series, casas: int) -> pd.Series` (Int64 1–5, `<NA>` for NaN; rounds to `casas` first);
  `faixa_cpc(cpc: pd.Series, insumos: pd.DataFrame, casas: int) -> pd.Series` (`faixa`, then 5 → 4 where any non-null input ≤ 0.945);
  `cpc_continuo(insumos: pd.DataFrame) -> pd.Series` (NaN when an input other than `nidd` is missing);
  `cpc_contrafactual(cpc_pub: pd.Series, nidd_pub: pd.Series, nidd_novo: pd.Series) -> pd.Series`.

- [ ] **Step 1: Write the failing tests**
  - `test_padronizada_linear`: one area, x = 0…18 → 5k/18 for each k.
  - `test_padronizada_outliers`: x = 0…18 plus 200 → 200 gets 5.0, the others 5k/18; x = −200 plus 0…18 → −200 gets 0.0, the others 5k/18.
  - `test_padronizada_por_area`: two areas interleaved in one Series → each equals its own standardization; index preserved.
  - `test_padronizada_degenerada`: area [7] → NaN; area [2, 2, 2] → NaN; area [0, 1, 2, NaN] → [0, 2.5, 5, NaN].
  - `test_casas`: [3.2835, 1.1] → 4; [4.207, 3.0] → 3.
  - `test_faixa_limites`: [0, 0.9449, 0.945, 1.9449, 1.945, 2.945, 3.945, 5, NaN] with `casas=4` → [1, 1, 2, 2, 3, 4, 5, 5, <NA>]; with `casas=3`, 0.9449 → 2.
  - `test_faixa_cpc_regra_5`: cpc [4.2, 4.2, 3.0], inputs all 1.0 / one input 0.9 / all 1.0 → [5, 4, 4].
  - `test_cpc_continuo`: all inputs 5 → 5.0; nc 5, others 0 → 1.0; nidd NaN, nc 5, others 0 → 2.75; `infra` NaN → NaN.
  - `test_contrafactual`: nidd_novo == nidd_pub → identical to cpc_pub (`==`, not approx) and `faixa_cpc` unchanged; nidd_pub NaN → cpc_pub; Δnidd = 1 → +0.35.
- [ ] **Step 2:** `python -m pytest tests/test_indicadores.py -q`. Expected: FAIL (module missing).
- [ ] **Step 3:** Implement `code/indicadores.py` with the signatures above and the rules in Global Constraints.
- [ ] **Step 4:** `python -m pytest tests/test_indicadores.py -q`. Expected: all pass.
- [ ] **Step 5:** Commit `code/indicadores.py tests/test_indicadores.py`: `IDD standardization, CPC formula and bands as INEP computes them (paper A)`.

### Task 3: Corrected series per course (`code/22_cpc_contrafactual.py`)

**Files:** Create `code/22_cpc_contrafactual.py`, `tests/test_cpc_contrafactual.py` (load the script with `importlib`, as `13_metodo_idd.py` loads its neighbors).

**Interfaces:**
- Consumes: `indicadores.*` (Task 2); `12_serie_historica.ler`, `.col`, `.categoria`, `.ARQ` (IDD file of each edition); `results/15_idd_cursos_<ano>.csv` (`curso, lambda, idd_novo, idd_antigo_todos`).
- Produces:
  `ARQ_CPC: dict[int, str]` (the six names from Task 1 plus `2023: 'CPC_2023.xlsx'`), `ANOS_ANTIGOS = (2016, 2017, 2018, 2019, 2021)`, `ANOS_VALIDACAO = (2022, 2023)`, `TOL = 0.001`, `TOL_AREA = 0.05`, `TOL_ESTRITA = {2021: 0.0015}` (default 0.001);
  `le_idd(ano) -> DataFrame[curso:int, area:int, n_enem, idd_pub, nidd_pub, faixa_idd_pub:Int64]`;
  `le_cpc(ano) -> DataFrame[curso:int, area:int, categoria, modalidade ('presencial' or 'distancia'), participantes, nc, nidd, doutores, mestres, regime, odp, infra, oport, cpc_pub, faixa_cpc_pub:Int64]`;
  `status_areas(idd, rec, ano) -> DataFrame[ano, area, cursos, ligados, max_dif, mediana_dif, entra:bool, estrita:bool]` (dif against `idd_antigo_todos` in old editions, `idd_novo` in 2022–2023);
  `serie(ano) -> DataFrame` with `ano, curso, area, categoria, modalidade, participantes, n_enem, lambda, idd_pub, idd_antigo, idd_novo, nidd_pub, nidd_cpc, nidd_rep, nidd_novo, faixa_idd_pub, faixa_idd_rep, faixa_idd_novo, cpc_pub, cpc_rep, cpc_novo, faixa_cpc_pub, faixa_cpc_rep, faixa_cpc_novo, area_entra, area_estrita, cpc_reproduz`;
  `verifica(s, ano) -> dict` (one row of the reproduction table) raising `ReproducaoFalhou(msg)`;
  CLI `python code/22_cpc_contrafactual.py [anos]` → `results/22_serie_corrigida.csv`, `results/22_reproducao.csv`, `results/22_status_areas.csv` (sep `;`, `%.4f`), written only if every edition passes.

- [ ] **Step 1: Write the failing tests** (synthetic files in `tmp_path`, `DADOS` and `RES` monkeypatched):
  - `test_le_cpc_layouts`: two xlsx files with the 2023 header (leading spaces, "Nº de Concluintes Participantes", "CPC (Faixa)" with "SC") and an older-style header (no "Nº de", codes as floats) → same columns, integer `curso`, "SC" → `<NA>`.
  - `test_le_idd_layouts`: "Nota Padronizada - IDD" and "IDD (Contínuo)" both land in `nidd_pub`.
  - `test_status_areas`: area A with max dif 0.03 → `entra` True, `estrita` False; area B with one unlinked course → `entra` False; area C with dif 0.0004 → both True; 2021 with dif 0.0012 → `estrita` True.
  - `test_serie_contrafactual`: toy edition where `idd_novo` equals `idd_pub` in one area → that area's `cpc_novo == cpc_pub` and bands unchanged; a course without nidd keeps `cpc_pub`; a course missing `infra` has `cpc_reproduz` False.
  - `test_verifica_para`: a published nidd perturbed by 0.002 → `ReproducaoFalhou`; nidd in IDD and CPC sheets differing by 0.002 → `ReproducaoFalhou`; in a validation year, `cpc_novo` off by 0.002 → `ReproducaoFalhou`.
- [ ] **Step 2:** `python -m pytest tests/test_cpc_contrafactual.py -q`. Expected: FAIL.
- [ ] **Step 3:** Implement. Column patterns follow `12_serie_historica.col`; `nidd_rep = nota_padronizada(idd_pub, area)` and `nidd_novo = nota_padronizada(idd_novo, area)` over the IDD sheet's courses of the area; bands with `casas_publicadas` of the published column. In areas with `entra` False, `nidd_novo`, `cpc_novo` and the new bands are NaN or `<NA>` (the counts drop those areas).
- [ ] **Step 4:** `python -m pytest tests/ -q`. Expected: all pass.
- [ ] **Step 5:** Commit `code/22_cpc_contrafactual.py tests/test_cpc_contrafactual.py`: `Script 22: reproduction checks and the corrected IDD and CPC per course (code only)`.

### Task 4: Counts and predictions (`code/contagens.py`, `code/23_contagens.py`)

**Files:** Create `code/contagens.py`, `code/23_contagens.py`, `tests/test_contagens.py`.

**Interfaces:**
- Consumes: `results/22_serie_corrigida.csv` (Task 3 columns).
- Produces:
  `GRUPO_CATEGORIA: dict` (Pública Federal → `federal`; Estadual, Municipal → `estadual_municipal`; Privada com fins lucrativos → `com_fins`; Privada sem fins lucrativos, Comunitária/Confessional → `sem_fins_comunitaria`; Especial → `especial`), `FAIXAS_TAMANHO = [(1, 14), (15, 39), (40, None)]`, `FAIXAS_SD = [(1, 5), (6, 10), (11, 20), (21, 40), (41, 80), (81, None)]`;
  `amostra(serie, estrita=False, indicador='cpc') -> DataFrame` (old editions; `area_entra` or `area_estrita`; for `cpc`: `cpc_reproduz` and a published band; for `idd`: a published IDD band);
  `transicoes(d, pub, novo) -> DataFrame` (5×5 counts, rows published band, columns new band);
  `cruzamentos(d, por=None, peso=None) -> DataFrame[grupo, cursos, mudam, sobem, descem, saldo, saldo_prop]` (sobem: published 1–2 → new 3–5; descem: the reverse; `saldo_prop = saldo / cursos`; `peso='participantes'` sums graduates instead of counting);
  `extremos_idd(d) -> DataFrame[tamanho, definicao, cursos, parcela_1_ou_5]`;
  `previsoes(d_cpc, d_idd) -> DataFrame[previsao, medida, valores, confirmada]` with the spec §5.4 rules: P1 true iff saldo(federal) > 0 and saldo(com_fins) < 0; P2 true iff saldo_prop(distancia) < saldo_prop(presencial); P3 true iff the share in IDD band 1 or 5 is larger at 1–14 than at 40+ under the published definition and smaller under the new one;
  CLI `python code/23_contagens.py` → `results/23_transicoes_cpc.csv`, `23_transicoes_idd.csv` (column `ano` = `todas` or the year), `23_cruzamentos.csv` (columns `amostra` principal/estrita, `dimensao` total/tamanho/tamanho_sd/categoria/setor (publica = federal + estadual_municipal; privada = com_fins + sem_fins_comunitaria)/modalidade, `unidade` cursos/concluintes, then the `cruzamentos` columns), `23_extremos_idd.csv`, `23_previsoes.csv` (main sample only).

- [ ] **Step 1: Write the failing tests**
  - `test_transicoes`: six toy courses → the expected 5×5 cells, zeros elsewhere.
  - `test_cruzamentos`: federal 2→3 and 4→4, com_fins 3→2 and 1→2 → federal cursos 2, mudam 1, sobem 1, descem 0, saldo 1; com_fins mudam 2, saldo −1, saldo_prop −0.5; with `peso='participantes'` the sums of graduates.
  - `test_amostra`: rows with `area_entra` False, `cpc_reproduz` False, published band `<NA>`, or `ano` 2022 are dropped; `estrita=True` also drops `area_estrita` False.
  - `test_previsoes`: toy data where P1 holds and P2 fails → `confirmada` [True, False] for P1, P2; P3 from a toy `extremos_idd`.
- [ ] **Step 2:** `python -m pytest tests/test_contagens.py -q`. Expected: FAIL.
- [ ] **Step 3:** Implement `contagens.py` and the thin CLI `23_contagens.py`.
- [ ] **Step 4:** `python -m pytest tests/ -q`. Expected: all pass.
- [ ] **Step 5:** Commit `code/contagens.py code/23_contagens.py tests/test_contagens.py`: `Script 23: band transitions, crossings of the 3 line and predictions P1-P3 (code only)`.

### Task 5: Run on the real files (author's computer)

**Files:** `results/22_*.csv`, `results/23_*.csv`, `paper/idd/implementation_notes.md`, `README.md` (how to run 22–23).

- [ ] **Step 1:** Confirm Tasks 2–4 are committed (`git status` clean for `code/`, `tests/`). Run `python -m pytest tests/ -q` on the author's computer. Expected: all pass.
- [ ] **Step 2:** `cd code && python 22_cpc_contrafactual.py`. Expected: exit 0; `22_status_areas.csv` with `entra` False only for 2019 area 55; `22_reproducao.csv` with max differences ≤ 0.001 in every edition and the 2022–2023 validation passing. Any other outcome (a failed check, another area out, a header not found): stop, write it in the notes and report to the author before any change.
- [ ] **Step 3:** `python 23_contagens.py`. Expected: exit 0 and the five files.
- [ ] **Step 4:** Notes: date, code commit, counts printed (courses per edition, excluded areas, courses whose CPC was not reproduced), the P1–P3 verdicts as computed. README: one paragraph on scripts 22–23 and the new inputs.
- [ ] **Step 5:** Commit `results/22_*.csv results/23_*.csv paper/idd/implementation_notes.md README.md`: `Paper A results: reproduction, corrected series 2016-2021, band changes and predictions`.

### Task 6: Tables and figures (`paper/idd/build_idd.py`)

**Files:** Create `paper/idd/build_idd.py`, `paper/idd/tables/*.tex`, `paper/idd/figures/*.pdf`.

- [ ] **Step 1:** Write `build_idd.py` (reads only `results/15_parametros.csv`, `22_*`, `23_*`; English labels). Body: `tab_reproducao.tex` (T1), `tab_transicao_cpc.tex` (T2, editions pooled), `tab_cruzamentos.tex` (T3: total, size bands 1–14/15–39/40+, category, mode; courses and graduates), `tab_faixas_idd.tex` (T4), `fig_funil.pdf` (F1: standardized IDD against graduates with an Enem score, log scale, published and current definitions side by side, 2019). Appendix: transitions by edition, the six size bands, the strict sample, model parameters by area, F1 for every edition.
- [ ] **Step 2:** `python paper/idd/build_idd.py`, then compile a scratch document that `\input`s every table and includes every figure with XeLaTeX. Expected: no errors; every number in a table equals its CSV cell (check three cells per table by hand and list them in the commit message body).
- [ ] **Step 3:** Commit `paper/idd/build_idd.py paper/idd/tables paper/idd/figures`: `Paper A tables and figures`.

### Task 7: Sources

**Files:** Create `paper/idd/refs_verificacao.csv` (`chave, tipo, conferido_em, doi_ou_url, situacao, nota`); modify `paper/refs.bib`, `paper/idd/implementation_notes.md`.

- [ ] **Step 1:** Open ter Haar (2021) in full (https://www.scielo.br/j/aval/a/SzvcwJ7wnJLjCNXXz4d8pXv/?format=pdf&lang=en). Record with page numbers: the reclassification counts, whether the closed form (1−λ)r̄ / λr̄ appears, whether the averaging over excluded students is mentioned. If it does not open, send the link to the author.
- [ ] **Step 2:** Verify with the reference-lookup tools (`verify_reference`) the candidates of spec §5.6 (Kane and Staiger 2002; Chetty, Friedman and Rockoff 2014; Guarino, Reckase and Wooldridge 2015; Koedel, Mihaly and Rockoff 2015; Cunha and Miller 2014; Robinson 1991), ter Haar 2021 and Fernandes et al. 2021. Keep 3–5 international works that support what the paper will say about them.
- [ ] **Step 3:** Locate and record the official documents: the IDD and CPC technical notes of each edition 2016–2021; Portaria Normativa 23/2017 (art. 38, 42); the SERES dispatches that set the satisfactory parameter in each cycle; Portaria 209/2018 and the wording of art. 4 in force in each year 2017–2022.
- [ ] **Step 4:** Check whether public MEC/INEP data give each course's CC with its date over 2017–2022 (spec §2, FIES extension). Write the answer in the notes; do not build anything; tell the author.
- [ ] **Step 5:** Add only verified entries to `refs.bib`; every row of `refs_verificacao.csv` filled. Commit the three files: `Paper A sources: verified references and regulatory documents`.

### Task 8: Text, part 1 (sections 1–3)

**Files:** Create `paper/idd/paper_idd.tex`.

- [ ] **Step 1:** Load `anthropic-skills:my-writing-style` and `anthropic-skills:regras-de-pesquisa`. Read spec §1, §5.1, §5.5, §5.6 and the EFP letter's three points (spec §1).
- [ ] **Step 2:** Write the preamble as in `paper/paper_efp.tex` (author Caio A. F. Cunha, ORCID 0009-0008-2153-901X, independent researcher, funding, AI declaration, data availability with the repository and Zenodo DOIs) and sections 1–3. The introduction states the one question, credits ter Haar with finding the flaw, and names the 3–5 verified international works in the contributions paragraph. Section 3 states the three assumptions of the counterfactual (spec §5.1), the area-edition rule, the timeline (spec §5.5, with commit hashes) and which counts were registered before the run (P1–P3).
- [ ] **Step 3:** `xelatex`, `bibtex`, `xelatex` ×2. Expected: no errors, no undefined citations or references.
- [ ] **Step 4:** Show the author the PDF of sections 1–3; apply only changes he approves.
- [ ] **Step 5:** Commit `paper/idd/paper_idd.tex`: `Paper A text: introduction, context and method`.

### Task 9: Text, part 2 (results to conclusion, abstract, appendix)

**Files:** Modify `paper/idd/paper_idd.tex`, `README.md`.

- [ ] **Step 1:** Write section 4 (reproduction; compression by size; IDD bands; CPC bands and the 3 line; who was affected), with the registered results (P1–P3) apart from the exploratory ones; section 5 (discussion and limitations, spec §5.6), section 6 (conclusion), the appendix, then the abstract. Abstract and conclusion state the main-sample result and the strict-sample result. Every number comes from `results/` or a table.
- [ ] **Step 2:** Count words of the body (`texcount` or equivalent). Expected: ≤ about 7,000; ≤ 4 tables and 2 figures in the body.
- [ ] **Step 3:** Compile as in Task 8. Expected: no errors or undefined references. README: a section for paper A (question, scripts 22–23, how to build the tables and the PDF).
- [ ] **Step 4:** Show the author the full PDF; apply only changes he approves.
- [ ] **Step 5:** Commit `paper/idd/paper_idd.tex paper/idd/paper_idd.pdf README.md`: `Paper A text: results, discussion, conclusion and abstract`.

After Task 9, outside this plan: `paper-critique`, `citation-check`, `related-work` and `decision-matrix` (rule 16), then the preprint, the Zenodo versions and the journal, each with the author's order.
