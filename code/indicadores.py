"""INEP's IDD standardization, CPC formula and rating bands, as pure functions (no data access).

Rules (INEP technical notes, as fixed in the replication plan):
- IDD standardization, within area: z = (x - mean)/sd (unweighted, ddof = 1); z < -3 -> 0; z > 3 -> 5;
  otherwise 5 (z - z_min)/(z_max - z_min), with z_min, z_max taken over courses with |z| <= 3.
- CPC = weighted sum of eight inputs; without the IDD component, nc takes weight 0.55.
- Bands: 1 if < 0.945; 2 if < 1.945; 3 if < 2.945; 4 if < 3.945; else 5, but 5 only if every
  input present and above 0.945, except that a missing IDD does not block it (otherwise 4). Bands are computed after rounding to the published decimals (up to 10).
Imported by the scripts that read INEP spreadsheets and count courses.
"""
import numpy as np
import pandas as pd

PESOS_CPC = {'nc': 0.20, 'nidd': 0.35, 'doutores': 0.15, 'mestres': 0.075,
             'regime': 0.075, 'odp': 0.075, 'infra': 0.05, 'oport': 0.025}
PESO_NC_SEM_IDD = 0.55
LIMITES = (0.945, 1.945, 2.945, 3.945)


def _padroniza_area(x):
    """Standardized 0-5 score for the non-null values of one area (NaN if degenerate)."""
    saida = pd.Series(np.nan, index=x.index)
    v = x.dropna()
    if len(v) < 2:
        return saida
    sd = v.std(ddof=1)
    if not sd > 0:
        return saida
    z = (v - v.mean()) / sd
    dentro = z[z.abs() <= 3]
    if len(dentro) == 0 or dentro.max() == dentro.min():
        return saida
    zmin, zmax = dentro.min(), dentro.max()
    nota = 5 * (z - zmin) / (zmax - zmin)
    nota[z < -3] = 0.0
    nota[z > 3] = 5.0
    saida[v.index] = nota
    return saida


def nota_padronizada(x, area):
    """Standardized IDD (0-5) of raw IDD x within each area; NaN where x is NaN or the area is degenerate."""
    partes = [_padroniza_area(g) for _, g in x.groupby(area, sort=False)]
    if not partes:
        return pd.Series(np.nan, index=x.index, dtype=float)
    return pd.concat(partes).reindex(x.index)


def casas_publicadas(s):
    """Number of decimals (0-10) of the published values; a value has k decimals if |round(v, k) - v| < 1e-12."""
    v = s.dropna().to_numpy(dtype=float)
    for d in range(11):
        if (np.abs(np.round(v, d) - v) < 1e-12).all():
            return d
    return 10


def faixa(x, casas):
    """Band 1-5 (Int64, <NA> for NaN) after rounding to `casas` decimals; a value on a limit goes up."""
    r = x.astype(float).round(casas)
    b = np.digitize(r.to_numpy(), LIMITES) + 1
    return pd.Series(b, index=x.index).astype('Int64').where(r.notna(), pd.NA)


def cpc_continuo(insumos):
    """Continuous CPC from a frame with the PESOS_CPC keys as columns; NaN if an input other than nidd is missing."""
    sem_idd = insumos['nidd'].isna()
    pesos = pd.DataFrame({k: v for k, v in PESOS_CPC.items()}, index=insumos.index)
    pesos.loc[sem_idd, 'nidd'] = 0.0
    pesos.loc[sem_idd, 'nc'] = PESO_NC_SEM_IDD
    ins = insumos[list(PESOS_CPC)].copy()
    ins.loc[sem_idd, 'nidd'] = 0.0
    return (ins * pesos).sum(axis=1, skipna=False)


def faixa_cpc(cpc, insumos, casas):
    """CPC band; a 5 becomes 4 if any input other than nidd is missing, or any non-missing input
    (nidd included) is at or below 0.945. A missing nidd alone does not block band 5."""
    b = faixa(cpc, casas)
    ins = insumos[list(PESOS_CPC)]
    baixo = (ins <= LIMITES[0]).any(axis=1)
    ausente = ins.drop(columns='nidd').isna().any(axis=1)
    return b.mask(((b == 5) & (baixo | ausente)).fillna(False).astype(bool), 4)


def cpc_contrafactual(cpc_pub, nidd_pub, nidd_novo):
    """CPC with the IDD replaced by nidd_novo; courses without a published nidd keep cpc_pub."""
    novo = cpc_pub + PESOS_CPC['nidd'] * (nidd_novo - nidd_pub)
    return novo.where(nidd_pub.notna(), cpc_pub)
