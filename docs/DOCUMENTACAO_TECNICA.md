# Documentação Técnica — Pegada de Carbono (Sustentabilidade Corporativa)

Documentação de referência para desenvolvedores/mantenedores do projeto.
Para uma visão comercial/voltada a recrutadores, veja o [README.md](../README.md).

## 1. Visão geral da arquitetura

```
Dashboard_Sustentabilidade/
├── app.py                          # App Dash: layout, filtros e callback principal
├── src/
│   ├── config.py                    # Constantes (caminhos, ações de mitigação, cores)
│   ├── data_loader.py               # Leitura/validação dos CSVs de consumo, metas e fatores de emissão
│   ├── emissions.py                 # Cálculo de emissões (Escopo 1/2/3) e agregação por fonte
│   ├── ranking.py                   # Ranking de departamentos por emissão per capita
│   ├── projections.py               # Projeção de emissões futuras com ações de mitigação
│   ├── goals.py                     # Progresso de metas de redução por departamento
│   └── report.py                    # Geração do relatório Excel exportável
├── scripts/
│   └── generate_sample_data.py      # Gerador dos datasets sintéticos de demonstração
├── data/
│   ├── consumo_departamentos.csv    # Dataset de exemplo — consumo mensal por departamento/região (versionado)
│   ├── metas_reducao.csv            # Dataset de exemplo — metas por departamento
│   └── fatores_emissao.csv          # Dataset de exemplo — fatores de emissão por ano e região
├── tests/                          # Suíte pytest (33 testes) cobrindo src/
├── assets/style.css                 # Estilo visual do dashboard (carregado automaticamente pelo Dash)
├── .claude/launch.json              # Config de preview local (dev)
├── requirements.txt / requirements-dev.txt
└── docs/DOCUMENTACAO_TECNICA.md     # Este arquivo
```

**Padrão arquitetural:** `app.py` cuida apenas de UI (layout Dash/Bootstrap) e
orquestração do callback; toda regra de negócio (cálculo de emissões,
ranking, projeção, metas) vive em `src/`, testável isoladamente sem subir o
servidor Dash. Isso é o que permite os 26 testes em `tests/` rodarem em
menos de 2 segundos, sem depender de browser.

## 2. Datasets sintéticos

Gerados por `scripts/generate_sample_data.py` (seed fixa = reproduzível).

### 2.1 `consumo_departamentos.csv`

Uma linha por departamento/mês (144 linhas = 6 departamentos × 24 meses,
jan/2024 a dez/2025):

| Coluna               | Descrição                                                  |
|-----------------------|-------------------------------------------------------------|
| `date`                | Primeiro dia do mês de referência                            |
| `department`          | Produção, Logística, TI, Comercial, Administrativo ou RH     |
| `region`              | Região/filial do departamento (`Sul` ou `Sudeste`) — usada para casar com o fator de emissão de eletricidade correto em `fatores_emissao.csv` |
| `employees`           | Headcount do departamento no mês                             |
| `energy_kwh`          | Consumo de energia elétrica comprada da rede                 |
| `fuel_liters`         | Combustível (diesel) da frota própria e geradores             |
| `travel_km_air`       | Quilometragem de viagens aéreas a trabalho                    |
| `travel_km_road`      | Quilometragem de viagens rodoviárias a trabalho (carro/táxi)  |
| `travel_km_rail`      | Quilometragem de viagens ferroviárias a trabalho              |
| `waste_kg_landfill`   | Resíduos gerados destinados a aterro sanitário                |
| `waste_kg_recycled`   | Resíduos gerados destinados à reciclagem                      |

**Modelo de geração:** cada departamento tem um perfil-base de consumo (ex.:
Produção com alto consumo de energia/combustível, Comercial com alta
quilometragem aérea), uma leve sazonalidade mensal (menos atividade em
dezembro/janeiro) e uma tendência de longo prazo — alguns departamentos
crescendo em consumo (Produção, Logística), outros em trajetória de queda
por ganhos de eficiência já em curso (TI, Comercial). Essa heterogeneidade é
o que torna o ranking e a projeção interessantes de explorar (departamentos
em situações opostas).

### 2.2 `metas_reducao.csv`

Uma linha por departamento com a meta de redução de emissões:

| Coluna                  | Descrição                                                |
|--------------------------|------------------------------------------------------------|
| `department`             | Departamento                                                |
| `baseline_year`          | Ano-base de comparação (2024)                               |
| `target_year`            | Ano-alvo da meta (2026)                                     |
| `target_reduction_pct`   | Redução percentual pretendida sobre o total de emissões do ano-base |

### 2.3 `fatores_emissao.csv`

Uma linha por combinação (ano, região, fonte) — formato longo, pivotado em
`src/emissions.py` na hora do cálculo:

| Coluna                      | Descrição                                                    |
|-------------------------------|-----------------------------------------------------------------|
| `year`                        | Ano de referência do fator                                       |
| `region`                      | Região/filial (`Sul` ou `Sudeste`)                                |
| `source`                      | Fonte de consumo (mesmo nome da coluna em `consumo_departamentos.csv`: `energy_kwh`, `fuel_liters`, `travel_km_air`, `travel_km_road`, `travel_km_rail`, `waste_kg_landfill`, `waste_kg_recycled`) |
| `factor_kg_co2e_per_unit`     | Fator de emissão (kg CO2e por unidade da fonte)                  |

