# Hedge cambial e incerteza

Trabalho de **Derivativos e Riscos** (Ciências Econômicas, UFRGS), professor Fernando A. Boeira Sabino.

Autores: Bernardo Fernandes Chevarria e Sofia Marques Ezechiello.

**O preço do seguro cambial em tempos de incerteza.** Relatório completo, com gráficos e
tabelas: [relatorio/relatorio_hedge.pdf](relatorio/relatorio_hedge.pdf)

## A pergunta

Uma empresa **importadora** compra mercadoria em dólar todo mês e paga 3 meses depois. Para
não correr o risco de o dólar subir, ela trava o câmbio comprando dólar futuro. O hedge
**compensa financeiramente**? E o que acontece quando a **incerteza econômica** está alta?

A ideia não é medir a eficiência do hedge pela redução de volatilidade, e sim o **resultado
em dinheiro**: a empresa pagou menos ou mais do que pagaria sem hedge?

**Resultado do hedge (importador):** H_t = ln(S_t+3 / F_t), em que F_t é o dólar futuro
travado no mês t e S_t+3 é a PTAX do dia em que o contrato liquida. Em reais:
(S_t+3 − F_t) × 50.000. Quando H_t > 0, o hedge compensou.

**Hipótese testada.**

- H0: β1 = 0 (a incerteza no mês da contratação não prevê o resultado do hedge)
- H1: β1 ≠ 0 (a incerteza prevê o resultado do hedge)

controlando pelo diferencial futuro/spot (forward discount), que reflete o diferencial de juros.

## Resultados principais

### Análise descritiva

240 operações, de jul/2006 a jun/2026, com 1 contrato (US$ 50 mil) por mês:

- Na média, **o hedge custou 0,6% por operação** e compensou em só 39% dos meses
  (resultado acumulado de cerca de −R$ 214 mil, em reais nominais, sem deflacionar).
- **Todo o custo veio dos meses de incerteza alta**: −3,0% por operação, contra 0,0% nos
  meses de incerteza normal.
- O resultado se mantém com outros cortes de "incerteza alta":

  | Incerteza alta = | Meses | Incerteza alta | Incerteza normal |
  |---|---|---|---|
  | 25% de meses mais incertos | 60 | −2,8% | +0,1% |
  | 20% de meses mais incertos | 48 | −3,0% | 0,0% |
  | 10% de meses mais incertos | 24 | −4,8% | −0,2% |

- Leitura: **o hedge protege contra a incerteza que ainda não chegou, não contra a que já
  está aí.** Os maiores ganhos vieram de hedges contratados antes dos choques (meados de
  2008, começo de 2020); contratado com a incerteza já alta, o dólar já subiu e o hedge
  trava um câmbio caro.

![Resultado acumulado](figuras/5_resultado_acumulado.png)
![Incerteza alta x normal](figuras/6_alta_vs_normal.png)

### Regressão

Modelo: H_t = β0 + β1·U_t + β2·ln(F_t / S_t) + ε_t (importador), em que U_t é o índice de
incerteza (EPU Brasil), com erro-padrão de Newey-West (L = 3), porque os hedges de meses
vizinhos se sobrepõem.

Modelo principal: **β1 = −0,0122 p.p. por ponto de EPU** (erro-padrão de Newey-West 0,0046;
p = 0,008; n = 240). Um desvio-padrão a mais de incerteza (cerca de 114 pontos de EPU) está
associado a uma queda de cerca de **1,39 p.p.** no resultado do hedge da importadora. O poder
explicativo é baixo (R² ≈ 3,7%). O coeficiente de Fama implícito é b = 0,33 (IC 95%: −1,23 a
1,89), largo demais para concluir algo sobre o forward premium puzzle.

