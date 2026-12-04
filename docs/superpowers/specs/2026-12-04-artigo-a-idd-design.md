# Artigo A: o método do IDD e as notas dos cursos, 2016–2021 (desenho)

04/12/2026. Revisado por um leitor independente e aprovado pelo autor em 04/12/2026, com as previsões P1–P3. Os itens marcados *(minha escolha)* foram propostos por mim; o resto foi decidido pelo autor nesta conversa (03–04/12/2026).

## 0. Regras do projeto

Cópia das regras de pesquisa do autor, que valem para este artigo:

1. Nada é alterado no texto sem aprovação do autor: antes de qualquer correção, mostrar o porquê e como o texto ficará.
2. Claude faz commit e push do que o autor aprovou, com a identidade git do autor e sem a linha "Co-Authored-By"; em repositório de artigo, direto na main. Antes do push, mostra a lista de arquivos. Nunca force-push. Tag e release (que geram DOI no Zenodo) só com ordem explícita.
3. Afirmação científica só com fonte revisada por pares.
4. Dados oficiais, documentos de agências e notícias servem só para fatos (leis, estatísticas, decisões de governo).
5. Cada referência é conferida no Crossref ou no original antes de entrar no texto; o que não foi conferido fica "a conferir"; citação sugerida de memória vem marcada "de memória, confirmar".
6. Site que não abrir e arquivo que não baixar: mandar o link ao autor.
7. Decidir antes de escrever se o artigo é descritivo, preditivo ou causal. Este é **descritivo**: não promete causa.
8. Resumo e conclusão só afirmam o que vale sob os pressupostos declarados.
9. Previsões declaradas antes da análise; plano registrado antes de olhar os resultados. Se os dados já eram públicos ou já tinham sido vistos, o texto diz isso e traz a linha do tempo. Registrado e exploratório em partes separadas.
10. Uma pergunta e uma narrativa; o resto vai para o apêndice ou outro artigo.
11. O caso brasileiro entra num debate internacional específico, com 3 a 5 trabalhos internacionais nomeados no parágrafo de contribuições.
12. Formato: resumo, introdução, literatura, dados e método, resultados, discussão e limitações.
13. Dados e scripts em repositório público, arquivos datados e SHA-256; cópias dos dados públicos no Zenodo.
14. Em figuras, nada de dados com licença não comercial.
15. Só revistas sem custo para o autor, com a política de uso de IA conferida.
16. Antes de submeter: `paper-critique`, `citation-check`, `related-work` e `decision-matrix`.

## 1. Intenção

**De onde vem.** "Selection or Teaching?" foi recusado pela Education Finance and Policy (MS 2026232, dez/2026). A carta apontou três coisas: o artigo é descritivo; o posicionamento internacional é fraco; as seções 6.4 (método do IDD) e 6.5 (custo) estão soltas da pergunta. O autor decidiu dividir o artigo: **A**, o método do IDD e suas consequências para as notas que regulam os cursos; **B**, seleção × ensino (03–04/12/2026). O A vem primeiro porque os resultados centrais já existem e são os mais sólidos. O B passará a citar o A.

**Pergunta (única).** Quanto o método que o INEP usou até 2021 para calcular o IDD mudou as notas com que o MEC regula os cursos de graduação, o IDD em faixas e o CPC, e quais cursos foram afetados?

**Para quem.** Quem faz e quem estuda a avaliação do ensino superior no Brasil (INEP, SERES/MEC, pesquisadores, instituições), e o debate internacional sobre indicadores de valor agregado usados em regulação e prestação de contas.

**O que já se sabe.**
- ter Haar (2021, *Avaliação* 26(2), doi 10.1590/S1414-40772021000200012) mostrou que o INEP publicava a média dos resíduos dos estudantes, e não o intercepto estimado do curso; reproduziu o IDD de 2019 a partir dos microdados; comparou com o intercepto; contou mudanças de categoria do IDD em quatro áreas (Medicina Veterinária, Odontologia, Medicina, Engenharia Civil); mostrou o funil por tamanho do curso e a maior confiabilidade do intercepto. Os números desse artigo foram lidos de um resumo automático e **devem ser conferidos no PDF** antes de entrar no texto.
- O INEP adotou o intercepto a partir de 2022 (Nota Técnica 29/2023).
- Fernandes et al. (2021, *Avaliação* 26(2)) propõem outra especificação do modelo; não tratam desta falha.

