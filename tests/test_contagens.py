import os, sys, importlib.util
import numpy as np
import pandas as pd
import pytest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, '..', 'code'))
import contagens as c


def serie(linhas):
    """Toy 22_serie_corrigida: each row is a dict, defaults fill the rest."""
    base = dict(ano=2019, curso=0, area=1, categoria='Pública Federal', modalidade='presencial', participantes=10, n_enem=10,
                faixa_idd_pub=3, faixa_idd_novo=3, faixa_cpc_pub=3, faixa_cpc_novo=3,
                area_entra=True, area_estrita=True, cpc_reproduz=True)
    d = pd.DataFrame([{**base, 'curso': i, **l} for i, l in enumerate(linhas)])
    for k in ('faixa_idd_pub', 'faixa_idd_novo', 'faixa_cpc_pub', 'faixa_cpc_novo'):
        d[k] = d[k].astype('float')  # as read back from CSV
    return d


def test_transicoes():
    d = pd.DataFrame({'pub': pd.array([1, 1, 2, 5, 3, 3], dtype='Int64'), 'novo': pd.array([1, 2, 2, 4, 3, 3], dtype='Int64')})
    t = c.transicoes(d, 'pub', 'novo')
    esperado = np.zeros((5, 5), dtype=int)
    esperado[0, 0] = 1; esperado[0, 1] = 1; esperado[1, 1] = 1; esperado[4, 3] = 1; esperado[2, 2] = 2
    assert t.shape == (5, 5)
    assert list(t.index) == [1, 2, 3, 4, 5] and list(t.columns) == [1, 2, 3, 4, 5]
    assert (t.values == esperado).all()


def toy_cruz():
    return c.amostra(serie([
        dict(categoria='Pública Federal', faixa_cpc_pub=2, faixa_cpc_novo=3, participantes=30),
        dict(categoria='Pública Federal', faixa_cpc_pub=4, faixa_cpc_novo=4, participantes=10),
        dict(categoria='Privada com fins lucrativos', faixa_cpc_pub=3, faixa_cpc_novo=2, participantes=5),
        dict(categoria='Privada com fins lucrativos', faixa_cpc_pub=1, faixa_cpc_novo=2, participantes=15),
    ]), indicador='cpc')


def test_cruzamentos():
    r = c.cruzamentos(toy_cruz(), 'grupo').set_index('grupo')
    f, p = r.loc['federal'], r.loc['com_fins']
    assert (f.cursos, f.mudam, f.sobem, f.descem, f.saldo) == (2, 1, 1, 0, 1)
    # com_fins: 3->2 is a descent; 1->2 changes band but stays inside 1-2 (neither rise nor descent)
    assert (p.cursos, p.mudam, p.sobem, p.descem, p.saldo, p.saldo_prop) == (2, 2, 0, 1, -1, -0.5)
    t = c.cruzamentos(toy_cruz())
    assert list(t.grupo) == ['total'] and t.cursos[0] == 4
    w = c.cruzamentos(toy_cruz(), 'grupo', peso='participantes').set_index('grupo')
    assert (w.loc['federal'].cursos, w.loc['federal'].mudam, w.loc['federal'].saldo) == (40, 30, 30)
    assert w.loc['com_fins'].saldo_prop == pytest.approx(-5 / 20)


def test_cruzamentos_descem():
    """descem: published 3-5 -> new 1-2."""
    d = c.amostra(serie([
        dict(categoria='Privada com fins lucrativos', faixa_cpc_pub=3, faixa_cpc_novo=2),
        dict(categoria='Privada com fins lucrativos', faixa_cpc_pub=4, faixa_cpc_novo=1),
    ]), indicador='cpc')
    p = c.cruzamentos(d, 'grupo').set_index('grupo').loc['com_fins']
    assert (p.mudam, p.sobem, p.descem, p.saldo, p.saldo_prop) == (2, 0, 2, -2, -1.0)


