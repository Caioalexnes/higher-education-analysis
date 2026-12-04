"""Reproduction of INEP's IDD and CPC per course, and the CPC with the IDD recomputed (counterfactual).

For each edition it reads the published IDD sheet and CPC sheet, re-standardizes the published raw IDD
within area, recomputes the continuous CPC and the bands with the rules of indicadores.py, and checks
them against the published values (tolerance TOL; for the standardized IDD, the area's tol_nidd, which
allows for the rounding or truncation of the published values; every comparison with a margin EPS for float error).
If any check fails, nothing is written.
It then substitutes the recomputed IDD (results/15_idd_cursos_<ano>.csv) into the CPC:
cpc_novo = cpc_pub + 0.35 (nidd_novo - nidd_pub), only in area-editions whose recomputed raw IDD links
to every course and stays within TOL_AREA of the published one (script 15 against the IDD sheet), and
whose published standardized IDD is reproduced within tol_nidd.
Reading fixes found on the real files (author's approval, 04/12/2026): '-' for a missing value in the 2018
CSV; 2018 standardized IDD of band-1 courses exported as blanks (read as 0); no IDD in the CPC of a course
without a published IDD (2022 shows 0); 2023 band 5 with an input <= 0.945 counted, not a failure (CPC 2023
note not found); validation skips areas with tau < TAU_MIN.
The areas left out of the counts, and those left out of the strict sample only, must be exactly the expected ones
(AREAS_FORA_ESPERADAS, AREAS_FORA_ESTRITA_ESPERADAS; ruling R11): any extra or missing area stops the run.
Outputs: results/22_serie_corrigida.csv, results/22_reproducao.csv, results/22_status_areas.csv. Editions can be given as
arguments (e.g. `python 22_cpc_contrafactual.py 2021`); the outputs are then rewritten with those editions only, and
scripts 23 and 24 stop if any of 2016, 2017, 2018, 2019 and 2021 is missing.
"""
import os, re, sys
import importlib.util
import numpy as np
import pandas as pd
from config import RES
import indicadores as ind

aqui = os.path.dirname(os.path.abspath(__file__))
def mod(nome, arq):
    s = importlib.util.spec_from_file_location(nome, os.path.join(aqui, arq)); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
s12 = mod('s12', '12_serie_historica.py')

ARQ_CPC = {2016: 'Resultado_CPC_2016_portal_23_02_2018.xls', 2017: 'resultado_cpc_2017.xlsx', 2018: 'portal_CPC_edicao2018.csv',
           2019: 'resultados_cpc_2019.xlsx', 2021: 'CPC_2021.xlsx', 2022: 'cpc_2022.xlsx', 2023: 'CPC_2023.xlsx'}
ANOS_ANTIGOS = (2016, 2017, 2018, 2019, 2021)
ANOS_VALIDACAO = (2022, 2023)
TOL = 0.001
TOL_AREA = 0.05
TOL_ESTRITA = {2021: 0.0015}
EPS = 1e-9  # float margin on every tolerance (2019: 3 against 4 decimals differ by 0.001 plus 3e-16)
ANOS_FAIXA5_SEM_NOTA = (2023,)  # band 5 with an input <= 0.945 published; NT 4/2023 (CPC 2022, §8.6a) forbids it, 2023 note not found
TAU_MIN = 0.05  # below it (results/15_parametros.csv) the published IDD is ~0, under results/15's 4 decimals: no validation
# areas left out of the counts (entra False) and areas in the counts but out of the strict sample (estrita False), by edition,
# as in the committed results/22_status_areas.csv (code 33f78fe); an edition not listed expects none
AREAS_FORA_ESPERADAS = {2019: [55], 2021: [904]}
AREAS_FORA_ESTRITA_ESPERADAS = {2021: [72, 1402, 2001, 2402]}
NUMERO_CSV = r'-?\d+(,\d+)?'

