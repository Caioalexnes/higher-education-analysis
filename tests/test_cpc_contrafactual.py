import os, sys, importlib.util
import numpy as np
import pandas as pd
import pytest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, '..', 'code'))
from indicadores import nota_padronizada, faixa, faixa_cpc, cpc_continuo

@pytest.fixture(autouse=True)
def fecha_arquivos_vazados(monkeypatch):
    """12_serie_historica.ler opens pd.ExcelFile without closing it (existing code, not part of this task);
    close those handles at teardown so no ResourceWarning is left for the garbage collector."""
    abertos = []

    class Registrado(pd.ExcelFile):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            abertos.append(self)

    monkeypatch.setattr(pd, 'ExcelFile', Registrado)
    yield
    for f in abertos:
        f.close()


def carrega():
    s = importlib.util.spec_from_file_location('s22', os.path.join(AQUI, '..', 'code', '22_cpc_contrafactual.py'))
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


@pytest.fixture(scope='module')
def m():
    return carrega()


@pytest.fixture
def amb(m, tmp_path, monkeypatch):
    monkeypatch.setattr(m, 'DADOS', str(tmp_path), raising=False)
    monkeypatch.setattr(m.s12, 'DADOS', str(tmp_path))
    monkeypatch.setattr(m, 'RES', str(tmp_path))
    monkeypatch.setattr(m.s12, 'ARQ', {2023: ('x.xlsx', 'idd.xlsx'), 2021: ('x.xlsx', 'idd.xlsx')})
    monkeypatch.setattr(m, 'ARQ_CPC', {2023: 'cpc.xlsx', 2021: 'cpc.xlsx'})
    return tmp_path


def monta(tmp, n=12, areas=(5, 6)):
    """Consistent toy edition: two areas, published values computed with the rules and rounded as INEP does."""
    rng = np.random.default_rng(3)
    cur = np.arange(100, 100 + n * len(areas))
    area = np.repeat(areas, n)
    raw = rng.normal(0, 1, len(cur))
    nidd = nota_padronizada(pd.Series(raw), pd.Series(area)).round(4)
    fidd = faixa(nidd, 4)
    ins = pd.DataFrame({k: rng.uniform(1.0, 4.5, len(cur)).round(3) for k in ['nc', 'doutores', 'mestres', 'regime', 'odp', 'infra', 'oport']})
    ins['nidd'] = nidd.round(3)
    cpc = cpc_continuo(ins).round(3)
    fcpc = faixa_cpc(cpc, ins, 3)
    idd = pd.DataFrame({'Código da Área': area, 'Categoria Administrativa': 'Pública Federal', 'Código do Curso': cur,
                        'Modalidade de Ensino': 'Educação Presencial', 'Nº de Concluintes Participantes': 25,
                        'Nº de Concluintes Participantes com nota no Enem': 20,
                        'Nota Bruta - IDD': raw, 'IDD (Contínuo)': nidd, 'IDD (Faixa)': fidd.astype(object).where(fidd.notna(), 'SC')})
    idd.to_excel(tmp / 'idd.xlsx', index=False)
    cp = pd.DataFrame({' Código do Curso ': cur, 'Código da Área': area, 'Categoria Administrativa': 'Pública Federal',
                       'Modalidade de Ensino': 'Educação a Distância', 'Nº de Concluintes Participantes': 20,
                       'Conceito Enade (Contínuo)': ins['nc'], 'Nota Padronizada - IDD': ins['nidd'],
                       'Nota Padronizada - Doutores': ins['doutores'], 'Nota Padronizada - Mestres': ins['mestres'],
                       'Nota Padronizada - Regime de Trabalho': ins['regime'],
                       'Nota Padronizada - Organização Didático-Pedagógica': ins['odp'],
                       'Nota Padronizada - Infraestrutura e Instalações Físicas': ins['infra'],
                       'Nota Padronizada - Oportunidade de Ampliação da Formação': ins['oport'],
                       'CPC (Contínuo)': cpc, 'CPC (Faixa)': fcpc.astype(object).where(fcpc.notna(), 'SC')})
    cp.to_excel(tmp / 'cpc.xlsx', index=False)
    rec = pd.DataFrame({'curso': cur, 'area': area, 'lambda': 0.8, 'idd_novo': raw, 'idd_antigo_todos': raw})
    return rec