**O que é novo neste artigo.**
1. Todas as edições de 2016 a 2021 e todas as áreas, com reprodução exata dos valores publicados (exceto Biomedicina em 2019, ver 5.2), inclusive o detalhe de que o método antigo só se reproduz com a média tomada sobre todos os concluintes, incluindo os excluídos como outliers; e a forma fechada das duas definições, antiga = (1−λ) r̄ e nova = λ r̄. (Conferir se ter Haar já escreve essa forma fechada; se sim, citar e não reivindicar.)
2. O **CPC** recalculado: é a nota que a regulação usa, e o IDD pesa 35% nela. ter Haar não recalculou o CPC.
3. Quem foi afetado: por tamanho do curso, categoria administrativa e modalidade.
4. A série corrigida (IDD e CPC por curso, 2016–2021) publicada como dado aberto.

**Por que as notas importam (fatos, com fonte).**
- CPC: pesos de cada insumo e faixas na Nota Técnica INEP 58/2020 (CPC 2019): Enade 20%, IDD 35%, doutores 15%, mestres 7,5%, regime de trabalho 7,5%, organização didático-pedagógica 7,5%, infraestrutura 5%, oportunidades de ampliação da formação 2,5%; sem IDD, o Enade passa a 55%.
- Renovação de reconhecimento: Portaria Normativa MEC 23/2017, art. 38: a renovação sem visita exige indicadores satisfatórios; curso com resultados insatisfatórios passa por avaliação in loco (§ 4º); os parâmetros de cada ciclo são fixados pela SERES (§ 1º). Insatisfatório na visita leva a protocolo de compromisso (art. 42). **A conferir:** o despacho da SERES de cada ciclo que fixa o parâmetro (na prática, CPC ≥ 3).
- FIES: Portaria MEC 209/2018, art. 4º: só curso com conceito ≥ 3 é elegível; vale o CC e, na falta dele ou se mais recente, o CPC (§§ 1º e 4º); curso abaixo de 3 não recebe vagas novas (§ 7º). Art. 48, §§ 5º–8º: a faixa 3, 4 ou 5 muda o percentual financiado. **A conferir:** a redação vigente em cada ano de 2017 a 2022 (o arquivo lido é a versão atualizada em 12/01/2022).

## 2. Metas, não metas e anti-metas

**Metas**
- Um artigo curto, em inglês, com uma pergunta, descritivo; preprint no SSRN e depois revista sem custo para o autor.
- Reprodução dos valores publicados em cada edição (IDD bruto, IDD padronizado, faixa do IDD, CPC contínuo, faixa do CPC), como checagem de tudo o que vem depois.
- Contagem das mudanças de faixa do IDD e do CPC em 2016–2021 sob a definição atual, em especial dos cursos que cruzam a linha do 3 (para cima e para baixo), por tamanho, categoria administrativa e modalidade, em número de cursos e de concluintes.
- A série corrigida por curso, como arquivo no repositório e no Zenodo.

**Não metas**
- A leitura seleção × ensino, a parcela da diferença presente na entrada e o custo: ficam no artigo B ou no ensaio. A diferença federal × privada aparece no A só como uma das linhas de "quem foi afetado"; a série federal × privada (tabela tab_recomputed e figura fig_series do paper_efp.tex) fica no B *(minha escolha, proposta ao autor em 04/12/2026)*.
- Dizer qual curso é bom. O artigo diz qual nota o INEP teria publicado, não a qualidade verdadeira do curso.
- Efeitos das notas sobre comportamento (matrículas, preços, decisões do MEC).
- Elegibilidade efetiva ao FIES, que exige o CC e sua data (caminho 2). Entra só como extensão, se o e-MEC tiver a série pronta; quem constrói verifica isso no plano e traz a resposta ao autor.
- Confiabilidade por metades da amostra (ter Haar já fez) *(minha escolha)*.
- IGC: fora; no máximo uma frase na discussão *(minha escolha)*.
- Edições de 2014 e 2015: não recalculáveis, porque as planilhas não trazem o código do curso; ficam fora das contagens e isso é dito no texto.

**Anti-metas** (fracasso mesmo que o código funcione)
- Reivindicar a descoberta da falha, que é de ter Haar.
- Dizer que cursos "foram punidos injustamente": o contrafactual é mecânico, a visita in loco não é punição e não se sabe o que a visita teria decidido.
- Ajustar a padronização ou os pesos até "bater" com o publicado. Se a reprodução falhar numa edição, parar e reportar ao autor.
- Repetir o erro do Selection: seção que não responde à pergunta.

