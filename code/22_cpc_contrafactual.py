"""Reproduction of INEP's IDD and CPC per course, and the CPC with the IDD recomputed (counterfactual).

For each edition it reads the published IDD sheet and CPC sheet, re-standardizes the published raw IDD
within area, recomputes the continuous CPC and the bands with the rules of indicadores.py, and checks
them against the published values (tolerance TOL). If any check fails, nothing is written.
It then substitutes the recomputed IDD (results/15_idd_cursos_<ano>.csv) into the CPC:
cpc_novo = cpc_pub + 0.35 (nidd_novo - nidd_pub), only in area-editions whose recomputed raw IDD links
to every course and stays within TOL_AREA of the published one (script 15 against the IDD sheet).
Outputs: results/22_serie_corrigida.csv, results/22_reproducao.csv, results/22_status_areas.csv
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

# Column patterns (regexes tried in order by s12.col). The CPC layouts of 2016, 2017, 2019, 2021, 2022 and 2023
# are known from real data (2016 and 2017 use the 'Nota Contínua do Enade', 'CPC Contínuo' and 'CPC Faixa' names);
# 2018 is not read yet, so re-check the CPC patterns here when its sheet is read.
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
    """INEP's CSV sheets: latin-1, ';' separator, decimal comma, trailing rows made only of separators."""
    d = pd.read_csv(os.path.join(s12.DADOS, arquivo), sep=';', decimal=',', encoding='latin-1').dropna(how='all')
    d.columns = [re.sub(r'\s+', ' ', re.sub(r'\*', '', str(c))).strip() for c in d.columns]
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
    """Published IDD sheet of an edition: raw IDD, standardized IDD and band (plus category, modality, graduates)."""
    d = _le(s12.ARQ[ano][1], PAD_IDD)
    for c in ['n_enem', 'idd_pub', 'nidd_pub']:
        d[c] = _num(d[c])
    return d[['curso', 'area', 'n_enem', 'idd_pub', 'nidd_pub', 'faixa_idd_pub', 'categoria', 'modalidade', 'participantes']]


def le_cpc(ano):
    """Published CPC sheet of an edition: the eight CPC inputs, the continuous CPC and the band."""
    d = _le(ARQ_CPC[ano], PAD_CPC)
    for c in INSUMOS + ['cpc_pub']:
        d[c] = _num(d[c])
    return d[['curso', 'area', 'categoria', 'modalidade', 'participantes'] + INSUMOS + ['cpc_pub', 'faixa_cpc_pub']]


def status_areas(idd, rec, ano):
    """Area-edition status: does the recomputed raw IDD link to every published course and agree with it?

    idd: frame with curso, area, idd_pub (published raw IDD); rec: results/15 frame with curso and
    idd_antigo_todos (old editions) or idd_novo (2022-2023). entra: all linked and max |dif| <= TOL_AREA;
    estrita: all linked and max |dif| <= the strict tolerance (0.001, 0.0015 in 2021)."""
    ref = 'idd_antigo_todos' if ano in ANOS_ANTIGOS else 'idd_novo'
    r = rec.drop_duplicates('curso').set_index('curso')[ref]
    d = idd[idd['idd_pub'].notna()].copy()
    d['rec'] = d['curso'].map(r)
    d['dif'] = (d['rec'] - d['idd_pub']).abs()
    linhas = []
    for area, g in d.groupby('area', sort=True):
        lig = int(g['rec'].notna().sum())
        mx = g['dif'].max() if lig else np.nan
        todos = lig == len(g)
        entra = bool(todos and mx <= TOL_AREA)
        estrita = bool(todos and mx <= TOL_ESTRITA.get(ano, TOL))
        linhas.append(dict(ano=ano, area=int(area), cursos=len(g), ligados=lig, max_dif=mx, mediana_dif=g['dif'].median(),
                           entra=entra, estrita=estrita))
    return pd.DataFrame(linhas, columns=['ano', 'area', 'cursos', 'ligados', 'max_dif', 'mediana_dif', 'entra', 'estrita'])


def _le_rec(ano):
    return pd.read_csv(f'{RES}/15_idd_cursos_{ano}.csv', sep=';')


def _sem_duplicatas(d, nome, ano):
    dup = d['curso'][d['curso'].duplicated()]
    if len(dup):
        raise ValueError(f'{ano}: duplicated course codes in the {nome} sheet, e.g. {dup.iloc[0]}')