# Column patterns (regexes tried in order by s12.col). The CPC layouts of 2016 to 2023 are known from real data (2016 and
# 2017 use the 'Nota Contínua do Enade', 'CPC Contínuo' and 'CPC Faixa' names; 2018 is INEP's CSV, read by _ler_csv).
PAD_IDD = {
    'curso': (r'^Código do Curso',),
    'area': (r'^Código da Área',),
    'categoria': (r'Categoria Administrativa',),
    'modalidade': (r'Modalidade de Ensino',),
    'participantes': (r'^(Nº de )?Concluintes Participantes$',),
    'n_enem': (r'^(Nº de )?Concluintes Participantes com nota no Enem$',),
    'idd_pub': (r'Nota Bruta - IDD',),
    'nidd_pub': (r'Nota Padronizada - IDD', r'IDD \(Contínuo\)'),
    'faixa_idd_pub': (r'IDD \(Faixa\)',),
}
PAD_CPC = {
    'curso': (r'^Código do Curso',),
    'area': (r'^Código da Área',),
    'categoria': (r'Categoria Administrativa',),
    'modalidade': (r'Modalidade de Ensino',),
    'participantes': (r'^(Nº de )?Concluintes Participantes$',),
    'nc': (r'Conceito Enade \(Contínuo\)', r'Nota Contínua do Enade'),
    'nidd': (r'Nota Padronizada - IDD',),
    'doutores': (r'Nota Padronizada - Doutores',),
    'mestres': (r'Nota Padronizada - Mestres',),
    'regime': (r'Nota Padronizada - Regime',),
    'odp': (r'Nota Padronizada - Organiza',),
    'infra': (r'Nota Padronizada - Infraestrutura',),
    'oport': (r'Nota Padronizada - Oportunidade',),
    'cpc_pub': (r'CPC \(Cont', r'CPC Contínuo'),
    'faixa_cpc_pub': (r'CPC \(Faixa\)', r'CPC Faixa'),
}
INSUMOS = list(ind.PESOS_CPC)
COLUNAS_SERIE = ['ano', 'curso', 'area', 'categoria', 'modalidade', 'participantes', 'n_enem', 'lambda', 'idd_pub', 'idd_antigo',
                 'idd_novo', 'nidd_pub', 'nidd_cpc', 'nidd_rep', 'nidd_novo', 'faixa_idd_pub', 'faixa_idd_rep', 'faixa_idd_novo',
                 'cpc_pub', 'cpc_rep', 'cpc_novo', 'faixa_cpc_pub', 'faixa_cpc_rep', 'faixa_cpc_novo', 'area_entra', 'area_estrita',
                 'cpc_reproduz']


class ReproducaoFalhou(Exception):
    pass


def _num(s):
    return pd.to_numeric(s, errors='coerce')


def _modalidade(s):
    t = str(s).lower()
    if 'dist' in t or 'ead' in t.split():
        return 'distancia'
    if 'presencial' in t:
        return 'presencial'
    return s


def _ler_csv(arquivo):
    """INEP's CSV sheets: latin-1, ';' separator, decimal comma, '-' for a missing value, trailing rows made only of separators.

    Every column is read as text; in a column whose non-missing values are all numbers (decimal comma), '-' or 'SC',
    the commas become points (_num then reads the numbers and turns '-' and 'SC' into NaN)."""
    d = pd.read_csv(os.path.join(s12.DADOS, arquivo), sep=';', dtype=str, encoding='latin-1').dropna(how='all')
    d.columns = [re.sub(r'\s+', ' ', re.sub(r'\*', '', str(c))).strip() for c in d.columns]
    for c in d.columns:
        v = d[c].dropna()
        if len(v) and (v.str.fullmatch(NUMERO_CSV) | v.isin(['-', 'SC'])).all():
            d[c] = d[c].str.replace(',', '.', regex=False)
    return d


