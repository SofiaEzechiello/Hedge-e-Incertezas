
# Hedge cambial e incerteza

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)

**O preço do seguro cambial em tempos de incerteza**

Trabalho de Derivativos e Riscos (UFRGS, Ciências Econômicas)  
Bernardo Fernandes Chevarria e Sofia Marques Ezechiello  
Professor: Fernando A. Boeira Sabino

---

## A pergunta

Uma empresa **importadora** compra mercadorias em dólar todo mês e paga três meses depois. Para se proteger contra o risco de valorização do dólar, ela trava o câmbio comprando **dólar futuro**.

1. O hedge **compensa financeiramente**? Ou seja, a empresa pagou menos ou mais do que pagaria sem hedge?
2. O resultado do hedge está **associado ao nível de incerteza** econômica no mês da contratação?

O objetivo não é medir a eficiência do hedge pela redução da volatilidade do fluxo de caixa, mas avaliar seu **resultado financeiro**.

**Hipótese testada.** H0: β1 = 0 (a incerteza do mês da contratação não está associada ao resultado do hedge) contra H1: β1 ≠ 0, controlando pelo diferencial futuro/spot (*forward discount*).

**Relatório completo, com gráficos e diagnóstico dos resíduos:**

[relatorio/relatorio_hedge.pdf](relatorio/relatorio_hedge.pdf)

---

## A estratégia simulada

- Todo mês *t*, de **jul/2006 a jun/2026**, a empresa assume uma obrigação de US$ 50 mil, equivalente a um contrato cheio de dólar futuro (DOL) da B3, para pagar ao final de *t+3*.
- O futuro trava o preço **F_t**. Sem hedge, a empresa pagaria **S_t+3**, correspondente à PTAX de referência do último dia útil de *t+3*. O contrato utilizado vence no primeiro dia útil de *t+4*.
- **Resultado do hedge da importadora:** H_t = ln(S_t+3 / F_t), ou, em reais, (S_t+3 − F_t) × 50.000. Valores positivos indicam que o hedge compensou.
- Para o exportador, que está do outro lado da operação, o resultado é simétrico: −H_t.
- A base contém 243 operações, das quais **240 possuem resultado conhecido** na data de corte dos dados. As três restantes ficam fora da análise.

**Medida de incerteza.** O índice **EPU Brasil** (*Economic Policy Uncertainty*, de Baker, Bloom e Davis), construído a partir da cobertura jornalística da Folha de S.Paulo. Quanto maior o índice, maior a incerteza de política econômica captada pela imprensa.

---

## Resultados principais

### 1. O hedge custou pouco na média, com custo concentrado nos meses de incerteza alta

- Na média, **o hedge custou 0,6% por operação** (média dos resultados em log) e compensou em **39% dos meses**. O resultado acumulado foi de aproximadamente **−R$ 214 mil** em 20 anos (reais nominais, sem deflacionar), equivalente a cerca de −R$ 890 por contrato.
- **O custo concentrou-se nos meses de incerteza alta**: −3,0% por operação, contra aproximadamente 0,0% nos meses de incerteza normal.

| Incerteza alta = | Meses | Resultado médio (alta) | Resultado médio (normal) |
|---|---|---|---|
| 25% de meses mais incertos | 60 | −2,8% | +0,1% |
| 20% de meses mais incertos (adotado) | 48 | −3,0% | 0,0% |
| 10% de meses mais incertos | 24 | −4,8% | −0,2% |

- **Leitura:** os maiores ganhos ocorreram em hedges contratados antes de grandes choques cambiais, como em meados de 2008 e no início de 2020. Em períodos de incerteza elevada, o hedge pode ser contratado com o dólar já valorizado, apresentando resultado financeiro negativo caso a moeda recue posteriormente.

![Dólar e incerteza](figuras/1_dolar_vs_incerteza.png)
![Resultado acumulado](figuras/5_resultado_acumulado.png)
![Incerteza alta x normal](figuras/6_alta_vs_normal.png)

> **Nota sobre os percentuais.** Os −0,6% correspondem à média dos resultados em log, com peso igual para cada operação. Dividindo o resultado total em reais pelo custo sem hedge, obtém-se −0,51%, pois operações de valor maior possuem maior peso.