Só o fator de `energy_kwh` varia por região no dataset de exemplo — reflete
a diferença real de intensidade de carbono entre os subsistemas elétricos do
Sul (mais geração térmica) e do Sudeste (mais hidrelétrica) — e por ano
(nível dos reservatórios). As demais fontes (combustível, viagens, resíduos)
usam o mesmo fator em qualquer região. Ver os valores completos em
`scripts/generate_sample_data.py::FACTORS_BY_YEAR_REGION`.

Para regenerar os três datasets:

```bash
python scripts/generate_sample_data.py
```

## 3. Regras de negócio

### 3.1 Fatores de emissão (`data/fatores_emissao.csv`)

Fatores de emissão (kg CO2e por unidade) usados para converter consumo em
emissão, carregados de um CSV configurável em vez de constantes fixas no
código — ver seção 2.3 para o schema. **Valores ilustrativos**, com ordem de
grandeza alinhada a referências públicas (GHG Protocol / EPA / DEFRA / MCTI)
— adequados para fins didáticos deste portfólio, mas não devem ser usados
para um inventário de emissões real sem validar contra a fonte oficial
vigente no ano-base.

| Fonte                          | Fator (Sudeste/2024) | Escopo |
|----------------------------------|-------------------------|--------|
| Combustível (diesel)              | 2,68 kg CO2e/L          | 1      |
| Energia elétrica                  | 0,0817 kg CO2e/kWh (varia por região/ano) | 2 |
| Viagens aéreas                    | 0,180 kg CO2e/km        | 3      |
| Viagens rodoviárias                | 0,192 kg CO2e/km        | 3      |
| Viagens ferroviárias               | 0,041 kg CO2e/km        | 3      |
| Resíduos — aterro                  | 0,467 kg CO2e/kg        | 3      |
| Resíduos — reciclagem              | 0,021 kg CO2e/kg        | 3      |

### 3.2 Cálculo de emissões (`src/emissions.py`)

`compute_emissions(df, factors_df)` pivota `factors_df` (formato longo) para
uma linha por `(year, region)` com uma coluna por fonte, e faz um `merge` com
o consumo usando `date.dt.year` e `region` como chave — cada linha de
consumo é convertida em kg CO2e com o fator do seu próprio ano/região, não
uma constante global. Se alguma combinação (ano, região) do consumo não tiver
fator cadastrado, a função levanta `ValueError` explicitamente (evita
`NaN` silencioso se propagando para os gráficos).

Para a projeção (seção 3.4), o Escopo 3 é subdividido em duas
sub-categorias independentes — **Viagens** e **Resíduos** — em vez de um
único agregado, porque as ações de mitigação atuam sobre fontes específicas
(ex.: home office reduz viagens, mas não afeta resíduos) e aplicar a redução
sobre o Escopo 3 inteiro distorceria o impacto simulado.

`emissions_by_source` agrega o total do período em formato longo
(`scope`, `source`, `kg_co2e`), uma linha por fonte, pronto para o Treemap.
Fontes com soma zero são excluídas para não poluir a visualização.

### 3.3 Ranking de departamentos (`src/ranking.py`)

Ranking por **emissão per capita** (`total_kg / employees` médio no
período), não por emissão total — evita que um departamento maior seja
injustamente comparado a um menor. Ordenado de forma ascendente (menor
per capita = mais sustentável = rank 1).

### 3.4 Projeção de redução (`src/projections.py`)

Modelo estatístico simples e auditável (regressão linear por mínimos
quadrados sobre a série mensal histórica), no lugar de um modelo de ML —
mesma filosofia de outros dashboards deste portfólio: com poucos meses de
histórico, um modelo mais sofisticado teria alta variância e pouca
interpretabilidade para um stakeholder de negócio.

1. Agrega o histórico mensal nas 4 sub-categorias de escopo
   (`monthly_totals`).
2. Para cada sub-categoria, ajusta uma reta (`np.polyfit`, grau 1) e
   extrapola `months_ahead` meses (12 por padrão), com piso em zero
   (`np.clip`) para nunca projetar emissão negativa.
3. Se uma série histórica é constante ou tem menos de 2 pontos, a
   "projeção" é simplesmente o último valor observado repetido (evita erro
   de `polyfit` com dados degenerados).
4. Ações de mitigação selecionadas (`src/config.py::MITIGATION_ACTIONS`)
   reduzem a sub-categoria de escopo correspondente. Quando duas ações
   afetam o mesmo escopo, as reduções se combinam multiplicativamente
   (`1 - (1-r1)×(1-r2)`), não somam — evita que a redução combinada
   ultrapasse 100%.
5. `app.py` chama `project_emissions` duas vezes (sem ações e com as ações
   selecionadas) para desenhar as duas curvas de comparação no gráfico.

### 3.5 Progresso de metas (`src/goals.py`)