def _le(arquivo, pad):
    d = _ler_csv(arquivo) if arquivo.lower().endswith('.csv') else s12.ler(arquivo)
    saida = {}
    for nome, padroes in pad.items():
        saida[nome] = d[s12.col(d, *padroes)]
    out = pd.DataFrame(saida)
    out['curso'] = _num(out['curso'])
    out = out.dropna(subset=['curso']).copy()
    out['curso'] = out['curso'].astype('int64')
    out['area'] = _num(out['area']).astype('Int64')
    out['categoria'] = out['categoria'].map(s12.categoria)
    out['modalidade'] = out['modalidade'].map(_modalidade)
    out['participantes'] = _num(out['participantes'])
    fx = 'faixa_idd_pub' if 'faixa_idd_pub' in out else 'faixa_cpc_pub'
    out[fx] = _num(out[fx]).astype('Int64')  # 'SC' and blanks become <NA>
    return out.reset_index(drop=True)


def le_idd(ano):
    """Published IDD sheet of an edition: raw IDD, standardized IDD and band (plus category, modality, graduates).

    A blank standardized IDD with a raw IDD and band 1 is read as 0 and marked in nidd_branco (2018: INEP exported
    those zeros as blanks; the nidd_rep check verifies them)."""
    d = _le(s12.ARQ[ano][1], PAD_IDD)
    for c in ['n_enem', 'idd_pub', 'nidd_pub']:
        d[c] = _num(d[c])
    d['nidd_branco'] = (d['nidd_pub'].isna() & d['idd_pub'].notna() & (d['faixa_idd_pub'] == 1).fillna(False)).astype(bool)
    d.loc[d['nidd_branco'], 'nidd_pub'] = 0.0
    return d[['curso', 'area', 'n_enem', 'idd_pub', 'nidd_pub', 'faixa_idd_pub', 'categoria', 'modalidade', 'participantes', 'nidd_branco']]


def le_cpc(ano):
    """Published CPC sheet of an edition: the eight CPC inputs, the continuous CPC and the band."""
    d = _le(ARQ_CPC[ano], PAD_CPC)
    for c in INSUMOS + ['cpc_pub']:
        d[c] = _num(d[c])
    return d[['curso', 'area', 'categoria', 'modalidade', 'participantes'] + INSUMOS + ['cpc_pub', 'faixa_cpc_pub']]


def _tol_nidd(x, k_nidd, k_raw):
    """Reproduction tolerance of the standardized IDD in one area, given its published raw IDD x.

    For non-outliers NIDD = 5 (x - a)/(b - a), with a, b the minimum and maximum raw IDD over |z| <= 3 (z with the
    unweighted mean and sd, ddof = 1). Its partials in a and b weigh (b - x)/(b - a) and (x - a)/(b - a), which sum
    to 1, so to first order |dNIDD| <= 5 (|dx| + max(|da|, |db|))/(b - a) + |d published NIDD|. Each published value
    is taken to be off by up to one unit of its last decimal, which covers rounding (half a unit) and truncation (a
    full unit; INEP truncated the 2021 raw and standardized IDD to 3 decimals, toward zero):
    tol_nidd = max(TOL, 10^-k_nidd + 10 10^-k_raw/(b - a)). TOL if fewer than 2 values or b == a."""
    v = x.dropna()
    if len(v) < 2:
        return TOL
    sd = v.std(ddof=1)
    if not sd > 0:
        return TOL
    dentro = v[((v - v.mean()) / sd).abs() <= 3]
    if len(dentro) == 0 or dentro.max() == dentro.min():
        return TOL
    return max(TOL, 10.0 ** -k_nidd + 10 * 10.0 ** -k_raw / (dentro.max() - dentro.min()))