## 3. Restrições

- **Dados:** só públicos do INEP. Já estão na pasta Downloads do autor: planilhas do IDD 2016–2023 (todas com IDD bruto, IDD padronizado ou contínuo e faixa), Conceito Enade, CPC 2014, 2015 e 2023, microdados do IDD 2016–2023. **Faltam** as planilhas do CPC de 2016, 2017, 2018, 2019 e 2021 (e a de 2022, para checagem), do portal do INEP. Downloads um grupo por vez; SHA-256 de cada arquivo em `DATA_SHA256SUMS.txt`; cópias no registro de dados do Zenodo (nova versão, só com ordem do autor). Se um download não funcionar do computador do autor, mandar o link a ele.
- **Repositório:** `Downloads/higher-education-analysis` no computador do autor (público no GitHub, main, HEAD 320a2f4). Pasta de dados: `DADOS` = Downloads (padrão do `config.py`).
- **Commits:** identidade `Caio A. F. Cunha <22238300+Caioalexnes@users.noreply.github.com>`, sem trailers; direto na main; cada commit aprovado pelo autor, por tarefa (como no artigo 3) *(minha escolha; o autor pode mudar)*. O código é commitado antes de rodar em dados reais; resultados em commit separado. O plano de análise e as previsões (seção 5.4) são commitados antes de rodar o CPC contrafactual.
- **Texto:** inglês, LaTeX, primeira pessoa do singular, voz do perfil de escrita do autor (my-writing-style).
- **Execução:** subagentes não têm acesso ao computador do autor; o que roda em dados reais roda lá (ou com arquivos levados à nuvem para um passo específico).
- **Publicação:** só revista sem custo para o autor, com a política de IA conferida.

## 4. Caminhos considerados

1. **Aproveitar o que existe e calcular o CPC por substituição** (escolhido pelo autor em 04/12/2026). Mesmo repositório; scripts 13–15 reaproveitados; um script novo reproduz o IDD padronizado e o CPC publicados e depois troca só o IDD. Pouco código novo, cada passo conferido contra valores publicados; a consequência para o FIES fica indireta.
2. **O caminho 1 mais o CC do e-MEC**, para contar a perda e o ganho reais de elegibilidade ao FIES. Número mais direto, mas uma fonte a mais, cuja série histórica do conceito vigente pode não existir pronta. Fica como extensão (seção 2).
3. **Repositório separado só do artigo A.** Identidade e DOI próprios, mas código duplicado com o B, que usa a mesma série. Rejeitado: um novo release do repositório atual já gera DOI novo no Zenodo.

## 5. Desenho

### 5.1 Tipo e pressuposto

Descritivo. O contrafactual é **mecânico**: a nota que o INEP teria publicado em 2016–2021 se tivesse usado a definição adotada em 2022, mantidos o modelo, os estudantes, a exclusão de outliers, a padronização, os pesos e os demais insumos do CPC. Pressupostos, declarados na seção de método: (a) mesmos cursos e estudantes; (b) demais insumos do CPC inalterados; (c) nenhuma reação das instituições ou do MEC a notas diferentes. O texto diz que (c) não pode ser testado e que o artigo não mede efeitos sobre decisões.

### 5.2 O que já existe

- `code/15_idd_microdados.py`: estima por REML, para cada área e edição, o modelo do INEP (Enade do concluinte sobre as quatro notas do Enem, com intercepto aleatório do curso), duas vezes, excluindo na segunda os estudantes com resíduo padronizado acima de 3 em valor absoluto; calcula as duas definições. Saídas `results/15_idd_cursos_<ano>.csv` (colunas: curso, area, n_estudantes, n_modelo, lambda, idd_novo, idd_antigo_mantidos, idd_antigo_todos, ies, categoria, participantes, participantes_com_enem, nota_bruta, idd_bruto [o publicado]), `results/15_parametros.csv`, `results/15_comparacao.csv`.
- Reprodução já obtida, curso a curso (conferida em 04/12/2026), `idd_antigo_todos` × IDD bruto publicado em 2016–2021 e `idd_novo` × publicado em 2022–2023:
  - 2016, 2017, 2018, 2022 e 2023: diferença máxima de 0,0001 a 0,0009 em todos os cursos.
  - 2019: todas as áreas reproduzem, **menos Biomedicina** (área 55): 295 de 297 cursos fora; o publicado é cerca de 0,84 vez o recalculado, com diferença de até 1,73 ponto. A causa não é conhecida. O "Selection or Teaching?" afirma reprodução exata em todas as edições; a afirmação precisa dessa ressalva, e o artigo B deve corrigi-la.
  - 2021: o INEP publicou com três casas, então diferenças de até 0,001 são arredondamento. Acima disso, pequenas diferenças constantes por área em Letras-Português (até 0,017), Física (até 0,031) e História (até 0,042), e até 0,004 em ADS e Pedagogia.
  - Correlação entre as duas definições nas edições antigas: 0,58 a 0,66.
