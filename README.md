# 🌍 Pegada de Carbono — Dashboard de Sustentabilidade Corporativa

**Dashboard de Business Intelligence para gestão de emissões de GEE**, construído com Python, Pandas, Plotly e Dash. Transforma o consumo de energia, combustível, viagens e resíduos de cada departamento em um inventário de emissões acionável — quanto cada área emite (Escopo 1, 2 e 3), quem está mais perto da meta, e o que aconteceria se a empresa investisse em ações de mitigação específicas.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Dash](https://img.shields.io/badge/Dash-2.x-008DE4?logo=plotly&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-5.x-3F4F75?logo=plotly&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-2.x-150458?logo=pandas&logoColor=white)
![Tests](https://img.shields.io/badge/tests-33%20passing-0A9EDC?logo=pytest&logoColor=white)

---

## 💡 Por que este projeto importa

Metas de sustentabilidade sem visibilidade de dados viram só uma frase no
relatório anual. Este dashboard responde, em segundos, as perguntas que um
comitê de ESG faz de verdade:

- **Quanto a empresa emite, por escopo (1, 2 e 3), e de onde vem essa
  emissão?** — combustível de frota, energia elétrica, viagens ou resíduos?
- **Qual departamento é o mais sustentável — e qual precisa de atenção
  imediata?** — ranking por emissão per capita, não emissão bruta.
- **Se investirmos em painéis solares, eletrificação de frota ou home
  office, quanto isso reduz a projeção de emissões dos próximos 12 meses?**
- **Cada departamento está no caminho de bater sua meta de redução, ou
  indo na direção contrária?**

## 🖥️ Demonstração

O repositório já vem com **datasets de exemplo prontos** em
[`data/consumo_departamentos.csv`](data/consumo_departamentos.csv) e
[`data/metas_reducao.csv`](data/metas_reducao.csv) (dados 100% sintéticos,
gerados por script) — não é necessário baixar nada, cadastrar API key ou
preparar dados para ver o dashboard funcionando.

```bash
git clone <url-do-repositorio>
cd Dashboard_Sustentabilidade
python -m venv .venv
.venv\Scripts\activate          # Windows (use `source .venv/bin/activate` no Linux/Mac)
pip install -r requirements.txt
python app.py
```

Acesse **http://127.0.0.1:8050** — o dashboard já abre carregado com as
emissões por escopo, o ranking de departamentos, a projeção de redução e o
progresso das metas calculados sobre os dados de exemplo. Use os filtros de
período e departamento no topo da página para explorar os dados de forma
interativa.

> Quer publicar uma versão pública (URL compartilhável, sem precisar rodar
> nada localmente)? Veja a seção [Deploy](#️-deploy-demo-pública-gratuita)
> abaixo.

## ✨ Funcionalidades

| Funcionalidade | Descrição |
|---|---|
| 🌳 **Treemap de emissões por fonte** | Visualização hierárquica (escopo → fonte) das emissões — o maior contribuinte salta aos olhos imediatamente |
| 📊 **Cálculo de emissões — Escopo 1, 2 e 3** | Combustível de frota (direto), energia elétrica (indireto de energia) e viagens/resíduos (demais indiretos), com fatores de emissão documentados |
| 🏆 **Ranking de departamentos mais sustentáveis** | Emissão per capita (não bruta) para comparar áreas de tamanhos diferentes de forma justa |
| 🔮 **Projeção de redução com ações de mitigação** | Simule o impacto de painéis solares, eletrificação de frota, home office e reciclagem na trajetória de emissões dos próximos 12 meses |
| 🎯 **Metas e progresso** | Progresso de cada departamento rumo à sua meta de redução, recalculado a cada consulta a partir dos dados mais recentes |
| 🌎 **Fatores de emissão por região e ano** | Eletricidade convertida em CO2e usando o fator do subsistema elétrico (Sul/Sudeste) e do ano de cada registro, não uma constante única — mais próximo de um cenário real com múltiplas filiais |
| 📥 **Exportação de relatório em Excel** | Baixa um workbook (.xlsx) com resumo, emissões por fonte, ranking e metas, já filtrado pela seleção atual da tela |
| 🎛️ **Filtros dinâmicos + limpar filtros** | Período e departamento — todos os gráficos, KPIs e tabelas recalculam instantaneamente, com um botão para voltar à visão completa |
| ✅ **Testado** | 33 testes automatizados (pytest) cobrindo cálculo de emissões, ranking, projeção, metas e geração do relatório, incluindo casos-limite |

## 🛠️ Tecnologias utilizadas

- **[Dash](https://dash.plotly.com/)** — framework Python para dashboards web reativos, com callbacks server-side
- **[Dash Bootstrap Components](https://dash-bootstrap-components.opensource.faculty.ai/)** — layout responsivo (grid, cards, tabs, barras de progresso)
- **[Plotly](https://plotly.com/python/)** — visualizações interativas, incluindo o Treemap de emissões
- **[Pandas](https://pandas.pydata.org/) / [NumPy](https://numpy.org/)** — processamento de dados, agregações, regressão linear da projeção e geração dos datasets sintéticos
- **[openpyxl](https://openpyxl.readthedocs.io/)** — geração do relatório Excel exportável (via `pandas.ExcelWriter`)
- **[pytest](https://pytest.org/)** — suíte de testes automatizados
- **Flask** (via Dash) — servidor WSGI, pronto para deploy com Gunicorn

> Este projeto é um **dashboard de BI**, por isso usa **Dash** — a biblioteca
> Python [Reflex](https://reflex.dev/) fica reservada, no restante deste
> portfólio, para projetos que sejam páginas/aplicações web completas.

## 📂 Estrutura do projeto

```
Dashboard_Sustentabilidade/
├── app.py                          # App Dash: layout, filtros e callback principal
├── src/
│   ├── config.py                    # Fatores de emissão, ações de mitigação, cores
│   ├── data_loader.py               # Carregamento/validação dos datasets
│   ├── emissions.py                 # Cálculo de emissões (Escopo 1/2/3)
│   ├── ranking.py                   # Ranking de sustentabilidade por departamento
│   ├── projections.py               # Projeção de redução com ações de mitigação
│   ├── goals.py                     # Progresso de metas de redução
│   └── report.py                    # Geração do relatório Excel exportável
├── scripts/generate_sample_data.py  # Gerador dos datasets sintéticos
├── data/                            # Datasets de exemplo (prontos para uso)
├── tests/                           # 33 testes automatizados (pytest)
├── docs/DOCUMENTACAO_TECNICA.md     # Documentação técnica detalhada (arquitetura, fórmulas, decisões)
├── assets/style.css                 # Estilo visual do dashboard
└── requirements.txt / requirements-dev.txt
```

## 🚀 Como executar

### 1. Clonar e instalar dependências

```bash
git clone <url-do-repositorio>
cd Dashboard_Sustentabilidade
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

### 2. Rodar o dashboard

```bash
python app.py
```

O app sobe em `http://127.0.0.1:8050`, já carregado com os dados de exemplo.

### 3. (Opcional) Regenerar os datasets de exemplo

```bash
python scripts/generate_sample_data.py
```

### 4. (Opcional) Usar seus próprios dados

Aponte as variáveis de ambiente `SUSTENTABILIDADE_DATA_PATH`,
`SUSTENTABILIDADE_GOALS_PATH` e `SUSTENTABILIDADE_FACTORS_PATH` para CSVs com
o mesmo schema dos arquivos em `data/` (veja `.env.example` e a
[documentação técnica](docs/DOCUMENTACAO_TECNICA.md#2-datasets-sintéticos)
para a lista completa de colunas obrigatórias) — inclusive para usar fatores
de emissão oficiais de outra região/ano sem alterar código.

### 5. (Opcional) Rodar os testes

```bash
pip install -r requirements-dev.txt
pytest -q
```

## ☁️ Deploy (demo pública gratuita)

`app.py` expõe `server` (o objeto Flask por trás do Dash), pronto para
qualquer host compatível com WSGI — por exemplo, [Render.com](https://render.com/)
(free tier):

1. Suba o repositório para o GitHub.
2. Crie um **Web Service** no Render apontando para o repositório.
3. Build command: `pip install -r requirements.txt` · Start command:
   `gunicorn app:server`.
4. Pronto — o app fica público, funcionando com os dados de exemplo, sem
   precisar de nenhuma credencial (mais detalhes e alternativas de host em
   [docs/DOCUMENTACAO_TECNICA.md](docs/DOCUMENTACAO_TECNICA.md#5-deploy-demo-pública-sem-instalação)).

## 📌 Sobre os dados

Os datasets incluídos (`data/consumo_departamentos.csv`,
`data/metas_reducao.csv` e `data/fatores_emissao.csv`) são **100%
sintéticos**, gerados por
[`scripts/generate_sample_data.py`](scripts/generate_sample_data.py)
especificamente para este projeto — não contêm nenhum dado real de empresa.
Simulam 24 meses de consumo (energia, combustível, viagens e resíduos) de 6
departamentos fictícios em 2 regiões (Sul e Sudeste), com perfis e
tendências distintas entre eles, o suficiente para popular todas as
visualizações do dashboard sem exigir download, login ou licença de
terceiros.

Os **fatores de emissão** usados para converter consumo em CO2e variam por
ano e região (`data/fatores_emissao.csv`) e são ilustrativos (ordem de
grandeza alinhada a referências públicas como GHG Protocol/EPA/DEFRA/MCTI) —
adequados para fins demonstrativos deste portfólio, mas não substituem um
inventário de emissões oficial.

## 🤝 Contribuição

Sugestões, correções e melhorias são bem-vindas:

1. Faça um fork do repositório.
2. Crie uma branch descritiva (`git checkout -b feature/nova-analise`).
3. Rode a suíte de testes antes de abrir o PR (`pytest -q`).
4. Descreva no Pull Request o que foi alterado e por quê.

Ideias de extensão já mapeadas: exportação também em PDF (hoje só Excel),
comparação lado a lado de múltiplos cenários de mitigação, e upload de um
CSV de fatores de emissão oficiais mais recente pela própria interface.

## 📬 Contato

**Leandro Miozzo Bonato** — Desenvolvedor sênior especializado em bancos de
dados e sistemas empresariais, em transição para Engenharia/Ciência de
Dados (pós-graduação em andamento na PUC-Rio).

- 💼 LinkedIn: [linkedin.com/in/leandro-miozzo-bonato](https://www.linkedin.com/in/leandro-miozzo-bonato)
- 🐙 GitHub: [github.com/leandrobonato](https://github.com/leandrobonato)
- ✉️ E-mail: [bonato16@gmail.com](mailto:bonato16@gmail.com)

---

Desenvolvido como parte de um portfólio de projetos de BI e Dashboards em Python.