def status_areas(idd, rec, ano):
    """Area-edition status: does the recomputed raw IDD link to every published course and agree with it, and is the
    published standardized IDD reproduced from the published raw IDD?

    idd: frame with curso, area, idd_pub (published raw IDD) and nidd_pub (published standardized IDD; absent = none);
    rec: results/15 frame with curso and idd_antigo_todos (old editions) or idd_novo (2022-2023).
    tol_nidd: the area's NIDD tolerance (_tol_nidd, decimals of the edition's nidd_pub and idd_pub); max_dif_nidd: max
    |re-standardized - published| NIDD over the area's courses with a published NIDD (inf if one is not reproduced);
    nidd_ok: max_dif_nidd <= tol_nidd + EPS (true if the area has no published NIDD).
    entra: all linked, max |dif| <= TOL_AREA and nidd_ok; estrita: all linked, max |dif| <= the strict tolerance
    (0.001, 0.0015 in 2021) and nidd_ok."""
    ref = 'idd_antigo_todos' if ano in ANOS_ANTIGOS else 'idd_novo'
    r = rec.drop_duplicates('curso').set_index('curso')[ref]
    nidd = idd['nidd_pub'] if 'nidd_pub' in idd else pd.Series(np.nan, index=idd.index)
    k_nidd, k_raw = ind.casas_publicadas(nidd), ind.casas_publicadas(idd['idd_pub'])
    rep = ind.nota_padronizada(idd['idd_pub'], idd['area'])
    dif_nidd = (rep - nidd).abs().where(rep.notna(), np.inf).where(nidd.notna())
    max_nidd = dif_nidd.groupby(idd['area']).max()
    d = idd[idd['idd_pub'].notna()].copy()
    d['rec'] = d['curso'].map(r)
    d['dif'] = (d['rec'] - d['idd_pub']).abs()
    linhas = []
    for area, g in d.groupby('area', sort=True):
        lig = int(g['rec'].notna().sum())
        mx = g['dif'].max() if lig else np.nan
        todos = lig == len(g)
        tol = _tol_nidd(g['idd_pub'], k_nidd, k_raw)
        mx_nidd = max_nidd.get(area, np.nan)
        nidd_ok = bool(np.isnan(mx_nidd) or mx_nidd <= tol + EPS)
        entra = bool(todos and mx <= TOL_AREA + EPS and nidd_ok)
        estrita = bool(todos and mx <= TOL_ESTRITA.get(ano, TOL) + EPS and nidd_ok)
        linhas.append(dict(ano=ano, area=int(area), cursos=len(g), ligados=lig, max_dif=mx, mediana_dif=g['dif'].median(),
                           entra=entra, estrita=estrita, tol_nidd=tol, max_dif_nidd=mx_nidd, nidd_ok=nidd_ok))
    return pd.DataFrame(linhas, columns=['ano', 'area', 'cursos', 'ligados', 'max_dif', 'mediana_dif', 'entra', 'estrita',
                                         'tol_nidd', 'max_dif_nidd', 'nidd_ok'])


def _le_rec(ano):
    return pd.read_csv(f'{RES}/15_idd_cursos_{ano}.csv', sep=';')


def areas_tau_min(ano):
    """Areas of the edition whose estimated sd of the course effect (tau, results/15_parametros.csv) is below TAU_MIN.

    There INEP's published IDD is ~0, below the 4 decimals of results/15, so the validation cannot work. Without the
    file no area is listed (every area is validated)."""
    arq = f'{RES}/15_parametros.csv'
    if not os.path.exists(arq):
        return []
    p = pd.read_csv(arq, sep=';')
    return sorted(int(a) for a in p.loc[(p['ano'] == ano) & (p['tau'] < TAU_MIN), 'area'].unique())


def _sem_duplicatas(d, nome, ano):
    dup = d['curso'][d['curso'].duplicated()]
    if len(dup):
        raise ValueError(f'{ano}: duplicated course codes in the {nome} sheet, e.g. {dup.iloc[0]}')


