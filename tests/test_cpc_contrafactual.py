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
    # toy editions: no area is expected out (the real expectations are checked by test_exclusoes_do_resultado)
    monkeypatch.setattr(m, 'AREAS_FORA_ESPERADAS', {})
    monkeypatch.setattr(m, 'AREAS_FORA_ESTRITA_ESPERADAS', {})
    return tmp_path


def monta(tmp, n=12, areas=(5, 6), casas_raw=None, casas_nidd=4, desvio=None, sem_idd=()):
    """Consistent toy edition: two areas, published values computed with the rules and rounded as INEP does.

    casas_raw: decimals of the published raw IDD (None: unrounded); casas_nidd: decimals of the standardized IDD;
    desvio: {course: amount} added to its standardized IDD before rounding (both sheets, CPC computed with it);
    sem_idd: courses without a raw IDD (blank standardized IDD, band SC, CPC without the IDD)."""
    rng = np.random.default_rng(3)
    cur = np.arange(100, 100 + n * len(areas))
    area = np.repeat(areas, n)
    raw = rng.normal(0, 1, len(cur))
    if casas_raw is not None:
        raw = raw.round(casas_raw)
    raw[np.isin(cur, list(sem_idd))] = np.nan
    nidd = nota_padronizada(pd.Series(raw), pd.Series(area))
    nidd = (nidd + pd.Series(cur).map(desvio or {}).fillna(0.0)).round(casas_nidd)
    fidd = faixa(nidd, casas_nidd)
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


COL_CPC = {'nc': 'Conceito Enade (Contínuo)', 'nidd': 'Nota Padronizada - IDD', 'doutores': 'Nota Padronizada - Doutores',
           'mestres': 'Nota Padronizada - Mestres', 'regime': 'Nota Padronizada - Regime de Trabalho',
           'odp': 'Nota Padronizada - Organização Didático-Pedagógica', 'infra': 'Nota Padronizada - Infraestrutura e Instalações Físicas',
           'oport': 'Nota Padronizada - Oportunidade de Ampliação da Formação'}


def recalcula_cpc(cp, linhas, sem_idd=False):
    """Published continuous CPC of the given rows of a toy CPC sheet recomputed from its inputs (without the IDD if
    sem_idd), rounded as INEP does; returns the inputs and the CPC so the caller can set the band."""
    ins = pd.DataFrame({k: cp.loc[linhas, c].astype(float) for k, c in COL_CPC.items()})
    if sem_idd:
        ins['nidd'] = np.nan
    cpc = cpc_continuo(ins).round(3)
    cp.loc[linhas, 'CPC (Contínuo)'] = cpc
    return ins, cpc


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


CAB_2018 = ['Ano', 'Código da IES', 'Nome da IES', 'Sigla da IES', 'Organização Acadêmica', 'Categoria Administrativa', 'Código do Curso',
            'Código da Área', 'Área de Avaliação', 'Modalidade de Ensino', 'Código do Município', 'Município do Curso', 'Sigla da UF',
            'Nº de Concluintes Inscritos', 'Nº de Concluintes Participantes', 'Nota Bruta - FG', 'Nota Padronizada - FG', 'Nota Bruta - CE',
            'Nota Padronizada - CE', 'Conceito Enade (Contínuo)', 'Concluintes participantes com nota no Enem',
            'Proporção de concluintes participantes com nota no Enem', 'Nota Bruta - IDD', 'Nota Padronizada - IDD',
            'Nota Bruta - Organização Didático-Pedagógica', 'Nota Padronizada - Organização Didático-Pedagógica',
            'Nota Bruta - Infraestrutura e Instalações Físicas', 'Nota Padronizada - Infraestrutura e Instalações Físicas',
            'Nota Bruta - Oportunidade de Ampliação da Formação', 'Nota Padronizada - Oportunidade de Ampliação da Formação',
            'Nota Bruta - Mestres', 'Nota Padronizada - Mestres', 'Nota Bruta - Doutores', 'Nota Padronizada - Doutores',
            'Nota Bruta - Regime de Trabalho', 'Nota Padronizada - Regime de Trabalho', 'CPC (Contínuo)', 'CPC (Faixa)']


