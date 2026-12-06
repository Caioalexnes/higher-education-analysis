import os, sys, importlib.util
import numpy as np
import pandas as pd
import pytest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, '..', 'code'))
import contagens as c


def carrega():
    s = importlib.util.spec_from_file_location('s24', os.path.join(AQUI, '..', 'code', '24_exploratorio.py'))
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


@pytest.fixture(scope='module')
def m():
    return carrega()


def serie(linhas):
    """Toy 22_serie_corrigida: each row is a dict, defaults fill the rest (a course of 2019 whose bands do not change)."""
    base = dict(ano=2019, curso=0, area=1, categoria='Pública Federal', modalidade='presencial', participantes=10, n_enem=10,
                **{'lambda': 0.5}, idd_pub=0.1, idd_antigo=0.1, idd_novo=0.1, nidd_pub=2.5, nidd_cpc=2.5, nidd_rep=2.5, nidd_novo=2.5,
                cpc_pub=3.0, cpc_novo=3.0, faixa_idd_pub=3, faixa_idd_novo=3, faixa_cpc_pub=4, faixa_cpc_novo=4,
                area_entra=True, area_estrita=True, cpc_reproduz=True)
    d = pd.DataFrame([{**base, 'curso': i, **l} for i, l in enumerate(linhas)])
    for k in ('faixa_idd_pub', 'faixa_idd_novo', 'faixa_cpc_pub', 'faixa_cpc_novo'):
        d[k] = d[k].astype('float')  # as read back from CSV
    return d


def test_lambda_por_tamanho(m):
    s = serie([dict(n_enem=5, **{'lambda': 0.4}), dict(n_enem=14, **{'lambda': 0.6}), dict(n_enem=20, **{'lambda': 0.7}),
               dict(n_enem=40, **{'lambda': 0.8}), dict(n_enem=60, **{'lambda': 0.9}),
               dict(n_enem=60, **{'lambda': 0.1}, ano=2022),  # validation edition: left out
               dict(n_enem=60, **{'lambda': np.nan}),  # no lambda: left out
               dict(n_enem=0, **{'lambda': 0.2})])  # no Enem graduates: not a size band
    t = m.lambda_por_tamanho(s)
    assert list(t.index) == ['1-14', '15-39', '40+']
    assert t.loc['1-14', 'mediana'] == pytest.approx(0.5) and t.loc['15-39', 'mediana'] == pytest.approx(0.7)
    assert t.loc['40+', 'mediana'] == pytest.approx(0.85)
    assert t.loc['40+', 'media_1_menos_lambda'] == pytest.approx(0.15)


def test_excluidos(m):
    rec = pd.DataFrame({'n_estudantes': [10, 12, 8, 5], 'n_modelo': [10.0, 10.0, 8.0, 4.0],
                        'idd_antigo_todos': [0.1, 0.13, -0.2, 0.505], 'idd_antigo_mantidos': [0.1, 0.11, -0.2, 0.5]})
    assert m.excluidos(rec) == dict(cursos=4, com_excluidos=2, parcela_dif=0.25)


def amostra_idd(linhas):
    return c.amostra(serie(linhas), indicador='idd')


def test_dp_por_tamanho(m):
    d = amostra_idd([dict(n_enem=3, nidd_pub=1.0, nidd_novo=2.0), dict(n_enem=4, nidd_pub=3.0, nidd_novo=2.5),
                     dict(n_enem=50, nidd_pub=2.4, nidd_novo=1.0), dict(n_enem=80, nidd_pub=2.6, nidd_novo=4.0)])
    t = m.dp_por_tamanho(d)
    assert t.loc['1-14', 'nidd_pub'] == pytest.approx(np.std([1.0, 3.0], ddof=1))
    assert t.loc['40+', 'nidd_novo'] == pytest.approx(np.std([1.0, 4.0], ddof=1))
    assert np.isnan(t.loc['15-39', 'nidd_pub'])  # no course of that size


