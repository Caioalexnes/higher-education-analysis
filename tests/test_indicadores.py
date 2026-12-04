import os, sys
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'code'))
from indicadores import (PESOS_CPC, PESO_NC_SEM_IDD, LIMITES, nota_padronizada, casas_publicadas,
                         faixa, faixa_cpc, cpc_continuo, cpc_contrafactual)


def lin(n=19):
    return pd.Series(np.arange(n, dtype=float))


def test_padronizada_linear():
    x = lin()
    r = nota_padronizada(x, pd.Series(1, index=x.index))
    assert r.to_numpy() == pytest.approx(5 * np.arange(19) / 18)


def test_padronizada_outliers():
    x = pd.concat([lin(), pd.Series([200.0])], ignore_index=True)
    r = nota_padronizada(x, pd.Series(1, index=x.index))
    assert r.iloc[-1] == 5.0
    assert r.iloc[:19].to_numpy() == pytest.approx(5 * np.arange(19) / 18)
    x = pd.concat([pd.Series([-200.0]), lin()], ignore_index=True)
    r = nota_padronizada(x, pd.Series(1, index=x.index))
    assert r.iloc[0] == 0.0
    assert r.iloc[1:].to_numpy() == pytest.approx(5 * np.arange(19) / 18)


def test_padronizada_por_area():
    a = np.arange(19, dtype=float)
    b = np.arange(19, dtype=float) * 10 + 3
    x = pd.Series(np.ravel(np.column_stack([a, b])), index=np.arange(100, 138))
    area = pd.Series(['A', 'B'] * 19, index=x.index)
    r = nota_padronizada(x, area)
    assert r.index.equals(x.index)
    assert r[area == 'A'].to_numpy() == pytest.approx(5 * a / 18)
    assert r[area == 'B'].to_numpy() == pytest.approx(5 * a / 18)


def test_padronizada_degenerada():
    r = nota_padronizada(pd.Series([7.0]), pd.Series([1]))
    assert r.isna().all()
    r = nota_padronizada(pd.Series([2.0, 2, 2]), pd.Series([1, 1, 1]))
    assert r.isna().all()
    r = nota_padronizada(pd.Series([0.0, 1, 2, np.nan]), pd.Series([1, 1, 1, 1]))
    assert r.iloc[:3].tolist() == pytest.approx([0, 2.5, 5])
    assert np.isnan(r.iloc[3])


def test_casas_seis():
    assert casas_publicadas(pd.Series([1.944978, 0.5])) == 6
    s = pd.Series([1.944978])
    assert faixa(s, casas_publicadas(s)).tolist() == [2]


def test_faixa_cpc_ausentes():
    cpc = pd.Series([4.2, 4.2, 4.2])
    ins = pd.DataFrame({k: [1.0] * 3 for k in PESOS_CPC})
    ins.loc[0, 'nidd'] = np.nan
    ins.loc[1, 'infra'] = np.nan
    assert faixa_cpc(cpc, ins, 4).tolist() == [5, 4, 5]


def test_casas():
    assert casas_publicadas(pd.Series([3.2835, 1.1])) == 4
    assert casas_publicadas(pd.Series([4.207, 3.0])) == 3


def test_faixa_limites():
    x = pd.Series([0, 0.9449, 0.945, 1.9449, 1.945, 2.945, 3.945, 5, np.nan])
    r = faixa(x, 4)
    assert str(r.dtype) == 'Int64'
    assert r.tolist()[:8] == [1, 1, 2, 2, 3, 4, 5, 5]
    assert r.isna().tolist() == [False] * 8 + [True]
    assert faixa(pd.Series([0.9449]), 3).tolist() == [2]


def test_faixa_cpc_regra_5():
    cpc = pd.Series([4.2, 4.2, 3.0])
    ins = pd.DataFrame(1.0, index=cpc.index, columns=list(PESOS_CPC))
    ins.loc[1, 'infra'] = 0.9
    assert faixa_cpc(cpc, ins, 4).tolist() == [5, 4, 4]
    cpc = pd.Series([np.nan, 4.2, np.nan])
    ins = pd.DataFrame(1.0, index=cpc.index, columns=list(PESOS_CPC))
    ins.loc[0, 'infra'] = 0.5
    r = faixa_cpc(cpc, ins, 4)
    assert r.isna().tolist() == [True, False, True] and r.iloc[1] == 5


def test_cpc_continuo():
    ins = pd.DataFrame([[5.0] * 8], columns=list(PESOS_CPC))
    assert cpc_continuo(ins).iloc[0] == pytest.approx(5.0)
    ins = pd.DataFrame([[0.0] * 8], columns=list(PESOS_CPC)); ins['nc'] = 5.0
    assert cpc_continuo(ins).iloc[0] == pytest.approx(1.0)
    ins['nidd'] = np.nan
    assert cpc_continuo(ins).iloc[0] == pytest.approx(2.75)
    ins['infra'] = np.nan
    assert np.isnan(cpc_continuo(ins).iloc[0])
    assert PESO_NC_SEM_IDD == 0.55 and LIMITES == (0.945, 1.945, 2.945, 3.945)


def test_contrafactual():
    cpc = pd.Series([4.2, 3.1, 2.0])
    nidd = pd.Series([3.0, 2.0, np.nan])
    ins = pd.DataFrame(1.0, index=cpc.index, columns=list(PESOS_CPC))
    r = cpc_contrafactual(cpc, nidd, nidd)
    assert (r == cpc).all()
    assert faixa_cpc(r, ins, 4).tolist() == faixa_cpc(cpc, ins, 4).tolist()
    r = cpc_contrafactual(cpc, nidd, nidd + 1)
    assert r.iloc[0] == pytest.approx(4.55) and r.iloc[1] == pytest.approx(3.45)
    assert r.iloc[2] == 2.0