Compara o total de emissões do **ano-base** da meta com o total do
**ano mais recente disponível** no histórico, por departamento — usa sempre
o dataset completo (não o filtro de período das outras abas), pois a meta é
referenciada a anos fixos. `progress_pct = achieved_reduction_pct /
target_reduction_pct`: acima de 1 significa meta batida antes do prazo;
negativo significa que as emissões aumentaram em vez de cair (ex.: Produção
e Logística no dataset de exemplo, refletindo a tendência de crescimento
simulada — ver seção 2.1).

### 3.6 Relatório exportável e limpar filtros (`src/report.py`, `app.py`)

O botão **"Baixar relatório (Excel)"** dispara um callback (`export_report`
em `app.py`) que reaplica os filtros atuais (via `State`, sem re-renderizar
o resto da tela) e chama `build_report_workbook`, que monta um workbook com
4 abas — Resumo, Emissões por Fonte, Ranking Departamentos, Metas e
Progresso — devolvido ao navegador via `dcc.send_bytes` (nenhum arquivo
temporário é gravado em disco no servidor). O botão **"Limpar filtros"** é
um callback separado e independente (`reset_filters`), que apenas escreve de
volta os valores padrão nos componentes de filtro — o callback principal
(`update_dashboard`) reage a essa mudança normalmente, como reagiria a uma
interação manual do usuário.

## 4. Como rodar localmente

```bash
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements-dev.txt   # inclui pytest
./.venv/Scripts/python.exe scripts/generate_sample_data.py          # opcional: já vem gerado
./.venv/Scripts/python.exe app.py
```

Acesse `http://127.0.0.1:8050`. Os datasets de exemplo já estão versionados
em `data/` — não é necessário baixar nada para testar.

### Rodar os testes

```bash
./.venv/Scripts/python.exe -m pytest -q
```

## 5. Deploy (demo pública sem instalação)

`app.py` expõe `server` (objeto Flask do Dash), pronto para qualquer host
compatível com WSGI:

- **Render.com** (free tier): `gunicorn app:server`, build command
  `pip install -r requirements.txt`.
- **Hugging Face Spaces** (SDK Docker): um `Dockerfile` simples com
  `CMD ["gunicorn", "app:server", "--bind", "0.0.0.0:7860"]`.
- **Railway / Fly.io**: mesmo padrão `gunicorn app:server`.

Como os datasets são sintéticos e já vêm versionados no repositório, nenhuma
credencial ou variável de ambiente é necessária para o deploy funcionar —
`SUSTENTABILIDADE_DATA_PATH`/`SUSTENTABILIDADE_GOALS_PATH` (ver
`.env.example`) são opcionais, só para apontar para CSVs alternativos.

## 6. Decisões técnicas e trade-offs

- **Dash em vez de Streamlit:** escolha de padrão do portfólio — projetos de
  **dashboard de BI** usam Dash (controle granular de layout/callbacks);
  **páginas/aplicações web completas** usariam Reflex.
- **Escopo 3 subdividido em Viagens/Resíduos na projeção:** um agregado
  único de Escopo 3 impediria simular corretamente o efeito de ações que
  afetam só uma das duas fontes (home office vs. reciclagem) — ver seção
  3.2.
- **Regressão linear em vez de ML para a projeção:** com 24 meses de
  histórico sintético por departamento, um modelo de série temporal mais
  complexo (ARIMA, Prophet) teria custo de manutenção e opacidade
  desnecessários para o objetivo de demonstrar o conceito de forma
  auditável.
- **Metas usam o histórico completo, não o filtro de período:** a aba
  "Metas e Progresso" sempre compara o ano-base com o ano mais recente
  disponível, independentemente do período selecionado nos filtros — que
  servem para explorar o detalhamento das outras abas, não para redefinir
  os anos de referência da meta.
- **Filtros recalculam tudo via um único callback:** evita estado
  inconsistente entre KPIs/gráficos/tabelas (todos derivam do mesmo
  DataFrame filtrado em cada disparo), ao custo de recomputar métricas que
  não mudaram — aceitável no volume de dados deste projeto.
- **Fatores de emissão em CSV configurável (ano × região) em vez de
  constantes no código:** aproxima o dashboard de um caso de uso real com
  múltiplas filiais/subsistemas elétricos, e permite atualizar fatores
  oficiais (ex.: divulgação anual do MCTI) sem alterar `src/`.
- **Exportação em Excel, não PDF:** um workbook com múltiplas abas
  representa melhor dados tabulares estruturados (resumo + 3 tabelas
  detalhadas) do que um PDF, que exigiria uma dependência de layout adicional
  (ex.: `reportlab`/`weasyprint`) para um ganho marginal — um comitê de ESG
  consegue exportar o `.xlsx` para PDF em um clique caso precise de um
  formato de leitura, se necessário.
- **Servidor de download stateless (`dcc.send_bytes`):** o workbook é gerado
  em memória (`io.BytesIO`) e devolvido direto na resposta HTTP, sem gravar
  arquivo temporário no servidor — importante para hospedagem em free tiers
  com sistema de arquivos efêmero (Render, Hugging Face Spaces).
