"""Descriptive and exploratory numbers of paper A that no table shows.

Reads results/22_serie_corrigida.csv (stops if any of the editions 2016, 2017, 2018, 2019 and 2021 is missing),
results/22_status_areas.csv, results/22_reproducao.csv and results/15_idd_cursos_<ano>.csv (2016-2021).
The samples are those of script 23 (contagens.amostra, main samples): the CPC sample of the paper's Tables 3 and 4 and
the IDD sample of Table 2.
Writes results/24_exploratorio.csv: one row per number, with columns nome, valor (counts as integers, other values with
4 decimals) and onde (section and paragraph of paper A, or table, where the number is printed).
"""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import RES
import contagens as c

LINHA_3 = 1.945  # lower limit of CPC band 3
JANELA = 0.2  # width of the bins on each side of the line
PESO_IDD = 0.35  # weight of the standardized IDD in the CPC
ANO_TER_HAAR = 2019
# fields of ter Haar (2021), Table 1, by area code; his course counts (232, 715, 214, 237) are those of 2019 here
AREAS_TER_HAAR = {12: 'medicina', 5710: 'engenharia_civil', 5: 'medicina_veterinaria', 6: 'odontologia'}
BIOMEDICINA = (2019, 55)
LETRAS_PORTUGUES = (2021, 904)
TOL = 0.001  # reproduction tolerance of script 22
TAMANHOS = c.rotulo_faixas(c.FAIXAS_TAMANHO)


def lambda_por_tamanho(serie):
    """Median lambda and mean 1 - lambda (the share of the mean residual kept by the old IDD) by size band of n_enem,
    over the courses of 2016-2021 with a lambda (results/15)."""
    d = serie[serie['ano'].isin(c.ANOS_ANTIGOS) & serie['lambda'].notna()]
    tam = d['n_enem'].map(lambda n: c.classifica_tamanho(n, c.FAIXAS_TAMANHO))
    g = d['lambda'].groupby(tam)
    return pd.DataFrame({'mediana': g.median(), 'media_1_menos_lambda': 1 - g.mean()}).reindex(TAMANHOS)


def excluidos(rec, limite=0.01):
    """Courses of results/15 (rec) with graduates left out of the second estimation as outliers (n_estudantes > n_modelo),
    and the share of all courses whose old IDD over all graduates (idd_antigo_todos) differs by more than limite from the
    old IDD over the graduates kept, (1 - lambda) r (idd_antigo_mantidos)."""
    com = rec['n_estudantes'] > rec['n_modelo']
    dif = (rec['idd_antigo_todos'] - rec['idd_antigo_mantidos']).abs()
    return dict(cursos=len(rec), com_excluidos=int(com.sum()), parcela_dif=float((dif > limite).mean()))


def dp_por_tamanho(d_idd):
    """Standard deviation of the published and the current standardized IDD by size band (IDD sample)."""
    return d_idd.groupby('tamanho')[['nidd_pub', 'nidd_novo']].std().reindex(TAMANHOS)


def ter_haar(d_idd, ano=ANO_TER_HAAR, areas=AREAS_TER_HAAR):
    """IDD-band crossings of the 3 line in the fields of ter Haar (2021), one edition: courses, rises (1-2 to 3-5) and
    falls (IDD sample)."""
    d = d_idd[(d_idd['ano'] == ano) & d_idd['area'].isin(list(areas))]
    t = c.cruzamentos(d, 'area').set_index('grupo')
    return t.reindex(list(areas), fill_value=0)[['cursos', 'sobem', 'descem']].astype(int)  # a field without courses: zeros