def test_ter_haar(m):
    d = amostra_idd([dict(area=12, faixa_idd_pub=2, faixa_idd_novo=3), dict(area=12, faixa_idd_pub=3, faixa_idd_novo=2),
                     dict(area=12, faixa_idd_pub=4, faixa_idd_novo=4), dict(area=5710, faixa_idd_pub=5, faixa_idd_novo=1),
                     dict(area=12, ano=2016, faixa_idd_pub=1, faixa_idd_novo=5),  # other edition
                     dict(area=99, faixa_idd_pub=1, faixa_idd_novo=5)])  # other field
    t = m.ter_haar(d)
    assert list(t.index) == [12, 5710, 5, 6]
    assert t.loc[12].tolist() == [3, 1, 1] and t.loc[5710].tolist() == [1, 0, 1]
    assert t.loc[5].tolist() == [0, 0, 0]  # a field without courses


def amostra_cpc(linhas):
    return c.amostra(serie(linhas), indicador='cpc')


def test_decomposicao(m):
    d = amostra_cpc([
        dict(faixa_cpc_pub=3, faixa_cpc_novo=2, cpc_pub=2.0, nidd_cpc=2.0, nidd_novo=1.0),  # band 3, within 0.2 above
        dict(faixa_cpc_pub=3, faixa_cpc_novo=3, cpc_pub=2.145, nidd_cpc=1.0, nidd_novo=1.0),  # 0.2 above: outside [1.945, 2.145)
        dict(faixa_cpc_pub=2, faixa_cpc_novo=2, cpc_pub=1.745, nidd_cpc=1.0, nidd_novo=2.0),  # 0.2 below: inside [1.745, 1.945)
        dict(faixa_cpc_pub=2, faixa_cpc_novo=2, cpc_pub=1.744, nidd_cpc=3.0, nidd_novo=3.0),  # further below
        dict(faixa_cpc_pub=4, faixa_cpc_novo=4, cpc_pub=3.5, nidd_cpc=np.nan, nidd_novo=np.nan, nidd_pub=np.nan),  # no IDD
    ])
    d['cpc_novo'] = d['cpc_pub'] + 0.35 * (d['nidd_novo'] - d['nidd_cpc']).fillna(0)
    r = m.decomposicao(d)
    delta = d['cpc_novo'] - d['cpc_pub']
    assert r['media_delta_cpc'] == pytest.approx(delta.mean())
    assert r['dp_cpc_pub'] == pytest.approx(d['cpc_pub'].std()) and r['dp_cpc_novo'] == pytest.approx(d['cpc_novo'].std())
    com = d[d['nidd_cpc'].notna()]
    resto = com['cpc_pub'] - 0.35 * com['nidd_cpc']
    assert r['dp_nidd_pub'] == pytest.approx(np.std(com['nidd_cpc'], ddof=1))
    assert r['corr_nidd_resto_pub'] == pytest.approx(np.corrcoef(com['nidd_cpc'], resto)[0, 1])
    assert r['corr_nidd_resto_novo'] == pytest.approx(np.corrcoef(com['nidd_novo'], resto)[0, 1])
    assert (r['cursos_acima_da_linha'], r['cursos_abaixo_da_linha']) == (1, 1)
    assert r['media_delta_faixa3'] == pytest.approx(-0.35 / 2)
    assert r['media_delta_faixas_1_2'] == pytest.approx(0.35 / 2)
    assert r['razao_faixa3_faixas_1_2'] == pytest.approx(1.0)


def test_media_delta_por_grupo(m):
    d = amostra_cpc([dict(categoria='Pública Federal', cpc_novo=3.1), dict(categoria='Pública Federal', cpc_novo=3.3),
                     dict(categoria='Privada com fins lucrativos', cpc_novo=2.9)])
    t = m.media_delta_por_grupo(d)
    assert t['federal'] == pytest.approx(0.2) and t['com_fins'] == pytest.approx(-0.1)


def test_descem_por_faixa_idd(m):
    d = amostra_cpc([dict(faixa_cpc_pub=3, faixa_cpc_novo=2, faixa_idd_novo=1),
                     dict(faixa_cpc_pub=4, faixa_cpc_novo=2, faixa_idd_novo=2),
                     dict(faixa_cpc_pub=3, faixa_cpc_novo=1, faixa_idd_novo=3),
                     dict(faixa_cpc_pub=2, faixa_cpc_novo=3, faixa_idd_novo=1)])  # a rise
    assert m.descem_por_faixa_idd(d) == dict(descem=3, descem_idd_1_2=2)


