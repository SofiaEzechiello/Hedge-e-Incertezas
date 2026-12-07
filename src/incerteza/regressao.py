"""
Passo 7: regressão econométrica do resultado do hedge na incerteza.

Segue o documento "Criando o modelo". Para a empresa IMPORTADORA:

    H_t = ln(S_t+3 / F_t) = β0 + β1·U_t + β2·ln(F_t / S_t) + ε_t

    H_t            resultado do hedge do importador (> 0: o hedge economizou dinheiro)
    U_t            incerteza (EPU) do mês de contratação t
    ln(F_t / S_t)  forward discount (diferencial de juros), controle de Fama

Por que o controle: H = (s_t+3 - s_t) - (f_t - s_t). Se a regressão de Fama
s_t+3 - s_t = a + b·(f_t - s_t) + e tem b < 1 (forward premium puzzle), então
H = a + (b - 1)·(f_t - s_t) + e, ou seja, β2 = b - 1. Sob "o futuro é um
previsor não viesado do spot" (b = 1), β2 = 0.

Cuidados de estimação (um por função):

    1. Estacionariedade (ADF com BIC)                       -> testes_estacionariedade
       A incerteza com raiz unitária entra diferenciada. O fd fica sempre em nível.
    2. Exogeneidade: câmbio e incerteza se movem juntos no mesmo mês, então a
       incerteza não é estritamente exógena e o resultado é lido como associação.
                                                         -> regressao_cambio_incerteza
    3. Resíduos são MA(h-1) por causa da janela de 3 meses (FAC/FACP)
                                                         -> diagnostico_residuos
       Por isso o erro-padrão é Newey-West (HAC) com L >= h  -> sensibilidade_lags
       h = 3 meses: a sobreposição entre cohorts vizinhos é de h-1 = 2 meses, então
       L = 3 já cobre a dependência teórica (e sobra um lag de folga).

Teste principal: H0: β1 = 0 contra H1: β1 != 0 (bicaudal), p-valor pela normal
com erro-padrão HAC.

Variantes (robustez): EPU padronizado, dummy de incerteza alta (percentis 75/80/90),
amostra até dez/2024 (salto do EPU em 2025), sem 2020, cohorts sem sobreposição,
variação mensal da incerteza, ln(EPU) e EPU defasado em um mês.
"""

import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.diagnostic import acorr_ljungbox, het_white
from statsmodels.stats.stattools import durbin_watson
from statsmodels.tsa.stattools import acf, adfuller, pacf

from . import analise, config, graficos

# A série do EPU dá um salto em 2025; a amostra de robustez para em dez/2024
# (mês de contratação do hedge).
ULTIMO_MES_ROBUSTEZ = "2024-12"
# Tamanhos de Newey-West testados na tabela de sensibilidade
LAGS_SENSIBILIDADE = (2, 3, 4, 6, 9, 12)

NOMES = {
    "H": "H = ln(S_t+3 / F_t)",
    "U": "Incerteza U_t (EPU)",
    "fd": "ln(F_t / S_t)",
}


# ---------------------------------------------------------------------------
# Dados
# ---------------------------------------------------------------------------
def _percentis_dummy():
    principal = config.PERCENTIL_INCERTEZA_ALTA
    return sorted({0.75, principal, 0.90})