def decomposicao(d_cpc, linha=LINHA_3, janela=JANELA, peso=PESO_IDD):
    """Why more CPC grades fall than rise (CPC sample).

    Mean change of the CPC; standard deviation of the published and the current CPC; over the grades whose CPC includes
    the IDD (nidd_cpc), standard deviation of the published and the current standardized IDD and their correlation with
    the rest of the CPC, cpc_pub - peso nidd_cpc (= cpc_novo - peso nidd_novo); grades in the bins [linha - janela, linha)
    and [linha, linha + janela), closed on the left like INEP's band limits, with the side of the line given by the
    published band; mean change in band 3 and below the line (bands 1-2), and how many times as many grades band 3 has."""
    delta = d_cpc['cpc_novo'] - d_cpc['cpc_pub']
    com = d_cpc[d_cpc['nidd_cpc'].notna()]
    resto = com['cpc_pub'] - peso * com['nidd_cpc']
    acima = (d_cpc['pub'] >= 3) & (d_cpc['cpc_pub'] < round(linha + janela, 6))
    abaixo = (d_cpc['pub'] <= 2) & (d_cpc['cpc_pub'] >= round(linha - janela, 6))
    b3, b12 = d_cpc['pub'] == 3, d_cpc['pub'] <= 2
    return dict(media_delta_cpc=delta.mean(), dp_cpc_pub=d_cpc['cpc_pub'].std(), dp_cpc_novo=d_cpc['cpc_novo'].std(),
                dp_nidd_pub=com['nidd_cpc'].std(), dp_nidd_novo=com['nidd_novo'].std(),
                corr_nidd_resto_pub=com['nidd_cpc'].corr(resto), corr_nidd_resto_novo=com['nidd_novo'].corr(resto),
                cursos_abaixo_da_linha=int(abaixo.sum()), cursos_acima_da_linha=int(acima.sum()),
                media_delta_faixa3=delta[b3].mean(), media_delta_faixas_1_2=delta[b12].mean(),
                razao_faixa3_faixas_1_2=b3.sum() / b12.sum())


def media_delta_por_grupo(d_cpc, por='grupo'):
    """Mean change of the CPC by group (CPC sample)."""
    return (d_cpc['cpc_novo'] - d_cpc['cpc_pub']).groupby(d_cpc[por]).mean()


def descem_por_faixa_idd(d_cpc):
    """CPC grades that cross the 3 line downward (published 3-5, current 1-2) and, of them, those in IDD band 1 or 2
    under the current definition."""
    desce = (d_cpc['pub'] >= 3) & (d_cpc['novo'] <= 2)
    baixo = pd.to_numeric(d_cpc['faixa_idd_novo'], errors='coerce').isin([1, 2])
    return dict(descem=int(desce.sum()), descem_idd_1_2=int((desce & baixo).sum()))


def sem_idd(d_cpc):
    """CPC grades without a published IDD (their CPC cannot change): all of them, those that change band (0 expected),
    those in the size rows (with graduates with an Enem score) and all grades without such graduates."""
    sem = d_cpc['nidd_pub'].isna()
    nas_faixas = d_cpc['tamanho'] != 'sem_enem'
    return dict(sem_idd=int(sem.sum()), sem_idd_mudam=int((sem & (d_cpc['pub'] != d_cpc['novo'])).sum()),
                sem_idd_nas_faixas=int((sem & nas_faixas).sum()), sem_enem=int((~nas_faixas).sum()))


def extremos_pequenos(d_idd):
    """Share of the courses in published IDD band 1 or 5 that have 1-14 graduates with an Enem score (IDD sample)."""
    e = d_idd[d_idd['pub'].isin([1, 5])]
    return float((e['tamanho'] == TAMANHOS[0]).mean())


def ligacao(status, reproducao):
    """By edition: courses with a published raw IDD that do not link to the recomputed file (22_status_areas: cursos -
    ligados), and courses only in the IDD sheet or only in the CPC sheet (22_reproducao)."""
    sem = (status['cursos'] - status['ligados']).groupby(status['ano']).sum()
    r = reproducao.set_index('ano')
    return pd.DataFrame({'sem_ligacao': sem, 'so_idd': r['cursos_idd_sem_cpc'], 'so_cpc': r['cursos_cpc_sem_idd']}).astype(int)