def grava_rec(tmp, rec, ano=2023):
    rec.to_csv(tmp / f'15_idd_cursos_{ano}.csv', sep=';', index=False)


def test_le_cpc_layouts(m, amb):
    novo = pd.DataFrame({' Código do Curso ': [1, 2, 3], 'Código da Área': [5, 5, 5], 'Categoria Administrativa': ['Pública Federal'] * 3,
                         'Modalidade de Ensino': ['Educação Presencial', 'Educação a Distância', 'Educação Presencial'],
                         'Nº de Concluintes Participantes': [10, 11, 12], 'Conceito Enade (Contínuo)': [1.0, 2.0, 3.0],
                         'Nota Padronizada - IDD': [1.5, np.nan, 2.5], 'Nota Padronizada - Doutores': 1.0, 'Nota Padronizada - Mestres': 1.0,
                         'Nota Padronizada - Regime de Trabalho': 1.0, 'Nota Padronizada - Organização Didático-Pedagógica': 1.0,
                         'Nota Padronizada - Infraestrutura e Instalações Físicas': 1.0,
                         'Nota Padronizada - Oportunidade de Ampliação da Formação': 1.0,
                         'CPC (Contínuo)': [1.1, 1.2, 1.3], 'CPC (Faixa)': ['2', 'SC', '3']})
    antigo = novo.copy()
    antigo.columns = [c.strip().replace('Nº de ', '') for c in antigo.columns]
    antigo['Código do Curso'] = antigo['Código do Curso'].astype(float)
    antigo['CPC (Faixa)'] = [2.0, np.nan, 3.0]
    novo.to_excel(amb / 'cpc.xlsx', index=False)
    a = m.le_cpc(2023)
    antigo.to_excel(amb / 'cpc.xlsx', index=False)
    b = m.le_cpc(2021)
    cols = ['curso', 'area', 'categoria', 'modalidade', 'participantes', 'nc', 'nidd', 'doutores', 'mestres', 'regime', 'odp',
            'infra', 'oport', 'cpc_pub', 'faixa_cpc_pub']
    for d in (a, b):
        assert list(d.columns) == cols
        assert d['curso'].dtype.kind == 'i'
        assert d['faixa_cpc_pub'].tolist() == [2, pd.NA, 3]
        assert str(d['faixa_cpc_pub'].dtype) == 'Int64'
        assert d['modalidade'].tolist() == ['presencial', 'distancia', 'presencial']
        assert d['categoria'].tolist() == ['Pública Federal'] * 3
    pd.testing.assert_frame_equal(a, b)


