#!/usr/bin/env python3
"""
buscar.py - procura trânsitos de exoplanetas na curva de luz TESS de UMA estrela.

Uso:
    .venv/bin/python -I buscar.py 261136679                # Pi Mensae (teste)
    .venv/bin/python -I buscar.py "TIC 150428135" --sinais 3
    .venv/bin/python -I buscar.py 123456789 --autor QLP --max-setores 3

O que faz, em ordem:
  1. Pergunta ao ExoFOP (e ao NASA Exoplanet Archive) se a estrela já tem TOI,
     CTOI ou planeta confirmado, e pega o raio da estrela.
  2. Baixa poucos setores de curva de luz SPOC (2 min) ou, se não houver, QLP.
  3. Limpa: normaliza, achata (flatten) e tira pontos para cima (outliers).
  4. Roda BLS (Box Least Squares), que procura "degraus" periódicos para baixo.
  5. Repete a busca escondendo o sinal achado, para achar um 2o, 3o planeta.
  6. Salva PNGs e um resumo; imprime período, profundidade, duração, SNR e
     se cada sinal é "redescoberta" de algo conhecido ou "candidato novo".

Tudo que é baixado fica em dados/; os resultados em resultados/TIC<id>/.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import socket
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
DADOS = AQUI / "dados"
RESULTADOS = AQUI / "resultados"
socket.setdefaulttimeout(120)  # rede travada não segura o script para sempre
RAIO_SOL_EM_TERRAS = 109.1
SNR_MINIMO = 7.1  # limiar clássico (Kepler/TESS usam ~7)
SDE_MINIMO = 9.0  # destaque do pico no periodograma; abaixo disso costuma ser ruído


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# --------------------------------------------------------------------------
# 1. Catálogos: o alvo já é conhecido?
# --------------------------------------------------------------------------
def _get_json(url: str, timeout: int = 40):
    req = urllib.request.Request(url, headers={"User-Agent": "buscar-planetas/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def _get_csv(url: str, timeout: int = 40) -> list[dict]:
    req = urllib.request.Request(url, headers={"User-Agent": "buscar-planetas/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        txt = r.read().decode("utf-8", "replace")
    return list(csv.DictReader(txt.splitlines()))


def _num(x):
    try:
        v = float(x)
        return v if np.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def consultar_catalogos(tic: int) -> dict:
    info = {"tic": tic, "tois": [], "ctois": [], "confirmados": [],
            "raio_estrela": None, "teff": None, "tmag": None,
            "contaminacao": None, "nomes": "", "fontes_ok": [], "ra": None, "dec": None}
    # ExoFOP: TOIs, CTOIs, planetas confirmados e parâmetros da estrela
    try:
        d = _get_json(f"https://exofop.ipac.caltech.edu/tess/target.php?id={tic}&json")
        info["fontes_ok"].append("ExoFOP")
        bi = d.get("basic_info", {}) or {}
        info["nomes"] = bi.get("star_names", "")
        info["contaminacao"] = _num(bi.get("tic_contamination_ratio"))
        if bi.get("confirmed_planets"):
            info["confirmados"] = [p.strip() for p in bi["confirmed_planets"].split(",") if p.strip()]
        for t in d.get("tois", []) or []:
            info["tois"].append({"nome": t.get("toi"), "disp": t.get("disp_tfop") or t.get("disp_tess"),
                                 "periodo": None, "notas": t.get("notes", "")})
        for c in d.get("ctois", []) or []:
            info["ctois"].append({"nome": c.get("ctoi") or c.get("ctoi_name"),
                                  "periodo": _num(c.get("period")), "notas": c.get("notes", "")})
        for s in d.get("stellar_parameters", []) or []:
            if s.get("srad") and info["raio_estrela"] is None:
                info["raio_estrela"] = _num(s.get("srad"))
                info["teff"] = _num(s.get("teff"))
        co = d.get("coordinates", {}) or {}
        info["ra"], info["dec"] = _num(co.get("ra")), _num(co.get("dec"))
        for m in d.get("magnitudes", []) or []:
            if m.get("band") == "TESS":
                info["tmag"] = _num(m.get("value"))
        # períodos dos TOIs estão na seção de parâmetros planetários
        per_por_nome = {}
        for p in d.get("planet_parameters", []) or []:
            nome = p.get("name") or p.get("toi")
            if nome and _num(p.get("per")):
                per_por_nome.setdefault(str(nome).replace("TOI-", "TOI "), _num(p.get("per")))
        for t in info["tois"]:
            t["periodo"] = per_por_nome.get(str(t["nome"]).replace("TOI-", "TOI "))
    except Exception as e:  # noqa: BLE001
        log(f"aviso: ExoFOP não respondeu ({e}); sigo com o NASA Exoplanet Archive")

    # NASA Exoplanet Archive: tabela TOI (tem períodos) e planetas confirmados
    tap = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync?format=csv&query="
    try:
        q = f"select toi,pl_orbper,pl_trandep,tfopwg_disp from toi where tid={tic}"
        linhas = _get_csv(tap + urllib.parse.quote(q))
        info["fontes_ok"].append("NASA-TOI")
        for l in linhas:
            nome = f"TOI {l['toi']}"
            alvo = next((t for t in info["tois"] if str(t["nome"]).strip() == nome), None)
            if alvo is None:
                alvo = {"nome": nome, "disp": l.get("tfopwg_disp"), "periodo": None, "notas": ""}
                info["tois"].append(alvo)
            alvo["periodo"] = alvo["periodo"] or _num(l.get("pl_orbper"))
            alvo["prof_ppm"] = _num(l.get("pl_trandep"))
    except Exception as e:  # noqa: BLE001
        log(f"aviso: tabela TOI do NASA Exoplanet Archive falhou ({e})")
    try:
        q = f"select pl_name,pl_orbper from pscomppars where tic_id='TIC {tic}'"
        linhas = _get_csv(tap + urllib.parse.quote(q))
        info["fontes_ok"].append("NASA-confirmados")
        info["planetas_periodos"] = [(l["pl_name"], _num(l["pl_orbper"])) for l in linhas]
        for nome, _ in info["planetas_periodos"]:
            if nome not in info["confirmados"]:
                info["confirmados"].append(nome)
    except Exception as e:  # noqa: BLE001
        info["planetas_periodos"] = []
        log(f"aviso: tabela de planetas confirmados falhou ({e})")
    return info


def periodos_conhecidos(info: dict) -> list[tuple[str, float]]:
    out = [(t["nome"], t["periodo"]) for t in info["tois"] if t.get("periodo")]
    out += [(c["nome"], c["periodo"]) for c in info["ctois"] if c.get("periodo")]
    out += [(n, p) for n, p in info.get("planetas_periodos", []) if p]
    return out


def comparar(periodo: float, conhecidos: list[tuple[str, float]], tol: float = 0.01):
    """Devolve (nome, relação) se o período bate com algo conhecido (ou múltiplo simples)."""
    for nome, p in conhecidos:
        for fator, rel in [(1, "mesmo período"), (2, "o dobro"), (0.5, "a metade"),
                           (3, "o triplo"), (1 / 3, "um terço")]:
            if abs(periodo - p * fator) / (p * fator) < tol:
                return nome, rel, p
    return None


# --------------------------------------------------------------------------
# 2. Curva de luz
# --------------------------------------------------------------------------
def escolher_setores(resultado, max_setores: int):
    """Escolhe até N setores seguidos no tempo.

    Setores colados (ex.: 5, 6, 7) dão uma curva contínua e uma busca BLS mais
    leve e sensível. Se não houver N seguidos, fica com o maior bloco seguido
    (tolerando 1 ou 2 setores de buraco).
    """
    n = len(resultado)
    if n <= 1:
        return resultado
    setores = np.array([int(s) for s in resultado.table["sequence_number"]])
    ordem = np.argsort(setores)
    for k in range(min(max_setores, n), 1, -1):
        melhor, melhor_span = None, None
        for i in range(n - k + 1):
            idx = ordem[i:i + k]
            span = setores[idx].max() - setores[idx].min()
            if melhor_span is None or span < melhor_span:
                melhor, melhor_span = idx, span
        if melhor_span <= k + 1:
            return resultado[sorted(melhor.tolist())]
    return resultado[[int(ordem[-1])]]


def baixar_via_scripts(tic: int, ra, dec, max_setores: int, max_scripts: int = 20):
    """Plano B quando a busca do MAST está fora do ar.

    O MAST publica, por setor, uma lista com o endereço de todas as curvas SPOC
    de 2 min (~3 MB de texto). O tess-point diz em quais setores a estrela caiu;
    procuramos nosso TIC nessas listas e baixamos o arquivo direto.
    """
    import lightkurve as lk
    from tess_stars2px import tess_stars2px_function_entry as tess_point

    if ra is None or dec is None:
        return None
    setores = sorted({int(x) for x in tess_point(tic, ra, dec)[3] if int(x) > 0})
    log(f"  plano B: TESS olhou esta estrela nos setores {setores}")
    pasta_scripts = DADOS / "scripts_setor"
    pasta_scripts.mkdir(parents=True, exist_ok=True)
    alvo = f"{tic:016d}"
    achados = []  # (setor, url)
    for n, sec in enumerate(setores[:max_scripts]):
        arq = pasta_scripts / f"tesscurl_sector_{sec}_lc.sh"
        if not arq.exists():
            url = (f"https://archive.stsci.edu/missions/tess/download_scripts/sector/"
                   f"tesscurl_sector_{sec}_lc.sh")
            log(f"  lista do setor {sec} ({n + 1}/{min(len(setores), max_scripts)})...")
            try:
                urllib.request.urlretrieve(url, arq)
            except Exception as e:  # noqa: BLE001
                log(f"    falhou: {e}")
                continue
        linha = next((l for l in arq.read_text().splitlines() if alvo in l and "_lc.fits" in l), None)
        if linha:
            if achados and sec - achados[0][0] > max_setores + 4:
                achados = []  # prefere setores próximos (grade do BLS menor)
            achados.append((sec, linha.split()[-1]))
            if len(achados) >= max_setores:
                break
    if not achados:
        log("  plano B: estrela sem curva SPOC de 2 min nesses setores")
        return None
    curvas, setores_ok = [], []
    for i, (sec, url) in enumerate(achados):
        nome = url.split("uri=mast:TESS/product/")[-1]
        dest = DADOS / "spoc_direto" / nome
        dest.parent.mkdir(parents=True, exist_ok=True)
        log(f"  [{i + 1}/{len(achados)}] baixando setor {sec} direto...")
        try:
            if not dest.exists():
                urllib.request.urlretrieve(url, dest)
            curvas.append(lk.read(str(dest), quality_bitmask="default").remove_nans().normalize())
            setores_ok.append(sec)
        except Exception as e:  # noqa: BLE001
            log(f"    falhou: {e}")
    if not curvas:
        return None
    return lk.LightCurveCollection(curvas).stitch(), "SPOC", setores_ok


def baixar_curva(tic: int, autor: str, max_setores: int, ra=None, dec=None):
    import lightkurve as lk

    autores = ["SPOC", "QLP"] if autor == "auto" else [autor]
    for a in autores:
        log(f"procurando curvas {a} no MAST...")
        res = None
        for tentativa in range(3):
            try:
                res = lk.search_lightcurve(f"TIC {tic}", mission="TESS", author=a)
                break
            except Exception as e:  # noqa: BLE001
                if tentativa < 2:
                    log(f"  MAST falhou ({e}); nova tentativa {tentativa + 2}/3 em 30 s")
                    time.sleep(30)
                else:
                    log(f"  MAST falhou 3 vezes ({e})")
        if res is None:
            break  # MAST fora do ar: não adianta tentar o outro pipeline
        if a == "SPOC" and len(res):
            ex = np.array(res.table["exptime"]).astype(float)
            if (ex == 120).any():
                res = res[ex == 120]          # 2 min: bom e leve (evita 20 s)
        if len(res) == 0:
            log(f"  nenhuma curva {a}")
            continue
        # um produto por setor
        _, unicos = np.unique(np.array(res.table["sequence_number"]), return_index=True)
        res = res[sorted(unicos.tolist())]
        log(f"  {len(res)} setor(es) {a} disponíveis: "
            f"{', '.join(str(s) for s in res.table['sequence_number'])}")
        res = escolher_setores(res, max_setores)
        setores = [int(s) for s in res.table["sequence_number"]]
        log(f"  baixando {len(setores)} setor(es): {setores}")
        curvas = []
        for i, linha in enumerate(res):
            log(f"  [{i + 1}/{len(res)}] setor {setores[i]}...")
            lc = None
            for tentativa in range(2):
                try:
                    lc = linha.download(download_dir=str(DADOS), quality_bitmask="default")
                    break
                except Exception as e:  # noqa: BLE001
                    log(f"    falhou ({e}); tentando de novo")
            if lc is None:
                continue
            lc = lc.remove_nans().normalize()
            curvas.append(lc)
        if curvas:
            return lk.LightCurveCollection(curvas).stitch(), a, setores
    # MAST fora do ar? plano B: listas de download por setor (só SPOC)
    if autor in ("auto", "SPOC"):
        r = baixar_via_scripts(tic, ra, dec, max_setores)
        if r is not None:
            return r
    # último recurso: o que já foi baixado antes, se houver
    locais = sorted(DADOS.rglob(f"*{tic:016d}*lc.fits"))
    if locais:
        log(f"  usando {len(locais)} arquivo(s) já baixados em dados/ (MAST indisponível)")
        curvas = [lk.read(str(f_), quality_bitmask="default").remove_nans().normalize()
                  for f_ in locais[:max_setores]]
        setores = [int(c.meta.get("SECTOR", 0)) for c in curvas]
        autor_l = "QLP" if "qlp" in str(locais[0]).lower() else "SPOC"
        return lk.LightCurveCollection(curvas).stitch(), autor_l + " (cache)", setores
    raise SystemExit(f"Nenhuma curva de luz TESS (SPOC/QLP) obtida para TIC {tic} "
                     "(sem dados ou MAST fora do ar; tente de novo mais tarde).")


def limpar(lc, mascara=None):
    dt = np.nanmedian(np.diff(lc.time.value))            # cadência em dias
    janela = int(round(1.0 / dt)) | 1                       # ~1 dia, ímpar
    janela = max(janela, 11)
    plano = lc.flatten(window_length=janela, polyorder=2, break_tolerance=int(0.5 / dt) + 1,
                       mask=mascara)
    # só corta outliers para CIMA (flares/raios cósmicos); para baixo pode ser trânsito
    plano = plano.remove_outliers(sigma_upper=4, sigma_lower=30)
    return plano.remove_nans(), janela, dt


# --------------------------------------------------------------------------
# 3. BLS
# --------------------------------------------------------------------------
def rodar_bls(t, f, e, pmin, pmax, duracoes, oversample=3):
    from astropy.timeseries import BoxLeastSquares

    base = t.max() - t.min()
    # grade log-uniforme: passo dP/P = dur_min / (oversample * baseline)
    passo = min(duracoes) / (oversample * base)
    n = int(np.log(pmax / pmin) / np.log1p(passo)) + 1
    periodos = np.exp(np.linspace(np.log(pmin), np.log(pmax), n))
    log(f"  BLS: {n} períodos entre {pmin:.2f} e {pmax:.1f} dias, {len(t)} pontos...")
    bls = BoxLeastSquares(t, f, dy=e)
    ini = time.time()
    pg = bls.power(periodos, duracoes, objective="likelihood")
    log(f"  BLS pronto em {time.time() - ini:.0f} s")
    return bls, pg


def ruido_em_blocos(t, f, dur):
    """Quanto o brilho oscila quando agrupado em blocos do tamanho do trânsito.

    Isso inclui o ruído 'vermelho' (variações lentas da estrela/instrumento),
    que o ruído ponto a ponto esconde. Usado para SNR e testes ímpar/par.
    """
    blocos = np.floor((t - t.min()) / dur).astype(int)
    cont = np.bincount(blocos)
    soma = np.bincount(blocos, f)
    bom = cont >= max(3, 0.5 * np.median(cont[cont > 0]))
    medias = soma[bom] / cont[bom]
    return float(1.4826 * np.median(np.abs(medias - np.median(medias))))


def profundidade_em(t, f, P, t0, dur, fase0=0.0, ciclos_ok=None):
    """Profundidade média (fora - dentro) num evento na fase fase0, e n de eventos."""
    tc = t0 + fase0 * P
    fase = ((t - tc + 0.5 * P) % P) - 0.5 * P
    ciclo = np.round((t - tc) / P).astype(int)
    # só a metade central do trânsito: entrada/saída e trânsitos cortados por
    # lacunas não puxam a média para cima
    dentro = np.abs(fase) < 0.25 * dur
    fora = (np.abs(fase) > 1.0 * dur) & (np.abs(fase) < 3.0 * dur)
    if ciclos_ok is not None:
        dentro &= ciclos_ok(ciclo)
        fora &= ciclos_ok(ciclo)
    if dentro.sum() < 3 or fora.sum() < 3:
        return None, 0
    return float(np.median(f[fora]) - np.mean(f[dentro])), len(np.unique(ciclo[dentro]))


def medir(t, f, e, P, dur, t0, raio_estrela):
    prof, n_tr = profundidade_em(t, f, P, t0, dur)
    prof = prof or 0.0
    fase = ((t - t0 + 0.5 * P) % P) - 0.5 * P
    n_in = int((np.abs(fase) < 0.5 * dur).sum())
    fora = np.abs(fase) > dur
    sig = ruido_em_blocos(t[fora], f[fora], dur) if fora.sum() > 50 else 0.0
    snr = float(prof / sig * np.sqrt(n_tr)) if sig > 0 and n_tr else 0.0
    # ímpar x par: uma binária eclipsante com o dobro do período alterna
    # profundidades. Mede cada trânsito separado e compara as médias usando a
    # variação real de um trânsito para outro como erro (mais honesto).
    por_ciclo = {}
    ciclo = np.round((t - t0) / P).astype(int)
    centro = np.abs(fase) < 0.25 * dur
    perto = (np.abs(fase) > dur) & (np.abs(fase) < 3 * dur)
    for c in np.unique(ciclo[centro]):
        dc, fc = centro & (ciclo == c), perto & (ciclo == c)
        if dc.sum() >= 2 and fc.sum() >= 5:
            por_ciclo[int(c)] = float(np.median(f[fc]) - np.mean(f[dc]))
    imp = np.array([v for c, v in por_ciclo.items() if c % 2])
    par = np.array([v for c, v in por_ciclo.items() if c % 2 == 0])
    pi = float(imp.mean()) if len(imp) else None
    pp = float(par.mean()) if len(par) else None
    imp_par = rel = None
    if len(imp) >= 2 and len(par) >= 2:
        err = np.sqrt(imp.var(ddof=1) / len(imp) + par.var(ddof=1) / len(par))
        if err > 0:
            imp_par = float(abs(pi - pp) / err)
            rel = float(abs(pi - pp) / max(abs(prof), 1e-9))
    elif pi is not None and pp is not None and sig > 0:   # poucos trânsitos: usa o ruído
        err = sig * np.sqrt(1 / max(len(imp), 1) + 1 / max(len(par), 1))
        imp_par = float(abs(pi - pp) / err)
        rel = float(abs(pi - pp) / max(abs(prof), 1e-9))
    # fase 0,5: estrela companheira passando atrás (eclipse secundário)
    ps, ns = profundidade_em(t, f, P, t0, dur, fase0=0.5)
    sec_sig = float(ps / (sig / np.sqrt(ns))) if ps is not None and ns and sig > 0 else None
    # forma: fora do trânsito a luz de um planeta é reta. Se logo ao lado do
    # "trânsito" o brilho ainda está bem abaixo do brilho longe dele, a queda
    # é uma onda contínua (manchas girando, binária de contato), não trânsito.
    longe = np.abs(fase) > 0.35 * P
    lado = (np.abs(fase) > dur) & (np.abs(fase) < min(3 * dur, 0.3 * P))
    forma = None
    if longe.sum() > 20 and lado.sum() > 20 and prof > 0:
        forma = float((np.median(f[longe]) - np.median(f[lado])) / prof)
    raio = (float(np.sqrt(max(prof, 0)) * raio_estrela * RAIO_SOL_EM_TERRAS)
            if raio_estrela else None)
    return {"periodo": P, "t0_btjd": t0, "t0": t0, "duracao_d": dur, "duracao_h": dur * 24,
            "profundidade": prof, "profundidade_ppm": prof * 1e6, "snr": snr,
            "pontos_em_transito": n_in, "n_transitos": n_tr,
            "prof_impar_ppm": None if pi is None else pi * 1e6,
            "prof_par_ppm": None if pp is None else pp * 1e6,
            "impar_par_sigma": imp_par, "impar_par_dif_rel": rel,
            "prof_fase05_ppm": None if ps is None else ps * 1e6,
            "secundario_sigma": sec_sig, "forma_onda": forma, "raio_terras": raio}


# --------------------------------------------------------------------------
# 4. Gráficos
# --------------------------------------------------------------------------
def graficos(pasta, tic, lc_bruta, lc_plana, sinais, pgs, conhecidos):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    cores = ["tab:red", "tab:orange", "tab:green", "tab:purple"]
    # (a) curva de luz
    fig, ax = plt.subplots(2, 1, figsize=(13, 6.5), sharex=True)
    ax[0].plot(lc_bruta.time.value, lc_bruta.flux.value, ",k", alpha=0.6)
    ax[0].set_ylabel("brilho (normalizado)")
    ax[0].set_title(f"TIC {tic} - curva de luz original (em cima) e achatada (embaixo)")
    ax[1].plot(lc_plana.time.value, lc_plana.flux.value, ",k", alpha=0.6)
    for k, s in enumerate(sinais):
        tt = s["t0"] + s["periodo"] * np.arange(
            np.floor((lc_plana.time.value.min() - s["t0"]) / s["periodo"]),
            np.ceil((lc_plana.time.value.max() - s["t0"]) / s["periodo"]) + 1)
        for x in tt:
            ax[1].axvline(x, color=cores[k % 4], alpha=0.25, lw=1)
    ax[1].set_ylabel("brilho achatado")
    ax[1].set_xlabel("tempo (dias, BTJD)")
    fig.tight_layout()
    fig.savefig(pasta / "1_curva_de_luz.png", dpi=110)
    plt.close(fig)

    # (b) periodogramas
    fig, axs = plt.subplots(len(pgs), 1, figsize=(13, 3.2 * len(pgs)), squeeze=False)
    for k, (pg, s) in enumerate(zip(pgs, sinais)):
        a = axs[k, 0]
        a.plot(pg.period, pg.power, "k", lw=0.6)
        a.axvline(s["periodo"], color=cores[k % 4], alpha=0.5, lw=3,
                  label=f"melhor: {s['periodo']:.4f} d")
        grupos = []  # junta nomes do mesmo objeto (ex.: "TOI 144.01" e "pi Men c")
        for nome, p in sorted(conhecidos, key=lambda x: x[1]):
            if grupos and abs(p - grupos[-1][1]) / p < 1e-3:
                grupos[-1][0].append(str(nome))
            else:
                grupos.append([[str(nome)], p])
        for nomes, p in grupos:
            nome = " / ".join(nomes)
            if pg.period.min() <= p <= pg.period.max():
                a.axvline(p, color="tab:blue", ls="--", lw=1)
                a.text(p, a.get_ylim()[1] * 0.9 if a.get_ylim()[1] else 1, f" {nome}",
                       color="tab:blue", fontsize=8, rotation=90, va="top")
        a.set_xscale("log")
        a.set_ylabel("força do sinal")
        a.legend(loc="upper right")
        a.set_title(f"Periodograma BLS - busca {k + 1}"
                    + (" (sinais anteriores escondidos)" if k else ""))
    axs[-1, 0].set_xlabel("período testado (dias)  -  azul tracejado = TOI/planeta já conhecido")
    fig.tight_layout()
    fig.savefig(pasta / "2_periodograma.png", dpi=110)
    plt.close(fig)

    # (c) curvas dobradas: geral, ímpar x par, fase 0,5
    t = lc_plana.time.value
    f = lc_plana.flux.value
    fig, axs = plt.subplots(len(sinais), 3, figsize=(15, 3.6 * len(sinais)), squeeze=False)
    for k, s in enumerate(sinais):
        P, t0, dur = s["periodo"], s["t0"], s["duracao_d"]
        fase_h = (((t - t0 + 0.5 * P) % P) - 0.5 * P) * 24
        ciclo = np.round((t - t0) / P).astype(int)
        jan = max(3 * dur * 24, 3)
        m = np.abs(fase_h) < jan
        def binned(x, y, nb=60):
            if len(x) < 5:
                return np.array([]), np.array([])
            ed = np.linspace(-jan, jan, nb + 1)
            idx = np.digitize(x, ed) - 1
            yy = np.array([np.median(y[idx == i]) if (idx == i).sum() else np.nan for i in range(nb)])
            return 0.5 * (ed[1:] + ed[:-1]), yy
        a = axs[k, 0]
        a.plot(fase_h[m], f[m], ".", color="0.6", ms=2)
        bx, by = binned(fase_h[m], f[m])
        a.plot(bx, by, "o", color=cores[k % 4], ms=4)
        a.axhline(1 - s["profundidade"], color=cores[k % 4], ls=":", lw=1)
        a.set_title(f"sinal {k + 1}: P={P:.4f} d, prof.={s['profundidade_ppm']:.0f} ppm, SNR~{s['snr']:.1f}")
        a.set_xlabel("horas desde o meio do trânsito")
        a.set_ylabel("brilho")
        a = axs[k, 1]
        for par, cor, rot in [(0, "tab:blue", "pares"), (1, "tab:red", "ímpares")]:
            mm = m & (ciclo % 2 == par)
            bx, by = binned(fase_h[mm], f[mm], 40)
            a.plot(bx, by, "o-", color=cor, ms=3, lw=0.8, label=rot)
        a.legend()
        a.set_title("ímpar x par (devem ter a mesma profundidade)")
        a.set_xlabel("horas desde o meio do trânsito")
        a = axs[k, 2]
        fase2 = (((t - t0) % P) - 0.5 * P) * 24
        m2 = np.abs(fase2) < jan
        a.plot(fase2[m2], f[m2], ".", color="0.6", ms=2)
        bx, by = binned(fase2[m2], f[m2])
        a.plot(bx, by, "o", color="k", ms=4)
        a.axhline(1 - s["profundidade"], color=cores[k % 4], ls=":", lw=1)
        a.set_title("meia órbita depois (eclipse secundário?)")
        a.set_xlabel("horas desde a fase 0,5")
        lo = 1 - 2.2 * s["profundidade"] - 3 * np.nanstd(f) / 5
        for a in axs[k]:
            a.set_ylim(min(lo, np.nanpercentile(f[m], 0.5)), np.nanpercentile(f[m], 99.5))
    fig.tight_layout()
    fig.savefig(pasta / "3_curva_dobrada.png", dpi=110)
    plt.close(fig)


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------
def classificar(s, info, conhecidos):
    alertas = []
    if s["snr"] < SNR_MINIMO:
        alertas.append(f"SNR {s['snr']:.1f} abaixo de {SNR_MINIMO}: provavelmente ruído")
    if s["n_transitos"] < 2:
        alertas.append("só 1 trânsito com dados: período não confirmado")
    if s.get("sde", 99) < SDE_MINIMO:
        alertas.append(f"pico do periodograma fraco (SDE {s['sde']:.1f} < {SDE_MINIMO})")
    if (s.get("impar_par_sigma") or 0) > 3 and (s.get("impar_par_dif_rel") or 0) > 0.2:
        alertas.append(f"ímpar e par diferem {s['impar_par_sigma']:.1f} sigma: cheiro de binária eclipsante")
    if s.get("secundario_sigma") is not None and s["secundario_sigma"] > 3:
        alertas.append(f"queda na fase 0,5 ({s['secundario_sigma']:.1f} sigma): cheiro de binária eclipsante")
    onda = (s.get("forma_onda") or 0) > 0.3
    if onda:
        alertas.append(f"queda sem fundo reto ({s['forma_onda']:.0%} da profundidade continua fora do "
                       "trânsito): parece variação contínua da estrela (manchas, rotação) ou binária de contato")
    if s.get("raio_terras") and s["raio_terras"] > 22:
        alertas.append(f"raio estimado {s['raio_terras']:.0f} R_Terra: grande demais para planeta")
    if info.get("contaminacao") and info["contaminacao"] > 0.2:
        alertas.append(f"contaminação TIC {info['contaminacao']:.2f}: estrelas vizinhas dentro do pixel")
    hit = comparar(s["periodo"], conhecidos)
    if hit:
        nome, rel, p = hit
        status = f"REDESCOBERTA de {nome} (P conhecido {p:.4f} d; achado = {rel})"
    elif s["snr"] < SNR_MINIMO or s.get("sde", 99) < SDE_MINIMO:
        status = "nada significativo"
    elif onda:
        status = "VARIAÇÃO DA ESTRELA, não trânsito"
    elif info["tois"] or info["confirmados"]:
        status = "SINAL NÃO LISTADO numa estrela que já tem TOI/planeta - conferir com cuidado"
    else:
        status = "CANDIDATO NOVO (ainda não vetado)"
    if alertas and status.startswith("CANDIDATO"):
        status += " com alertas"
    return status, alertas


def main():
    ap = argparse.ArgumentParser(description="Busca trânsitos numa estrela TESS (por TIC ID).")
    ap.add_argument("tic", help="TIC ID, ex.: 261136679 ou 'TIC 261136679'")
    ap.add_argument("--autor", default="auto", choices=["auto", "SPOC", "QLP"],
                    help="pipeline: SPOC (2 min) ou QLP (imagens cheias). auto = SPOC, senão QLP")
    ap.add_argument("--max-setores", type=int, default=4, help="quantos setores baixar (padrão 4)")
    ap.add_argument("--sinais", type=int, default=2, help="quantos sinais procurar em sequência")
    ap.add_argument("--pmin", type=float, default=0.5, help="período mínimo (dias)")
    ap.add_argument("--pmax", type=float, default=None, help="período máximo (dias)")
    a = ap.parse_args()

    tic = int(str(a.tic).upper().replace("TIC", "").strip())
    pasta = RESULTADOS / f"TIC{tic}"
    pasta.mkdir(parents=True, exist_ok=True)
    DADOS.mkdir(exist_ok=True)

    log(f"=== TIC {tic} ===")
    log("consultando ExoFOP / NASA Exoplanet Archive...")
    info = consultar_catalogos(tic)
    conhecidos = periodos_conhecidos(info)
    log(f"  TOIs: {[t['nome'] for t in info['tois']] or 'nenhum'} | CTOIs: "
        f"{[c['nome'] for c in info['ctois']] or 'nenhum'} | confirmados: {info['confirmados'] or 'nenhum'}")
    log(f"  estrela: Tmag={info['tmag']}, Teff={info['teff']} K, raio={info['raio_estrela']} R_Sol")

    lc_bruta, autor, setores = baixar_curva(tic, a.autor, a.max_setores, info["ra"], info["dec"])
    lc_plana, janela, dt = limpar(lc_bruta)
    log(f"  {len(lc_plana)} pontos após limpeza (cadência {dt * 1440:.1f} min, janela flatten {janela} pts)")

    # BLS em dados binados a 10 min (mesmo resultado, bem mais leve)
    lc_bls = lc_plana.bin(time_bin_size=10 / 1440) if dt < 9 / 1440 else lc_plana
    lc_bls = lc_bls.remove_nans()
    t = lc_bls.time.value
    f = np.asarray(lc_bls.flux.value, float)
    e = np.asarray(lc_bls.flux_err.value, float)
    if not np.isfinite(e).all() or (e <= 0).any():
        e = np.full_like(f, 1.4826 * np.median(np.abs(f - np.median(f))))
    base = t.max() - t.min()
    pmax = a.pmax or min(base / 2.0, 40.0)
    duracoes = np.array([0.03, 0.05, 0.08, 0.12, 0.17, 0.25])
    duracoes = duracoes[duracoes < a.pmin * 0.5]

    mascara = np.zeros(len(t), bool)
    achados, pgs = [], []
    for k in range(a.sinais):
        log(f"busca {k + 1}/{a.sinais}")
        ok = ~mascara
        bls, pg = rodar_bls(t[ok], f[ok], e[ok], a.pmin, pmax, duracoes)
        i = int(np.argmax(pg.power))
        pw = np.asarray(pg.power)
        sde = float((pw[i] - pw.mean()) / pw.std())   # quão acima do "chão" está o pico
        achados.append((float(pg.period[i]), float(pg.duration[i]), float(pg.transit_time[i]), sde))
        pgs.append(pg)
        mascara |= bls.transit_mask(t, float(pg.period[i]), 2 * float(pg.duration[i]),
                                    float(pg.transit_time[i]))

    # 2a passada: achata de novo PROTEGENDO os trânsitos achados (o flatten
    # não "come" parte do trânsito) e mede tudo nessa curva melhor.
    import lightkurve as lk  # noqa: F401
    masc_bruta = np.zeros(len(lc_bruta), bool)
    for P, dur, t0, _ in achados:
        masc_bruta |= lc_bruta.create_transit_mask(period=P, duration=2 * dur, transit_time=t0)
    lc_plana1 = lc_plana
    if masc_bruta.mean() > 0.4:
        log("  2a passada pulada: a máscara cobriria quase tudo (período curto demais)")
    else:
        try:
            lc_plana, _, _ = limpar(lc_bruta, mascara=masc_bruta)
        except ValueError as erro:
            # um trecho inteiro ficou mascarado: fica com a 1a passada
            log(f"  2a passada falhou ({erro}); usando a 1a")
            lc_plana = lc_plana1
    lc_m = lc_plana.bin(time_bin_size=10 / 1440) if dt < 9 / 1440 else lc_plana
    lc_m = lc_m.remove_nans()
    tm, fm = lc_m.time.value, np.asarray(lc_m.flux.value, float)
    em = np.asarray(lc_m.flux_err.value, float)
    if not np.isfinite(em).all() or (em <= 0).any():
        em = np.full_like(fm, 1.4826 * np.median(np.abs(fm - np.median(fm))))
    sinais = []
    outros = np.zeros(len(tm), bool)
    for k, (P, dur, t0, sde) in enumerate(achados):
        ok = ~outros
        s = medir(tm[ok], fm[ok], em[ok], P, dur, t0, info["raio_estrela"])
        s["busca"] = k + 1
        s["sde"] = sde
        s["status"], s["alertas"] = classificar(s, info, conhecidos)
        # mesmo objeto de novo? (múltiplo ou fração do período de um sinal anterior)
        anteriores = [(f"sinal {j + 1}", x["periodo"]) for j, x in enumerate(sinais)]
        eco = comparar(P, anteriores) if anteriores else None
        if eco and not s["status"].startswith("REDESCOBERTA"):
            s["status"] = f"ECO do {eco[0]} ({eco[1]}): mesmo fenômeno, não é outro objeto"
        sinais.append(s)
        outros |= np.abs(((tm - t0 + 0.5 * P) % P) - 0.5 * P) < dur

    log("gerando gráficos...")
    graficos(pasta, tic, lc_bruta, lc_plana, sinais, pgs, conhecidos)

    # resumo
    linhas = [f"TIC {tic}  |  dados: {autor}, setores {setores}  |  {len(lc_plana)} pontos",
              f"nomes: {info['nomes'][:150]}",
              f"conhecidos: TOIs={[t['nome'] for t in info['tois']]}, CTOIs={[c['nome'] for c in info['ctois']]}, "
              f"confirmados={info['confirmados']}",
              f"estrela: Tmag={info['tmag']}  Teff={info['teff']} K  raio={info['raio_estrela']} R_Sol  "
              f"contaminação={info['contaminacao']}", ""]
    for s in sinais:
        linhas += [f"Sinal {s['busca']}: período {s['periodo']:.5f} d | profundidade {s['profundidade_ppm']:.0f} ppm "
                   f"| duração {s['duracao_h']:.2f} h | SNR ~{s['snr']:.1f} | SDE {s['sde']:.1f} | trânsitos com dados {s['n_transitos']}"
                   + (f" | raio ~{s['raio_terras']:.1f} R_Terra" if s["raio_terras"] else ""),
                   f"   => {s['status']}"]
        linhas += [f"   ! {x}" for x in s["alertas"]]
    texto = "\n".join(linhas)
    print("\n" + texto + "\n")
    (pasta / "resumo.txt").write_text(texto + "\n", encoding="utf-8")
    (pasta / "resumo.json").write_text(json.dumps(
        {"tic": tic, "autor": autor, "setores": setores, "catalogo": info, "sinais": sinais},
        ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    reg = RESULTADOS / "registro.csv"
    novo = not reg.exists()
    with reg.open("a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if novo:
            w.writerow(["data", "tic", "autor", "setores", "sinal", "periodo_d", "prof_ppm",
                        "duracao_h", "snr", "status"])
        for s in sinais:
            w.writerow([time.strftime("%Y-%m-%d %H:%M"), tic, autor, " ".join(map(str, setores)),
                        s["busca"], f"{s['periodo']:.5f}", f"{s['profundidade_ppm']:.0f}",
                        f"{s['duracao_h']:.2f}", f"{s['snr']:.1f}", s["status"]])
    log(f"pronto: {pasta}/ (1_curva_de_luz.png, 2_periodograma.png, 3_curva_dobrada.png, resumo.txt)")


if __name__ == "__main__":
    sys.exit(main())