def serie(ano):
    """One row per course of the edition (outer merge of the IDD and CPC sheets) with published, reproduced and corrected values.

    attrs: status (status_areas table), nidd_branco_zero (blank standardized IDD read as 0), nidd_cpc_sem_idd (CPC-sheet
    IDD dropped because the course has no published IDD), cursos_idd_sem_cpc, cursos_cpc_sem_idd (sheet membership)."""
    idd, cpc, rec = le_idd(ano), le_cpc(ano), _le_rec(ano)
    _sem_duplicatas(idd, 'IDD', ano); _sem_duplicatas(cpc, 'CPC', ano)
    st = status_areas(idd, rec, ano)
    n_branco = int(idd.pop('nidd_branco').sum())
    idd = idd.rename(columns={'area': 'area_idd', 'categoria': 'cat_idd', 'modalidade': 'mod_idd', 'participantes': 'part_idd'})
    cpc = cpc.rename(columns={'nidd': 'nidd_cpc'})
    m = idd.merge(cpc, on='curso', how='outer', indicator=True).sort_values('curso').reset_index(drop=True)
    origem = m.pop('_merge')  # sheet membership: left_only = IDD sheet only, right_only = CPC sheet only
    # no published IDD, no IDD in the CPC: INEP computed it with Enade at 0.55 (2022 shows 0 for band SC)
    sem_idd = m['nidd_pub'].isna()
    n_sem_idd = int((sem_idd & m['nidd_cpc'].notna()).sum())
    m['nidd_cpc'] = m['nidd_cpc'].where(~sem_idd)
    rec = rec.drop_duplicates('curso').set_index('curso')
    m['ano'] = ano
    m['area'] = m['area'].fillna(m['area_idd']).astype('Int64')
    m['categoria'] = m['categoria'].fillna(m['cat_idd'])
    m['modalidade'] = m['modalidade'].fillna(m['mod_idd'])
    m['participantes'] = m['participantes'].fillna(m['part_idd'])
    m['lambda'] = m['curso'].map(rec['lambda']) if 'lambda' in rec else np.nan
    m['idd_antigo'] = m['curso'].map(rec['idd_antigo_todos']) if 'idd_antigo_todos' in rec else np.nan
    m['idd_novo'] = m['curso'].map(rec['idd_novo'])
    # area status: by the IDD sheet's area where the course is in it, else by the CPC sheet's area
    mapa = st.set_index('area')
    chave = m['area_idd'].astype(float).fillna(m['area'].astype(float))
    m['area_entra'] = chave.map(mapa['entra']).fillna(False).astype(bool)
    m['area_estrita'] = chave.map(mapa['estrita']).fillna(False).astype(bool)
    com_idd = m['idd_pub'].notna()
    area_std = m['area_idd']
    m['nidd_rep'] = ind.nota_padronizada(m['idd_pub'], area_std)
    novo_mascarado = m['idd_novo'].where(com_idd & m['area_entra'])
    m['nidd_novo'] = ind.nota_padronizada(novo_mascarado, area_std).where(m['area_entra'])
    # corrected CPC
    ins = m[INSUMOS[:1] + INSUMOS[2:]].copy()
    ins.insert(1, 'nidd', m['nidd_cpc'])
    ins = ins[INSUMOS]
    casas_idd = ind.casas_publicadas(m['nidd_pub'])
    casas_cpc = ind.casas_publicadas(m['cpc_pub'])
    m['cpc_rep'] = ind.cpc_continuo(ins)
    m['cpc_reproduz'] = (m['cpc_rep'].notna() & ((m['cpc_rep'] - m['cpc_pub']).abs() <= TOL + EPS)).astype(bool)
    m['cpc_novo'] = ind.cpc_contrafactual(m['cpc_pub'], m['nidd_cpc'], m['nidd_novo']).where(m['area_entra'])
    ins_novo = ins.copy()
    ins_novo['nidd'] = m['nidd_novo'].where(m['nidd_cpc'].notna())
    m['faixa_idd_rep'] = ind.faixa(m['nidd_pub'], casas_idd)
    m['faixa_idd_novo'] = ind.faixa(m['nidd_novo'], casas_idd)
    m['faixa_cpc_rep'] = ind.faixa_cpc(m['cpc_pub'], ins, casas_cpc)
    m['faixa_cpc_novo'] = ind.faixa_cpc(m['cpc_novo'], ins_novo, casas_cpc)
    for c in ['faixa_idd_novo', 'faixa_cpc_novo']:
        m[c] = m[c].where(m['area_entra'], pd.NA).astype('Int64')
    out = m[COLUNAS_SERIE].copy()
    out.attrs['cursos_idd_sem_cpc'] = int((origem == 'left_only').sum())
    out.attrs['cursos_cpc_sem_idd'] = int((origem == 'right_only').sum())
    out.attrs['nidd_branco_zero'] = n_branco
    out.attrs['nidd_cpc_sem_idd'] = n_sem_idd
    out.attrs['status'] = st
    return out