### 2. Regressão

**Modelo (importadora):**

```
H_t = β0 + β1·U_t + β2·ln(F_t / S_t) + ε_t
```

- `U_t`: EPU do mês da contratação (centrado na média da amostra).
- `ln(F_t / S_t)`: *forward discount*, medida do diferencial de juros (controle de Fama).
- **Erro-padrão de Newey-West (L = 3).** Como cada operação possui horizonte de três meses, operações consecutivas compartilham dois meses de variação cambial. Essa sobreposição pode gerar autocorrelação dos resíduos com padrão semelhante ao de uma média móvel de ordem 2, tornando inadequados os erros-padrão convencionais do MQO.

**Resultado do modelo principal:**

- β1 = **−0,0122 p.p.** por ponto de EPU (erro-padrão de Newey-West de 0,0046; **p = 0,008**; n = 240).
- Um desvio-padrão a mais de incerteza (cerca de 114 pontos de EPU) está associado a uma queda de **aproximadamente 1,39 p.p.** no resultado do hedge da importadora.
- O poder explicativo é **baixo** (R² ≈ 3,7%): o resultado do hedge depende sobretudo da trajetória do dólar.
- O coeficiente de Fama implícito é b = 0,33 (IC 95%: −1,23 a 1,89), com intervalo de confiança amplo demais para concluir sobre o *forward premium puzzle*.

| Especificação | n | Unidade do efeito | Efeito (p.p.) | Erro-padrão | p-valor |
|---|---|---|---|---|---|
| **Principal (amostra completa)** | 240 | +1 d.p. de EPU | −1,39 | 0,52 | 0,008 |
| Sem 2020 | 228 | +1 d.p. de EPU | −1,46 | 0,55 | 0,008 |
| EPU defasado em 1 mês (t−1) | 239 | +1 d.p. de EPU | −1,56 | 0,56 | 0,006 |
| Até dez/2024 | 222 | +1 d.p. de EPU | −1,20 | 0,62 | 0,053 |
| Operações sem sobreposição | 80 | +1 d.p. de EPU | −1,78 | 0,72 | 0,014 |
| ln(EPU) | 240 | +1 d.p. de ln(EPU) | −1,33 | 0,63 | 0,035 |
| Variação mensal ΔU | 239 | +1 d.p. de ΔU | +0,19 | 0,42 | 0,647 |
| Dummy: 25% de meses mais incertos | 240 | alta − normal | −2,77 | 1,12 | 0,013 |
| Dummy: 20% de meses mais incertos | 240 | alta − normal | −2,88 | 1,22 | 0,018 |
| Dummy: 10% de meses mais incertos | 240 | alta − normal | −4,46 | 1,26 | < 0,001 |

Os resultados indicam uma associação com o **nível da incerteza**, enquanto a regressão com sua variação mensal (ΔU) não apresenta significância estatística (p = 0,65).

O EPU de *t* é divulgado depois do fechamento do mês. A especificação com o EPU defasado em um mês apresenta resultado semelhante ao modelo principal.

### 3. Diagnóstico dos resíduos

| Pressuposto | Teste | Resultado |
|---|---|---|
| Autocorrelação | Durbin-Watson | 0,59 (longe de 2) |
| | Ljung-Box (6 defasagens) | 166,6; p < 0,001 |
| | Ljung-Box, operações sem sobreposição (n = 80) | 5,60; p = 0,470 |
| Heterocedasticidade | White | 6,24; p = 0,283 |

- Os resíduos apresentam autocorrelação forte, com padrão compatível com uma **média móvel de ordem 2** (FAC de 0,70 e 0,43 nas defasagens 1 e 2). Essa evidência é consistente com a sobreposição das janelas de três meses.
- Com uma operação a cada três meses (n = 80), o teste de Ljung-Box deixa de rejeitar a hipótese de ausência de autocorrelação, enquanto β1 permanece negativo e estatisticamente significativo. Por isso, mantém-se o modelo estático com erro-padrão HAC.
- O teste de White não rejeita a hipótese de variância constante dos resíduos.
- A conclusão é robusta às diferentes escolhas de defasagem do estimador de Newey-West, mantendo-se a significância estatística a 5%.

![FAC e FACP dos resíduos](figuras/7_fac_facp_residuos.png)