def linha_2018(curso, modal, nc, idd, cpc, faixa):
    """One course row of the 2018 CPC CSV (decimal comma), with the given Enade, standardized IDD and CPC fields."""
    v = ['2018', '1', 'UNIVERSIDADE FEDERAL DE MATO GROSSO', 'UFMT', 'Universidade', 'Pública Federal', str(curso), '2', 'DIREITO', modal,
         '5103403', 'CUIABA', 'MT', '82', '72', '68,40972', '4,73046', '50,31806', '4,02107', nc, '68', '0,94444', '-1,20286', idd,
         '4,00294', '0,86503', '3,87777', '1,22725', '4,15202', '2,48336', '0,97872', '4,85607', '0,82979', '4,33752', '1', '5', cpc, faixa]
    assert len(v) == len(CAB_2018)
    return ';'.join(v)


def grava_csv_2018(tmp, linhas):
    corpo = [';'.join(CAB_2018)] + linhas + [';' * (len(CAB_2018) - 1)] * 4
    (tmp / 'cpc2018.csv').write_bytes(('\r\n'.join(corpo) + '\r\n').encode('latin-1'))


def test_le_cpc_csv_2018(m, amb, monkeypatch):
    grava_csv_2018(amb, [linha_2018(1, 'Educação Presencial', '4,19842', '1,74298', '3,02788', '4'),
                         linha_2018(2, 'Educação a Distância', '2,50000', '-0,50000', '2,10000', 'SC'),
                         linha_2018(3, 'Educação Presencial', '3,00000', '0,25000', '2,75000', '3')])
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


def test_csv_tracos(m, amb, monkeypatch):
    # '-' marks a missing value in INEP's CSV; the columns that carry it must still have their decimal commas parsed
    grava_csv_2018(amb, [linha_2018(1, 'Educação Presencial', '4,19842', '1,74298', '3,02788', '4'),
                         linha_2018(2, 'Educação a Distância', '-', '-', '-', 'SC'),
                         linha_2018(3, 'Educação Presencial', '3,00000', '0,25000', '2,75000', '3')])
    monkeypatch.setattr(m, 'ARQ_CPC', {2018: 'cpc2018.csv'})
    d = m.le_cpc(2018)
    assert d['curso'].tolist() == [1, 2, 3]
    for c, esperado in [('nc', [4.19842, 3.0]), ('nidd', [1.74298, 0.25]), ('cpc_pub', [3.02788, 2.75])]:
        assert d[c].dtype == float
        assert d[c].isna().tolist() == [False, True, False]
        assert d[c].dropna().tolist() == esperado
    assert d['mestres'].tolist() == [4.85607] * 3 and d['regime'].tolist() == [5.0] * 3
    assert d['faixa_cpc_pub'].tolist() == [4, pd.NA, 3]
    assert d['categoria'].tolist() == ['Pública Federal'] * 3 and d['modalidade'].tolist() == ['presencial', 'distancia', 'presencial']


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
    assert list(m.status_areas(idd, rec, 2023).columns) == ['ano', 'area', 'cursos', 'ligados', 'max_dif', 'mediana_dif', 'entra', 'estrita',
                                                            'tol_nidd', 'max_dif_nidd', 'nidd_ok']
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