def test_sem_idd(m):
    d = amostra_cpc([dict(nidd_pub=np.nan, n_enem=0), dict(nidd_pub=np.nan, n_enem=12), dict(nidd_pub=np.nan, n_enem=50),
                     dict(n_enem=0, faixa_cpc_novo=3), dict(n_enem=20)])
    assert m.sem_idd(d) == dict(sem_idd=3, sem_idd_mudam=0, sem_idd_nas_faixas=2, sem_enem=2)


def test_extremos_pequenos(m):
    d = amostra_idd([dict(n_enem=3, faixa_idd_pub=1), dict(n_enem=10, faixa_idd_pub=5), dict(n_enem=45, faixa_idd_pub=5),
                     dict(n_enem=20, faixa_idd_pub=1), dict(n_enem=5, faixa_idd_pub=3)])
    assert m.extremos_pequenos(d) == pytest.approx(0.5)


def test_ligacao(m):
    st = pd.DataFrame({'ano': [2019, 2019, 2022], 'area': [55, 12, 1], 'cursos': [298, 232, 10], 'ligados': [297, 232, 10]})
    rp = pd.DataFrame({'ano': [2019, 2022], 'cursos_idd_sem_cpc': [0, 5], 'cursos_cpc_sem_idd': [0, 0]})
    t = m.ligacao(st, rp)
    assert t.loc[2019].tolist() == [1, 0, 0] and t.loc[2022].tolist() == [0, 5, 0]


def test_diagnosticos(m):
    rec = [0.5, -1.0, 2.0, 0.3]
    bio = [dict(ano=2019, area=55, idd_antigo=x, idd_pub=round(0.8 * x, 4)) for x in rec[:3]]
    bio += [dict(ano=2019, area=55, idd_antigo=0.3, idd_pub=0.3),  # reproduced
            dict(ano=2019, area=55, idd_antigo=np.nan, idd_pub=0.2),  # not linked
            dict(ano=2019, area=55, idd_antigo=0.4, idd_pub=np.nan)]  # no published IDD
    rep = [1.0, 2.0, 4.0]
    let = [dict(ano=2021, area=904, nidd_rep=x, nidd_pub=0.99 * x + 0.053) for x in rep]
    r = m.diagnosticos(serie(bio + let))
    assert (r['biomedicina_cursos'], r['biomedicina_ligados'], r['biomedicina_diferem']) == (5, 4, 3)
    assert r['biomedicina_razao'] == pytest.approx(0.8)
    assert r['letras_inclinacao'] == pytest.approx(0.99) and r['letras_intercepto'] == pytest.approx(0.053)


def test_formata(m):
    assert m.formata(3) == '3' and m.formata(np.int64(4218)) == '4218'
    assert m.formata(0.123456) == '0.1235' and m.formata(np.float64(-0.0013)) == '-0.0013'