def diagnosticos(serie, tol=TOL, biomedicina=BIOMEDICINA, letras=LETRAS_PORTUGUES):
    """The two field-editions out of the counts.

    Biomedicine 2019: courses with a published raw IDD, of them linked to the recomputed one, of them differing by more
    than tol, and the median ratio published / recomputed among the latter. Portuguese language and literature 2021:
    least-squares line of the published standardized IDD on the one reproduced from the published raw IDD."""
    b = serie[(serie['ano'] == biomedicina[0]) & (serie['area'] == biomedicina[1]) & serie['idd_pub'].notna()]
    lig = b[b['idd_antigo'].notna()]
    dif = lig[(lig['idd_pub'] - lig['idd_antigo']).abs() > tol + 1e-9]
    p = serie[(serie['ano'] == letras[0]) & (serie['area'] == letras[1]) & serie['nidd_pub'].notna() & serie['nidd_rep'].notna()]
    inclinacao, intercepto = np.polyfit(p['nidd_rep'], p['nidd_pub'], 1)
    return dict(biomedicina_cursos=len(b), biomedicina_ligados=len(lig), biomedicina_diferem=len(dif),
                biomedicina_razao=float((dif['idd_pub'] / dif['idd_antigo']).median()),
                letras_inclinacao=float(inclinacao), letras_intercepto=float(intercepto))


def numeros(serie, status, reproducao, rec, d_cpc, d_idd):
    """Rows (nome, valor, onde) of results/24_exploratorio.csv."""
    out = []
    add = lambda nome, valor, onde: out.append((nome, valor, onde))
    add('parcela_extremos_idd_publicados_1-14', extremos_pequenos(d_idd), '1 para. 6')
    lig = ligacao(status, reproducao)
    for ano, r in lig.iterrows():
        for k in ('sem_ligacao', 'so_idd', 'so_cpc'):
            add(f'{k}_{ano}', int(r[k]), '3.1 para. 1')
    lam = lambda_por_tamanho(serie)
    for tam, r in lam.iterrows():
        add(f'lambda_mediana_{tam}', r['mediana'], '3.2 para. 1')
    add('parcela_antiga_media_40+', lam.loc['40+', 'media_1_menos_lambda'], '3.2 para. 1')
    ex = excluidos(rec)
    add('cursos_15_2016_2021', ex['cursos'], '3.2 para. 2')
    add('cursos_com_excluidos', ex['com_excluidos'], '3.2 para. 2')
    add('parcela_idd_antigo_muda_mais_0.01', ex['parcela_dif'], '3.2 para. 2')
    dg = diagnosticos(serie)
    for k, v in dg.items():
        add(k, v, '3.3 para. 3')
    dp = dp_por_tamanho(d_idd)
    for tam, r in dp.iterrows():
        add(f'dp_nidd_pub_{tam}', r['nidd_pub'], '4.3 para. 1')
        add(f'dp_nidd_novo_{tam}', r['nidd_novo'], '4.3 para. 1')
    th = ter_haar(d_idd)
    for area, r in th.iterrows():
        for k in ('cursos', 'sobem', 'descem'):
            add(f'ter_haar_{AREAS_TER_HAAR[area]}_{k}', int(r[k]), '4.3 para. 2')
    for k, v in decomposicao(d_cpc).items():
        add(k, v, '4.4 para. 2')
    for g, v in media_delta_por_grupo(d_cpc).items():
        add(f'media_delta_cpc_{g}', v, '4.5 para. 2')
    for k, v in sem_idd(d_cpc).items():
        add(f'cpc_{k}', v, 'Table 4 notes')
    for k, v in descem_por_faixa_idd(d_cpc).items():
        add(k, v, '5 para. 1')
    return out


def formata(v):
    """Counts as integers, other values with 4 decimals."""
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    return f'{float(v):.4f}'


def principal():
    serie = pd.read_csv(os.path.join(RES, '22_serie_corrigida.csv'), sep=';')
    c.exige_edicoes(serie)
    status = pd.read_csv(os.path.join(RES, '22_status_areas.csv'), sep=';')
    reproducao = pd.read_csv(os.path.join(RES, '22_reproducao.csv'), sep=';')
    rec = pd.concat([pd.read_csv(os.path.join(RES, f'15_idd_cursos_{a}.csv'), sep=';') for a in c.ANOS_ANTIGOS], ignore_index=True)
    d_cpc, d_idd = c.amostra(serie, indicador='cpc'), c.amostra(serie, indicador='idd')
    out = pd.DataFrame([(n, formata(v), o) for n, v, o in numeros(serie, status, reproducao, rec, d_cpc, d_idd)],
                       columns=['nome', 'valor', 'onde'])
    out.to_csv(os.path.join(RES, '24_exploratorio.csv'), sep=';', index=False)
    print(out.to_string(index=False))


if __name__ == '__main__':
    principal()
