"""Builds the LaTeX tables and figures of paper A (IDD and CPC) from results/15, 22 and 23."""
import os, re
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.environ.get('RESULTS', os.path.join(HERE, '..', '..', 'results')) + '/'
TAB, FIG = os.path.join(HERE, 'tables'), os.path.join(HERE, 'figures')
os.makedirs(TAB, exist_ok=True); os.makedirs(FIG, exist_ok=True)
rd = lambda n: pd.read_csv(f'{R}{n}.csv', sep=';')

def save(name, rows):
    open(f'{TAB}/{name}.tex', 'w').write(menos('\n'.join(rows)) + '\n')
def menos(r):
    """Typeset minus signs; a value that rounds to zero is shown without sign."""
    return re.sub(r'\$-\$(0\.0+)(?![\d])', r'\1', re.sub(r'(?<![-\w\\])-(\d)', r'$-$\1', r))
def n0(x): return f'{int(round(x)):,}'.replace(',', '{,}')
def d(x, k): return f'{x:,.{k}f}'.replace(',', '{,}') if pd.notna(x) else '--'
def pc(x, k=1): return f'{100*x:.{k}f}' if pd.notna(x) else '--'
def sg(x, k=0):  # signed integer/decimal count
    return f'{x:,.{k}f}'.replace(',', '{,}')
def tab(cols, head, body):
    return [f'\\begin{{tabular}}{{{cols}}}', '\\toprule'] + head + ['\\midrule'] + body + ['\\bottomrule', '\\end{tabular}']

AREAS = {55: 'Biomedicine', 904: 'Portuguese language and literature'}
BANDS = ['1', '2', '3', '4', '5']

# ---------- T1: reproduction ----------
rep = rd('22_reproducao')
st = rd('22_status_areas')
bruto = st[st.entra.astype(bool)].groupby('ano').max_dif.max()  # recomputed vs published raw IDD, fields that enter the counts
body = []
for _, r in rep.iterrows():
    val = int(r.ano) >= 2022
    fora = ', '.join(AREAS.get(int(float(a)), str(int(float(a)))) for a in str(r.areas_fora).replace('nan', '').split(',') if a.strip()) if pd.notna(r.areas_fora) else '--'
    novo = d(r.max_dif_cpc_novo, 4) if val else '--'
    adaga = '$^{\\dagger}$' if val else ''  # outside the f-string: Python 3.10 forbids backslashes there
    body.append(f"{int(r.ano)}{adaga} & {n0(r.cursos_com_idd)} & {d(bruto.get(int(r.ano)), 4)} & {d(r.max_dif_nidd_rep, 4)} & {d(r.max_dif_cpc_rep, 4)} & {novo} & {int(r.n_cpc_nao_reproduzidos)} & {fora} \\\\")
save('tab_reproducao', tab('lrrrrrrl', [
    'Edition & Courses with IDD & Max $|\\Delta|$ raw IDD (fields in) & Max $|\\Delta|$ std.\\ IDD & Max $|\\Delta|$ CPC & Max $|\\Delta|$ CPC, current IDD & CPCs not reproduced & Areas out \\\\'], body))

# ---------- transitions ----------
def trans(name, amostra='principal', ano='todas'):
    t = rd(name); t['ano'] = t.ano.astype(str)
    t = t[(t.amostra == amostra) & (t.ano == ano)].sort_values('faixa_publicada')
    return t[[f'nova_{i}' for i in range(1, 6)]].to_numpy(float)
def matrix(M, first):
    head = [f'{first} & \\multicolumn{{5}}{{c}}{{Current definition}} & \\\\', '\\cmidrule(lr){2-6}',
            ' & ' + ' & '.join(BANDS) + ' & Total \\\\']
    body = [f'{BANDS[i]} & ' + ' & '.join(n0(v) for v in M[i]) + f' & {n0(M[i].sum())} \\\\' for i in range(5)]
    body += ['\\midrule', 'Total & ' + ' & '.join(n0(v) for v in M.sum(0)) + f' & {n0(M.sum())} \\\\']
    return head, body
h, b = matrix(trans('23_transicoes_cpc'), 'Published')
save('tab_transicao_cpc', tab('lrrrrrr', h, b))

