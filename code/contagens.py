"""Counts of band transitions, crossings of the 3 line and predictions P1-P3 (spec section 5.4).

All functions take the corrected series (results/22_serie_corrigida.csv) or a sample drawn from it by
`amostra`. A sample carries the generic columns `pub` and `novo` (published and new band of the chosen
indicator), `grupo` (category group), `setor`, `tamanho` and `tamanho_sd` (size bands of n_enem).
"""
import numpy as np
import pandas as pd

GRUPO_CATEGORIA = {
    'Pública Federal': 'federal',
    'Pública Estadual': 'estadual_municipal',
    'Pública Municipal': 'estadual_municipal',
    'Privada com fins lucrativos': 'com_fins',
    'Privada sem fins lucrativos': 'sem_fins_comunitaria',
    'Comunitária/Confessional': 'sem_fins_comunitaria',
    'Especial': 'especial',
}
SETOR = {'federal': 'publica', 'estadual_municipal': 'publica', 'com_fins': 'privada', 'sem_fins_comunitaria': 'privada'}
FAIXAS_TAMANHO = [(1, 14), (15, 39), (40, None)]
FAIXAS_SD = [(1, 5), (6, 10), (11, 20), (21, 40), (41, 80), (81, None)]
ANOS_ANTIGOS = (2016, 2017, 2018, 2019, 2021)
COLS_FAIXA = ('faixa_idd_pub', 'faixa_idd_rep', 'faixa_idd_novo', 'faixa_cpc_pub', 'faixa_cpc_rep', 'faixa_cpc_novo')


def exige_edicoes(serie, anos=ANOS_ANTIGOS):
    """Raise ValueError if any edition of anos is missing from the corrected series (script 22 run with edition arguments
    rewrites results/22_* with those editions only, and pooled counts would then leave editions out silently)."""
    presentes = set(pd.to_numeric(serie['ano'], errors='coerce').dropna().astype(int))
    faltam = sorted(set(anos) - presentes)
    if faltam:
        raise ValueError(f'editions missing from the corrected series: {faltam}; run script 22 with every edition')


def rotulo_faixas(faixas):
    """Labels such as '1-14', '40+' for a list of (low, high) pairs (high None = open)."""
    return [f'{a}+' if b is None else f'{a}-{b}' for a, b in faixas]


def classifica_tamanho(n, faixas):
    """Size-band label of n_enem; missing or 0 -> 'sem_enem' (kept, visible)."""
    if pd.isna(n) or n < 1:
        return 'sem_enem'
    for (a, b), r in zip(faixas, rotulo_faixas(faixas)):
        if n >= a and (b is None or n <= b):
            return r
    return 'sem_enem'


def amostra(serie, estrita=False, indicador='cpc', relatorio=None):
    """Old editions only, area filter, and for the chosen indicator a published and a new band.

    indicador 'cpc': also requires cpc_reproduz; bands faixa_cpc_pub / faixa_cpc_novo.
    indicador 'idd': bands faixa_idd_pub / faixa_idd_novo.
    estrita=True also requires area_estrita. If `relatorio` is a dict it receives how many
    rows each filter dropped (applied in order: area, CPC reproduction, published band, new band).
    Adds the columns pub, novo, grupo, setor, tamanho, tamanho_sd.
    """
    if indicador not in ('cpc', 'idd'):
        raise ValueError(indicador)
    d = serie[serie['ano'].isin(ANOS_ANTIGOS)].copy()
    for k in COLS_FAIXA:
        if k in d:
            d[k] = pd.to_numeric(d[k], errors='coerce').astype('Int64')
    pub, novo = f'faixa_{indicador}_pub', f'faixa_{indicador}_novo'
    dentro = d['area_entra'].astype(bool)
    if estrita:
        dentro = dentro & d['area_estrita'].astype(bool)
    passos = [('area_fora', ~dentro)]
    if indicador == 'cpc':
        passos.append(('cpc_nao_reproduz', ~d['cpc_reproduz'].astype(bool)))
    passos += [('sem_faixa_publicada', d[pub].isna()), ('sem_faixa_nova', d[novo].isna())]
    rel = {}
    for nome, fora in passos:
        fora = fora.reindex(d.index).fillna(True).astype(bool)
        rel[nome] = int(fora.sum())
        d = d[~fora]
    if relatorio is not None:
        relatorio.update(rel)
    d['pub'], d['novo'] = d[pub], d[novo]
    d['grupo'] = d['categoria'].map(GRUPO_CATEGORIA).fillna('outra')
    d['setor'] = d['grupo'].map(SETOR)
    d['tamanho'] = d['n_enem'].map(lambda n: classifica_tamanho(n, FAIXAS_TAMANHO))
    d['tamanho_sd'] = d['n_enem'].map(lambda n: classifica_tamanho(n, FAIXAS_SD))
    return d.reset_index(drop=True)