def preparar(base, ate=None, diferenciar=()):
    """
    Monta o quadro da regressão: uma linha por cohort que já venceu.

        H   ln(S_t+3 / F_t)  (importador, como no documento)
        U   incerteza em t
        fd  ln(F_t / S_t)
        D75, D80, D90  dummies de incerteza alta (U acima do percentil da AMOSTRA)

    ate:        último mês de contratação incluído, ex.: "2024-12".
    diferenciar: nomes entre "U" e "fd" que entram em primeira diferença
                 (calculada em meses consecutivos; a dummy usa sempre o nível de U).
    """
    d = analise.amostra_completa(base).dropna(subset=["ptax", "futuro", "ptax_liquidacao"])
    if ate is not None:
        d = d[d.index <= pd.Period(ate, "M")]
    q = pd.DataFrame({
        "H": d["H_importador"].astype(float),
        "U": d["incerteza"].astype(float),
        "fd": np.log(d["futuro"].astype(float) / d["ptax"].astype(float)),
    })
    for p in _percentis_dummy():
        q[f"D{round(100 * p)}"] = (q["U"] > q["U"].quantile(p)).astype(float)

    for v in diferenciar:
        meses = pd.period_range(q.index.min(), q.index.max(), freq="M")
        q[v] = q[v].reindex(meses).diff().reindex(q.index)
    return q.dropna()


# ---------------------------------------------------------------------------
# 1. Estacionariedade
# ---------------------------------------------------------------------------
def testes_estacionariedade(d, variaveis=("H", "U", "fd"), nivel=0.05):
    """
    ADF (H0: raiz unitária) com constante e lags escolhidos por BIC.
    A decisão usa o ADF: p >= nivel -> "raiz unitária" (diferenciar).
    """
    linhas = []
    for v in variaveis:
        x = d[v].dropna().astype(float)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # o adfuller avisa sobre mudança futura do retorno
            est, p, lags, n, *_ = adfuller(x, regression="c", autolag="BIC")
        linhas.append({
            "variavel": v, "descricao": NOMES.get(v, v), "n": int(n),
            "adf_estatistica": est, "adf_p": p, "adf_lags": int(lags),
            "decisao": ("estacionária" if p < nivel else
                        "persistente (mantida em nível)" if v == "fd" else "raiz unitária"),
        })
    return pd.DataFrame(linhas).set_index("variavel")


# ---------------------------------------------------------------------------
# Estimação
# ---------------------------------------------------------------------------
def _ajustar(y, X, lags):
    """MQO + a versão com erro-padrão robusto (Newey-West; HC1 se lags = 0)."""
    X = sm.add_constant(X.astype(float), has_constant="add")
    y = y.astype(float)
    mqo = sm.OLS(y, X).fit()
    if lags > 0:
        robusto = sm.OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    else:
        robusto = sm.OLS(y, X).fit(cov_type="HC1")
    return mqo, robusto


def _linha(nome, d, u, controle=True, lags=config.LAGS_NEWEY_WEST, transformacao="níveis"):
    """
    Uma especificação. u: "U" (índice centrado na média da amostra), "z" (padronizado)
    ou o nome de uma dummy ("D80"...). Devolve (linha da tabela, resultado robusto).
    """
    d = d.copy()
    if u == "U":
        d["x"] = d["U"] - d["U"].mean()  # α passa a ser o H esperado com U na média da amostra
    elif u == "z":
        d["x"] = (d["U"] - d["U"].mean()) / d["U"].std(ddof=1)
    else:
        d["x"] = d[u]
    X = d[["x", "fd"]] if controle else d[["x"]]
    mqo, rob = _ajustar(d["H"], X, lags)
    linha = {
        "especificacao": nome, "transformacao": transformacao, "n": int(rob.nobs),
        "regressor": {"U": "U (pontos)", "z": "U padronizada (1 d.p.)"}.get(u, f"{u}"),
        "dp_incerteza": d["U"].std(ddof=1),
        "alfa": rob.params["const"],
        "beta1": rob.params["x"], "beta1_ep": rob.bse["x"], "beta1_t": rob.tvalues["x"],
        "beta1_p": rob.pvalues["x"], "beta1_p_mqo": mqo.pvalues["x"],
        "beta1_ep_mqo": mqo.bse["x"],
        "beta2": np.nan, "beta2_ep": np.nan, "beta2_p": np.nan, "b_fama": np.nan,
        "r2": rob.rsquared, "lags_nw": lags,
    }
    if controle:
        linha.update(beta2=rob.params["fd"], beta2_ep=rob.bse["fd"], beta2_p=rob.pvalues["fd"],
                     b_fama=1 + rob.params["fd"])
    return linha, rob