def serie(ano):
    """One row per course of the edition (outer merge of the IDD and CPC sheets) with published, reproduced and corrected values."""
    idd, cpc, rec = le_idd(ano), le_cpc(ano), _le_rec(ano)
    _sem_duplicatas(idd, 'IDD', ano); _sem_duplicatas(cpc, 'CPC', ano)
    st = status_areas(idd, rec, ano)
    idd = idd.rename(columns={'area': 'area_idd', 'categoria': 'cat_idd', 'modalidade': 'mod_idd', 'participantes': 'part_idd'})
    cpc = cpc.rename(columns={'nidd': 'nidd_cpc'})
    m = idd.merge(cpc, on='curso', how='outer', indicator=True).sort_values('curso').reset_index(drop=True)
    origem = m.pop('_merge')  # sheet membership: left_only = IDD sheet only, right_only = CPC sheet only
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
    m['cpc_reproduz'] = (m['cpc_rep'].notna() & ((m['cpc_rep'] - m['cpc_pub']).abs() <= TOL)).astype(bool)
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
    return out


def _dif(a, b):
    """|a - b| where both exist; NaN elsewhere."""
    return (a - b).abs()


def _pior(s, nome, ano, dif, lim):
    i = dif.idxmax()
    raise ReproducaoFalhou(f'{ano}: {nome} differs from the published value by {dif.loc[i]:.6f} (> {lim}); worst course {int(s.loc[i, "curso"])}')


def _bandas_dif(a, b):
    """True where two Int64 band series differ (<NA> equals <NA>)."""
    a, b = a.astype('Int64'), b.astype('Int64')
    return (a.isna() != b.isna()) | ((a != b).fillna(False).astype(bool))


def verifica(s, ano):
    """Reproduction checks of one edition; raises ReproducaoFalhou, else returns the row of the reproduction table."""
    d_rep = _dif(s['nidd_rep'], s['nidd_pub'])
    # a published nidd that cannot be reproduced (e.g. degenerate area) is a failure
    d_rep = d_rep.where(~(s['nidd_pub'].notna() & s['nidd_rep'].isna()), np.inf)
    if (d_rep > TOL).any():
        _pior(s, 'nidd_rep (re-standardized raw IDD)', ano, d_rep, TOL)
    mf = _bandas_dif(s['faixa_idd_rep'], s['faixa_idd_pub'])
    if mf.any():
        raise ReproducaoFalhou(f'{ano}: faixa_idd differs from the published band; worst course {int(s.loc[mf.idxmax(), "curso"])}')
    d_cpc_idd = _dif(s['nidd_cpc'], s['nidd_pub'])
    if (d_cpc_idd > TOL).any():
        _pior(s, 'nidd_cpc (IDD in the CPC sheet vs the IDD sheet)', ano, d_cpc_idd, TOL)
    d_cpc = _dif(s['cpc_rep'], s['cpc_pub'])
    if (d_cpc > TOL).any():
        _pior(s, 'cpc_rep (recomputed continuous CPC)', ano, d_cpc, TOL)
    mf = _bandas_dif(s['faixa_cpc_rep'], s['faixa_cpc_pub'])
    if mf.any():
        raise ReproducaoFalhou(f'{ano}: faixa_cpc differs from the published band; worst course {int(s.loc[mf.idxmax(), "curso"])}')
    sel = s['area_entra'] & s['cpc_pub'].notna() & (s['idd_pub'].notna() | s['nidd_cpc'].isna())  # a CPC-only course with an IDD has no recomputed IDD
    d_novo = _dif(s['cpc_novo'], s['cpc_pub']).where(sel)
    if ano in ANOS_VALIDACAO:
        d_chk = d_novo.where(~sel | d_novo.notna(), np.inf)
        if (d_chk > TOL).any():
            _pior(s, 'cpc_novo (CPC with the recomputed IDD)', ano, d_chk, TOL)
        mf = _bandas_dif(s['faixa_cpc_novo'], s['faixa_cpc_pub']) & sel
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
                n_cpc_nao_reproduzidos=len(nao_rep), cpc_nao_reproduzidos=nao_rep, areas_fora=sorted(fora))


def principal(argv):
    anos = [int(a) for a in argv] or sorted(ARQ_CPC)
    series, repro, status = [], [], []
    try:
        for ano in anos:
            s = serie(ano)
            r = verifica(s, ano)
            series.append(s); repro.append(r)
            status.append(status_areas(le_idd(ano), _le_rec(ano), ano))
            print(ano, f'{r["cursos"]} courses; areas out {r["areas_fora"]}; CPC not reproduced {r["n_cpc_nao_reproduzidos"]}', flush=True)
    except ReproducaoFalhou as e:
        print(f'REPRODUCTION FAILED: {e}', file=sys.stderr)
        sys.exit(1)
    rep = pd.DataFrame(repro)
    rep['areas_fora'] = rep['areas_fora'].map(lambda l: ','.join(map(str, l)))
    rep['cpc_nao_reproduzidos'] = rep['cpc_nao_reproduzidos'].map(lambda l: ','.join(map(str, l)))
    for nome, d in [('22_serie_corrigida.csv', pd.concat(series)), ('22_reproducao.csv', rep), ('22_status_areas.csv', pd.concat(status))]:
        d.to_csv(f'{RES}/{nome}', sep=';', index=False, float_format='%.4f')


if __name__ == '__main__':
    principal(sys.argv[1:])
