"""
Gráficos do trabalho. Cada função recebe a base mensal (PeriodIndex) e salva um PNG em figuras/.
"""

import matplotlib

matplotlib.use("Agg")  # salva sem abrir janela (funciona em qualquer terminal)
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from . import config


def _estilo(ax, titulo, ylabel):
    ax.set_title(titulo, loc="left", fontsize=13, fontweight="bold", color=config.COR_TEXTO)
    ax.set_ylabel(ylabel, color=config.COR_TEXTO)
    ax.set_xlabel("")
    ax.grid(axis="y", color=config.COR_GRADE, linewidth=0.6)
    ax.set_axisbelow(True)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_color(config.COR_GRADE)
    ax.tick_params(colors=config.COR_TEXTO)
    ax.xaxis.set_major_locator(mdates.YearLocator(2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))


def _salvar(fig, nome, fonte):
    fig.text(0.01, -0.02, fonte, fontsize=8, color="#6b6b6b")
    config.FIGURAS.mkdir(parents=True, exist_ok=True)
    caminho = config.FIGURAS / nome
    fig.savefig(caminho, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return caminho


def grafico_futuro_vs_spot(base, horizonte, nome="futuro_vs_ptax.png"):
    """
    Em cada mês t: o preço do futuro contratado em t e a PTAX que de fato
    ocorreu no vencimento (t + horizonte). A distância entre as linhas é o
    "erro" do futuro. Os últimos meses só têm futuro: o vencimento ainda não chegou.
    """
    x = base.index.to_timestamp()
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(x, base["futuro"], color=config.COR_PRINCIPAL, linewidth=2,
            label=f"Dólar futuro em t (vence em {horizonte} meses)")
    ax.plot(x, base["ptax_liquidacao"], color=config.COR_SECUNDARIA, linewidth=2,
            label=f"PTAX efetiva {horizonte} meses depois")
    ax.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="none", framealpha=0.9)
    _estilo(ax, "Dólar futuro vs. dólar que de fato ocorreu no vencimento", r"R\$ por US\$")
    ax.xaxis.set_major_locator(mdates.YearLocator(2))
    ax.set_xlabel("Mês em que o hedge é contratado (t)", color=config.COR_TEXTO)
    return _salvar(fig, nome, "Fontes: B3 (preço de ajuste do DOL) e Banco Central (PTAX). "
                              "Elaboração própria.")


FONTE_HEDGE = ("Fontes: B3 (dólar futuro), Banco Central (PTAX) e Baker, Bloom e Davis "
               "(EPU Brasil). Elaboração própria.")
COR_ALTA = config.COR_SECUNDARIA      # laranja: incerteza alta
COR_NORMAL = config.COR_PRINCIPAL     # azul: incerteza normal
COR_SOMBRA = "#f3d9c4"                # faixa clara dos meses de incerteza alta


def _sombrear_incerteza_alta(ax, base):
    """Pinta de fundo os meses em que a incerteza estava acima do limiar."""
    alta = base["incerteza_alta"].fillna(False).astype(bool)
    for mes in base.index[alta]:
        ax.axvspan(mes.to_timestamp(), (mes + 1).to_timestamp(),
                   color=COR_SOMBRA, linewidth=0, zorder=0)