def _amostra_principal(base, ate, nivel):
    """Prepara a amostra, roda o ADF e diferencia o que tiver raiz unitária."""
    d0 = preparar(base, ate)
    adf = testes_estacionariedade(d0, nivel=nivel)
    # O fd NUNCA é diferenciado automaticamente: H = (s_t+3 - s_t) - fd_t, com H e a variação
    # de 3 meses do câmbio estacionárias, logo fd = (s_t+3 - s_t) - H também é. O ADF falha
    # no fd por baixo poder (ele é muito persistente: é o diferencial de juros) e, diferenciado,
    # o coeficiente deixa de ser o b - 1 de Fama.
    diferenciar = [v for v in ("U",) if adf.loc[v, "decisao"] == "raiz unitária"]
    d = preparar(base, ate, diferenciar) if diferenciar else d0
    return d, diferenciar, adf


def _rotulo(diferenciar):
    return "níveis" if not diferenciar else "Δ em " + ", ".join(diferenciar)


def estimar(base, ate=None, lags=config.LAGS_NEWEY_WEST, nivel=0.05):
    """
    Estima todas as especificações. Devolve um dicionário:

        especificacoes  tabela principal + robustez (uma linha por modelo)
        adf             testes de estacionariedade (amostra principal e até 2024)
        diferenciar     o que entrou diferenciado na amostra principal
        principal       resultado do statsmodels do modelo principal (para diagnósticos)
        dados           quadro usado no modelo principal
    """
    d, dif, adf = _amostra_principal(base, ate, nivel)
    rot = _rotulo(dif)

    linhas = []
    linha, _ = _linha("(1) Básico: H ~ U", d, "U", controle=False, lags=lags, transformacao=rot)
    linhas.append(linha)
    linha, principal = _linha("(2) PRINCIPAL: H ~ U + ln(F/S)", d, "U", lags=lags, transformacao=rot)
    linhas.append(linha)
    linha, _ = _linha("(3) U padronizada + ln(F/S)", d, "z", lags=lags, transformacao=rot)
    linhas.append(linha)
    for p in _percentis_dummy():
        col = f"D{round(100 * p)}"
        linha, _ = _linha(f"(4) Dummy U > percentil {round(100 * p)} + ln(F/S)", d, col,
                          lags=lags, transformacao=rot)
        linhas.append(linha)

    inicio, fim = (pd.Period(p, "M") for p in config.PERIODO_PANDEMIA)
    sem_pandemia = d[(d.index < inicio) | (d.index > fim)]
    linha, _ = _linha("(5) Principal sem 2020", sem_pandemia, "U", lags=lags, transformacao=rot)
    linhas.append(linha)
    sem_sobreposicao = d[d.index.month % config.HORIZONTE_HEDGE == 1]
    linha, _ = _linha("(6) Principal, cohorts sem sobreposição (jan/abr/jul/out)",
                      sem_sobreposicao, "U", lags=0, transformacao=rot)
    linhas.append(linha)

    if not dif:  # só faz sentido quando a incerteza entra em nível no modelo principal
        # (8) Variação mensal da incerteza: pergunta se importa o NÍVEL ou a MUDANÇA da incerteza
        d_dif = preparar(base, ate, diferenciar=("U",))
        linha, _ = _linha("(8) Variação mensal da incerteza (ΔU) + ln(F/S)", d_dif, "U", lags=lags,
                          transformacao="Δ em U")
        linhas.append(linha)
        # (9) Incerteza em logaritmo: reduz o peso dos picos (2017, 2025)
        d_log = d.assign(lnU=np.log(d["U"]))
        linha, _ = _linha("(9) ln(EPU) + ln(F/S)", d_log, "lnU", lags=lags, transformacao=rot)
        linhas.append(linha)
        # (10) EPU defasado 1 mês: o índice de t só é conhecido depois que o mês termina
        inc = base["incerteza"].astype(float)
        inc = inc.reindex(pd.period_range(inc.index.min(), inc.index.max(), freq="M"))
        d_lag = d.assign(U=inc.shift(1).reindex(d.index)).dropna(subset=["U"])
        linha, _ = _linha("(10) EPU defasado 1 mês (t-1) + ln(F/S)", d_lag, "U", lags=lags,
                          transformacao=rot)
        linhas.append(linha)

    adf = adf.assign(amostra="principal")
    ate_rob = ULTIMO_MES_ROBUSTEZ
    if ate is None or pd.Period(ate, "M") > pd.Period(ate_rob, "M"):
        d24, dif24, adf24 = _amostra_principal(base, ate_rob, nivel)
        linha, _ = _linha(f"(7) Principal até {ate_rob}", d24, "U", lags=lags,
                          transformacao=_rotulo(dif24))
        linhas.append(linha)
        adf = pd.concat([adf, adf24.assign(amostra=f"até {ate_rob}")])

    tabela = pd.DataFrame(linhas).set_index("especificacao")
    return {"especificacoes": tabela, "adf": adf, "diferenciar": dif,
            "principal": principal, "dados": d}