def transicoes(d, pub, novo):
    """5x5 counts: rows = published band, columns = new band (column names of d)."""
    t = pd.crosstab(d[pub].astype('Int64'), d[novo].astype('Int64'))
    return t.reindex(index=range(1, 6), columns=range(1, 6), fill_value=0).astype(int)


def _linha(g, peso):
    w = pd.Series(1.0, index=g.index) if peso is None else g[peso].fillna(0).astype(float)
    sobe = (g['pub'] <= 2) & (g['novo'] >= 3)
    desce = (g['pub'] >= 3) & (g['novo'] <= 2)
    cursos = w.sum()
    mudam, sobem, descem = (w[(g['pub'] != g['novo']).to_numpy(bool)].sum(), w[sobe.to_numpy(bool)].sum(), w[desce.to_numpy(bool)].sum())
    saldo = sobem - descem
    return dict(cursos=cursos, mudam=mudam, sobem=sobem, descem=descem, saldo=saldo, saldo_prop=saldo / cursos if cursos else np.nan)


def cruzamentos(d, por=None, peso=None):
    """Crossings of the 3 line by group. `por` is a column name of d (None -> one row 'total').

    sobem: published 1-2 -> new 3-5; descem: the reverse; mudam: any band change; saldo = sobem - descem;
    saldo_prop = saldo / cursos. With `peso` (e.g. 'participantes') every count is a sum of that weight.
    """
    cols = ['grupo', 'cursos', 'mudam', 'sobem', 'descem', 'saldo', 'saldo_prop']
    if por is None:
        return pd.DataFrame([{'grupo': 'total', **_linha(d, peso)}], columns=cols)
    linhas = [{'grupo': g, **_linha(sub, peso)} for g, sub in d.groupby(por, sort=True, dropna=True)]
    return pd.DataFrame(linhas, columns=cols)


def extremos_idd(d):
    """Share of courses in IDD band 1 or 5 by size band (1-14, 15-39, 40+), published and current definition."""
    linhas = []
    for tam in rotulo_faixas(FAIXAS_TAMANHO):
        g = d[d['tamanho'] == tam]
        for definicao, col in (('publicada', 'faixa_idd_pub'), ('atual', 'faixa_idd_novo')):
            f = g[col].dropna()
            linhas.append(dict(tamanho=tam, definicao=definicao, cursos=len(f),
                               parcela_1_ou_5=float(f.isin([1, 5]).mean()) if len(f) else np.nan))
    return pd.DataFrame(linhas, columns=['tamanho', 'definicao', 'cursos', 'parcela_1_ou_5'])


def previsoes(d_cpc, d_idd):
    """Predictions P1-P3 (spec 5.4), main sample.

    P1: saldo(federal) > 0 and saldo(com_fins) < 0 (CPC sample, by category group).
    P2: saldo_prop(distancia) < saldo_prop(presencial) (CPC sample, by modality).
    P3: share in IDD band 1 or 5 larger at 1-14 than at 40+ under the published definition and smaller
        under the new one (IDD sample).
    """
    cg = cruzamentos(d_cpc, 'grupo').set_index('grupo')
    cm = cruzamentos(d_cpc, 'modalidade').set_index('grupo')
    ex = extremos_idd(d_idd).set_index(['tamanho', 'definicao'])['parcela_1_ou_5']

    def val(t, g, col):
        return t.loc[g, col] if g in t.index else np.nan

    fed, cf = val(cg, 'federal', 'saldo'), val(cg, 'com_fins', 'saldo')
    di, pr = val(cm, 'distancia', 'saldo_prop'), val(cm, 'presencial', 'saldo_prop')
    p1 = bool(fed > 0 and cf < 0)
    p2 = bool(di < pr)
    pp, pn = (ex[('1-14', 'publicada')], ex[('40+', 'publicada')]), (ex[('1-14', 'atual')], ex[('40+', 'atual')])
    p3 = bool(pp[0] > pp[1] and pn[0] < pn[1])
    sg = lambda x: 'NA' if pd.isna(x) else f'{x:+.0f}'
    return pd.DataFrame([
        dict(previsao='P1', medida='saldo CPC: federal > 0 e com fins lucrativos < 0',
             valores=f'federal saldo={sg(fed)}; com_fins saldo={sg(cf)}', confirmada=p1),
        dict(previsao='P2', medida='saldo_prop CPC: distancia < presencial',
             valores=f'distancia saldo_prop={di:.4f}; presencial saldo_prop={pr:.4f}', confirmada=p2),
        dict(previsao='P3', medida='parcela IDD 1 ou 5: 1-14 > 40+ (publicada) e 1-14 < 40+ (atual)',
             valores=f'publicada 1-14={pp[0]:.4f} 40+={pp[1]:.4f}; atual 1-14={pn[0]:.4f} 40+={pn[1]:.4f}', confirmada=p3),
    ])