def test_le_cpc_layout_2016(m, amb, monkeypatch):
    cab = ['Ano', 'Código da IES', 'Nome da IES', 'Sigla da IES', 'Organização Acadêmica', 'Categoria Administrativa', 'Código do Curso',
           'Código da Área', 'Área de Enquadramento', 'Modalidade de Ensino', 'Código do Município', 'Município do Curso', 'Sigla da UF',
           'Concluintes Inscritos', 'Concluintes Participantes', 'Nota Bruta - FG', 'Nota Bruta - CE', 'Nota Contínua do Enade',
           'Concluintes Participantes com nota no Enem', 'Percentual de Concluintes participantes com nota no Enem', 'Nota Bruta - IDD',
           'Nota Padronizada - IDD', 'Nota Bruta - Organização Didático-Pedagógica', 'Nota Padronizada - Organização Didático-Pedagógica',
           'Nota Bruta - Infraestrutura e Instalações Físicas', 'Nota Padronizada - Infraestrutura e Instalações Físicas',
           'Nota Bruta - Oportunidades de Ampliação da Formação', 'Nota Padronizada - Oportunidades de Ampliação da Formação',
           'Nr. de Docentes', 'Nota Bruta - Mestres', 'Nota Padronizada - Mestres', 'Nota Bruta - Doutores', 'Nota Padronizada - Doutores',
           'Nota Bruta - Regime de Trabalho', 'Nota Padronizada - Regime de Trabalho', 'CPC Contínuo', 'CPC Faixa', 'Observação']
    lin = pd.DataFrame(1.0, index=range(3), columns=cab)
    lin['Código do Curso'] = [1, 2, 3]
    lin['Código da Área'] = 5
    lin['Categoria Administrativa'] = 'Pública Federal'
    lin['Modalidade de Ensino'] = ['Educação Presencial', 'Educação a Distância', 'Educação Presencial']
    lin['Concluintes Participantes'] = [10, 11, 12]
    lin['Nota Contínua do Enade'] = [1.0, 2.0, 3.0]
    lin['Nota Padronizada - IDD'] = [1.5, np.nan, 2.5]
    lin['Nota Padronizada - Oportunidades de Ampliação da Formação'] = [1.25, 1.5, 1.75]
    lin['CPC Contínuo'] = [1.1, 1.2, 1.3]
    lin['CPC Faixa'] = ['2', 'SC', '-']
    lin['Observação'] = None
    lin.to_excel(amb / 'cpc2016.xlsx', index=False)
    monkeypatch.setattr(m, 'ARQ_CPC', {2016: 'cpc2016.xlsx'})
    d = m.le_cpc(2016)
    cols = ['curso', 'area', 'categoria', 'modalidade', 'participantes', 'nc', 'nidd', 'doutores', 'mestres', 'regime', 'odp',
            'infra', 'oport', 'cpc_pub', 'faixa_cpc_pub']
    assert list(d.columns) == cols
    assert d['curso'].dtype.kind == 'i' and d['curso'].tolist() == [1, 2, 3]
    assert d['nc'].tolist() == [1.0, 2.0, 3.0]
    assert d['nidd'].isna().tolist() == [False, True, False] and d['nidd'].dropna().tolist() == [1.5, 2.5]
    assert d['oport'].tolist() == [1.25, 1.5, 1.75]
    assert d['cpc_pub'].tolist() == [1.1, 1.2, 1.3]
    assert d['faixa_cpc_pub'].tolist() == [2, pd.NA, pd.NA]
    assert str(d['faixa_cpc_pub'].dtype) == 'Int64'
    assert d['modalidade'].tolist() == ['presencial', 'distancia', 'presencial']
    assert d['categoria'].tolist() == ['Pública Federal'] * 3


def test_le_cpc_csv_2018(m, amb, monkeypatch):
    cab = ['Ano', 'Código da IES', 'Nome da IES', 'Sigla da IES', 'Organização Acadêmica', 'Categoria Administrativa', 'Código do Curso',
           'Código da Área', 'Área de Avaliação', 'Modalidade de Ensino', 'Código do Município', 'Município do Curso', 'Sigla da UF',
           'Nº de Concluintes Inscritos', 'Nº de Concluintes Participantes', 'Nota Bruta - FG', 'Nota Padronizada - FG', 'Nota Bruta - CE',
           'Nota Padronizada - CE', 'Conceito Enade (Contínuo)', 'Concluintes participantes com nota no Enem',
           'Proporção de concluintes participantes com nota no Enem', 'Nota Bruta - IDD', 'Nota Padronizada - IDD',
           'Nota Bruta - Organização Didático-Pedagógica', 'Nota Padronizada - Organização Didático-Pedagógica',
           'Nota Bruta - Infraestrutura e Instalações Físicas', 'Nota Padronizada - Infraestrutura e Instalações Físicas',
           'Nota Bruta - Oportunidade de Ampliação da Formação', 'Nota Padronizada - Oportunidade de Ampliação da Formação',
           'Nota Bruta - Mestres', 'Nota Padronizada - Mestres', 'Nota Bruta - Doutores', 'Nota Padronizada - Doutores',
           'Nota Bruta - Regime de Trabalho', 'Nota Padronizada - Regime de Trabalho', 'CPC (Contínuo)', 'CPC (Faixa)']
    def linha(curso, modal, nc, idd, cpc, faixa):
        v = ['2018', '1', 'UNIVERSIDADE FEDERAL DE MATO GROSSO', 'UFMT', 'Universidade', 'Pública Federal', str(curso), '2', 'DIREITO', modal,
             '5103403', 'CUIABA', 'MT', '82', '72', '68,40972', '4,73046', '50,31806', '4,02107', nc, '68', '0,94444', '-1,20286', idd,
             '4,00294', '0,86503', '3,87777', '1,22725', '4,15202', '2,48336', '0,97872', '4,85607', '0,82979', '4,33752', '1', '5', cpc, faixa]
        assert len(v) == len(cab)
        return ';'.join(v)
    corpo = [';'.join(cab), linha(1, 'Educação Presencial', '4,19842', '1,74298', '3,02788', '4'),
             linha(2, 'Educação a Distância', '2,50000', '-0,50000', '2,10000', 'SC'),
             linha(3, 'Educação Presencial', '3,00000', '0,25000', '2,75000', '3')]
    corpo += [';' * (len(cab) - 1)] * 4
    (amb / 'cpc2018.csv').write_bytes(('\r\n'.join(corpo) + '\r\n').encode('latin-1'))
    monkeypatch.setattr(m, 'ARQ_CPC', {2018: 'cpc2018.csv'})
    d = m.le_cpc(2018)
    assert len(d) == 3
    assert d['curso'].dtype.kind == 'i' and d['curso'].tolist() == [1, 2, 3]
    assert d['cpc_pub'].tolist() == [3.02788, 2.1, 2.75]
    assert d['nc'].tolist() == [4.19842, 2.5, 3.0]
    assert d['nidd'].tolist() == [1.74298, -0.5, 0.25]
    assert d['faixa_cpc_pub'].tolist() == [4, pd.NA, 3]
    assert d['modalidade'].tolist() == ['presencial', 'distancia', 'presencial']
    assert d['categoria'].tolist() == ['Pública Federal'] * 3