def test_status_areas_margem(m):
    # 4-decimal values exactly on a limit differ by slightly more than it in float
    assert 1.0017 - 1.0007 > 0.001 and 1.05 - 1.0 > 0.05
    idd = pd.DataFrame({'curso': range(1, 7), 'area': [1, 1, 1, 2, 2, 2], 'idd_pub': [1.0007, 0.5, 0.0, 1.0, 0.5, 0.0]})
    rec = pd.DataFrame({'curso': range(1, 7), 'idd_novo': [1.0017, 0.5, 0.0, 1.05, 0.5, 0.0], 'idd_antigo_todos': np.nan})
    st = m.status_areas(idd, rec, 2023).set_index('area')
    assert st.loc[1, 'entra'] and st.loc[1, 'estrita']  # exactly 0.001
    assert st.loc[2, 'entra'] and not st.loc[2, 'estrita']  # exactly 0.05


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
    # 1. reproduced nidd off by 0.002 in an area whose published NIDD is reproduced (nidd_ok): the nidd_rep check fails
    #    (a published NIDD off in the sheets puts its area out instead; see test_tolerancia_por_area)
    s = m.serie(2023)
    s.loc[3, 'nidd_rep'] += 0.002
    with pytest.raises(m.ReproducaoFalhou, match='nidd_rep'):
        m.verifica(s, 2023)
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
    # no published IDD for course 100, so no IDD in its CPC (NP IDD 0, Enade at 0.55), as INEP does for band SC
    i100 = cp.index[cp[' Código do Curso '] == 100]
    cp.loc[i100, 'Nota Padronizada - IDD'] = 0.0
    ins, cpc = recalcula_cpc(cp, i100, sem_idd=True)
    cp.loc[i100, 'CPC (Faixa)'] = faixa_cpc(cpc, ins, 3).astype(int)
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
    assert r['nidd_cpc_sem_idd'] == 1


def test_nidd_branco_zero(m, amb):
    grava_rec(amb, monta(amb))
    base = pd.read_excel(amb / 'idd.xlsx')
    i = base.loc[base['Código da Área'] == 5, 'Nota Bruta - IDD'].idxmin()  # the area's minimum course: standardized IDD 0, band 1
    assert base.loc[i, 'IDD (Contínuo)'] == 0 and base.loc[i, 'IDD (Faixa)'] == 1
    curso = int(base.loc[i, 'Código do Curso'])
    # only a blank with band 1 and a raw IDD is read as 0; a blank with band SC stays missing
    idd = base.copy()
    idd['IDD (Faixa)'] = idd['IDD (Faixa)'].astype(object)
    idd.loc[i, 'IDD (Contínuo)'] = np.nan
    idd.loc[i + 1, ['IDD (Contínuo)', 'IDD (Faixa)']] = [np.nan, 'SC']
    idd.to_excel(amb / 'idd.xlsx', index=False)
    d = m.le_idd(2023).set_index('curso')
    assert d.loc[curso, 'nidd_pub'] == 0.0 and d.loc[curso, 'nidd_branco']
    assert pd.isna(d.loc[curso + 1, 'nidd_pub']) and d['nidd_branco'].sum() == 1
    # INEP exported the zero as a blank (2018): the reproduction confirms it
    idd = base.copy(); idd.loc[i, 'IDD (Contínuo)'] = np.nan; idd.to_excel(amb / 'idd.xlsx', index=False)
    s = m.serie(2023)
    assert 'nidd_branco' not in s.columns
    assert s.attrs['nidd_branco_zero'] == 1
    assert s.loc[s.curso == curso, 'nidd_pub'].tolist() == [0.0] and s.loc[s.curso == curso, 'nidd_rep'].tolist() == [0.0]
    r = m.verifica(s, 2023)
    assert r['nidd_branco_zero'] == 1