def _dif(a, b):
    """|a - b| where both exist; NaN elsewhere."""
    return (a - b).abs()


def _pior(s, nome, ano, dif, lim):
    """Raise for the course with the largest dif; lim is a number or a per-course Series."""
    i = dif.idxmax()
    lim = lim.loc[i] if isinstance(lim, pd.Series) else lim
    raise ReproducaoFalhou(f'{ano}: {nome} differs from the published value by {dif.loc[i]:.6f} (> {lim:.6g}); worst course {int(s.loc[i, "curso"])}')


def _bandas_dif(a, b):
    """True where two Int64 band series differ (<NA> equals <NA>)."""
    a, b = a.astype('Int64'), b.astype('Int64')
    return (a.isna() != b.isna()) | ((a != b).fillna(False).astype(bool))


def _difere_faixa_cpc(s, col, cpc, casas, ano, sel, faixa5):
    """Courses in sel whose CPC band col differs from the published one. In ANOS_FAIXA5_SEM_NOTA a published 5 against a
    computed 4 is not a difference when the continuous value cpc alone gives 5 (ind.faixa at casas decimals), i.e. the
    input rule demoted it to 4: those courses go into the set faixa5. Any other mismatch counts."""
    mf = _bandas_dif(s[col], s['faixa_cpc_pub']) & sel
    if ano in ANOS_FAIXA5_SEM_NOTA:
        pub5 = (s['faixa_cpc_pub'].astype('Int64') == 5).fillna(False).astype(bool)
        calc4 = (s[col].astype('Int64') == 4).fillna(False).astype(bool)
        valor5 = (ind.faixa(s[cpc], casas) == 5).fillna(False).astype(bool)
        isento = mf & pub5 & calc4 & valor5
        faixa5.update(s.loc[isento, 'curso'].astype(int).tolist())
        mf = mf & ~isento
    return mf