- `code/13_metodo_idd.py`: dispersão do IDD bruto por faixa de tamanho (`FAIXAS_SD` = 1–5, 6–10, 11–20, 21–40, 41–80, 81+ concluintes com Enem) e diferenças por grupo (`FAIXAS_GAP` = 1–14, 15–39, 40+); tabela `paper/tables/tab_method.tex`.
- Texto da seção 6.4 de `paper/paper_efp.tex` (linhas 192–236): álgebra, padrões por tamanho e reprodução; serve de matéria-prima, a reescrever para a pergunta do A.

### 5.3 Análise nova

**Passo 0. Regra para o IDD recalculado dos microdados** *(minha escolha, depois da leitura independente)*. A unidade é a área-edição. Uma área-edição entra nas contagens principais se a diferença máxima entre o IDD antigo recalculado e o publicado for de até 0,05 ponto (cerca de 2% do desvio-padrão do IDD entre os cursos de uma área; o efeito sobre o CPC fica abaixo de 0,01). Hoje isso exclui só Biomedicina 2019. Área-edição excluída fica fora das contagens inteiras (publicado e atual), e o texto diz quantas e quais. Num apêndice, as mesmas contagens só com as áreas-edições dentro de 0,001 (0,0015 em 2021, pelo arredondamento). Quem constrói pode procurar, em tempo limitado, uma regra documentada pelo INEP que explique Biomedicina 2019; se achar e a regra for citável, aplica e reporta; se não, exclui. Essa regra entra no plano commitado antes do contrafactual.

**Passo 1. Reproduzir a padronização do IDD** a partir do IDD bruto publicado, em cada edição de 2016 a 2023: dentro de cada área, z = (x − média)/desvio-padrão, com média e desvio-padrão não ponderados (ddof = 1) sobre os cursos com IDD bruto publicado; z < −3 vira 0 e z > 3 vira 5; os demais, 5(z − z_min)/(z_max − z_min), com z_min e z_max tomados entre os cursos com |z| ≤ 3. Testado em 04/12/2026 na edição de 2019: reproduz o "IDD (Contínuo)" publicado de 7.979 cursos com diferença máxima de 0,0001. Reproduzir também a faixa do IDD publicada. Tolerância: diferença máxima de 0,001 em cada edição. Se outra edição usar regra diferente, aplicar a regra da nota técnica daquela edição, citada; nunca ajustar até bater.

**Passo 2. Reproduzir o CPC contínuo e a faixa publicados** com os pesos da seção 1 (sem IDD: Enade 55%). Faixas: 1 se < 0,945; 2 se < 1,945; 3 se < 2,945; 4 se < 3,945; 5 caso contrário, mas a faixa 5 só se todos os insumos forem maiores que 0,945 (NT 58/2020, § 7.6). Testado em 04/12/2026 no CPC 2023: diferença máxima de 0,0005 em 8.824 cursos com todos os insumos e em 547 sem IDD. Mesma tolerância e mesma regra de parada do passo 1; pesos e regras de cada edição conferidos na nota técnica do CPC daquele ano.

**Passo 3. Contrafactual.** Para 2016–2021, padronizar `idd_novo` com a regra do passo 1, dentro da área, sobre o mesmo conjunto de cursos que teve IDD publicado; recalcular o CPC trocando só a nota do IDD (equivale a CPC novo = CPC publicado + 0,35 × (IDD padronizado novo − publicado)); recalcular as faixas. Cursos sem IDD publicado, ou "SC", não mudam. **Validação:** em 2022 e 2023, o mesmo código, aplicado ao `idd_novo` recalculado, deve devolver o CPC publicado dentro da tolerância. Ligação pelo código do curso; contar e reportar cursos sem ligação.