def test_nidd_cpc_sem_idd(m, amb):
    grava_rec(amb, monta(amb, sem_idd=(103,)))  # course 103: no raw IDD, band SC, CPC computed with Enade at 0.55
    idd = pd.read_excel(amb / 'idd.xlsx')
    assert idd.loc[idd['Código do Curso'] == 103, 'IDD (Faixa)'].tolist() == ['SC']
    cp = pd.read_excel(amb / 'cpc.xlsx')
    i = cp.index[cp[' Código do Curso '] == 103]
    assert cp.loc[i, 'Nota Padronizada - IDD'].isna().all()
    cp.loc[i, 'Nota Padronizada - IDD'] = 0.0  # as in the 2022 CPC sheet
    cp.to_excel(amb / 'cpc.xlsx', index=False)
    s = m.serie(2023)
    c = s.set_index('curso').loc[103]
    assert pd.isna(c['nidd_pub']) and pd.isna(c['nidd_cpc'])
    assert c['cpc_reproduz'] == True and abs(c['cpc_rep'] - c['cpc_pub']) <= m.TOL  # noqa: E712
    assert c['cpc_novo'] == c['cpc_pub']
    assert s.attrs['nidd_cpc_sem_idd'] == 1
    r = m.verifica(s, 2023)
    assert r['nidd_cpc_sem_idd'] == 1 and r['cpc_nao_reproduzidos'] == []


def _alem_de_0001(p):
    """A float c with 0.001 < |c - p| < 0.001 + 1e-15 (the smallest float step past 0.001)."""
    c = p - 0.001
    while abs(c - p) <= 0.001:
        c = np.nextafter(c, -np.inf)
    assert 0.001 < abs(c - p) < 0.001 + 1e-15
    return c


def test_epsilon(m, amb):
    # 2019: CPC-sheet NIDD with 3 decimals against the IDD sheet's 4 differ by exactly 0.001 plus ~3e-16
    grava_rec(amb, monta(amb))
    s = m.serie(2023)
    i, j, k = s.index[s['nidd_cpc'].notna()][:3]
    s.loc[i, 'nidd_cpc'] = _alem_de_0001(s.loc[i, 'nidd_pub'])
    s.loc[j, 'nidd_rep'] = _alem_de_0001(s.loc[j, 'nidd_pub'])
    s.loc[k, 'cpc_rep'] = _alem_de_0001(s.loc[k, 'cpc_pub'])
    m.verifica(s, 2023)
    s.loc[i, 'nidd_cpc'] = s.loc[i, 'nidd_pub'] - 0.0011
    with pytest.raises(m.ReproducaoFalhou, match='nidd_cpc'):
        m.verifica(s, 2023)


def test_tolerancia_por_area(m, amb):
    # 2021: raw and standardized IDD published with 3 decimals; course 117 (area 6) off by 0.0015, course 103 (area 5) by 0.05
    rec = monta(amb, casas_raw=3, casas_nidd=3, desvio={117: 0.0015, 103: 0.05})
    grava_rec(amb, rec, 2021)
    s = m.serie(2021)
    st = s.attrs['status'].set_index('area')
    raw = rec.loc[rec.area == 6, 'idd_antigo_todos']
    z = (raw - raw.mean()) / raw.std(ddof=1)
    a, b = raw[z.abs() <= 3].min(), raw[z.abs() <= 3].max()
    assert st.loc[6, 'tol_nidd'] == pytest.approx(max(m.TOL, 10 ** -3 + 10 * 10 ** -3 / (b - a)))
    assert m.TOL < st.loc[6, 'max_dif_nidd'] <= st.loc[6, 'tol_nidd']  # the flat 0.001 would have stopped the run
    assert st.loc[6, 'nidd_ok'] and st.loc[6, 'entra'] and st.loc[6, 'estrita']
    assert st.loc[5, 'max_dif_nidd'] == pytest.approx(0.05, abs=0.001) and st.loc[5, 'max_dif'] == 0
    assert not st.loc[5, 'nidd_ok'] and not st.loc[5, 'entra'] and not st.loc[5, 'estrita']
    assert s.loc[s.area == 6, 'area_entra'].all() and not s.loc[s.area == 5, 'area_entra'].any()
    assert s.loc[s.area == 5, 'nidd_novo'].isna().all()
    r = m.verifica(s, 2021)
    assert r['areas_fora'] == [5]
    assert m.TOL < r['max_dif_nidd_rep'] <= st.loc[6, 'tol_nidd']  # the excluded area is not in the check