def grafico_resultado_hedge(base, lado, nome="5_resultado_hedge.png"):
    """
    Dois painéis com o mesmo eixo de tempo (em vez de dois eixos y):
    em cima a incerteza em t, embaixo o resultado do hedge contratado em t.
    """
    dados = base.dropna(subset=["resultado"])
    x = dados.index.to_timestamp()
    cores = [COR_ALTA if a else COR_NORMAL for a in dados["incerteza_alta"].fillna(False)]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7), sharex=True,
                                   gridspec_kw={"height_ratios": [1, 1.4], "hspace": 0.15})
    ax1.plot(x, dados["incerteza"], color=config.COR_TEXTO, linewidth=1.8)
    ax1.axhline(config.LIMIAR_INCERTEZA, color=COR_ALTA, linewidth=1, linestyle="--")
    ax1.text(1.0, config.LIMIAR_INCERTEZA, f" limiar\n {config.LIMIAR_INCERTEZA}",
             transform=ax1.get_yaxis_transform(), va="center", ha="left",
             fontsize=8, color=COR_ALTA)
    _estilo(ax1, f"Resultado do hedge do {lado} e incerteza no mês da contratação",
            "Incerteza (U_t)")

    ax2.bar(x, 100 * dados["resultado"], width=25, color=cores)
    ax2.axhline(0, color=config.COR_TEXTO, linewidth=0.8)
    _estilo(ax2, "", f"Resultado do hedge (%)\nln(s_t+{config.HORIZONTE_HEDGE} / f_t)"
            if lado == "importador" else
            f"Resultado do hedge (%)\nln(f_t / s_t+{config.HORIZONTE_HEDGE})")
    ax2.xaxis.set_major_locator(mdates.YearLocator(2))
    ax2.set_xlabel("Mês em que o hedge é contratado (t)", color=config.COR_TEXTO)

    from matplotlib.patches import Patch
    ax2.legend(handles=[Patch(color=COR_ALTA, label="Incerteza alta em t"),
                        Patch(color=COR_NORMAL, label="Incerteza normal em t")],
               loc="upper left", frameon=True, facecolor="white", edgecolor="none",
               framealpha=0.9)
    return _salvar(fig, nome, FONTE_HEDGE)


def grafico_acumulado(base, lado, nome="7_resultado_acumulado.png"):
    """Ganho acumulado (R$) de fazer hedge todo mês em vez de nunca fazer."""
    dados = base.dropna(subset=["resultado_reais"])
    acumulado = dados["resultado_reais"].cumsum() / 1e6

    fig, ax = plt.subplots(figsize=(10, 5))
    _sombrear_incerteza_alta(ax, dados)
    ax.plot(acumulado.index.to_timestamp(), acumulado, color=config.COR_PRINCIPAL, linewidth=2.2)
    ax.axhline(0, color=config.COR_TEXTO, linewidth=0.8)
    _estilo(ax, f"Quanto o {lado} ganhou (ou perdeu) por fazer hedge todo mês",
            r"Ganho acumulado (R\$ milhões)")
    ax.xaxis.set_major_locator(mdates.YearLocator(2))
    ax.set_xlabel("Mês em que o hedge é contratado (t)", color=config.COR_TEXTO)

    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=COR_SOMBRA, label="Meses de incerteza alta")],
              loc="upper left", frameon=True, facecolor="white", edgecolor="none",
              framealpha=0.9)
    exposicao = f"US$ {config.EXPOSICAO_USD:,.0f}".replace(",", ".")
    return _salvar(fig, nome, f"Empresa simulada: {exposicao} por mês, hedge de "
                              f"{config.HORIZONTE_HEDGE} meses. {FONTE_HEDGE}")


# ---------------------------------------------------------------------------
# Gráficos da análise descritiva (EPU, alta x normal, crises, por ano)
# ---------------------------------------------------------------------------
COR_GANHO, COR_PERDA = "#1b998b", "#b22200"


def _rotulo_barra(ax, barras, textos):
    for barra, texto in zip(barras, textos):
        altura = barra.get_height()
        ax.annotate(texto, (barra.get_x() + barra.get_width() / 2, altura),
                    xytext=(0, 4 if altura >= 0 else -12), textcoords="offset points",
                    ha="center", fontsize=10, color=config.COR_TEXTO, fontweight="bold")


def grafico_epu(base, nome="1_incerteza_epu.png"):
    """O índice EPU nos meses do trabalho, com o limiar e as crises marcadas."""
    dados = base.dropna(subset=["incerteza"])
    limiar = dados["limiar_incerteza"].iloc[0]
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for nome_crise, (ini, fim) in config.CRISES.items():
        x0, x1 = pd.Period(ini, "M").to_timestamp(), (pd.Period(fim, "M") + 1).to_timestamp()
        ax.axvspan(x0, x1, color="#e6e6e6", linewidth=0, zorder=0)
        ax.text(x0, 0.97, " " + nome_crise, transform=ax.get_xaxis_transform(),
                fontsize=7.5, color="#6b6b6b", va="top")
    ax.plot(dados.index.to_timestamp(), dados["incerteza"], color=config.COR_TEXTO, linewidth=1.5)
    ax.axhline(limiar, color=config.COR_SECUNDARIA, linewidth=1.2, linestyle="--")
    ax.text(1.0, limiar, f" incerteza\n alta > {limiar:.0f}", transform=ax.get_yaxis_transform(),
            va="center", fontsize=8, color=config.COR_SECUNDARIA)
    _estilo(ax, "Incerteza de política econômica no Brasil (EPU)", "Índice EPU")
    return _salvar(fig, nome, "Fonte: Baker, Bloom e Davis, www.PolicyUncertainty.com. "
                              "Faixas cinza: crises.")