| Especificação | n | Unidade do efeito | Efeito (p.p.) | Erro-padrão | p-valor |
|---|---|---|---|---|---|
| Principal (amostra completa) | 240 | +1 d.p. de EPU | −1,39 | 0,52 | 0,008 |
| EPU padronizada | 240 | +1 d.p. de EPU | −1,39 | 0,52 | 0,008 |
| Sem 2020 | 228 | +1 d.p. de EPU | −1,46 | 0,55 | 0,008 |
| Até dez/2024 | 222 | +1 d.p. de EPU | −1,20 | 0,62 | 0,053 |
| Operações sem sobreposição | 80 | +1 d.p. de EPU | −1,78 | 0,72 | 0,014 |
| ln(EPU) | 240 | +1 d.p. de ln(EPU) | −1,33 | 0,63 | 0,035 |
| Variação mensal do EPU (ΔU) | 239 | +1 d.p. de ΔU | +0,19 | 0,42 | 0,647 |
| Dummy: 25% de meses mais incertos | 240 | alta − normal | −2,77 | 1,12 | 0,013 |
| Dummy: 20% de meses mais incertos | 240 | alta − normal | −2,88 | 1,22 | 0,018 |
| Dummy: 10% de meses mais incertos | 240 | alta − normal | −4,46 | 1,26 | < 0,001 |

O que importa é o **nível** de incerteza na contratação, não a variação do mês (linha ΔU).
É uma associação condicional, não um efeito causal.

### Diagnóstico dos resíduos e robustez

O passo 7 do programa não se limita a rodar a regressão. Ele verifica os pressupostos e
mostra onde o resultado é frágil:

| Pressuposto | Teste | Resultado |
|---|---|---|
| Autocorrelação | Durbin-Watson; Ljung-Box; FAC/FACP | DW = 0,59; Ljung-Box p < 0,001; FAC significativa nos lags 1 e 2 (MA(2)), como esperado para janelas de 3 meses |
| Causa da autocorrelação | Ljung-Box com 1 operação a cada 3 meses (n = 80) | p = 0,47: a autocorrelação vem da sobreposição, e não de dinâmica omitida |
| Heterocedasticidade | Breusch-Pagan; White | p = 0,12 e p = 0,28: não rejeita variância constante |
| Normalidade | Jarque-Bera | p < 0,001 (cauda direita pesada); a inferência usa erro-padrão HAC, que não depende disso |
| Forma funcional | RESET | p = 0,55: não rejeita |
| Observações influentes | Alavancagem, distância de Cook, DFBETAS | Maior Cook = 0,06 (longe de 1): nenhuma observação isolada domina |
| Sensibilidade do HAC | Newey-West com L = 2 a 12 | A rejeição de H0 a 5% se mantém em todos os valores de L |

**Estabilidade por episódio.** O sinal de β1 é negativo em todas as amostras, mas a
significância depende dos episódios de maior incerteza: sem 2015–2016, p = 0,035; sem
2025–2026, p = 0,053; sem os dois juntos, p = 0,32.

**Previsão fora da amostra** (janela expansível, 180 previsões, referência = média
histórica de H): o modelo H ~ U tem R² fora da amostra de 1,7% (Diebold-Mariano, p = 0,50).
A incerteza está associada ao resultado dentro da amostra, mas não melhora a previsão fora
dela de forma detectável.

![FAC e FACP dos resíduos](figuras/7_fac_facp_residuos.png)
![Diagnóstico dos resíduos](figuras/7_diagnosticos_residuos.png)

Todas as tabelas estão em `data/processed/regressao_*.csv`.

## Limitações

- Associação, não causalidade. Os meses de incerteza alta se concentram em poucos episódios
  (2015–2017 e 2025), então o número efetivo de observações independentes é pequeno.
- "Incerteza alta" usa o percentil 80 da amostra inteira, então não é uma regra que a
  empresa conseguiria aplicar em tempo real (não é ex ante).
- As médias descritivas vêm de hedges com janelas que se sobrepõem, o que reduz o número
  efetivo de observações independentes; poucos episódios (2008, 2020) pesam muito.
- O R² é baixo (cerca de 3,7%): o resultado do hedge depende sobretudo do dólar.
- Não entram custos de margem, ajuste diário, corretagem nem custo de oportunidade. Em alguns
  meses o contrato usado tinha poucos contratos em aberto.
- Os valores em R$ são nominais, somados ao longo de 20 anos.
- O EPU Brasil é construído só com notícias da *Folha de S.Paulo* e dá um salto em 2025; por
  isso há uma especificação de robustez só até dez/2024.

## Como rodar