def test_tolerancia_truncamento(m):
    # 2021: INEP truncated the raw and the standardized IDD to 3 decimals. Each area: raw IDD at 3 decimals with b - a = 10,
    # so tol_nidd = 10^-3 + 10 10^-3 / 10 = 0.002; published NIDD = reproduced truncated to 3 decimals, except course 3.
    # With b - a = 10 the reproduced NIDD (x - a)/2 is a multiple of 0.0005, so the differences are too (0.0019 cannot occur).
    linhas = []
    for area, x3, pub3 in [(1, 3.001, 1.502), (2, 3.000, 1.502), (3, 3.001, 1.503), (4, 3.000, 1.55)]:
        for i, x in enumerate([0.0, 2.0, x3, 5.0, 6.001, 10.0], start=1):
            linhas.append(dict(curso=10 * area + i, area=area, idd_pub=x))
    idd = pd.DataFrame(linhas)
    rep = nota_padronizada(idd['idd_pub'], idd['area'])
    idd['nidd_pub'] = np.trunc(rep * 1000) / 1000
    for area, x3, pub3 in [(1, 3.001, 1.502), (2, 3.000, 1.502), (3, 3.001, 1.503), (4, 3.000, 1.55)]:
        idd.loc[idd.curso == 10 * area + 3, 'nidd_pub'] = pub3
    rec = pd.DataFrame({'curso': idd['curso'], 'idd_novo': np.nan, 'idd_antigo_todos': idd['idd_pub']})
    st = m.status_areas(idd, rec, 2021).set_index('area')
    assert st['tol_nidd'].tolist() == pytest.approx([0.002] * 4)
    assert st['max_dif_nidd'].tolist() == pytest.approx([0.0015, 0.002, 0.0025, 0.05])
    assert st['nidd_ok'].tolist() == [True, True, False, False]  # 0.002 is on the bound (EPS)
    assert st['entra'].tolist() == [True, True, False, False] and st['estrita'].tolist() == [True, True, False, False]


def test_faixa5_sem_nota(m, amb):
    grava_rec(amb, monta(amb))
    cp = pd.read_excel(amb / 'cpc.xlsx')
    i = cp.index[cp[' Código do Curso '] == 109]  # standardized IDD 5 (area 5's maximum)
    for k in ['nc', 'doutores', 'mestres', 'regime', 'infra', 'oport']:
        cp.loc[i, COL_CPC[k]] = 4.5
    cp.loc[i, COL_CPC['odp']] = 0.9  # an input at or below 0.945: the band-5 rule gives 4
    ins, cpc = recalcula_cpc(cp, i)
    assert (cpc >= 3.945).all() and (faixa_cpc(cpc, ins, 3) == 4).all()
    cp.loc[i, 'CPC (Faixa)'] = 5  # published band 5 (2023)
    cp.to_excel(amb / 'cpc.xlsx', index=False)
    s = m.serie(2023)
    c = s.set_index('curso').loc[109]
    assert (c['faixa_cpc_pub'], c['faixa_cpc_rep'], c['faixa_cpc_novo']) == (5, 4, 4)
    r = m.verifica(s, 2023)
    assert r['faixa5_sem_regra'] == 1 and r['faixa5_sem_regra_cursos'] == [109]
    # the same data in 2022 (rule of NT 4/2023 applies)
    with pytest.raises(m.ReproducaoFalhou, match='faixa_cpc'):
        m.verifica(s, 2022)
    # any other mismatch still fails in 2023: published 4, computed 5
    t = s.copy()
    t.loc[t.curso == 109, ['faixa_cpc_pub', 'faixa_cpc_rep']] = [4, 5]
    with pytest.raises(m.ReproducaoFalhou, match='faixa_cpc'):
        m.verifica(t, 2023)
    # published 5 with a continuous value below 3.945 (band 4 without the input rule): not exempted in 2023
    t = s.copy()
    t.loc[t.curso == 109, ['cpc_pub', 'cpc_rep', 'cpc_novo']] = 3.9
    with pytest.raises(m.ReproducaoFalhou, match='faixa_cpc differs'):
        m.verifica(t, 2023)
    # the same in the validation check: cpc_novo within TOL of cpc_pub but below 3.945 after rounding
    t = s.copy()
    t.loc[t.curso == 109, ['cpc_pub', 'cpc_rep', 'cpc_novo']] = [3.945, 3.945, 3.9442]
    assert m.ind.faixa(t.loc[t.curso == 109, 'cpc_pub'], 3).tolist() == [5]
    with pytest.raises(m.ReproducaoFalhou, match='faixa_cpc_novo'):
        m.verifica(t, 2023)