**Passo 4. Saídas** (os nomes dos arquivos ficam para quem constrói):
- T1. Reprodução, por edição: número de cursos e diferenças máxima e mediana para IDD bruto, IDD padronizado, faixa do IDD, CPC contínuo e faixa do CPC.
- T2. Matriz de transição da faixa do CPC, publicada × definição atual, 2016–2021 juntas (por edição no apêndice).
- T3. Cursos que mudam de faixa do CPC e que cruzam o 3 (para cima, para baixo, saldo), por faixa de tamanho (`FAIXAS_GAP` no corpo, `FAIXAS_SD` no apêndice) *(minha escolha)*, categoria administrativa (pública federal; pública estadual e municipal; privada com fins lucrativos; privada sem fins lucrativos e comunitária) e modalidade (presencial, a distância); em cursos e em concluintes participantes.
- T4. O mesmo que T2/T3 para a faixa do IDD, comparável a ter Haar.
- F1. Funil: IDD padronizado publicado e pela definição atual contra o número de concluintes com Enem (2019 no corpo, demais edições no apêndice).
- Arquivo da série corrigida por curso e edição: IDD bruto (as duas definições), IDD padronizado e faixa (publicado e atual), CPC contínuo e faixa (publicado e atual).
- Para o FIES: cursos privados que cruzam o 3, com concluintes, com a ressalva de que o FIES usa o CC quando ele existe e é mais recente.

### 5.4 Previsões (propostas por mim e aprovadas pelo autor em 04/12/2026, antes de qualquer contagem)

O IDD bruto pelas duas definições já foi visto (novembro de 2026); as faixas do IDD e o CPC recalculados não. As previsões abaixo valem só para eles:
- P1. Entre os cursos que cruzam o 3 no CPC, as públicas federais têm saldo positivo (mais sobem que descem) e as privadas com fins lucrativos, saldo negativo.
- P2. Os cursos a distância têm saldo negativo maior, em proporção, que os presenciais.
- P3. Na definição antiga, as faixas extremas do IDD (1 e 5) concentram-se nos cursos pequenos; na atual, deslocam-se para os cursos grandes. (Decorre da dispersão por tamanho já vista; o texto dirá que não é uma previsão independente.)
- Sem previsão numérica para a proporção de cursos que mudam de faixa; ela é relatada seja qual for.

**Como cada uma é medida** *(minha escolha, depois da leitura independente)*. Tudo em número de cursos, com 2016–2021 juntas e o conjunto da regra do passo 0; em concluintes e por edição, só como informação adicional. Saldo = cursos que passam de faixa 1–2 para 3–5 menos os que passam de 3–5 para 1–2.
- P1 se confirma se o saldo das federais for > 0 e o das privadas com fins lucrativos for < 0.
- P2 se confirma se o saldo dividido pelo número de cursos com CPC publicado for mais negativo na modalidade a distância que na presencial.
- P3 se confirma se, na definição antiga, a parcela de cursos nas faixas 1 ou 5 do IDD for maior entre os de 1–14 concluintes com Enem que entre os de 40 ou mais, e, na atual, o contrário.
- As contagens cobrem todos os cursos com nota; não são amostra, por isso não há intervalo de confiança, e o sinal da contagem decide. O texto diz isso.

### 5.5 Linha do tempo (vai para o texto)

- 16/11/2026: scripts 13–15 e o IDD de 2016–2023 recalculado pelas duas definições (commits 8dbe4eb e 92acc19).
- 17–18/11/2026: versão para a EFP; resultados públicos no Zenodo (doi 10.5281/zenodo.24328157) em 18/11/2026.
- Dez/2026: recusa da EFP; decisão de dividir o artigo.
- 04/12/2026: testes de reprodução do IDD padronizado (2019) e do CPC (2023), feitos durante o desenho, sem nenhuma conta contrafactual.
- 04/12/2026: commit deste desenho, com as previsões aprovadas, antes de qualquer conta contrafactual; depois o plano, o código do contrafactual e os resultados, em commits separados.

### 5.6 O texto