### 4. O efeito depende de poucos episódios

| Amostra | n | p-valor de β1 |
|---|---|---|
| Principal | 240 | 0,008 |
| Sem a crise de 2008 | 233 | 0,007 |
| Sem 2015–2016 | 216 | 0,035 |
| Sem 2025–2026 | 222 | 0,053 |
| **Sem 2015–2016 e sem 2025–2026** | 198 | **0,321** |
| Primeira metade (2006–2016) | 120 | 0,058 |
| Segunda metade (2016–2026) | 120 | 0,007 |

O sinal é negativo em todas as amostras, mas a significância depende dos episódios de maior incerteza. Retirando 2015–2016 e 2025–2026 simultaneamente, a relação deixa de ser estatisticamente significativa.

---

## Limitações

- **Associação, não causalidade.** Não há choque de incerteza exógeno identificado. A incerteza e o câmbio apresentam associação contemporânea (regressão de Δ câmbio em Δ EPU: p = 0,025). O trabalho **não testa se o EPU permite prever o resultado do hedge**.
- **Disponibilidade do EPU.** O EPU do mês *t* não está disponível no dia da contratação. A relação estimada não constitui uma regra operacional. A classificação de incerteza alta utiliza o percentil 80 da amostra completa.
- **Poucas observações independentes.** As janelas de três meses se sobrepõem, e os meses de maior incerteza concentram-se em poucos episódios.
- **Poder explicativo baixo.** O R² é de aproximadamente 3,7%, indicando que o resultado do hedge depende sobretudo da trajetória cambial.
- **Prêmio de risco não observado.** Sua interpretação depende da hipótese de expectativas racionais, pois o resultado observado combina o prêmio de risco e o erro de previsão.
- **Simplificações operacionais.** Um contrato por mês, sem corretagem, margem ou custos de financiamento dos ajustes diários. O pagamento da importação e a PTAX de referência são considerados na mesma data (último dia útil de *t+3*), embora a liquidação financeira do contrato ocorra no primeiro dia útil de *t+4*. Em alguns meses, o vencimento utilizado apresentava poucos contratos em aberto. Os valores em reais são nominais.
- **Medida de incerteza.** O EPU Brasil utiliza um único jornal, capta pouco a crise de 2008 e apresenta um salto em 2025, motivo pelo qual também foi estimada uma especificação com dados até dezembro de 2024.

---

## Como rodar

É necessário ter **Python 3.10 ou mais novo**.

```bash
# 1. Crie e ative um ambiente virtual
python -m venv .venv
.venv\Scripts\activate            # Windows (Mac/Linux: source .venv/bin/activate)

# 2. Instale as dependências
python -m pip install -r requirements.txt

# 3. Execute o projeto
python main.py
```

Com Anaconda, é possível utilizar o interpretador correspondente em **Ctrl+Shift+P → Python: Select Interpreter** e executar os comandos de instalação das dependências e execução do projeto.

| Comando | O que faz |
|---|---|
| `python main.py` | Executa todas as etapas utilizando os dados de `data/raw/` |
| `python main.py --atualizar` | Baixa novamente o EPU e a PTAX |
| `python main.py --ate 2024-12` | Regressão apenas com hedges contratados até dez/2024 |
| `python -m pytest` | Executa os **23 testes** automatizados |

- Os dados brutos utilizados no trabalho estão em `data/raw/`: a planilha do dólar futuro (`dolar_futuro_t4_bdi_a_partir_2006-07.xlsx`, extraída dos Boletins Diários da B3), o EPU Brasil e a PTAX (Banco Central).
- O `main.py` grava as tabelas em `data/processed/` e os gráficos em `figuras/`.
- No Windows, para salvar a saída do terminal em um arquivo, execute previamente `$env:PYTHONUTF8=1` (PowerShell), para a correta exibição dos símbolos (β, Δ).
- O arquivo `notebook_resultados.py` (células `# %%`) reproduz os resultados descritivos a partir de `data/processed/base_hedge.csv`.

---

## O que o programa faz