def test_le_idd_layouts(m, amb):
    base = pd.DataFrame({'Código do Curso': [1.0, 2.0], 'Código da Área': [5, 5], 'Categoria Administrativa': ['Pessoa Jurídica de Direito Público - Federal'] * 2,
                         'Modalidade de Ensino': ['Educação Presencial'] * 2, 'Concluintes Participantes': [12, 11],
                         'Concluintes Participantes com nota no Enem': [9, 8],
                         'Percentual de Concluintes participantes com nota no Enem': [0.5, 0.6],
                         'Nota Bruta - IDD': [0.1, -0.2], 'Nota Padronizada - IDD': [2.5, 1.5], 'IDD (Faixa)': ['3', 'SC']})
    base.to_excel(amb / 'idd.xlsx', index=False)
    a = m.le_idd(2023)
    novo = base.rename(columns={'Nota Padronizada - IDD': 'IDD (Contínuo)', 'Concluintes Participantes com nota no Enem': 'Nº de Concluintes Participantes com nota no Enem', 'Concluintes Participantes': 'Nº de Concluintes Participantes'})
    novo['IDD (Faixa)'] = [3.0, np.nan]
    novo.to_excel(amb / 'idd.xlsx', index=False)
    b = m.le_idd(2023)
    for d in (a, b):
        assert d['nidd_pub'].tolist() == [2.5, 1.5]
        assert d['n_enem'].tolist() == [9, 8]
        assert d['idd_pub'].tolist() == [0.1, -0.2]
        assert d['faixa_idd_pub'].tolist() == [3, pd.NA]
        assert d['curso'].dtype.kind == 'i'
        assert d['categoria'].tolist() == ['Pública Federal'] * 2 and d['participantes'].tolist() == [12, 11]
    pd.testing.assert_frame_equal(a, b)


def test_status_areas(m):
    idd = pd.DataFrame({'curso': range(1, 10), 'area': [1, 1, 2, 2, 2, 3, 3, 3, 3],
                        'idd_pub': [0.0, 1.0, 0.0, 1.0, 2.0, 0.0, 1.0, 2.0, 3.0]})
    rec = pd.DataFrame({'curso': [1, 2, 3, 4, 6, 7, 8, 9],
                        'idd_novo': [0.03, 1.0, 0.0, 1.0, 0.0004, 1.0, 2.0, 3.0],
                        'idd_antigo_todos': np.nan})
    st = m.status_areas(idd, rec, 2023).set_index('area')
    assert list(m.status_areas(idd, rec, 2023).columns) == ['ano', 'area', 'cursos', 'ligados', 'max_dif', 'mediana_dif', 'entra', 'estrita']
    assert st.loc[1, 'entra'] and not st.loc[1, 'estrita'] and st.loc[1, 'max_dif'] == pytest.approx(0.03)
    assert not st.loc[2, 'entra'] and not st.loc[2, 'estrita']
    assert st.loc[2, 'cursos'] == 3 and st.loc[2, 'ligados'] == 2
    assert st.loc[3, 'entra'] and st.loc[3, 'estrita']
    # old edition uses idd_antigo_todos; 2021 strict limit is 0.0015
    rec2 = pd.DataFrame({'curso': [6, 7, 8, 9], 'idd_novo': 99.0, 'idd_antigo_todos': [0.0012, 1.0, 2.0, 3.0]})
    s21 = m.status_areas(idd[idd.area == 3], rec2, 2021).set_index('area')
    assert s21.loc[3, 'entra'] and s21.loc[3, 'estrita']
    s19 = m.status_areas(idd[idd.area == 3], rec2, 2019).set_index('area')
    assert s19.loc[3, 'entra'] and not s19.loc[3, 'estrita']