# ---------- T3 ----------
cz = rd('23_cruzamentos')
LAB = {'total': 'All courses', '1-14': '1--14', '15-39': '15--39', '40+': '40 or more',
       'federal': 'Federal', 'estadual_municipal': 'State and municipal', 'com_fins': 'Private for-profit',
       'sem_fins_comunitaria': 'Private non-profit and community', 'especial': 'Special',
       'presencial': 'In-person', 'distancia': 'Distance',
       '1-5': '1--5', '6-10': '6--10', '11-20': '11--20', '21-40': '21--40', '41-80': '41--80', '81+': '81 or more'}
def row(amostra, dim, g, lab=None, indent=True, z=None):
    z = cz if z is None else z
    c = z[(z.amostra == amostra) & (z.dimensao == dim) & (z.grupo == g)]
    a, b_ = c[c.unidade == 'cursos'].iloc[0], c[c.unidade == 'concluintes'].iloc[0]
    return (('\\quad ' if indent else '') + (lab or LAB[g]) + f' & {n0(a.cursos)} & {pc(a.mudam / a.cursos)} & {n0(a.sobem)} & {n0(a.descem)} & '
            f'{sg(a.saldo)} & {sg(100 * a.saldo / a.cursos, 1)} & {n0(b_.descem)} & {n0(b_.sobem)} \\\\')
HEAD3 = ['Group & Courses & Change band (\\%) & Cross 3 up & Cross 3 down & Net & Net per 100 courses & \\multicolumn{2}{c}{Graduates in courses crossing} \\\\',
         '\\cmidrule(lr){8-9}', ' & & & & & & & Down & Up \\\\']
def panel(title): return [f'\\multicolumn{{9}}{{l}}{{\\textit{{{title}}}}} \\\\']
def t3(amostra, sizes=('1-14', '15-39', '40+'), size_dim='tamanho', full=True, z=None):
    body = [row(amostra, 'total', 'total', 'All courses', False, z=z)]
    if full:
        body += ['\\midrule'] + panel('Graduates with an Enem score') + [row(amostra, size_dim, g, z=z) for g in sizes]
    body += ['\\midrule'] + panel('Category') + [row(amostra, 'categoria', g, z=z) for g in ('federal', 'estadual_municipal', 'com_fins', 'sem_fins_comunitaria', 'especial')]
    if full:
        body += ['\\midrule'] + panel('Mode') + [row(amostra, 'modalidade', g, z=z) for g in ('presencial', 'distancia')]
    return body
COLS3 = 'lrrrrrrrr'
save('tab_cruzamentos', tab(COLS3, HEAD3, t3('principal')))
save('tab_a_estrita', tab(COLS3, HEAD3, t3('estrita')))
SD = ['1-5', '6-10', '11-20', '21-40', '41-80', '81+']
save('tab_a_tamanho_sd', tab(COLS3, HEAD3, [row('principal', 'tamanho_sd', g, indent=False) for g in SD]))
# appendix: the same counts for the IDD band (spec T4)
save('tab_a_cruzamentos_idd', tab(COLS3, HEAD3, t3('principal', z=rd('23_cruzamentos_idd'))))

# appendix: crossings beyond the estimation error of the new CPC (exploratory, results/24_incerteza)
def tab_a_incerteza():
    z = rd('24_incerteza').set_index('tamanho')
    head = ['Group & \\multicolumn{3}{c}{Falls} & \\multicolumn{3}{c}{Rises} & Median SE \\\\',
            '\\cmidrule(lr){2-4}\\cmidrule(lr){5-7}',
            ' & Total & Beyond 1 SE & Beyond 2 SE & Total & Beyond 1 SE & Beyond 2 SE & of the CPC \\\\']
    body = [f"{LAB['total' if g == 'Total' else g]} & " + ' & '.join(n0(z.loc[g, k]) for k in ('descem', 'descem_alem_1ep', 'descem_alem_2ep', 'sobem', 'sobem_alem_1ep', 'sobem_alem_2ep'))
            + f" & {d(z.loc[g, 'se_cpc_mediana'], 3)} \\\\" for g in ('1-14', '15-39', '40+', 'Total')]
    body.insert(3, '\\midrule')
    save('tab_a_incerteza', tab('lrrrrrrr', head, body))
tab_a_incerteza()