def test_amostra():
    s = serie([
        dict(),                                          # kept
        dict(area_entra=False, area_estrita=False),     # area out
        dict(cpc_reproduz=False),                        # not reproduced
        dict(faixa_cpc_pub=np.nan),                      # no published band
        dict(faixa_cpc_novo=np.nan),                     # no new band
        dict(ano=2022),                                  # validation edition
        dict(area_estrita=False),                        # kept only in the main sample
        dict(categoria='nan'),                           # kept, group 'outra'
    ])
    a = c.amostra(s)
    assert sorted(a.curso) == [0, 6, 7]
    assert sorted(c.amostra(s, estrita=True).curso) == [0, 7]
    assert a.faixa_cpc_pub.dtype == 'Int64'
    assert a.set_index('curso').loc[7, 'grupo'] == 'outra'
    # IDD sample ignores cpc_reproduz and the CPC bands
    i = c.amostra(s, indicador='idd')
    assert sorted(i.curso) == [0, 2, 3, 4, 6, 7]
    # discard report
    rel = {}
    c.amostra(s, relatorio=rel)
    assert rel == {'area_fora': 1, 'cpc_nao_reproduz': 1, 'sem_faixa_publicada': 1, 'sem_faixa_nova': 1}


def test_tamanhos():
    s = serie([dict(n_enem=14), dict(n_enem=15), dict(n_enem=39), dict(n_enem=40), dict(n_enem=0), dict(n_enem=np.nan),
               dict(n_enem=5), dict(n_enem=6), dict(n_enem=81), dict(n_enem=80)])
    a = c.amostra(s).set_index('curso')
    assert list(a.tamanho) == ['1-14', '15-39', '15-39', '40+', 'sem_enem', 'sem_enem', '1-14', '1-14', '40+', '40+']
    assert list(a.tamanho_sd) == ['11-20', '11-20', '21-40', '21-40', 'sem_enem', 'sem_enem', '1-5', '6-10', '81+', '41-80']


def toy_extremos(extremo_pequeno_pub, extremo_pequeno_novo):
    linhas = []
    """Small courses (n=10) and large ones (n=50), 2 of 4 courses in each group at the given band; the large
    ones are extreme (band 1) only under the new definition."""
    for n, pub, novo in ((10, extremo_pequeno_pub, extremo_pequeno_novo), (50, 3, 1)):
        for k in range(4):
            linhas.append(dict(n_enem=n, faixa_idd_pub=pub if k < 2 else 3, faixa_idd_novo=novo if k < 2 else 3))
    return c.amostra(serie(linhas), indicador='idd')


def test_extremos_idd():
    e = c.extremos_idd(toy_extremos(5, 3))
    assert list(e.columns) == ['tamanho', 'definicao', 'cursos', 'parcela_1_ou_5']
    g = e.set_index(['tamanho', 'definicao'])
    assert g.loc[('1-14', 'publicada')].parcela_1_ou_5 == 0.5
    assert g.loc[('1-14', 'atual')].parcela_1_ou_5 == 0.0
    assert g.loc[('40+', 'publicada')].cursos == 4 and g.loc[('40+', 'atual')].parcela_1_ou_5 == 0.5
    assert len(e) == 6


def test_previsoes():
    base = [dict(categoria=cat, faixa_cpc_pub=pub, faixa_cpc_novo=novo, modalidade=mod) for cat, pub, novo, mod in (
        ('Pública Federal', 2, 3, 'presencial'), ('Pública Federal', 4, 4, 'presencial'),
        ('Privada com fins lucrativos', 1, 3, 'distancia'), ('Privada com fins lucrativos', 4, 1, 'presencial'),
        ('Privada com fins lucrativos', 5, 2, 'presencial'), ('Privada com fins lucrativos', 3, 2, 'presencial'))]
    # P1 holds (federal +1, com_fins +1-3 = -2); P2 fails (distancia saldo_prop 1 > presencial -2/5)
    d_cpc = c.amostra(serie(base), indicador='cpc')
    p = c.previsoes(d_cpc, toy_extremos(5, 3))
    assert list(p.previsao) == ['P1', 'P2', 'P3']
    assert list(p.columns) == ['previsao', 'medida', 'valores', 'confirmada']
    assert [type(x) for x in p.confirmada.tolist()] == [bool, bool, bool]
    assert p.confirmada.tolist() == [True, False, True]
    assert 'federal saldo=+1' in p.valores[0]
    p2 = c.previsoes(d_cpc, toy_extremos(3, 5))
    assert p2.confirmada.tolist()[2] is False