def grafico_alta_vs_normal(cen, nome="6_alta_vs_normal.png"):
    """Três números lado a lado para incerteza normal e alta."""
    grupos = ["Incerteza normal", "Incerteza alta"]
    cen = cen.loc[grupos]
    cores = [config.COR_PRINCIPAL, config.COR_SECUNDARIA]
    paineis = [
        ("Resultado médio por operação", cen["resultado_medio_%"], "%", "{:+.1f}%"),
        ("Meses em que o hedge compensou", cen["hedge_compensou_%"], "% dos meses", "{:.0f}%"),
        ("Resultado total (1 contrato/mês)", cen["ganho_do_hedge_R$"] / 1000, "R$ mil", "{:+,.0f} mil"),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.5))
    for ax, (titulo, valores, ylabel, fmt) in zip(axes, paineis):
        barras = ax.bar(["Normal", "Alta"], valores, color=cores, width=0.6)
        _rotulo_barra(ax, barras, [fmt.format(v).replace(",", ".") for v in valores])
        ax.axhline(0, color=config.COR_TEXTO, linewidth=0.8)
        ax.margins(y=0.2)
        ax.set_title(titulo, loc="left", fontsize=11, fontweight="bold", color=config.COR_TEXTO)
        ax.set_ylabel(ylabel, color=config.COR_TEXTO)
        ax.grid(axis="y", color=config.COR_GRADE, linewidth=0.6)
        ax.set_axisbelow(True)
        for lado in ("top", "right"):
            ax.spines[lado].set_visible(False)
    n_alta, n_normal = int(cen.loc["Incerteza alta", "meses"]), int(cen.loc["Incerteza normal", "meses"])
    fig.suptitle(f"Hedge da importadora: incerteza normal ({n_normal} meses) x alta ({n_alta} meses)",
                 x=0.01, ha="left", fontsize=13, fontweight="bold", color=config.COR_TEXTO)
    fig.tight_layout()
    return _salvar(fig, nome, "Incerteza alta: os 20% de meses com o EPU mais alto. " + FONTE_HEDGE)


def grafico_crises(crises, nome="6_crises.png"):
    """Resultado médio do hedge contratado em cada crise e fora delas."""
    tabela = crises.drop("Total")
    valores = tabela["resultado_medio_%"]
    meses_pt = "jan fev mar abr mai jun jul ago set out nov dez".split()

    def periodo(nome):
        if nome not in config.CRISES:
            return ""
        i, f = (pd.Period(d, "M") for d in config.CRISES[nome])
        return f"{meses_pt[i.month - 1]}/{i.year % 100:02d} a {meses_pt[f.month - 1]}/{f.year % 100:02d}, "

    rotulos = [f"{n}\n({periodo(n)}{m} meses)" for n, m in zip(tabela.index, tabela["meses"])]
    fig, ax = plt.subplots(figsize=(10, 4))
    y = range(len(tabela))[::-1]
    barras = ax.barh(list(y), valores, color=[COR_GANHO if v > 0 else COR_PERDA for v in valores],
                     height=0.6)
    ax.set_yticks(list(y), rotulos)
    for barra, v, r in zip(barras, valores, tabela["resultado_total_R$"]):
        ax.annotate(f"{v:+.1f}%  (R$ {r / 1000:+,.0f} mil)".replace(",", "."),
                    (v, barra.get_y() + barra.get_height() / 2),
                    xytext=(6 if v >= 0 else -6, 0), textcoords="offset points",
                    ha="left" if v >= 0 else "right", va="center", fontsize=9,
                    color=config.COR_TEXTO)
    ax.axvline(0, color=config.COR_TEXTO, linewidth=0.8)
    ax.margins(x=0.45)
    ax.set_title("Resultado médio do hedge contratado em cada crise (% por operação)", loc="left",
                 fontsize=13, fontweight="bold", color=config.COR_TEXTO)
    ax.grid(axis="x", color=config.COR_GRADE, linewidth=0.6)
    ax.set_axisbelow(True)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    return _salvar(fig, nome, "Pelo mês em que o hedge foi contratado. Verde: o hedge compensou "
                              "em média. " + FONTE_HEDGE)