| Passo | O quê | Arquivo |
|---|---|---|
| 1 | Série de incerteza: **EPU Brasil** (Baker, Bloom e Davis) | `epu.py` |
| 2 | Dólar futuro: preço de ajuste no fechamento do mês *t*, do contrato que vence em *t+4*, com PTAX de referência do último dia útil de *t+3* | `cambio.py` |
| 3 | PTAX de fechamento do mês de contratação e PTAX de referência do contrato | `cambio.py` |
| 4 | Base casada: futuro travado em *t* × PTAX realizada em *t+3* | `base_hedge.py` |
| 5 | Resultado do hedge, em percentual e em reais | `base_hedge.py` |
| 6 | Análise descritiva: incerteza alta × normal, por ano e nas crises | `analise.py` |
| 7 | Regressão com ADF, Newey-West, diagnóstico dos resíduos e estabilidade | `regressao.py` |

### Tabelas geradas (`data/processed/`)

| Arquivo | Conteúdo |
|---|---|
| `base_hedge.csv` | Base completa, uma linha por mês |
| `cenarios.csv`, `por_ano.csv`, `por_crise.csv` | Análise descritiva |
| `regressao_especificacoes.csv` | Modelo principal e especificações de robustez |
| `regressao_adf.csv` | Teste de raiz unitária (ADF) |
| `regressao_cambio_incerteza.csv` | Câmbio e incerteza no mesmo mês |
| `regressao_residuos_fac.csv` | FAC e FACP dos resíduos |
| `regressao_testes_pressupostos.csv` | Durbin-Watson, Ljung-Box e White |
| `regressao_lags_hac.csv` | Sensibilidade do erro-padrão às defasagens de Newey-West |
| `regressao_estabilidade.csv` | β1 retirando episódios e com operações sem sobreposição |

---

## Estrutura do repositório

```
hedge-incerteza/
├── main.py                      # executa os 7 passos
├── notebook_resultados.py       # resultados descritivos em células
├── requirements.txt
├── data/
│   ├── raw/                     # dados brutos (EPU, PTAX, dólar futuro)
│   └── processed/               # tabelas geradas
├── figuras/                     # gráficos gerados
├── relatorio/
│   └── relatorio_hedge.pdf      # relatório completo
├── src/incerteza/
│   ├── config.py                # parâmetros (horizonte, percentil, defasagens, crises)
│   ├── epu.py                   # leitura do EPU Brasil
│   ├── cambio.py                # dólar futuro e PTAX
│   ├── base_hedge.py            # base casada e resultado do hedge
│   ├── analise.py               # cenários, crises e anos
│   ├── regressao.py             # ADF, MQO com Newey-West, diagnósticos
│   └── graficos.py              # figuras
└── tests/                       # 23 testes (pytest)
```

---

## Referências

- Baker, S. R., Bloom, N. e Davis, S. J. (2016). Measuring economic policy uncertainty. *Quarterly Journal of Economics*, 131(4), 1593–1636. Dados: <https://www.policyuncertainty.com>.
- Bloom, N. (2009). The impact of uncertainty shocks. *Econometrica*, 77(3), 623–685.
- Dickey, D. A. e Fuller, W. A. (1979). Distribution of the estimators for autoregressive time series with a unit root. *Journal of the American Statistical Association*, 74(366), 427–431.
- Durbin, J. e Watson, G. S. (1950). Testing for serial correlation in least squares regression: I. *Biometrika*, 37(3–4), 409–428.
- Engel, C. (1996). The forward discount anomaly and the risk premium: a survey of recent evidence. *Journal of Empirical Finance*, 3(2), 123–192.
- Fama, E. F. (1984). Forward and spot exchange rates. *Journal of Monetary Economics*, 14(3), 319–338.
- Hansen, L. P. e Hodrick, R. J. (1980). Forward exchange rates as optimal predictors of future spot rates: an econometric analysis. *Journal of Political Economy*, 88(5), 829–853.
- Ljung, G. M. e Box, G. E. P. (1978). On a measure of lack of fit in time series models. *Biometrika*, 65(2), 297–303.
- Newey, W. K. e West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. *Econometrica*, 55(3), 703–708.
- Schwarz, G. (1978). Estimating the dimension of a model. *Annals of Statistics*, 6(2), 461–464.
- White, H. (1980). A heteroskedasticity-consistent covariance matrix estimator and a direct test for heteroskedasticity. *Econometrica*, 48(4), 817–838.