# ---------------------------------------------------------------------------
# 2. Exogeneidade
# ---------------------------------------------------------------------------
def regressao_cambio_incerteza(base, ate=None):
    """
    Δln(PTAX_t) = α0 + α1·ΔU_t + u_t   (variações mensais, sem sobreposição).
    Mostra que câmbio e incerteza andam juntos no mesmo mês: α1 != 0 é o motivo
    de a incerteza não ser estritamente exógena.
    """
    b = base.dropna(subset=["ptax", "incerteza"])
    if ate is not None:
        b = b[b.index <= pd.Period(ate, "M")]
    meses = pd.period_range(b.index.min(), b.index.max(), freq="M")
    dlnS = np.log(b["ptax"].astype(float)).reindex(meses).diff()
    dU = b["incerteza"].astype(float).reindex(meses).diff()
    q = pd.concat([dlnS.rename("dlnS"), dU.rename("dU")], axis=1).dropna()
    _, rob = _ajustar(q["dlnS"], q[["dU"]], lags=0)
    return {"n": int(rob.nobs), "alfa0": rob.params["const"], "alfa1": rob.params["dU"],
            "alfa1_ep": rob.bse["dU"], "alfa1_p": rob.pvalues["dU"], "r2": rob.rsquared}


# ---------------------------------------------------------------------------
# 3. Resíduos e erro-padrão
# ---------------------------------------------------------------------------
def diagnostico_residuos(res, nlags=12):
    """
    FAC e FACP dos resíduos do modelo principal e Ljung-Box.
    Esperado com janela de h = 3 meses: FAC significativa nos lags 1 e 2
    (MA(h-1)) e que se apaga depois; FACP decaindo.
    """
    e = np.asarray(res.resid, dtype=float)
    n = len(e)
    tabela = pd.DataFrame({
        "fac": acf(e, nlags=nlags, fft=False)[1:],
        "facp": pacf(e, nlags=nlags, method="ywm")[1:],
    }, index=pd.Index(range(1, nlags + 1), name="lag"))
    tabela["banda_95"] = 1.96 / np.sqrt(n)
    tabela["fac_significativa"] = tabela["fac"].abs() > tabela["banda_95"]
    tabela["facp_significativa"] = tabela["facp"].abs() > tabela["banda_95"]
    lb = acorr_ljungbox(e, lags=[3, 6, 12])
    lb.index.name = "lag"
    return tabela, lb