1. Abra a pasta do projeto no VS Code (**Arquivo → Abrir Pasta**).
2. Os dados brutos usados no trabalho já estão em `data/raw/`: a planilha do dólar futuro
   (`dolar_futuro_t4_bdi_a_partir_2006-07.xlsx`, extraída dos Boletins Diários da B3), o EPU
   e a PTAX. Para baixar EPU e PTAX de novo, use `python main.py --atualizar`.
3. No terminal do VS Code (**Ctrl + '**), com Python 3.10 ou mais novo:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate          # Windows  (Mac/Linux: source .venv/bin/activate)
   python -m pip install -r requirements.txt
   python main.py
   ```

   Com Anaconda, dá para pular as duas primeiras linhas: escolha o interpretador do
   Anaconda em **Ctrl+Shift+P → Python: Select Interpreter** e rode as duas últimas.

O `main.py` baixa sozinho o EPU e a PTAX (leva menos de um minuto) e guarda tudo em
`data/raw/`. Opções:

| Comando | O que faz |
|---|---|
| `python main.py` | Roda todos os passos e grava tabelas e figuras |
| `python main.py --atualizar` | Ignora o cache e baixa tudo de novo |
| `python main.py --ate 2024-12` | Regressão só com hedges contratados até dez/2024 |
| `python -m pytest` | Roda os 24 testes automatizados |

No Windows, se o terminal reclamar de caracteres especiais ao salvar a saída em arquivo,
use `$env:PYTHONUTF8=1` antes do comando (PowerShell).

O arquivo `notebook_resultados.py` (células `# %%`) reproduz os resultados descritivos a
partir de `data/processed/base_hedge.csv`.

## O que o programa faz

| Passo | O quê | Arquivo |
|---|---|---|
| 1 | Série de incerteza: **EPU Brasil** (Baker, Bloom e Davis) | `epu.py` |
| 2 | Dólar futuro: ajuste de fim de mês do contrato que liquida em t + 3 (planilha) | `cambio.py` |
| 3 | PTAX: a do dia exato em que cada contrato liquida | `cambio.py` |
| 4 | Base casada: futuro travado em t × PTAX que de fato ocorreu em t + 3 | `base_hedge.py` |
| 5 | Resultado do hedge, em % e em R$ | `base_hedge.py` |
| 6 | Análise descritiva: incerteza alta × normal, por ano e nas crises | `analise.py` |
| 7 | Regressão, diagnóstico de resíduos, robustez e previsão fora da amostra | `regressao.py` |

Os gráficos são gerados por `graficos.py`, e os parâmetros (horizonte, defasagens do
Newey-West, percentis, crises, cores) ficam em `config.py`.

## Estrutura do repositório

```text
.
├── main.py                  # executa os 7 passos
├── notebook_resultados.py   # resultados descritivos em células
├── requirements.txt
├── data/
│   ├── raw/                 # dados brutos (planilha do dólar futuro, EPU, PTAX)
│   └── processed/           # base_hedge.csv e tabelas de resultados (regressao_*.csv)
├── figuras/                 # gráficos do relatório
├── relatorio/               # relatório em PDF
├── src/incerteza/           # código: epu, cambio, base_hedge, analise, regressao, graficos, config
└── tests/                   # 24 testes (pytest)
```

## Referências

- Baker, S., Bloom, N. e Davis, S. (2016). Measuring Economic Policy Uncertainty.
  *Quarterly Journal of Economics*, 131(4), 1593–1636.
- Fama, E. (1984). Forward and spot exchange rates. *Journal of Monetary Economics*, 14(3), 319–338.
- Hansen, L. e Hodrick, R. (1980). Forward exchange rates as optimal predictors of future
  spot rates. *Journal of Political Economy*, 88(5), 829–853.
- Newey, W. e West, K. (1987). A simple, positive semi-definite, heteroskedasticity and
  autocorrelation consistent covariance matrix. *Econometrica*, 55(3), 703–708.
- Diebold, F. e Mariano, R. (1995). Comparing predictive accuracy. *Journal of Business &
  Economic Statistics*, 13(3), 253–263.
- Bloom, N. (2009). The impact of uncertainty shocks. *Econometrica*, 77(3), 623–685.

A lista completa de referências está no relatório.