def verifica(s, ano):
    """Reproduction checks of one edition; raises ReproducaoFalhou, else returns the row of the reproduction table.

    The nidd_rep check compares each course with its area's tol_nidd (s.attrs['status'], TOL without it) and skips the
    areas whose published NIDD is not reproduced (nidd_ok false: out, in areas_fora). In ANOS_FAIXA5_SEM_NOTA a published
    CPC band 5 against a computed 4 whose continuous value alone gives 5 (the input rule demoted it) is counted
    (faixa5_sem_regra, faixa5_sem_regra_cursos), not a failure. The validation (ANOS_VALIDACAO) skips
    the areas with tau < TAU_MIN (areas_tau_min). Every tolerance has the margin EPS."""
    chave = s['area'].astype(float)
    st = s.attrs.get('status')
    if st is not None:
        por_area = st.set_index('area')
        tol = chave.map(por_area['tol_nidd']).fillna(TOL)
        cobre = ~chave.map(por_area['nidd_ok']).eq(False)
    else:
        tol, cobre = pd.Series(TOL, index=s.index), pd.Series(True, index=s.index)
    d_rep = _dif(s['nidd_rep'], s['nidd_pub'])
    # a published nidd that cannot be reproduced (e.g. degenerate area) is a failure, unless status_areas put its area out
    d_rep = d_rep.where(~(s['nidd_pub'].notna() & s['nidd_rep'].isna()), np.inf).where(cobre)
    if (d_rep > tol + EPS).any():
        _pior(s, 'nidd_rep (re-standardized raw IDD)', ano, d_rep.where(d_rep > tol + EPS), tol)
    mf = _bandas_dif(s['faixa_idd_rep'], s['faixa_idd_pub'])
    if mf.any():
        raise ReproducaoFalhou(f'{ano}: faixa_idd differs from the published band; worst course {int(s.loc[mf.idxmax(), "curso"])}')
    d_cpc_idd = _dif(s['nidd_cpc'], s['nidd_pub'])
    if (d_cpc_idd > TOL + EPS).any():
        _pior(s, 'nidd_cpc (IDD in the CPC sheet vs the IDD sheet)', ano, d_cpc_idd, TOL)
    d_cpc = _dif(s['cpc_rep'], s['cpc_pub'])
    if (d_cpc > TOL + EPS).any():
        _pior(s, 'cpc_rep (recomputed continuous CPC)', ano, d_cpc, TOL)
    faixa5 = set()
    casas_cpc = ind.casas_publicadas(s['cpc_pub'])
    mf = _difere_faixa_cpc(s, 'faixa_cpc_rep', 'cpc_pub', casas_cpc, ano, True, faixa5)
    if mf.any():
        raise ReproducaoFalhou(f'{ano}: faixa_cpc differs from the published band; worst course {int(s.loc[mf.idxmax(), "curso"])}')
    tau_min = areas_tau_min(ano)
    # a course whose CPC uses an IDD (nidd_cpc) but that has no published raw IDD has no recomputed IDD
    sel = s['area_entra'] & s['cpc_pub'].notna() & (s['idd_pub'].notna() | s['nidd_cpc'].isna())
    if ano in ANOS_VALIDACAO:
        sel = sel & ~s['area'].isin(tau_min).fillna(False).astype(bool)
    d_novo = _dif(s['cpc_novo'], s['cpc_pub']).where(sel)
    if ano in ANOS_VALIDACAO:
        d_chk = d_novo.where(~sel | d_novo.notna(), np.inf)
        if (d_chk > TOL + EPS).any():
            _pior(s, 'cpc_novo (CPC with the recomputed IDD)', ano, d_chk, TOL)
        mf = _difere_faixa_cpc(s, 'faixa_cpc_novo', 'cpc_novo', casas_cpc, ano, sel, faixa5)
        if mf.any():
            raise ReproducaoFalhou(f'{ano}: faixa_cpc_novo differs from the published band; worst course {int(s.loc[mf.idxmax(), "curso"])}')
    fora = s.loc[s['idd_pub'].notna() & ~s['area_entra'], 'area'].dropna().astype(int).unique().tolist()
    nao_rep = s.loc[s['cpc_pub'].notna() & ~s['cpc_reproduz'], 'curso'].astype(int).tolist()
    med = lambda x: x.dropna().median() if x.notna().any() else np.nan
    mx = lambda x: x.max() if x.notna().any() else np.nan
    d_idd_novo = _dif(s['nidd_novo'], s['nidd_pub'])
    return dict(ano=ano, cursos=len(s), cursos_com_idd=int(s['idd_pub'].notna().sum()), cursos_com_cpc=int(s['cpc_pub'].notna().sum()),
                cursos_idd_sem_cpc=s.attrs.get('cursos_idd_sem_cpc', np.nan), cursos_cpc_sem_idd=s.attrs.get('cursos_cpc_sem_idd', np.nan),
                max_dif_nidd_rep=mx(d_rep.replace(np.inf, np.nan)), mediana_dif_nidd_rep=med(d_rep.replace(np.inf, np.nan)),
                max_dif_nidd_cpc=mx(d_cpc_idd), mediana_dif_nidd_cpc=med(d_cpc_idd),
                max_dif_cpc_rep=mx(d_cpc), mediana_dif_cpc_rep=med(d_cpc),
                max_dif_cpc_novo=mx(d_novo), mediana_dif_cpc_novo=med(d_novo),
                max_dif_nidd_novo=mx(d_idd_novo), mediana_dif_nidd_novo=med(d_idd_novo),
                n_cpc_nao_reproduzidos=len(nao_rep), cpc_nao_reproduzidos=nao_rep, areas_fora=sorted(fora),
                nidd_branco_zero=s.attrs.get('nidd_branco_zero', np.nan), nidd_cpc_sem_idd=s.attrs.get('nidd_cpc_sem_idd', np.nan),
                faixa5_sem_regra=len(faixa5), faixa5_sem_regra_cursos=sorted(faixa5), areas_tau_min=tau_min)