def arquivos(tmp, anos=c.ANOS_ANTIGOS):
    """Toy results/ folder for principal: a corrected series with every field the numbers need, status, reproduction
    table and results/15 files."""
    linhas = []
    for ano in anos:
        linhas += [dict(ano=ano, area=12, n_enem=5, faixa_idd_pub=1, faixa_idd_novo=3),
                   dict(ano=ano, area=5710, n_enem=50, faixa_cpc_pub=3, faixa_cpc_novo=2, cpc_pub=2.0, cpc_novo=1.65,
                        nidd_cpc=3.0, nidd_novo=2.0, idd_novo=-0.25, faixa_idd_novo=2),
                   dict(ano=ano, area=5710, n_enem=50, idd_novo=0.0, nidd_novo=2.5, area_entra=False),  # second point of the line
                   dict(ano=ano, area=1, n_enem=20, faixa_cpc_pub=2, faixa_cpc_novo=2, cpc_pub=1.8, cpc_novo=1.8, nidd_cpc=1.0,
                        nidd_novo=1.0)]
    linhas += [dict(ano=2019, area=55, idd_antigo=x, idd_pub=0.8 * x, area_entra=False) for x in (0.5, 1.0)]
    linhas += [dict(ano=2021, area=904, nidd_rep=x, nidd_pub=x + 0.05, area_entra=False) for x in (1.0, 2.0)]
    serie(linhas).to_csv(tmp / '22_serie_corrigida.csv', sep=';', index=False)
    pd.DataFrame({'ano': list(anos), 'area': 12, 'cursos': 1, 'ligados': 1}).to_csv(tmp / '22_status_areas.csv', sep=';', index=False)
    pd.DataFrame({'ano': list(anos), 'cursos_idd_sem_cpc': 0, 'cursos_cpc_sem_idd': 0}).to_csv(tmp / '22_reproducao.csv', sep=';', index=False)
    pd.DataFrame({'ano': [a for a in anos for _ in (0, 1)], 'area': [5710, 1] * len(anos), 'tau': 2.0}).to_csv(
        tmp / '15_parametros.csv', sep=';', index=False)
    for ano in c.ANOS_ANTIGOS:
        pd.DataFrame({'curso': [1, 2], 'n_estudantes': [10, 11], 'n_modelo': [10.0, 10.0], 'idd_antigo_todos': [0.1, 0.3],
                      'idd_antigo_mantidos': [0.1, 0.2]}).to_csv(tmp / f'15_idd_cursos_{ano}.csv', sep=';', index=False)