def test_serie_contrafactual(m, amb):
    rec = monta(amb)
    # area 5: idd_novo == idd_pub; area 6: shifted by 0.02 (inside the 0.05 area limit)
    rec.loc[rec.area == 6, 'idd_novo'] += 0.02
    rec.loc[rec.area == 6, 'idd_antigo_todos'] += 0.02
    cp = pd.read_excel(amb / 'cpc.xlsx')
    # course 101 (area 5): no published nidd; course 102 (area 5): missing infra
    cp.loc[cp[' Código do Curso '] == 101, 'Nota Padronizada - IDD'] = np.nan
    cp.loc[cp[' Código do Curso '] == 102, 'Nota Padronizada - Infraestrutura e Instalações Físicas'] = np.nan
    cp.to_excel(amb / 'cpc.xlsx', index=False)
    grava_rec(amb, rec)
    s = m.serie(2023)
    assert list(s.columns) == ['ano', 'curso', 'area', 'categoria', 'modalidade', 'participantes', 'n_enem', 'lambda', 'idd_pub',
                               'idd_antigo', 'idd_novo', 'nidd_pub', 'nidd_cpc', 'nidd_rep', 'nidd_novo', 'faixa_idd_pub',
                               'faixa_idd_rep', 'faixa_idd_novo', 'cpc_pub', 'cpc_rep', 'cpc_novo', 'faixa_cpc_pub', 'faixa_cpc_rep',
                               'faixa_cpc_novo', 'area_entra', 'area_estrita', 'cpc_reproduz']
    s = s.set_index('curso')
    a5 = s[s.area == 5]
    assert a5['area_entra'].all()
    ok = a5.drop(index=[102])
    assert (ok['cpc_novo'] - ok['cpc_pub']).abs().max() < m.TOL
    assert (ok['faixa_cpc_novo'] == ok['faixa_cpc_pub']).all()
    assert (a5['faixa_idd_novo'] == a5['faixa_idd_rep']).all()
    assert pd.isna(s.loc[101, 'nidd_cpc']) and s.loc[101, 'cpc_novo'] == s.loc[101, 'cpc_pub']
    assert s.loc[102, 'cpc_reproduz'] == False and pd.isna(s.loc[102, 'cpc_rep'])  # noqa: E712
    assert s.loc[100, 'cpc_reproduz'] == True  # noqa: E712
    assert s.loc[100, 'categoria'] == 'Pública Federal' and s.loc[100, 'modalidade'] == 'distancia'
    assert s.loc[100, 'lambda'] == 0.8
    a6 = s[s.area == 6]
    assert a6['area_entra'].all() and not a6['area_estrita'].any()
    assert (a6['cpc_novo'] - a6['cpc_pub']).abs().max() > 0  # the IDD shift moves the CPC


def test_serie_area_fora(m, amb):
    rec = monta(amb)
    rec.loc[rec.curso == 120, 'idd_novo'] = np.nan  # one unlinked course in area 6
    grava_rec(amb, rec)
    s = m.serie(2023)
    f = s[s.area == 6]
    assert not f['area_entra'].any()
    assert f['nidd_novo'].isna().all() and f['cpc_novo'].isna().all()
    assert f['faixa_cpc_novo'].isna().all() and f['faixa_idd_novo'].isna().all()
    assert s[s.area == 5]['area_entra'].all()
    assert m.verifica(s, 2023)['areas_fora'] == [6]


def test_verifica_ok(m, amb):
    grava_rec(amb, monta(amb))
    r = m.verifica(m.serie(2023), 2023)
    assert r['ano'] == 2023 and r['cursos'] == 24 and r['areas_fora'] == []
    assert r['max_dif_nidd_rep'] < m.TOL and r['cpc_nao_reproduzidos'] == []