def sensibilidade_lags(d, lags=LAGS_SENSIBILIDADE):
    """β1 do modelo principal com Newey-West de diferentes tamanhos (e o MQO sem correção)."""
    x = d[["U", "fd"]].copy()
    x["U"] = x["U"] - x["U"].mean()
    linhas = []
    mqo, _ = _ajustar(d["H"], x, 1)
    linhas.append({"erro_padrao": "MQO simples (inválido)", "lags": 0,
                   "beta1": mqo.params["U"], "ep": mqo.bse["U"], "p": mqo.pvalues["U"]})
    for L in lags:
        _, rob = _ajustar(d["H"], x, L)
        linhas.append({"erro_padrao": f"Newey-West L = {L}", "lags": L,
                       "beta1": rob.params["U"], "ep": rob.bse["U"], "p": rob.pvalues["U"]})
    return pd.DataFrame(linhas).set_index("erro_padrao")


# ---------------------------------------------------------------------------
# Leitura
# ---------------------------------------------------------------------------
def texto_conclusao(tabela, diferenciar=()):
    """Frases em português sobre o modelo principal (sem interpretar causalidade)."""
    p = tabela.loc[[i for i in tabela.index if "PRINCIPAL" in i][0]]
    unidade = ("ponto de variação mensal da incerteza" if "U" in diferenciar
               else "ponto de incerteza")
    efeito = 100 * p["beta1"] * p["dp_incerteza"]
    rejeita = p["beta1_p"] < 0.05
    frases = [
        f"Modelo principal (n = {p['n']:.0f}; {p['transformacao']}): "
        f"β1 = {100 * p['beta1']:+.4f} p.p. por {unidade} "
        f"(EP Newey-West {100 * p['beta1_ep']:.4f}; p = {p['beta1_p']:.3f}).",
        f"+1 desvio-padrão de incerteza ({p['dp_incerteza']:.1f} pontos) está associado a "
        f"{efeito:+.2f} p.p. no resultado do hedge do importador.",
        ("Rejeita H0: β1 = 0 a 5%: a incerteza está associada ao resultado do hedge (associação, não causalidade)."
         if rejeita else
         "Não rejeita H0: β1 = 0 a 5%: sem evidência de que a incerteza e o resultado do hedge."),
        f"Controle de Fama: β2 = {p['beta2']:+.3f} (p = {p['beta2_p']:.3f}); "
        f"b implícito = {p['b_fama']:.3f} (IC 95%: [{p['b_fama'] - 1.96 * p['beta2_ep']:.2f}; "
        f"{p['b_fama'] + 1.96 * p['beta2_ep']:.2f}]): " + (
            "rejeita b = 1 com b < 1, compatível com o forward premium puzzle."
            if p["beta2_p"] < 0.05 and p["b_fama"] < 1 else
            "rejeita b = 1 com b > 1."
            if p["beta2_p"] < 0.05 else
            "não rejeita b = 1, mas o intervalo é largo: isso é falta de informação, "
            "não evidência de que o futuro seja um previsor não viesado."),
    ]
    return "\n".join(frases)


# ---------------------------------------------------------------------------
# Gráfico
# ---------------------------------------------------------------------------
def grafico_fac_facp(tabela, n, nome="7_fac_facp_residuos.png"):
    """FAC e FACP dos resíduos do modelo principal, com a banda de 95% (±1,96/√n)."""
    plt = graficos.plt
    banda = 1.96 / n ** 0.5
    fig, eixos = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
    for ax, col, titulo in ((eixos[0], "fac", "FAC dos resíduos"),
                            (eixos[1], "facp", "FACP dos resíduos")):
        fora = tabela[col].abs() > banda
        cores = [config.COR_SECUNDARIA if f else config.COR_PRINCIPAL for f in fora]
        ax.bar(tabela.index, tabela[col], color=cores, width=0.6, zorder=3)
        ax.axhline(0, color="#8c8c8c", linewidth=0.8)
        for sinal in (1, -1):
            ax.axhline(sinal * banda, color="#8c8c8c", linewidth=0.8, linestyle="--")
        ax.set_title(titulo, loc="left", fontsize=12, fontweight="bold", color=config.COR_TEXTO)
        ax.set_xlabel("Defasagem (meses)", color=config.COR_TEXTO)
        ax.set_xticks(list(tabela.index))
        ax.grid(axis="y", color=config.COR_GRADE, linewidth=0.6)
        ax.set_axisbelow(True)
        for lado in ("top", "right"):
            ax.spines[lado].set_visible(False)
    return graficos._salvar(fig, nome, "Laranja: fora da banda de 95%. Elaboração própria.")