# ---------- T4 ----------
h, b = matrix(trans('23_transicoes_idd'), 'Published')
ex = rd('23_extremos_idd'); ex = ex[ex.amostra == 'principal']
b += ['\\midrule', '\\multicolumn{7}{l}{\\textit{Share of courses in IDD band 1 or 5 (\\%), by graduates with an Enem score}} \\\\',
      ' & Courses & \\multicolumn{2}{c}{Published} & \\multicolumn{2}{c}{Current} & \\\\']
for t in ('1-14', '15-39', '40+'):
    p = ex[(ex.tamanho == t) & (ex.definicao == 'publicada')].iloc[0]; a = ex[(ex.tamanho == t) & (ex.definicao == 'atual')].iloc[0]
    b.append(f'{LAB[t]} & {n0(p.cursos)} & \\multicolumn{{2}}{{c}}{{{pc(p.parcela_1_ou_5)}}} & \\multicolumn{{2}}{{c}}{{{pc(a.parcela_1_ou_5)}}} & \\\\')
save('tab_faixas_idd', tab('lrrrrrr', h, b))

# ---------- appendix: transitions by edition ----------
body = []
for ano in ('2016', '2017', '2018', '2019', '2021', 'todas'):
    M = trans('23_transicoes_cpc', ano=ano); n = M.sum()
    up = M[:2, 2:].sum(); down = M[2:, :2].sum(); ch = n - np.trace(M)
    if ano == 'todas': body.append('\\midrule')
    body.append(f"{'Pooled' if ano == 'todas' else ano} & {n0(n)} & {pc(ch / n)} & {n0(up)} & {n0(down)} & {sg(up - down)} \\\\")
save('tab_a_transicao_por_edicao', tab('lrrrrr', ['Edition & Courses & Change band (\\%) & Cross 3 up & Cross 3 down & Net \\\\'], body))

# ---------- appendix: model parameters ----------
par = rd('15_parametros'); body = []
rng = lambda s, k: f'{s.median():.{k}f} [{s.min():.{k}f}, {s.max():.{k}f}]'
for ano, g in par.groupby('ano'):
    body.append(f'{ano} & {len(g)} & {n0(g.cursos.sum())} & {n0(g.estudantes.sum())} & {n0(g.excluidos.sum())} & {rng(g.tau, 2)} & {rng(g.sigma, 2)} \\\\')
save('tab_a_parametros', tab('lrrrrrr', ['Edition & Areas & Courses & Students & Excluded & $\\tau$: median [min, max] & $\\sigma$: median [min, max] \\\\'], body))

# ---------- figures ----------
names = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams.update({'font.family': 'TeX Gyre Termes' if 'TeX Gyre Termes' in names else 'serif', 'font.size': 9,
                     'pdf.fonttype': 42, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.unicode_minus': False})
ser = rd('22_serie_corrigida'); ser = ser[ser.area_entra & ser.nidd_pub.notna() & ser.nidd_novo.notna() & (ser.n_enem > 0)]
def funnel(ax, g, col, ylabel=True, xlabel=True):
    ax.scatter(g.n_enem, g[col], s=3, c='0.15', alpha=0.15, linewidths=0, rasterized=True)
    ax.set_xscale('log'); ax.set_ylim(0, 5)
    if xlabel: ax.set_xlabel('Graduates with an Enem score (log scale)')
    if ylabel: ax.set_ylabel('Standardized IDD (0--5)')
def fig(ano_list, name, w, h):
    f, ax = plt.subplots(len(ano_list), 2, figsize=(w, h), sharex=True, sharey=True, squeeze=False)
    for i, ano in enumerate(ano_list):
        g = ser[ser.ano == ano]
        funnel(ax[i, 0], g, 'nidd_pub', ylabel=False, xlabel=i == len(ano_list) - 1); funnel(ax[i, 1], g, 'nidd_novo', ylabel=False, xlabel=i == len(ano_list) - 1)
        ax[i, 0].set_ylabel(f'{ano}\nStandardized IDD' if len(ano_list) > 1 else 'Standardized IDD (0--5)')
    ax[0, 0].set_title('Published definition', fontsize=9); ax[0, 1].set_title('Current definition', fontsize=9)
    f.tight_layout(); f.savefig(f'{FIG}/{name}.pdf', metadata={'CreationDate': None}); plt.close(f)
fig([2019], 'fig_funil', 6.3, 3.0)
fig([2016, 2017, 2018, 2019, 2021], 'fig_a_funil_edicoes', 6.3, 8.0)