def test_verifica_para(m, amb):
    rec = monta(amb)
    grava_rec(amb, rec)
    base_idd = pd.read_excel(amb / 'idd.xlsx')
    base_cpc = pd.read_excel(amb / 'cpc.xlsx')
    # 1. published nidd perturbed by the same amount in both sheets: only the nidd_rep check can fail
    p = base_idd.copy(); p.loc[3, 'IDD (Contínuo)'] += 0.002; p.to_excel(amb / 'idd.xlsx', index=False)
    c = base_cpc.copy(); c.loc[3, 'Nota Padronizada - IDD'] += 0.002; c.to_excel(amb / 'cpc.xlsx', index=False)
    with pytest.raises(m.ReproducaoFalhou, match='nidd_rep'):
        m.verifica(m.serie(2023), 2023)
    # 2. nidd differing between the IDD and CPC sheets
    base_idd.to_excel(amb / 'idd.xlsx', index=False)
    c = base_cpc.copy(); c.loc[4, 'Nota Padronizada - IDD'] += 0.002; c.to_excel(amb / 'cpc.xlsx', index=False)
    with pytest.raises(m.ReproducaoFalhou, match='nidd_cpc'):
        m.verifica(m.serie(2023), 2023)
    # 3. validation year, cpc_novo off by 0.002 (idd_novo shifted so nidd_novo moves; both stay linked)
    base_cpc.to_excel(amb / 'cpc.xlsx', index=False)
    s = m.serie(2023)
    s.loc[2, 'cpc_novo'] += 0.002
    with pytest.raises(m.ReproducaoFalhou, match='cpc_novo'):
        m.verifica(s, 2023)
    # same perturbation is not a failure in a non-validation year
    s['ano'] = 2021
    m.verifica(s, 2021)
    # 4. published CPC band different
    s = m.serie(2023)
    s.loc[1, 'faixa_cpc_pub'] = 1 if s.loc[1, 'faixa_cpc_pub'] != 1 else 2
    with pytest.raises(m.ReproducaoFalhou, match='faixa_cpc'):
        m.verifica(s, 2023)


def test_cli_nao_grava_se_falha(m, amb, monkeypatch, capsys):
    grava_rec(amb, monta(amb))
    c = pd.read_excel(amb / 'cpc.xlsx'); c.loc[4, 'Nota Padronizada - IDD'] += 0.002; c.to_excel(amb / 'cpc.xlsx', index=False)
    with pytest.raises(SystemExit) as e:
        m.principal(['2023'])
    assert e.value.code == 1
    assert not (amb / '22_serie_corrigida.csv').exists()
    assert 'nidd_cpc' in capsys.readouterr().err


def test_cli_grava(m, amb, capsys):
    grava_rec(amb, monta(amb))
    m.principal(['2023'])
    for n in ['22_serie_corrigida.csv', '22_reproducao.csv', '22_status_areas.csv']:
        assert (amb / n).exists()
    d = pd.read_csv(amb / '22_serie_corrigida.csv', sep=';')
    assert len(d) == 24


def test_contagem_por_planilha(m, amb):
    rec = monta(amb)
    idd = pd.read_excel(amb / 'idd.xlsx'); cp = pd.read_excel(amb / 'cpc.xlsx')
    # course 100 only in the CPC sheet, course 101 only in the IDD sheet (blank raw IDD, band SC)
    idd = idd[idd['Código do Curso'] != 100]
    cp = cp[cp[' Código do Curso '] != 101]
    idd.to_excel(amb / 'idd.xlsx', index=False); cp.to_excel(amb / 'cpc.xlsx', index=False)
    rec = rec[rec.curso != 100]
    grava_rec(amb, rec)
    s = m.serie(2023)
    assert len(s) == 24
    assert s.loc[s.curso == 100, 'categoria'].iloc[0] == 'Pública Federal'  # CPC-sheet values for a CPC-only course
    assert s.loc[s.curso == 101, 'categoria'].iloc[0] == 'Pública Federal'  # fallback to the IDD sheet
    assert s.loc[s.curso == 101, 'modalidade'].iloc[0] == 'presencial'
    r = m.verifica(s, 2023)
    assert r['cursos_idd_sem_cpc'] == 1 and r['cursos_cpc_sem_idd'] == 1