# ---------------------------------------------------------------------------
# 4. Pressupostos do MQO e estabilidade
# ---------------------------------------------------------------------------
def diagnostico_adicional(d, lags=config.LAGS_NEWEY_WEST):
    """
    Pressupostos do MQO no modelo principal H ~ U + ln(F/S):

        Durbin-Watson, Ljung-Box   autocorrelação  (esperada: janela de 3 meses)
        White                      heterocedasticidade (H0: variância constante)

    Também refaz a regressão tirando episódios e usando só cohorts sem sobreposição.
    Devolve (testes, estabilidade).
    """
    X = sm.add_constant(d[["U", "fd"]].astype(float), has_constant="add")
    y = d["H"].astype(float)
    mqo = sm.OLS(y, X).fit()
    e = mqo.resid

    sem_sobr = d[d.index.month % config.HORIZONTE_HEDGE == 1]
    mqo_sem = sm.OLS(sem_sobr["H"].astype(float),
                     sm.add_constant(sem_sobr[["U", "fd"]].astype(float))).fit()

    lb = acorr_ljungbox(e, lags=[6])
    lb_sem = acorr_ljungbox(mqo_sem.resid, lags=[6])
    testes = pd.DataFrame([
        ("Durbin-Watson (perto de 2: sem autocorrelação)", durbin_watson(e), np.nan),
        ("Ljung-Box, 6 lags (H0: sem autocorrelação)", lb.iloc[0, 0], lb.iloc[0, 1]),
        ("Ljung-Box, 6 lags, só cohorts sem sobreposição", lb_sem.iloc[0, 0], lb_sem.iloc[0, 1]),
        ("White (H0: variância constante)", het_white(e, X)[0], het_white(e, X)[1]),
    ], columns=["teste", "estatistica", "p_valor"]).set_index("teste")

    def _b1(amostra, rotulo, usar_hac=True):
        Xa = sm.add_constant(amostra[["U", "fd"]].astype(float), has_constant="add")
        ya = amostra["H"].astype(float)
        if usar_hac:
            r = sm.OLS(ya, Xa).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
        else:
            r = sm.OLS(ya, Xa).fit(cov_type="HC1")
        return {"amostra": rotulo, "n": int(r.nobs), "beta1": r.params["U"],
                "ep": r.bse["U"], "p": r.pvalues["U"]}

    def _sem(ini, fim):
        i, f = pd.Period(ini, "M"), pd.Period(fim, "M")
        return d[(d.index < i) | (d.index > f)]

    d_sem_2015_16_2025 = d[((d.index < pd.Period("2015-01", "M")) | (d.index > pd.Period("2016-12", "M")))
                           & (d.index < pd.Period("2025-01", "M"))]
    estab = pd.DataFrame([
        _b1(d, "Modelo principal (todos os 240 cohorts)"),
        _b1(_sem("2008-09", "2009-03"), "Sem a crise de 2008"),
        _b1(_sem("2015-01", "2016-12"), "Sem 2015-2016"),
        _b1(_sem("2025-01", "2026-12"), "Sem 2025-2026"),
        _b1(d_sem_2015_16_2025, "Sem 2015-2016 e sem 2025-2026"),
        _b1(d[d.index <= pd.Period("2016-06", "M")], "1ª metade (2006-2016)"),
        _b1(d[d.index > pd.Period("2016-06", "M")], "2ª metade (2016-2026)"),
        _b1(sem_sobr, "Cohorts sem sobreposição (n=80)", usar_hac=False),
    ]).set_index("amostra")
    return testes, estab