def test_principal(m, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(m, 'RES', str(tmp_path))
    arquivos(tmp_path)
    m.principal()
    out = pd.read_csv(tmp_path / '24_exploratorio.csv', sep=';', dtype=str).set_index('nome')
    assert list(out.columns) == ['valor', 'onde']
    assert out.loc['cursos_com_excluidos', 'valor'] == '5' and out.loc['cursos_15_2016_2021', 'valor'] == '10'
    assert out.loc['parcela_idd_antigo_muda_mais_0.01', 'valor'] == '0.5000'
    assert out.loc['ter_haar_medicina_sobem', 'valor'] == '1' and out.loc['ter_haar_medicina_sobem', 'onde'] == '4.3 para. 2'
    assert out.loc['descem', 'valor'] == '5' and out.loc['descem_idd_1_2', 'valor'] == '5'
    assert out.loc['biomedicina_razao', 'valor'] == '0.8000'
    assert out.loc['letras_intercepto', 'valor'] == '0.0500'
    # new rows: five falls (one per edition, distinct toy course codes), four without 2021, slope 2, se_idd = 2 sqrt(0.5), se_cpc = 0.35 * 2 * se_idd
    assert out.loc['descem_cursos_distintos', 'valor'] == '5' and out.loc['descem_cursos_distintos', 'onde'] == '4.4 para. 1'
    assert out.loc['sobem_cursos_distintos', 'valor'] == '0'
    assert out.loc['descem_sem_2021', 'valor'] == '4' and out.loc['descem_sem_2021', 'onde'] == '4.5 para. 3'
    assert out.loc['sobem_sem_2021', 'valor'] == '0'
    assert out.loc['descem_alem_1ep', 'valor'] == '0' and out.loc['descem_alem_1ep', 'onde'] == '5 para. 3'  # k = 0.295 / 0.99 < 1
    assert out.loc['descem_alem_2ep_40+', 'valor'] == '0'
    inc = pd.read_csv(tmp_path / '24_incerteza.csv', sep=';', index_col='tamanho')
    assert list(inc.index) == ['1-14', '15-39', '40+', 'Total'] and inc.loc['Total', 'descem'] == 5


def test_principal_para_sem_edicao(m, tmp_path, monkeypatch):
    monkeypatch.setattr(m, 'RES', str(tmp_path))
    arquivos(tmp_path, anos=(2016, 2017, 2019, 2021))
    with pytest.raises(ValueError, match='2018'):
        m.principal()
    assert not (tmp_path / '24_exploratorio.csv').exists()


def test_cursos_distintos(m):
    d = amostra_cpc([dict(curso=7, ano=2016, faixa_cpc_pub=3, faixa_cpc_novo=2), dict(curso=7, ano=2017, faixa_cpc_pub=4, faixa_cpc_novo=1),
                     dict(curso=8, faixa_cpc_pub=3, faixa_cpc_novo=2), dict(curso=9, faixa_cpc_pub=3, faixa_cpc_novo=3),
                     dict(curso=5, ano=2016, faixa_cpc_pub=2, faixa_cpc_novo=3), dict(curso=5, ano=2017, faixa_cpc_pub=1, faixa_cpc_novo=4)])
    assert m.cursos_distintos(d) == dict(descem=2, sobem=1)
    assert c.cruzamentos(d)[['descem', 'sobem']].iloc[0].tolist() == [3, 2]


def test_sem_edicao(m):
    d = amostra_cpc([dict(curso=1, ano=2021, faixa_cpc_pub=3, faixa_cpc_novo=2), dict(curso=2, ano=2021, faixa_cpc_pub=2, faixa_cpc_novo=3),
                     dict(curso=3, ano=2019, faixa_cpc_pub=3, faixa_cpc_novo=2), dict(curso=4, ano=2018, faixa_cpc_pub=2, faixa_cpc_novo=4)])
    assert m.sem_edicao(d) == dict(descem=1, sobem=1)
    assert m.sem_edicao(d, ano=2019) == dict(descem=1, sobem=2)


def linha_padronizacao(a, b, ano=2019, area=1, x=(0.0, 0.5, 1.0, 1.5)):
    """Courses of one field-edition with nidd_novo = 5 (idd_novo - a) / (b - a), clipped at 0 and 5."""
    linhas = [dict(ano=ano, area=area, idd_novo=v, nidd_novo=float(np.clip(5 * (v - a) / (b - a), 0, 5))) for v in x]
    return linhas + [dict(ano=ano, area=area, idd_novo=a - 1.0, nidd_novo=0.0), dict(ano=ano, area=area, idd_novo=b + 1.0, nidd_novo=5.0)]


def test_inclinacao_padronizacao(m):
    s = serie(linha_padronizacao(-0.4, 1.6) + linha_padronizacao(-1.0, 0.5, area=2, x=(-0.5, -0.2, 0.0, 0.3)) + [dict(ano=2019, area=3, idd_novo=0.2, nidd_novo=2.5)])
    t = m.inclinacao_padronizacao(s)
    assert t.loc[(2019, 1)] == pytest.approx(5 / 2.0) and t.loc[(2019, 2)] == pytest.approx(5 / 1.5)
    assert np.isnan(t.loc[(2019, 3)])  # one course on the linear part: no slope
    assert t.attrs['residuo_maximo'] < 1e-12


def test_inclinacao_residuo(m):
    ruim = linha_padronizacao(-0.4, 1.6)
    ruim[1]['nidd_novo'] += 0.01  # not on the line
    with pytest.raises(ValueError, match='not linear'):
        m.inclinacao_padronizacao(serie(ruim))
    pequeno = linha_padronizacao(-0.4, 1.6)
    pequeno[1]['nidd_novo'] += 0.0004  # inside the tolerance
    assert m.inclinacao_padronizacao(serie(pequeno)).loc[(2019, 1)] == pytest.approx(2.5, abs=0.01)


def d_se(linhas, tau=2.0, extra=()):
    s = serie(linha_padronizacao(-0.4, 1.6) + list(extra))
    d = amostra_cpc(linhas)
    return s, d, pd.DataFrame({'ano': [2019], 'area': [1], 'tau': [tau]})


def test_erro_padrao_cpc(m):
    s, d, p = d_se([dict(faixa_cpc_pub=3, faixa_cpc_novo=2, cpc_novo=1.5, **{'lambda': 0.75}), dict(**{'lambda': np.nan})])
    r = m.erro_padrao_cpc(d, p, s)
    se_idd = np.sqrt(4.0 * 0.25)
    assert r.loc[0, 'se_idd'] == pytest.approx(se_idd) and r.loc[0, 'inclinacao'] == pytest.approx(2.5)
    assert r.loc[0, 'se_cpc'] == pytest.approx(0.35 * 2.5 * se_idd)
    assert np.isnan(r.loc[1, 'se_cpc'])  # a grade without lambda that does not cross: left empty
    # a falling grade without a finite se_cpc raises
    s, d, p = d_se([dict(faixa_cpc_pub=3, faixa_cpc_novo=2, **{'lambda': np.nan})])
    with pytest.raises(ValueError, match='no finite standard error'):
        m.erro_padrao_cpc(d, p, s)
    s, d, p = d_se([dict(faixa_cpc_pub=2, faixa_cpc_novo=4, area=9)])  # field-edition without tau and slope
    with pytest.raises(ValueError, match='no finite standard error'):
        m.erro_padrao_cpc(d, p, s)


def test_erro_padrao_cpc_tau_por_campo(m):
    # tau matched by (ano, area): another field in the same edition and the same field in another edition have their own tau
    s = serie(linha_padronizacao(-0.4, 1.6) + linha_padronizacao(-1.0, 0.5, area=2, x=(-0.5, -0.2, 0.0, 0.3))
              + linha_padronizacao(-0.4, 1.6, ano=2018))
    p = pd.DataFrame({'ano': [2019, 2019, 2018], 'area': [1, 2, 1], 'tau': [2.0, 3.0, 5.0]})
    d = amostra_cpc([dict(area=a, ano=y, faixa_cpc_pub=3, faixa_cpc_novo=2, **{'lambda': 0.0}) for a, y in ((1, 2019), (2, 2019), (1, 2018))])
    r = m.erro_padrao_cpc(d, p, s)
    assert r['se_idd'].tolist() == pytest.approx([2.0, 3.0, 5.0])
    assert r['inclinacao'].tolist() == pytest.approx([2.5, 5 / 1.5, 2.5])
    assert r['se_cpc'].tolist() == pytest.approx([0.35 * 2.5 * 2.0, 0.35 * 5 / 1.5 * 3.0, 0.35 * 2.5 * 5.0])


def test_incerteza_limiares(m):
    # se_cpc = 0.5: k = |cpc_novo - 1.945| / 0.5 -> 1.0 (not beyond 1), 1.2, 2.0 (not beyond 2), 2.4
    linhas = [dict(n_enem=10, faixa_cpc_pub=3, faixa_cpc_novo=2, cpc_novo=cn, se_cpc=0.5) for cn in (1.445, 1.345, 0.945, 0.745)]
    linhas += [dict(n_enem=10, faixa_cpc_pub=2, faixa_cpc_novo=3, cpc_novo=2.445, se_cpc=0.5),  # rise at k = 1
               dict(n_enem=10, faixa_cpc_pub=1, faixa_cpc_novo=3, cpc_novo=2.695, se_cpc=0.5)]  # rise at k = 1.5
    linhas += [dict(n_enem=10, se_cpc=0.1), dict(n_enem=50, faixa_cpc_pub=3, faixa_cpc_novo=2, cpc_novo=1.0, se_cpc=0.2)]
    t = m.incerteza(amostra_cpc(linhas))
    assert list(t.index) == ['1-14', '15-39', '40+', 'Total'] and t.index.name == 'tamanho'
    assert t.loc['1-14', ['descem', 'descem_alem_1ep', 'descem_alem_2ep']].tolist() == [4, 3, 1]
    assert t.loc['1-14', ['sobem', 'sobem_alem_1ep', 'sobem_alem_2ep']].tolist() == [2, 1, 0]
    assert t.loc['40+', ['descem', 'descem_alem_1ep', 'descem_alem_2ep']].tolist() == [1, 1, 1]
    assert t.loc['1-14', 'se_cpc_mediana'] == pytest.approx(0.5) and t.loc['40+', 'se_cpc_mediana'] == pytest.approx(0.2)
    assert t.loc['15-39'].fillna(0).sum() == 0
    assert t.loc['Total', 'se_cpc_mediana'] == pytest.approx(0.5)  # median of 0.5 x6, 0.1, 0.2
    for col in t.columns[:-1]:
        assert t.loc['Total', col] == t.loc[['1-14', '15-39', '40+'], col].sum() and np.issubdtype(t[col].dtype, np.integer)