def test_cli(tmp_path, monkeypatch):
    s = serie([dict(ano=a, curso=i + 10 * a, categoria=cat, faixa_cpc_pub=pub, faixa_cpc_novo=novo, faixa_idd_pub=pub, faixa_idd_novo=novo,
                    n_enem=n, modalidade=m)
               for a in (2016, 2017, 2018, 2019, 2021, 2022)
               for i, (cat, pub, novo, n, m) in enumerate([('Pública Federal', 2, 3, 12, 'presencial'), ('Privada com fins lucrativos', 4, 1, 50, 'distancia'),
                                                          ('Especial', 5, 5, 3, 'presencial')])])
    s['lambda'] = 0.5
    s.to_csv(tmp_path / '22_serie_corrigida.csv', sep=';', index=False, float_format='%.4f')
    sp = importlib.util.spec_from_file_location('s23', os.path.join(AQUI, '..', 'code', '23_contagens.py'))
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    monkeypatch.setattr(m, 'RES', str(tmp_path))
    m.main()
    for f in ('23_transicoes_cpc.csv', '23_transicoes_idd.csv', '23_cruzamentos.csv', '23_cruzamentos_idd.csv', '23_extremos_idd.csv',
              '23_previsoes.csv'):
        assert (tmp_path / f).exists(), f
    t = pd.read_csv(tmp_path / '23_transicoes_cpc.csv', sep=';')
    assert set(t.ano.astype(str)) == {'todas', '2016', '2017', '2018', '2019', '2021'} and set(t.amostra) == {'principal', 'estrita'}
    x = pd.read_csv(tmp_path / '23_cruzamentos.csv', sep=';')
    assert set(x.dimensao) == {'total', 'tamanho', 'tamanho_sd', 'categoria', 'setor', 'modalidade'}
    assert set(x.unidade) == {'cursos', 'concluintes'}
    xi = pd.read_csv(tmp_path / '23_cruzamentos_idd.csv', sep=';')
    assert list(xi.columns) == list(x.columns) and len(xi) == len(x)
    # IDD band, main sample, in courses: 5 editions x (2 -> 3 up, 4 -> 1 down, 5 -> 5)
    tot = xi[(xi.amostra == 'principal') & (xi.dimensao == 'total') & (xi.unidade == 'cursos')].iloc[0]
    assert (tot.cursos, tot.mudam, tot.sobem, tot.descem, tot.saldo) == (15, 10, 5, 5, 0)
    assert len(pd.read_csv(tmp_path / '23_previsoes.csv', sep=';')) == 3


def test_exige_edicoes():
    s = serie([dict(ano=a) for a in (2016, 2017, 2018, 2019, 2021, 2022)])
    c.exige_edicoes(s)
    with pytest.raises(ValueError, match=r'\[2018\]'):
        c.exige_edicoes(s[s.ano != 2018])
    with pytest.raises(ValueError, match=r'\[2016, 2017, 2018, 2019, 2021\]'):
        c.exige_edicoes(s[s.ano == 2022])


def test_cli_para_sem_edicao(tmp_path, monkeypatch):
    """A series written by a partial run of script 22 (2018 missing) stops script 23 before it writes anything."""
    serie([dict(ano=a, curso=a) for a in (2016, 2017, 2019, 2021)]).to_csv(tmp_path / '22_serie_corrigida.csv', sep=';', index=False)
    sp = importlib.util.spec_from_file_location('s23', os.path.join(AQUI, '..', 'code', '23_contagens.py'))
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    monkeypatch.setattr(m, 'RES', str(tmp_path))
    with pytest.raises(ValueError, match='2018'):
        m.main()
    assert not list(tmp_path.glob('23_*'))