def test_tau_min(m, amb):
    rec = monta(amb)
    rec.loc[rec.curso == 117, 'idd_novo'] += 0.04  # area 6 still enters (raw |dif| <= 0.05) but its cpc_novo moves
    grava_rec(amb, rec)
    s = m.serie(2023)
    assert s.loc[s.area == 6, 'area_entra'].all()
    assert (s['cpc_novo'] - s['cpc_pub']).abs()[s.area == 6].max() > m.TOL
    par = pd.DataFrame({'ano': [2023, 2023, 2022], 'area': [5, 6, 5], 'cursos': 12, 'rho': 0.1, 'sigma': 9.0, 'tau': [1.5, 0.03, 0.03]})
    par.to_csv(amb / '15_parametros.csv', sep=';', index=False)
    r = m.verifica(s, 2023)
    assert r['areas_tau_min'] == [6]
    # with tau above TAU_MIN the area is validated, and fails
    par.loc[1, 'tau'] = 0.06
    par.to_csv(amb / '15_parametros.csv', sep=';', index=False)
    with pytest.raises(m.ReproducaoFalhou, match='cpc_novo'):
        m.verifica(s, 2023)


def test_cli_grava_status(m, amb, capsys):
    rec = monta(amb)
    grava_rec(amb, rec); grava_rec(amb, rec, 2021)
    m.principal(['2021', '2023'])
    st = pd.read_csv(amb / '22_status_areas.csv', sep=';')
    assert list(st.columns) == ['ano', 'area', 'cursos', 'ligados', 'max_dif', 'mediana_dif', 'entra', 'estrita',
                                'tol_nidd', 'max_dif_nidd', 'nidd_ok']
    assert st['ano'].tolist() == [2021, 2021, 2023, 2023] and st['nidd_ok'].all()
    assert len(pd.read_csv(amb / '22_serie_corrigida.csv', sep=';')) == 48
    rep = pd.read_csv(amb / '22_reproducao.csv', sep=';')
    assert {'nidd_branco_zero', 'nidd_cpc_sem_idd', 'faixa5_sem_regra', 'faixa5_sem_regra_cursos', 'areas_tau_min'} <= set(rep.columns)
    out = capsys.readouterr().out
    assert 'band 5 without the rule' in out and 'tau' in out


def test_confere_exclusoes(m, monkeypatch):
    monkeypatch.setattr(m, 'AREAS_FORA_ESPERADAS', {2019: [55], 2021: [904]})
    monkeypatch.setattr(m, 'AREAS_FORA_ESTRITA_ESPERADAS', {2021: [72, 1402]})
    m.confere_exclusoes(2021, [904], [1402, 72])  # the expected sets, in any order
    m.confere_exclusoes(2019, [55], [])
    m.confere_exclusoes(2016, [], [])  # an edition not listed expects none
    with pytest.raises(m.ReproducaoFalhou, match=r'out of the counts.*extra \[12\]'):
        m.confere_exclusoes(2019, [55, 12], [])
    with pytest.raises(m.ReproducaoFalhou, match=r'out of the counts.*missing \[904\]'):
        m.confere_exclusoes(2021, [], [72, 1402])
    with pytest.raises(m.ReproducaoFalhou, match=r'extra \[6\]'):
        m.confere_exclusoes(2016, [6], [])
    with pytest.raises(m.ReproducaoFalhou, match=r'strict sample only.*missing \[1402\]'):
        m.confere_exclusoes(2021, [904], [72])
    with pytest.raises(m.ReproducaoFalhou, match=r'strict sample only.*extra \[2001\]'):
        m.confere_exclusoes(2021, [904], [72, 1402, 2001])