def confere_exclusoes(ano, fora, fora_estrita):
    """Stop (ReproducaoFalhou) unless the areas left out of the counts (fora) and the areas in the counts but out of the
    strict sample (fora_estrita) are exactly AREAS_FORA_ESPERADAS and AREAS_FORA_ESTRITA_ESPERADAS for the edition (none
    if the edition is not listed). An extra area and a missing expected area both stop the run."""
    for nome, obtido, esperado in (('areas out of the counts', fora, AREAS_FORA_ESPERADAS.get(ano, [])),
                                   ('areas out of the strict sample only', fora_estrita, AREAS_FORA_ESTRITA_ESPERADAS.get(ano, []))):
        obtido, esperado = {int(a) for a in obtido}, {int(a) for a in esperado}
        if obtido != esperado:
            raise ReproducaoFalhou(f'{ano}: {nome} {sorted(obtido)}, expected {sorted(esperado)} '
                                   f'(extra {sorted(obtido - esperado)}, missing {sorted(esperado - obtido)})')


def principal(argv):
    anos = [int(a) for a in argv] or sorted(ARQ_CPC)
    series, repro, status = [], [], []
    try:
        for ano in anos:
            s = serie(ano)
            r = verifica(s, ano)
            st = s.attrs.pop('status')  # written as its own CSV (a table in attrs would also break pd.concat)
            confere_exclusoes(ano, r['areas_fora'], st.loc[st['entra'].astype(bool) & ~st['estrita'].astype(bool), 'area'].tolist())
            status.append(st)
            series.append(s); repro.append(r)
            print(ano, f'{r["cursos"]} courses; areas out {r["areas_fora"]}; CPC not reproduced {r["n_cpc_nao_reproduzidos"]}; '
                       f'blank NIDD read as 0: {r["nidd_branco_zero"]}; CPC-sheet NIDD dropped (no published IDD): {r["nidd_cpc_sem_idd"]}; '
                       f'band 5 without the rule: {r["faixa5_sem_regra"]} {r["faixa5_sem_regra_cursos"]}; areas with tau < {TAU_MIN}: {r["areas_tau_min"]}', flush=True)
    except ReproducaoFalhou as e:
        print(f'REPRODUCTION FAILED: {e}', file=sys.stderr)
        sys.exit(1)
    rep = pd.DataFrame(repro)
    for c in ['areas_fora', 'cpc_nao_reproduzidos', 'faixa5_sem_regra_cursos', 'areas_tau_min']:
        rep[c] = rep[c].map(lambda l: ','.join(map(str, l)))
    for nome, d in [('22_serie_corrigida.csv', pd.concat(series)), ('22_reproducao.csv', rep), ('22_status_areas.csv', pd.concat(status))]:
        d.to_csv(f'{RES}/{nome}', sep=';', index=False, float_format='%.4f')


if __name__ == '__main__':
    principal(sys.argv[1:])