Estrutura (regra 12), alvo de até cerca de 7.000 palavras no corpo, com até 4 tabelas e 2 figuras *(minha escolha)*:
- **Resumo:** pergunta, dados, método (reprodução e contrafactual mecânico), números principais (cursos que mudam de faixa do CPC; que cruzam o 3; quem), o pressuposto.
- **1. Introdução:** o IDD e o CPC na regulação; a falha, mostrada por ter Haar; o que ainda não se sabia; o que faço; contribuições, com 3 a 5 trabalhos internacionais nomeados; resultados principais.
- **2. Contexto e literatura:** como o IDD e o CPC são calculados e usados (portarias); literatura brasileira sobre o IDD; literatura internacional sobre valor agregado e notas imprecisas em prestação de contas.
- **3. Dados e método:** microdados e planilhas; o modelo; as duas definições (álgebra); a reprodução; padronização e CPC; o contrafactual e seus pressupostos; linha do tempo e o que foi registrado antes.
- **4. Resultados:** reprodução; como a definição antiga comprimia o efeito do curso conforme o tamanho; faixas do IDD; faixas do CPC e a linha do 3; quem foi afetado.
- **5. Discussão e limitações:** o que muda para a regulação (visita in loco, FIES, faixas publicadas); o que o artigo não diz (qualidade verdadeira; a definição atual também encolhe os cursos pequenos; o modelo só controla pelo Enem; 2014–2015 fora; IGC fora); recomendações (republicar a série corrigida; publicar intervalos).
- **6. Conclusão.**
- **Apêndice:** transições por edição; faixas de tamanho detalhadas; parâmetros do modelo por área.

Trabalhos internacionais candidatos *(de memória, confirmar todos)*: Kane e Staiger (2002, *Journal of Economic Perspectives*), sobre notas imprecisas de escolas pequenas em prestação de contas; Chetty, Friedman e Rockoff (2014, *American Economic Review*), sobre valor agregado e encolhimento; Guarino, Reckase e Wooldridge (2015, *Education Finance and Policy*), sobre como o estimador muda rankings; Koedel, Mihaly e Rockoff (2015, *Economics of Education Review*), revisão; Cunha e Miller (2014, *Economics of Education Review*), valor agregado de instituições de ensino superior (já no refs.bib). Para o BLUP: Robinson (1991, *Statistical Science*).

O que a carta da EFP ensinou e como entra aqui: posicionamento internacional explícito no parágrafo de contribuições; toda seção responde à pergunta; credibilidade pelo plano e previsões commitados antes e pela linha do tempo.

## 6. Produto

- Artigo em `paper/idd/` (LaTeX, tabelas e figuras próprias).
- Script novo do contrafactual em `code/` e resultados em `results/`, incluindo o arquivo da série corrigida.
- `README.md` com uma seção do artigo A; `CITATION.cff` atualizado na hora do release.
- `DATA_SHA256SUMS.txt` com os CPCs novos; nova versão do registro de dados no Zenodo, com ordem do autor.
- Preprint no SSRN; depois revista escolhida com `decision-matrix` entre revistas sem custo e com política de IA conferida. Candidatas, **a conferir**: *Avaliação* (onde ter Haar publicou), *Estudos em Avaliação Educacional*, *Ensaio: Avaliação e Políticas Públicas em Educação*, *Education Policy Analysis Archives*.
- Antes de submeter: `paper-critique`, `citation-check`, `related-work`, `decision-matrix`.

## 7. O que fica para quem constrói

- Nomes de scripts, de arquivos de resultados e de tabelas; formato das tabelas; estilo das figuras.
- Se o artigo A usa o `refs.bib` existente ou um próprio.
- A ordem das tarefas e o tamanho de cada commit, respeitando a seção 3.
- A prosa exata, na voz do autor.
- O título. Sugestão: "What the old IDD hid: Brazil's value-added indicator and course ratings recomputed, 2016–2021".

## 8. Decisões depois da leitura independente (04/12/2026)

Um leitor independente leu o desenho como quem vai construir e levantou três pontos.
- **Regra para o IDD recalculado que não reproduz.** Resolvida por mim (passo 0), depois de conferir curso a curso: só Biomedicina 2019 falha de verdade; 2021 tem diferenças pequenas em três áreas.
- **Como medir P1–P3.** Definido por mim (seção 5.4). Previsões e medidas aprovadas pelo autor em 04/12/2026.
- **Itens marcados *(minha escolha)*.** Aprovados com o documento em 04/12/2026; o principal é a série federal × privada ficar no artigo B.