def test_exclusoes_do_resultado(m):
    """The expected exclusions are those of the committed run (results/22_status_areas.csv), so a rerun with the same
    files passes the guard."""
    arq = os.path.join(AQUI, '..', 'results', '22_status_areas.csv')
    if not os.path.exists(arq):
        pytest.skip('results/22_status_areas.csv not present')
    st = pd.read_csv(arq, sep=';')
    assert sorted(st['ano'].unique()) == sorted(m.ARQ_CPC)
    fora = {int(a): sorted(int(x) for x in g.loc[~g['entra'], 'area']) for a, g in st.groupby('ano')}
    estrita = {int(a): sorted(int(x) for x in g.loc[g['entra'] & ~g['estrita'], 'area']) for a, g in st.groupby('ano')}
    assert {a: v for a, v in fora.items() if v} == m.AREAS_FORA_ESPERADAS
    assert {a: v for a, v in estrita.items() if v} == m.AREAS_FORA_ESTRITA_ESPERADAS


def test_cli_para_area_fora_inesperada(m, amb, capsys):
    rec = monta(amb)
    rec.loc[rec.curso == 120, 'idd_novo'] = np.nan  # one unlinked course: area 6 out, not expected
    grava_rec(amb, rec)
    with pytest.raises(SystemExit) as e:
        m.principal(['2023'])
    assert e.value.code == 1
    assert not (amb / '22_serie_corrigida.csv').exists()
    assert 'extra [6]' in capsys.readouterr().err


def test_cli_para_area_esperada_ausente(m, amb, monkeypatch, capsys):
    grava_rec(amb, monta(amb))
    monkeypatch.setattr(m, 'AREAS_FORA_ESPERADAS', {2023: [6]})  # expected out, but every area enters
    with pytest.raises(SystemExit) as e:
        m.principal(['2023'])
    assert e.value.code == 1
    assert not (amb / '22_serie_corrigida.csv').exists()
    assert 'missing [6]' in capsys.readouterr().err


def test_cli_grava_com_exclusao_esperada(m, amb, monkeypatch, capsys):
    rec = monta(amb)
    rec.loc[rec.curso == 120, 'idd_novo'] = np.nan
    grava_rec(amb, rec)
    monkeypatch.setattr(m, 'AREAS_FORA_ESPERADAS', {2023: [6]})
    m.principal(['2023'])
    rep = pd.read_csv(amb / '22_reproducao.csv', sep=';')
    assert rep['areas_fora'].astype(str).tolist() == ['6']


def test_cli_exclusao_estrita(m, amb, monkeypatch, capsys):
    """2021: area 6 off by 0.02 enters the counts but not the strict sample; the guard checks that set too."""
    rec = monta(amb)
    rec.loc[rec.area == 6, 'idd_antigo_todos'] += 0.02
    grava_rec(amb, rec, 2021)
    with pytest.raises(SystemExit):
        m.principal(['2021'])
    assert 'strict sample only [6]' in capsys.readouterr().err and not (amb / '22_serie_corrigida.csv').exists()
    monkeypatch.setattr(m, 'AREAS_FORA_ESTRITA_ESPERADAS', {2021: [6]})
    m.principal(['2021'])
    assert (amb / '22_serie_corrigida.csv').exists()