def grafico_por_ano(anos, nome="6_por_ano.png"):
    """Incerteza média e resultado do hedge, ano a ano."""
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True,
                                   gridspec_kw={"height_ratios": [1, 1.3], "hspace": 0.3})
    ax1.bar(anos.index, anos["incerteza_media"], color=config.COR_TEXTO, width=0.7)
    ax1.set_title("Incerteza média do ano (EPU)", loc="left", fontsize=12,
                  fontweight="bold", color=config.COR_TEXTO)
    resultado = anos["resultado_total_R$"] / 1000
    ax2.bar(anos.index, resultado, width=0.7,
            color=[COR_GANHO if v > 0 else COR_PERDA for v in resultado])
    ax2.axhline(0, color=config.COR_TEXTO, linewidth=0.8)
    ax2.set_title("Resultado do hedge contratado no ano (1 contrato por mês)", loc="left",
                  fontsize=12, fontweight="bold", color=config.COR_TEXTO)
    ax2.set_ylabel(r"R\$ mil  (verde = compensou)", color=config.COR_TEXTO)
    ax1.set_ylabel("Índice EPU", color=config.COR_TEXTO)
    for ax in (ax1, ax2):
        ax.grid(axis="y", color=config.COR_GRADE, linewidth=0.6)
        ax.set_axisbelow(True)
        for lado in ("top", "right"):
            ax.spines[lado].set_visible(False)
    ax2.set_xticks(anos.index)
    ax2.tick_params(axis="x", rotation=45)
    return _salvar(fig, nome, FONTE_HEDGE)

def grafico_dolar_vs_incerteza(base, nome="1_dolar_vs_incerteza.png"):
    """Dólar (PTAX) e incerteza (EPU) lado a lado, com as crises em cinza."""
    dados = base.dropna(subset=["incerteza", "ptax"])
    x = dados.index.to_timestamp()
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for nome_crise, (ini, fim) in config.CRISES.items():
        x0, x1 = pd.Period(ini, "M").to_timestamp(), (pd.Period(fim, "M") + 1).to_timestamp()
        ax.axvspan(x0, x1, color="#e6e6e6", linewidth=0, zorder=0)
    ax.plot(x, dados["incerteza"], color=config.COR_PRINCIPAL, linewidth=1.5, label="Incerteza (EPU, eixo esquerdo)")
    _estilo(ax, "Dólar e incerteza de política econômica", "Índice EPU")
    ax2 = ax.twinx()
    ax2.plot(x, dados["ptax"], color=config.COR_SECUNDARIA, linewidth=1.5, label="Dólar (PTAX, eixo direito)")
    ax2.set_ylabel("R\\$ por US\\$", color=config.COR_TEXTO)
    ax2.tick_params(colors=config.COR_TEXTO)
    for lado in ("top", "left"):
        ax2.spines[lado].set_visible(False)
    ax2.spines["right"].set_color(config.COR_GRADE)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", frameon=False, fontsize=8.5, bbox_to_anchor=(0.0, 0.93))
    return _salvar(fig, nome, "Fontes: Baker, Bloom e Davis (EPU); Banco Central (PTAX). "
                              "Faixas cinza: crises. Os dois movimentos coincidem em alguns episódios, mas isso não prova causa.")


def graficos_descritivos(base, cen, crises, anos):
    """Gera todos os gráficos da análise descritiva de uma vez."""
    grafico_epu(base)
    grafico_dolar_vs_incerteza(base) 
    grafico_alta_vs_normal(cen)
    grafico_crises(crises)
    grafico_por_ano(anos)