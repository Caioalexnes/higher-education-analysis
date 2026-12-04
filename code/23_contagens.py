"""Band transitions, crossings of the 3 line and predictions P1-P3 from the corrected series.

Reads results/22_serie_corrigida.csv and stops if any of the editions 2016, 2017, 2018, 2019 and 2021 is missing from it.
Writes results/23_transicoes_cpc.csv, 23_transicoes_idd.csv, 23_cruzamentos.csv (CPC band), 23_cruzamentos_idd.csv
(IDD band), 23_extremos_idd.csv, 23_previsoes.csv (the last one on the main sample only).
"""
import os, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import RES
import contagens as c

DIMENSOES = [('total', None), ('tamanho', 'tamanho'), ('tamanho_sd', 'tamanho_sd'), ('categoria', 'grupo'), ('setor', 'setor'), ('modalidade', 'modalidade')]


def grava(df, nome):
    df.to_csv(os.path.join(RES, nome), sep=';', index=False, float_format='%.4f')


def tabela_cruzamentos(amostras, ind):
    """Crossings of the 3 line of the band of indicator ind ('cpc' or 'idd'), main and strict samples, every dimension,
    in courses and in participating graduates."""
    linhas = []
    for nome in ('principal', 'estrita'):
        d = amostras[(ind, nome)]
        for dim, por in DIMENSOES:
            for unidade, peso in (('cursos', None), ('concluintes', 'participantes')):
                t = c.cruzamentos(d, por, peso)
                t.insert(0, 'unidade', unidade); t.insert(0, 'dimensao', dim); t.insert(0, 'amostra', nome)
                linhas.append(t)
    return pd.concat(linhas, ignore_index=True)


def main():
    serie = pd.read_csv(os.path.join(RES, '22_serie_corrigida.csv'), sep=';')
    c.exige_edicoes(serie)
    amostras = {}
    for ind in ('cpc', 'idd'):
        for nome, estrita in (('principal', False), ('estrita', True)):
            rel = {}
            amostras[(ind, nome)] = c.amostra(serie, estrita=estrita, indicador=ind, relatorio=rel)
            print(f'amostra {nome} {ind}: {len(amostras[(ind, nome)])} cursos; descartados {rel}')
    for ind in ('cpc', 'idd'):
        linhas = []
        for nome in ('principal', 'estrita'):
            d = amostras[(ind, nome)]
            for ano in ['todas'] + sorted(d['ano'].unique()):
                sub = d if ano == 'todas' else d[d['ano'] == ano]
                t = c.transicoes(sub, 'pub', 'novo')
                t.index.name = 'faixa_publicada'
                t = t.reset_index().rename(columns={i: f'nova_{i}' for i in range(1, 6)})
                t.insert(0, 'ano', ano if ano == 'todas' else int(ano)); t.insert(1, 'amostra', nome)
                linhas.append(t)
        grava(pd.concat(linhas, ignore_index=True), f'23_transicoes_{ind}.csv')
    grava(tabela_cruzamentos(amostras, 'cpc'), '23_cruzamentos.csv')
    grava(tabela_cruzamentos(amostras, 'idd'), '23_cruzamentos_idd.csv')
    ext = []
    for nome in ('principal', 'estrita'):
        e = c.extremos_idd(amostras[('idd', nome)]); e.insert(0, 'amostra', nome); ext.append(e)
    grava(pd.concat(ext, ignore_index=True), '23_extremos_idd.csv')
    prev = c.previsoes(amostras[('cpc', 'principal')], amostras[('idd', 'principal')])
    grava(prev, '23_previsoes.csv')
    print(prev.to_string(index=False))


if __name__ == '__main__':
    main()
