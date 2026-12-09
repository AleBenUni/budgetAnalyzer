"""Motore budgetAnalyzer."""

import math
import re
from copy import deepcopy

SECTIONS = (
    ("A", "Ricavi (A)", "A) TOTALE RICAVI PRODUZIONE"),
    ("B", "Materie Prime (B)", "B) TOTALE COSTI MATERIE PRIME"),
    ("C", "Costi Variabili (C)", "C) COSTI VARIABILI DI PRODUZIONE"),
    ("D", "Costi di Vendita (D)", "D) TOTALE COSTI DI VENDITA"),
    ("F", "Costi Fissi Prod. (F)", "F) TOTALE COSTI FISSI DI PRODUZIONE"),
    ("G", "Struttura Comm./Amm.va (G)", "G) TOTALE COSTI STRUTTURA COMM./AMM.VA"),
    ("I", "Ammortamenti (I)", "I) TOTALE AMMORTAMENTI"),
    ("M", "Gestione Finanziaria (M)", "M) ONERI E PROVENTI FINANZIARI NETTI"),
    ("O", "Gestione Straordinaria (O)", "O) ONERI E PROVENTI STRAORDINARI NETTI"),
)
SECTION_CODES = {code for code, _, _ in SECTIONS}
COST_SECTIONS = {"B", "C", "D", "F", "G", "I", "M", "O"}

# Basi 2021 delle voci indicizzate all'inflazione costi fissi
INFLATION_2021 = {
    "c_materiali": -150_000.0,
    "f_altri_oneri_pers": -300_000.0,
    "f_assicurazioni": -148_000.0,
    "f_consulenze_tec": -302_000.0,
    "f_godimento_terzi": -207_000.0,
    "g_consulenze_amm": -550_000.0,
    "g_spese_ufficio": -300_000.0,
    "g_imposte_tasse": -100_000.0,
}

DEMO_PARAMS = {
    "var_metano_pct": 14.0,
    "var_ee_pct": 11.0,
    "costo_co2": 71.0,
    "quote_pagamento_pct": 25.0,
    "cambio_usd_eur": 0.91776,
    "dazio_mp_pct": 6.5,
    "provvigioni_pct": 2.0,
    "inflaz_costi_fissi_pct": 2.5,
    "prodotti_venduti_t": 34_182.75,
    "emulsioni_prodotte_t": 43_868.33,
    "vapore_prodotto_t": 31_827.17,
    "aliquota_imposte_pct": 30.0,
}

DEMO_ROWS = [
    # A) Ricavi
    {"id": "a_ricavi_pf", "section": "A", "voce": "Ricavi delle vendite di prodotti finiti", "consuntivo": 61294659.02, "budget": 69107301.05, "note": "PF + trasporto − premio"},
    {"id": "a_ricavi_mp", "section": "A", "voce": "Ricavi vendite materie prime - Riaddebiti MP a Gamma", "consuntivo": 528226.63, "budget": 196584.24, "note": "Foglio2 (MP)"},
    {"id": "a_ricavi_pcl", "section": "A", "voce": "Ricavi conto lavorazione - Gamma e Polikemia", "consuntivo": 1877590.35, "budget": 2489618.96, "note": "Foglio2 (PCL)"},
    {"id": "a_altri_ricavi", "section": "A", "voce": "Altri ricavi e lavori in economia", "consuntivo": 120000.0, "budget": 0.0, "note": "Non ipotizzati"},
    {"id": "a_var_pf", "section": "A", "voce": "Variazione prodotti finiti", "consuntivo": 500000.0, "budget": 0.0, "note": "Prodotto = venduto"},
    # B) Materie prime
    {"id": "b_acquisto_mp", "section": "B", "voce": "Acquisto materie prime", "consuntivo": -49370805.52, "budget": -52763786.47, "note": "CMP + cambio USD + dazio 6,5%"},
    {"id": "b_var_scorte", "section": "B", "voce": "Variazione scorte", "consuntivo": 2500000.0, "budget": 0.0, "note": "Prodotto = venduto"},
    # C) Costi variabili
    {"id": "c_energia", "section": "C", "voce": "Costo energia totale", "consuntivo": -5167840.01, "budget": -4992847.62, "note": "Da + Calcolo Energia"},
    {"id": "c_materiali", "section": "C", "voce": "Materiali di consumo", "consuntivo": -175000.0, "budget": -153750.0, "note": "+2,5% vs 2021"},
    {"id": "c_smaltimento", "section": "C", "voce": "Pulizia e smaltimento rifiuti", "consuntivo": -519959.95, "budget": -449211.75, "note": "10,24 €/t emulsioni"},
    # D) Costi di vendita
    {"id": "d_trasporti", "section": "D", "voce": "Trasporti e oneri di vendita + acquisto", "consuntivo": -1000000.0, "budget": -1476694.78, "note": "40 € × 1,08 / t"},
    {"id": "d_provvigioni", "section": "D", "voce": "Costo di vendita - Provvigioni - Enasarco", "consuntivo": -550000.0, "budget": -881789.37, "note": "2% su polveri"},
    # F) Costi fissi di produzione
    {"id": "f_personale", "section": "F", "voce": "Costo del personale", "consuntivo": -5650000.0, "budget": -5575785.91, "note": "2021 − 50×100×13"},
    {"id": "f_manutenzioni", "section": "F", "voce": "Manutenzioni", "consuntivo": -1100000.0, "budget": -1050000.0, "note": "2021 + 150.000 (risparmio)"},
    {"id": "f_altri_oneri_pers", "section": "F", "voce": "Altri oneri del personale", "consuntivo": -305000.0, "budget": -307500.0, "note": "+2,5% vs 2021"},
    {"id": "f_assicurazioni", "section": "F", "voce": "Assicurazioni", "consuntivo": -145000.0, "budget": -151700.0, "note": "+2,5% vs 2021"},
    {"id": "f_consulenze_tec", "section": "F", "voce": "Consulenze tecniche e canoni acque", "consuntivo": -307000.0, "budget": -309550.0, "note": "+2,5% vs 2021"},
    {"id": "f_godimento_terzi", "section": "F", "voce": "Costo per godimento di beni di terzi", "consuntivo": -209500.0, "budget": -212175.0, "note": "+2,5% vs 2021"},
    # G) Struttura comm./amm.va
    {"id": "g_consulenze_amm", "section": "G", "voce": "Consulenze e amministratori", "consuntivo": -556000.0, "budget": -563750.0, "note": "+2,5% vs 2021"},
    {"id": "g_spese_ufficio", "section": "G", "voce": "Spese ufficio varie e oneri diversi di gestione", "consuntivo": -297000.0, "budget": -307500.0, "note": "+2,5% vs 2021"},
    {"id": "g_imposte_tasse", "section": "G", "voce": "Imposte e tasse varie non sul reddito", "consuntivo": -98000.0, "budget": -102500.0, "note": "+2,5% vs 2021"},
    # I) Ammortamenti
    {"id": "i_immateriali", "section": "I", "voce": "Ammortamenti immobilizzazioni immateriali", "consuntivo": -190000.0, "budget": -275000.0, "note": "2021 + 10% su 750k"},
    {"id": "i_materiali", "section": "I", "voce": "Ammortamenti immobilizzazioni materiali", "consuntivo": -810000.0, "budget": -750000.0, "note": "Valore 2021"},
    {"id": "i_svalutazione", "section": "I", "voce": "Svalutazione crediti", "consuntivo": -25000.0, "budget": 0.0, "note": ""},
    # M) Gestione finanziaria
    {"id": "m_oneri_fin", "section": "M", "voce": "Oneri finanziari", "consuntivo": -140133.04, "budget": -87500.0, "note": "3.000.000 × 5% × 7/12"},
    {"id": "m_proventi_fin", "section": "M", "voce": "Proventi finanziari", "consuntivo": 3543.62, "budget": 0.0, "note": ""},
    # O) Gestione straordinaria
    {"id": "o_oneri_str", "section": "O", "voce": "Oneri straordinari", "consuntivo": -130503.97, "budget": 0.0, "note": "Non ipotizzati"},
    {"id": "o_proventi_str", "section": "O", "voce": "Proventi straordinari", "consuntivo": 0.0, "budget": 0.0, "note": ""},
    {"id": "o_svalutazioni", "section": "O", "voce": "Svalutazioni e accantonamenti", "consuntivo": 0.0, "budget": 0.0, "note": ""},
]

DEMO_FAMILIES = [
    {"code": "PF_P_EUR", "label": "PF Polveri (EUR)", "p_cur": "EUR", "c_cur": "EUR", "has_duty": False, "q_bgt": 11185.677, "q_cons": 8595.271, "r_bgt": 33908225.62, "r_cons": 17588798.76, "c_bgt": 23520413.76, "c_cons": 12630937.80},
    {"code": "PF_P_USD", "label": "PF Polveri (USD)", "p_cur": "USD", "c_cur": "EUR", "has_duty": False, "q_bgt": 3439.006, "q_cons": 10047.475, "r_bgt": 11093578.94, "r_cons": 21856217.75, "c_bgt": 7873265.18, "c_cons": 15114819.16},
    {"code": "PF_A_EUR", "label": "PF Acriliche (EUR)", "p_cur": "EUR", "c_cur": "EUR", "has_duty": False, "q_bgt": 8134.84499, "q_cons": 7942.143, "r_bgt": 13420823.33, "r_cons": 11624714.34, "c_bgt": 10019254.46, "c_cons": 9039792.71},
    {"code": "PF_A_USD", "label": "PF Acriliche (USD)", "p_cur": "USD", "c_cur": "EUR", "has_duty": False, "q_bgt": 1520.364, "q_cons": 1785.115, "r_bgt": 2528407.44, "r_cons": 2129691.81, "c_bgt": 1978613.89, "c_cons": 2102191.11},
    {"code": "PF_V_EUR", "label": "PF Viniliche (EUR)", "p_cur": "EUR", "c_cur": "EUR", "has_duty": False, "q_bgt": 5264.509, "q_cons": 5751.016, "r_bgt": 8132587.58, "r_cons": 7115299.96, "c_bgt": 6204011.03, "c_cons": 5017310.57},
    {"code": "PF_V_USD", "label": "PF Viniliche (USD)", "p_cur": "USD", "c_cur": "EUR", "has_duty": False, "q_bgt": 1205.493, "q_cons": 941.968, "r_bgt": 1467401.24, "r_cons": 912978.89, "c_bgt": 1123626.11, "c_cons": 690768.56},
    {"code": "PCL", "label": "Conto Lavorazione (PCL)", "p_cur": "EUR", "c_cur": "EUR", "has_duty": False, "q_bgt": 3319.903, "q_cons": 3223.711, "r_bgt": 2489618.962, "r_cons": 1877590.352, "c_bgt": 1908077.849, "c_cons": 1905226.978},
    {"code": "MP_EUR", "label": "Materie Prime (EUR)", "p_cur": "EUR", "c_cur": "EUR", "has_duty": False, "q_bgt": 57.97752, "q_cons": 70.50704, "r_bgt": 127970.4919, "r_cons": 97484.11, "c_bgt": 89579.343, "c_cons": 68238.87},
    {"code": "MP_USD", "label": "Materie Prime (USD + Dazio)", "p_cur": "EUR", "c_cur": "USD", "has_duty": True, "q_bgt": 54.975, "q_cons": 170.06751, "r_bgt": 68613.75, "r_cons": 430742.5155, "c_bgt": 48029.625, "c_cons": 301519.7678},
]
DEMO_RAW_FAM = {f["code"]: f for f in DEMO_FAMILIES}
DEMO_EXACT_VOLS = {
    "prodotti_venduti_t": 34_182.74951,
    "emulsioni_prodotte_t": 43_868.3346,
    "vapore_prodotto_t": 31_827.165148,
}


def _fx_factors(f, params):
    """Restituisce (fx_ricavi, fx_costi, molt_dazio) dalle valute P/C e dalla spunta dazio."""
    p = params or {}
    rate = max(0.0, p.get("cambio_usd_eur", 1.0))
    fx_rev = rate if f.get("p_cur") == "USD" else 1.0
    fx_cost = rate if f.get("c_cur") == "USD" else 1.0
    duty = 1.0 + (max(0.0, p.get("dazio_mp_pct", 0.0)) / 100.0) if f.get("has_duty") else 1.0
    return fx_rev, fx_cost, duty


def _eff_fam(f, mode="empty", params=None):
    """Restituisce volumi, ricavi e costi in EUR (applicando cambio USD→EUR e dazio live)."""
    raw = DEMO_RAW_FAM.get(f["code"]) if mode == "demo" else None
    if raw:
        qb_same = round(f["q_bgt"], 2) == round(raw["q_bgt"], 2)
        pb_same = round(f["p_bgt"], 2) == round(raw["r_bgt"] / raw["q_bgt"], 2)
        cb_same = round(f["c_bgt"], 2) == round(raw["c_bgt"] / raw["q_bgt"], 2)
        qc_same = round(f["q_cons"], 2) == round(raw["q_cons"], 2)
        pc_same = round(f["p_cons"], 2) == round(raw["r_cons"] / raw["q_cons"], 2)
        qb = raw["q_bgt"] if qb_same else f["q_bgt"]
        qc = raw["q_cons"] if qc_same else f["q_cons"]
        rb_native = raw["r_bgt"] if (qb_same and pb_same) else f["q_bgt"] * f["p_bgt"]
        cb_native = raw["c_bgt"] if (qb_same and cb_same) else f["q_bgt"] * f["c_bgt"]
        rc_eur = raw["r_cons"] if (qc_same and pc_same) else f["q_cons"] * f["p_cons"]
    else:
        qb, qc = f["q_bgt"], f["q_cons"]
        rb_native = f["q_bgt"] * f["p_bgt"]
        cb_native = f["q_bgt"] * f["c_bgt"]
        rc_eur = f["q_cons"] * f["p_cons"]
    fx_rev, fx_cost, duty = _fx_factors(f, params)
    return qb, qc, rb_native * fx_rev, cb_native * fx_cost * duty, rc_eur


def _demo_group_sums(eff):
    """Aggrega volumi (q_b, q_c) e ricavi Bgt per macro-famiglia FAR Polymers."""
    groups = ("PF_P", "PF_A", "PF_V", "PCL", "MP")
    q_b = {g: 0.0 for g in groups}
    q_c = {g: 0.0 for g in groups}
    rev = {g: 0.0 for g in groups}
    extra_q, extra_rev = 0.0, 0.0
    for code, vals in eff.items():
        matched = next((g for g in groups if code == g or code.startswith(g + "_")), None)
        if matched:
            q_b[matched] += vals[0]
            q_c[matched] += vals[1]
            rev[matched] += vals[2]
        else:
            extra_q += vals[0]
            extra_rev += vals[2]
    return q_b, q_c, rev, extra_q, extra_rev


def _eff_vol(params, key, mode="empty"):
    """Preserva il volume esatto Excel su /demo finché l'input arrotondato non viene modificato."""
    val = params[key]
    if mode == "demo" and key in DEMO_EXACT_VOLS and round(val, 2) == DEMO_PARAMS[key]:
        return DEMO_EXACT_VOLS[key]
    return val


def parse_number(value, default=0.0):
    """Pulisce e converte numeri italiani ('69.107.301', '+14,0', '0,91776') o standard in float."""
    if value is None or isinstance(value, bool):
        return default
    if isinstance(value, (int, float)):
        return float(value)

    text = re.sub(r"[^0-9+\-,.]", "", str(value))
    if not text:
        return default

    # Mantiene l'eventuale segno solo all'inizio
    sign = "-" if text[0] == "-" else ""
    text = text.lstrip("+-").replace("+", "").replace("-", "")
    if not text:
        return default

    if "," in text and "." in text:
        text = text.replace(".", "").replace(",", ".") if text.rfind(",") > text.rfind(".") else text.replace(",", "")
    elif "," in text:
        head, tail = text.rsplit(",", 1)
        text = head.replace(",", "") + "." + tail
    elif text.count(".") > 1:
        text = text.replace(".", "")
    elif "." in text:
        head, tail = text.split(".", 1)
        if len(tail) == 3 and head.isdigit() and tail.isdigit() and head != "0":
            text = head + tail

    try:
        return float(sign + text)
    except ValueError:
        return default


def format_it(value, decimals=2):
    """Formatta un numero in stile italiano (es. -52.763.786,47)."""
    val = round(float(value), decimals)
    if val == 0:
        val = 0.0
    if decimals == 0:
        return f"{int(round(val)):,}".replace(",", ".")
    return f"{val:,.{decimals}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def get_demo_families():
    """Restituisce le famiglie di /demo separate per valuta (EUR/USD) e dazio, da Foglio2."""
    return [
        {
            "code": f["code"],
            "label": f["label"],
            "p_cur": f["p_cur"],
            "c_cur": f["c_cur"],
            "has_duty": f["has_duty"],
            "q_cons": round(f["q_cons"], 2),
            "p_cons": round(f["r_cons"] / f["q_cons"], 2),
            "c_cons": round(f["c_cons"] / f["q_cons"], 2),
            "q_bgt": round(f["q_bgt"], 2),
            "p_bgt": round(f["r_bgt"] / f["q_bgt"], 2),
            "c_bgt": round(f["c_bgt"] / f["q_bgt"], 2),
        }
        for f in DEMO_FAMILIES
    ]


def get_empty_state():
    """Stato iniziale vuoto per '/': 1 riga vuota per sezione A-O e 1 famiglia vuota."""
    rows = [
        {"id": f"row_{code.lower()}_1", "section": code, "voce": "", "consuntivo": 0.0, "budget": 0.0, "note": ""}
        for code, _, _ in SECTIONS
    ]
    params = {k: 0.0 for k in DEMO_PARAMS}
    params["cambio_usd_eur"] = 0.92
    params["aliquota_imposte_pct"] = 30.0
    families = [
        {
            "code": "fam_1",
            "label": "",
            "p_cur": "EUR",
            "c_cur": "EUR",
            "has_duty": False,
            "q_cons": 0.0,
            "p_cons": 0.0,
            "c_cons": 0.0,
            "q_bgt": 0.0,
            "p_bgt": 0.0,
            "c_bgt": 0.0,
        }
    ]
    return {"mode": "empty", "rows": rows, "params": params, "custom_calcs": [], "families": families}


def get_demo_state():
    """Stato precompilato per '/demo' con i dati di FAR Polymers s.r.l. 2022."""
    return {
        "mode": "demo",
        "rows": deepcopy(DEMO_ROWS),
        "params": deepcopy(DEMO_PARAMS),
        "custom_calcs": [],
        "families": get_demo_families(),
    }


def normalize_families(raw_families, mode="empty"):
    """Normalizza l'elenco delle famiglie ricevute dal form (valido su / e /demo)."""
    if raw_families is None:
        return get_demo_families() if mode == "demo" else get_empty_state()["families"]
    demo_by_code = {f["code"]: f for f in get_demo_families()}
    out = []
    for i, src in enumerate(raw_families):
        if not isinstance(src, dict):
            continue
        code = str(src.get("code") or f"fam_{i + 1}").strip()
        base = demo_by_code.get(code, {"c_cons": 0.0})
        p_cur = str(src.get("p_cur", "EUR")).strip().upper()
        c_cur = str(src.get("c_cur", "EUR")).strip().upper()
        out.append({
            "code": code,
            "label": str(src.get("label", "")).strip(),
            "p_cur": "USD" if p_cur == "USD" else "EUR",
            "c_cur": "USD" if c_cur == "USD" else "EUR",
            "has_duty": bool(src.get("has_duty", False)),
            "q_cons": max(0.0, parse_number(src.get("q_cons"), 0.0)),
            "p_cons": max(0.0, parse_number(src.get("p_cons"), 0.0)),
            "c_cons": max(0.0, parse_number(src.get("c_cons"), base["c_cons"])),
            "q_bgt": max(0.0, parse_number(src.get("q_bgt"), 0.0)),
            "p_bgt": max(0.0, parse_number(src.get("p_bgt"), 0.0)),
            "c_bgt": max(0.0, parse_number(src.get("c_bgt"), 0.0)),
        })
    return out


def normalize_params(raw_params, mode="demo"):
    base = DEMO_PARAMS if mode == "demo" else get_empty_state()["params"]
    source = raw_params or {}
    return {k: parse_number(source.get(k), default) for k, default in base.items()}


def normalize_rows(raw_rows):
    rows = []
    for i, r in enumerate(raw_rows or []):
        sec = str(r.get("section", "")).strip().upper()
        if sec not in SECTION_CODES:
            continue
        rows.append({
            "id": str(r.get("id") or f"row_{sec.lower()}_{i + 1}").strip(),
            "section": sec,
            "voce": str(r.get("voce", "")).strip(),
            "consuntivo": parse_number(r.get("consuntivo"), 0.0),
            "budget": parse_number(r.get("budget"), 0.0),
            "note": str(r.get("note", "")).strip(),
        })
    return rows


def compute_energy(params, smc=None, kwh=None, vapore=None, mode="demo"):
    """Calcola dettaglio e totale costo energia a Budget (Metano + EE + CO2)."""
    if smc is None:
        smc = 4_565_221.57775 if mode == "demo" else 0.0
    if kwh is None:
        kwh = 8_044_431.25595 if mode == "demo" else 0.0
    if vapore is None:
        vapore = _eff_vol(params, "vapore_prodotto_t", mode=mode)
    metano = (3_950_000.0 * 0.59 / 4_300_000.0) * (1 + params["var_metano_pct"] / 100) * smc
    ee = (3_950_000.0 * 0.41 / 8_997_222.22) * (1 + params["var_ee_pct"] / 100) * kwh
    co2 = vapore * (params["quote_pagamento_pct"] / 100) * params["costo_co2"]
    return {
        "metano": round(metano, 2),
        "ee": round(ee, 2),
        "co2": round(co2, 2),
        "totale": round(-(metano + ee + co2), 2),
    }


def apply_families(rows, params, families, mode="empty"):
    """Propaga il Budget per famiglia (già convertito per valuta e dazio) su volumi, ricavi e costi CE."""
    if not families:
        return rows, params, compute_energy(params, mode=mode)

    updated_rows = deepcopy(rows)
    updated_params = deepcopy(params)
    by_id = {r["id"]: r for r in updated_rows}
    eff = {f["code"]: _eff_fam(f, mode=mode, params=updated_params) for f in families}
    tot_cost = sum(v[3] for v in eff.values())

    # Modalità FAR Polymers (/demo): tutto calcolato live dalle famiglie (inclusi cambio USD e dazio)
    if mode == "demo":
        q_g, _, rev_g, extra_q, extra_rev = _demo_group_sums(eff)
        prod_venduti = sum(q_g.values()) + extra_q
        emulsioni = q_g["PF_A"] + q_g["PCL"] + q_g["PF_V"] + 1.67 * q_g["PF_P"]
        reparto_a = q_g["PF_A"] + q_g["PCL"]
        reparto_v = q_g["PF_V"] + 1.67 * q_g["PF_P"]
        vapore = reparto_a * (80.0 / 86.0) + reparto_v * (55.0 / 86.0)
        smc = reparto_a * 80.0 + reparto_v * 55.0 + q_g["PF_P"] * 125.0
        kwh = reparto_a * 65.0 + reparto_v * 60.0 + q_g["PF_P"] * 140.0 + 3_300_000.0

        updated_params["prodotti_venduti_t"] = round(prod_venduti, 2)
        updated_params["emulsioni_prodotte_t"] = round(emulsioni, 2)
        updated_params["vapore_prodotto_t"] = round(vapore, 2)
        energy = compute_energy(updated_params, smc=smc, kwh=kwh, vapore=vapore, mode=mode)

        ce_updates = {
            "a_ricavi_pf": round(rev_g["PF_P"] + rev_g["PF_A"] + rev_g["PF_V"] + extra_rev + 25_000.0 - 227_771.85, 2),
            "a_ricavi_mp": round(rev_g["MP"], 2),
            "a_ricavi_pcl": round(rev_g["PCL"], 2),
            "b_acquisto_mp": round(-tot_cost, 2),
            "c_energia": energy["totale"],
            "c_smaltimento": round(-10.24 * emulsioni, 2),
            "d_trasporti": round(-40.0 * 1.08 * prod_venduti, 2),
            "d_provvigioni": round(-rev_g["PF_P"] * (updated_params["provvigioni_pct"] / 100), 2),
        }
        for row_id, val in ce_updates.items():
            if row_id in by_id:
                by_id[row_id]["budget"] = val
        return updated_rows, updated_params, energy

    # Modalità generica (/): scrive totale Ricavi Bgt su prima riga A e -Costi MP Bgt su prima riga B
    updated_params["prodotti_venduti_t"] = round(sum(v[0] for v in eff.values()), 2)
    tot_rev = round(sum(v[2] for v in eff.values()), 2)
    tot_cost_neg = round(-tot_cost, 2)
    first_a = next((r for r in updated_rows if r["section"] == "A"), None)
    first_b = next((r for r in updated_rows if r["section"] == "B"), None)
    if first_a is not None:
        first_a["budget"] = tot_rev
    elif tot_rev:
        updated_rows.insert(0, {"id": "row_a_auto", "section": "A", "voce": "Ricavi vendite", "consuntivo": 0.0, "budget": tot_rev, "note": "Da famiglie"})
    if first_b is not None:
        first_b["budget"] = tot_cost_neg
    elif tot_cost_neg:
        updated_rows.append({"id": "row_b_auto", "section": "B", "voce": "Acquisto materie prime", "consuntivo": 0.0, "budget": tot_cost_neg, "note": "Da famiglie"})
    return updated_rows, updated_params, compute_energy(updated_params, mode=mode)


def apply_parameters(rows, params, custom_calcs=None, families=None, mode="demo"):
    """Applica i parametri di '+ Calcolo' (inclusi cambio USD e dazio live dalle famiglie) e '+ Nuovo calcolo'."""
    updated = deepcopy(rows)
    by_id = {r["id"]: r for r in updated}
    eff = {f["code"]: _eff_fam(f, mode=mode, params=params) for f in (families or [])}

    if mode == "demo":
        q_g, _, rev_g, _, extra_rev = _demo_group_sums(eff)
        reparto_a = q_g["PF_A"] + q_g["PCL"]
        reparto_v = q_g["PF_V"] + 1.67 * q_g["PF_P"]
        smc = reparto_a * 80.0 + reparto_v * 55.0 + q_g["PF_P"] * 125.0
        kwh = reparto_a * 65.0 + reparto_v * 60.0 + q_g["PF_P"] * 140.0 + 3_300_000.0
        energy = compute_energy(params, smc=smc, kwh=kwh, mode=mode)

        emulsioni_eff = _eff_vol(params, "emulsioni_prodotte_t", mode=mode)
        venduti_eff = _eff_vol(params, "prodotti_venduti_t", mode=mode)
        updates = {
            "a_ricavi_pf": round(rev_g["PF_P"] + rev_g["PF_A"] + rev_g["PF_V"] + extra_rev + 25_000.0 - 227_771.85, 2),
            "a_ricavi_mp": round(rev_g["MP"], 2),
            "a_ricavi_pcl": round(rev_g["PCL"], 2),
            "b_acquisto_mp": round(-sum(v[3] for v in eff.values()), 2),
            "c_energia": energy["totale"],
            "c_smaltimento": round(-10.24 * emulsioni_eff, 2),
            "d_trasporti": round(-40.0 * 1.08 * venduti_eff, 2),
            "d_provvigioni": round(-rev_g["PF_P"] * (params["provvigioni_pct"] / 100), 2),
        }
        inflaz = 1 + params["inflaz_costi_fissi_pct"] / 100
        for row_id, base_2021 in INFLATION_2021.items():
            updates[row_id] = round(base_2021 * inflaz, 2)
        for row_id, val in updates.items():
            if row_id in by_id:
                by_id[row_id]["budget"] = val
    else:
        energy = compute_energy(params, mode=mode)
        if any(f["q_bgt"] > 0 for f in (families or [])):
            tot_rev = round(sum(v[2] for v in eff.values()), 2)
            tot_cost = round(-sum(v[3] for v in eff.values()), 2)
            first_a = next((r for r in updated if r["section"] == "A"), None)
            first_b = next((r for r in updated if r["section"] == "B"), None)
            if first_a is not None:
                first_a["budget"] = tot_rev
            if first_b is not None:
                first_b["budget"] = tot_cost

    # Blocchi personalizzati (+ Nuovo calcolo): Quantita x Costo, Base +/- %, % su sezione/voce CE
    for calc in custom_calcs or []:
        target = str(calc.get("target_row_id", "")).strip()
        if target not in by_id:
            continue
        c_mode = calc.get("mode")
        if c_mode == "pct":
            val = parse_number(calc.get("base")) * (1 + parse_number(calc.get("pct")) / 100)
        elif c_mode == "ref_pct":
            sign = -1.0 if str(calc.get("sign", "-1")).strip() in {"-1", "-", "costo"} else 1.0
            ref = str(calc.get("ref", "")).strip()
            if ref.startswith("sec:"):
                sec_code = ref[4:].upper()
                base_val = sum(r["budget"] for r in updated if r["section"] == sec_code and r["id"] != target)
            elif ref in by_id:
                base_val = by_id[ref]["budget"]
            else:
                base_val = 0.0
            val = sign * abs(base_val) * (abs(parse_number(calc.get("pct"))) / 100)
        else:
            sign = -1.0 if str(calc.get("sign", "-1")).strip() in {"-1", "-", "costo"} else 1.0
            val = sign * abs(parse_number(calc.get("qty"))) * abs(parse_number(calc.get("unit_cost")))
        by_id[target]["budget"] = round(val, 2)

    return updated, energy


def _variance(label, cons, bgt, is_cost=False, highlight=""):
    delta = cons - bgt
    if bgt == 0:
        pct = None
    elif is_cost and bgt < 0:
        pct = (-delta / abs(bgt)) * 100
    else:
        pct = (delta / abs(bgt)) * 100

    if abs(delta) < 0.005:
        esito, css = "Invariato", "neutral"
    elif delta > 0:
        esito, css = "Favorevole", "pos"
    else:
        esito, css = "Sfavorevole", "neg"

    return {
        "label": label,
        "consuntivo": round(cons, 2),
        "budget": round(bgt, 2),
        "delta": round(delta, 2),
        "delta_pct": None if pct is None else round(pct, 1),
        "esito": esito,
        "css": css,
        "highlight": highlight,
    }


def compute_families(families, mode="empty", params=None):
    """Calcola dettaglio scostamenti per famiglia con scomposizione Δ Volume e Δ Prezzo."""
    out = []
    tot_r_bgt = 0.0
    tot_c_bgt = 0.0
    eff = {}
    p = params or {}
    for f in families:
        q_bgt_e, q_cons_e, r_bgt, c_bgt, r_cons = _eff_fam(f, mode=mode, params=p)
        eff[f["code"]] = (q_bgt_e, q_cons_e, r_bgt, c_bgt, r_cons)
        tot_r_bgt += r_bgt
        tot_c_bgt += c_bgt
        fx_rev, _, _ = _fx_factors(f, p)
        p_bgt_e = (r_bgt / q_bgt_e) if q_bgt_e else f["p_bgt"] * fx_rev
        p_cons_e = (r_cons / q_cons_e) if q_cons_e else f["p_cons"]
        delta_r = round(r_cons - r_bgt, 2)
        delta_vol = round((q_cons_e - q_bgt_e) * p_bgt_e, 2)
        delta_price = round(delta_r - delta_vol, 2) if q_cons_e else round(r_cons - r_bgt - delta_vol, 2)
        out.append({
            "code": f["code"],
            "label": f["label"],
            "p_cur": f.get("p_cur", "EUR"),
            "c_cur": f.get("c_cur", "EUR"),
            "has_duty": bool(f.get("has_duty", False)),
            "q_cons": round(f["q_cons"], 2),
            "p_cons": round(f["p_cons"], 2),
            "p_cons_eur": round(p_cons_e, 2),
            "c_cons": round(f["c_cons"], 2),
            "q_bgt": round(f["q_bgt"], 2),
            "p_bgt": round(f["p_bgt"], 2),
            "p_bgt_eur": round(p_bgt_e, 2),
            "c_bgt": round(f["c_bgt"], 2),
            "r_bgt": round(r_bgt, 2),
            "cost_bgt": round(c_bgt, 2),
            "delta_q": round(q_cons_e - q_bgt_e, 2),
            "delta_vol": delta_vol,
            "delta_price": delta_price,
            "delta_r": delta_r,
        })
    q_b_g, q_c_g, _, _, _ = _demo_group_sums(eff)
    has_em = mode == "demo" and any(q_b_g[g] > 0 for g in ("PF_A", "PCL", "PF_V", "PF_P"))
    em_bgt = q_b_g["PF_A"] + q_b_g["PCL"] + q_b_g["PF_V"] + 1.67 * q_b_g["PF_P"] if has_em else None
    em_cons = q_c_g["PF_A"] + q_c_g["PCL"] + q_c_g["PF_V"] + 1.67 * q_c_g["PF_P"] if has_em else None
    return {
        "rows": out,
        "tot_q_bgt": round(sum(v[0] for v in eff.values()), 2),
        "tot_r_bgt": round(tot_r_bgt, 2),
        "tot_c_bgt": round(tot_c_bgt, 2),
        "emulsioni_bgt": None if em_bgt is None else round(em_bgt, 0),
        "emulsioni_cons": None if em_cons is None else round(em_cons, 0),
        "emulsioni_delta": None if em_bgt is None else round(em_cons - em_bgt, 0),
    }


def _short_eur(value, euro=False):
    """Formatta importi brevi per etichette grafici (M, k o €)."""
    v = float(value)
    suffix = "€" if euro else ""
    if abs(v) >= 1_000_000:
        return f"{format_it(v / 1_000_000, 2)} M{suffix}"
    if abs(v) >= 1_000:
        return f"{format_it(v / 1_000, 1)} k{suffix}"
    return f"{format_it(v, 0)} €"


def _nice_top(max_val):
    """Calcola il tetto arrotondato dell'asse Y."""
    if max_val <= 0:
        return 100.0
    mag = 10 ** math.floor(math.log10(max_val))
    for mult in (1, 2, 4, 6, 8, 10):
        if mult * mag >= max_val:
            return float(mult * mag)
    return float(10 * mag)


def compute_charts(totals, energy, mode="empty", families=None):
    """Prepara coordinate e valori SVG dei 4 grafici dal motore Python."""
    # 1. Confronto Consuntivo vs Budget (barre verticali)
    fissi_c = abs(totals["F"]["consuntivo"] + totals["G"]["consuntivo"])
    fissi_b = abs(totals["F"]["budget"] + totals["G"]["budget"])
    cmp_items = [
        ("Ricavi", totals["A"]["consuntivo"], totals["A"]["budget"]),
        ("Mat. Prime", abs(totals["B"]["consuntivo"]), abs(totals["B"]["budget"])),
        ("MOL", totals["E"]["consuntivo"], totals["E"]["budget"]),
        ("Costi Fissi", fissi_c, fissi_b),
        ("EBITDA", totals["H"]["consuntivo"], totals["H"]["budget"]),
    ]
    max_cmp = max((max(0.0, c, b) for _, c, b in cmp_items), default=0.0)
    top = _nice_top(max_cmp)
    div, unit = (1_000_000.0, "M€") if top >= 1_000_000 else ((1_000.0, "k€") if top >= 1_000 else (1.0, "€"))
    top_scaled = top / div
    tick_dec = 0 if (top_scaled >= 4 and top_scaled % 4 == 0) else 1
    ticks = [
        {"y": 24 + i * 45, "label": format_it(top_scaled * (4 - i) / 4, tick_dec)}
        for i in range(5)
    ]
    cmp_bars = []
    for idx, (label, c_val, b_val) in enumerate(cmp_items):
        x0 = 70 + idx * 90
        hc = round(max(0.0, c_val) / top * 180, 1) if top else 0.0
        hb = round(max(0.0, b_val) / top * 180, 1) if top else 0.0
        cmp_bars.append({
            "label": label,
            "x_cons": x0,
            "y_cons": 200.0 if c_val < 0 else round(200 - hc, 1),
            "h_cons": 4.0 if c_val < 0 else hc,
            "cls_cons": "svg-bar-neg" if c_val < 0 else "svg-bar-cons",
            "x_bgt": x0 + 28,
            "y_bgt": 200.0 if b_val < 0 else round(200 - hb, 1),
            "h_bgt": 4.0 if b_val < 0 else hb,
            "cls_bgt": "svg-bar-neg" if b_val < 0 else "svg-bar-bgt",
            "x_lbl": x0 + 26,
            "cons": c_val,
            "bgt": b_val,
        })

    # 2. Scostamenti per macro-voce (barre orizzontali attorno ad asse x=295)
    axis_x = 295.0
    var_items = [
        ("A) Ricavi", totals["A"]["consuntivo"] - totals["A"]["budget"], False),
        ("B) Mat. Prime", totals["B"]["consuntivo"] - totals["B"]["budget"], False),
        ("C) Variabili", totals["C"]["consuntivo"] - totals["C"]["budget"], False),
        ("D) Vendita", totals["D"]["consuntivo"] - totals["D"]["budget"], False),
        ("F+G) Fissi", (totals["F"]["consuntivo"] + totals["G"]["consuntivo"]) - (totals["F"]["budget"] + totals["G"]["budget"]), False),
        ("H) EBITDA", totals["H"]["consuntivo"] - totals["H"]["budget"], True),
    ]
    max_var = max((abs(d) for _, d, _ in var_items), default=0.0)
    var_bars = []
    for idx, (label, delta, bold) in enumerate(var_items):
        y = 26 + idx * 34
        w = round(abs(delta) / max_var * 125, 1) if max_var > 0 else 0.0
        if abs(delta) > 0 and w < 2:
            w = 2.0
        is_zero = abs(delta) < 0.005
        is_pos = delta >= 0
        x = axis_x if is_pos else round(axis_x - w, 1)
        var_bars.append({
            "label": label, "y": y, "y_txt": y + 12, "x": x, "w": w, "bold": bold,
            "txt_x": round(axis_x + w + 6, 1) if is_pos else round(x - 6, 1),
            "anchor": "start" if is_pos else "end",
            "bar_cls": "svg-bar-cons" if bold else ("svg-bar-pos" if is_pos else "svg-bar-neg"),
            "val_cls": "svg-val-neutral" if (bold or is_zero) else ("svg-val-pos" if is_pos else "svg-val-neg"),
            "val_txt": ("+" if delta > 0 else "") + _short_eur(delta),
            "delta": delta,
        })

    # 3. Grafico ciambella: Costo Energia (/demo) oppure Composizione Costi a Budget (/)
    circ = 351.86
    if mode == "demo":
        v1, v2, v3 = max(0.0, energy["metano"]), max(0.0, energy["ee"]), max(0.0, energy["co2"])
        labels3 = ("Metano", "Energia elettrica", "Quote CO₂")
        title3_prefix = "Ripartizione Costo Energia a Budget"
    else:
        v1 = abs(min(0.0, totals["B"]["budget"]))
        v2 = abs(min(0.0, totals["C"]["budget"])) + abs(min(0.0, totals["D"]["budget"]))
        v3 = abs(min(0.0, totals["F"]["budget"])) + abs(min(0.0, totals["G"]["budget"])) + abs(min(0.0, totals["I"]["budget"]))
        labels3 = ("Materie Prime (B)", "Variabili e Vendita (C+D)", "Fissi e Amm. (F+G+I)")
        title3_prefix = "Composizione Costi a Budget"

    tot3 = v1 + v2 + v3
    if tot3 > 0:
        d_m = round(circ * v1 / tot3, 1) if v1 > 0 else 0.0
        if v3 > 0:
            d_e = round(circ * v2 / tot3, 1) if v2 > 0 else 0.0
            d_c = round(max(0.0, circ - d_m - d_e), 1)
        else:
            d_e = round(max(0.0, circ - d_m), 1) if v2 > 0 else 0.0
            d_c = 0.0
        pcts = (round(v1 / tot3 * 100, 1), round(v2 / tot3 * 100, 1), round(v3 / tot3 * 100, 1))
    else:
        d_m = d_e = d_c = 0.0
        pcts = (0.0, 0.0, 0.0)

    energy_chart = {
        "title": f"{title3_prefix} ({_short_eur(tot3, euro=True)})",
        "total_label": _short_eur(tot3, euro=True),
        "circ": circ,
        "d_m": d_m, "d_e": d_e, "d_c": d_c,
        "off_e": round(-d_m, 1), "off_c": round(-(d_m + d_e), 1),
        "rows": [
            {"label": labels3[0], "val": _short_eur(v1, euro=True), "pct": pcts[0]},
            {"label": labels3[1], "val": _short_eur(v2, euro=True), "pct": pcts[1]},
            {"label": labels3[2], "val": _short_eur(v3, euro=True), "pct": pcts[2]},
        ],
    }

    # 4. Ripartizione (Volumi per famiglia quando presenti, altrimenti Ripartizione costi a Budget)
    bar_classes = ("bar-pf-p", "bar-pf-a", "bar-pf-v", "bar-pcl", "bar-mp")
    fam_rows = families["rows"] if families else []
    tot_q = sum(f["q_bgt"] for f in fam_rows)
    if mode == "demo" or tot_q > 0:
        if mode == "demo":
            macro_labels = {
                "PF_P": "PF Polveri (PF_P)",
                "PF_A": "PF Acriliche (PF_A)",
                "PF_V": "PF Viniliche (PF_V)",
                "PCL": "Conto Lavorazione (PCL)",
                "MP": "Materie Prime (MP)",
            }
            grouped = []
            idx_map = {}
            for f in fam_rows:
                mkey = next((k for k in macro_labels if f["code"] == k or f["code"].startswith(k + "_")), None)
                lbl = macro_labels[mkey] if mkey else (f["label"] or "(famiglia senza nome)")
                key = mkey or f["code"]
                if key in idx_map:
                    grouped[idx_map[key]][1] += f["q_bgt"]
                else:
                    idx_map[key] = len(grouped)
                    grouped.append([lbl, f["q_bgt"]])
            chart_items = [(lbl, q) for lbl, q in grouped]
        else:
            chart_items = [(f["label"] if f["label"] else "(famiglia senza nome)", f["q_bgt"]) for f in fam_rows]
        bars4 = [
            {
                "label": lbl,
                "val": f"{format_it(q, 0)} t ({format_it(q / tot_q * 100, 1)}%)" if tot_q else "0 t (0,0%)",
                "width": round(max(1.5, q / tot_q * 100), 1) if tot_q and q > 0 else 0.0,
                "cls": bar_classes[i % len(bar_classes)],
            }
            for i, (lbl, q) in enumerate(chart_items)
        ]
        chart4 = {"title": f"Volumi venduti a Budget per famiglia ({format_it(tot_q, 0)} t)", "bars": bars4}
    else:
        cost_items = [
            ("B) Materie Prime", abs(min(0.0, totals["B"]["budget"]))),
            ("C) Costi Variabili", abs(min(0.0, totals["C"]["budget"]))),
            ("D) Costi di Vendita", abs(min(0.0, totals["D"]["budget"]))),
            ("F) Costi Fissi Prod.", abs(min(0.0, totals["F"]["budget"]))),
            ("G+I) Struttura e Amm.", abs(min(0.0, totals["G"]["budget"])) + abs(min(0.0, totals["I"]["budget"]))),
        ]
        tot_cost = sum(v for _, v in cost_items)
        bars4 = [
            {
                "label": lbl,
                "val": f"{_short_eur(v, euro=True)} ({format_it(v / tot_cost * 100, 1)}%)" if tot_cost else "0 € (0,0%)",
                "width": round(max(1.5, v / tot_cost * 100), 1) if tot_cost and v > 0 else 0.0,
                "cls": bar_classes[i % len(bar_classes)],
            }
            for i, (lbl, v) in enumerate(cost_items)
        ]
        chart4 = {"title": f"Ripartizione Costi a Budget ({_short_eur(tot_cost, euro=True)})", "bars": bars4}

    return {
        "compare": {"unit": unit, "ticks": ticks, "bars": cmp_bars},
        "variances": var_bars,
        "energy": energy_chart,
        "breakdown": chart4,
    }


def compute_statement(
    raw_rows,
    raw_params=None,
    custom_calcs=None,
    apply_params=False,
    mode="empty",
    raw_families=None,
    apply_fam=False,
):
    """Calcola subtotali, margini, imposte, risultato netto, famiglie e scostamenti."""
    params = normalize_params(raw_params, mode=mode)
    rows = normalize_rows(raw_rows)
    families_in = normalize_families(raw_families, mode=mode)
    energy = None

    if apply_fam and families_in:
        rows, params, energy = apply_families(rows, params, families_in, mode=mode)
    if apply_params:
        rows, energy = apply_parameters(rows, params, custom_calcs, families=families_in, mode=mode)
    if energy is None:
        if mode == "demo":
            eff_all = {f["code"]: _eff_fam(f, mode=mode, params=params) for f in families_in}
            q_g, _, _, _, _ = _demo_group_sums(eff_all)
            rep_a = q_g["PF_A"] + q_g["PCL"]
            rep_v = q_g["PF_V"] + 1.67 * q_g["PF_P"]
            smc = rep_a * 80.0 + rep_v * 55.0 + q_g["PF_P"] * 125.0
            kwh = rep_a * 65.0 + rep_v * 60.0 + q_g["PF_P"] * 140.0 + 3_300_000.0
            energy = compute_energy(params, smc=smc, kwh=kwh, mode=mode)
        else:
            energy = compute_energy(params, mode=mode)

    sec = {code: [0.0, 0.0] for code in SECTION_CODES}
    for r in rows:
        sec[r["section"]][0] += r["consuntivo"]
        sec[r["section"]][1] += r["budget"]

    def pair(code):
        return sec[code][0], sec[code][1]

    a_c, a_b = pair("A")
    b_c, b_b = pair("B")
    c_c, c_b = pair("C")
    d_c, d_b = pair("D")
    f_c, f_b = pair("F")
    g_c, g_b = pair("G")
    i_c, i_b = pair("I")
    m_c, m_b = pair("M")
    o_c, o_b = pair("O")

    e_c, e_b = a_c + b_c + c_c + d_c, a_b + b_b + c_b + d_b
    h_c, h_b = e_c + f_c + g_c, e_b + f_b + g_b
    l_c, l_b = h_c + i_c, h_b + i_b
    n_c, n_b = l_c + m_c, l_b + m_b
    p_c, p_b = n_c + o_c, n_b + o_b

    tax = max(0.0, params["aliquota_imposte_pct"]) / 100
    imp_c, imp_b = round(-max(0.0, p_c) * tax, 2), round(-max(0.0, p_b) * tax, 2)
    net_c, net_b = round(round(p_c, 2) + imp_c, 2), round(round(p_b, 2) + imp_b, 2)

    totals = {
        k: {"consuntivo": round(vc, 2), "budget": round(vb, 2)}
        for k, (vc, vb) in {
            "A": (a_c, a_b), "B": (b_c, b_b), "C": (c_c, c_b), "D": (d_c, d_b),
            "E": (e_c, e_b), "F": (f_c, f_b), "G": (g_c, g_b), "H": (h_c, h_b),
            "I": (i_c, i_b), "L": (l_c, l_b), "M": (m_c, m_b), "N": (n_c, n_b),
            "O": (o_c, o_b), "P": (p_c, p_b), "IMPOSTE": (imp_c, imp_b), "NETTO": (net_c, net_b),
        }.items()
    }

    variances = [
        _variance("A) Totale Ricavi Produzione", a_c, a_b),
        _variance("B) Totale Costi Materie Prime", b_c, b_b, is_cost=True),
        _variance("C) Costi Variabili di Produzione", c_c, c_b, is_cost=True),
        _variance("D) Totale Costi di Vendita", d_c, d_b, is_cost=True),
        _variance("E) Margine Operativo Lordo (MOL)", e_c, e_b, highlight="riga-evidenziata"),
        _variance("F) Totale Costi Fissi di Produzione", f_c, f_b, is_cost=True),
        _variance("G) Totale Costi Struttura Comm./Amm.va", g_c, g_b, is_cost=True),
        _variance("H) Reddito Operativo (EBITDA)", h_c, h_b, highlight="riga-evidenziata"),
        _variance("L) Margine Operativo Netto (EBIT)", l_c, l_b),
        _variance("Risultato Netto", net_c, net_b, highlight="riga-finale"),
    ]

    families_data = compute_families(families_in, mode=mode, params=params)
    return {
        "mode": mode,
        "rows": rows,
        "params": params,
        "totals": totals,
        "variances": variances,
        "kpis": {
            "ricavi": _variance("Δ Ricavi (A)", a_c, a_b),
            "materie_prime": _variance("Δ Materie Prime (B)", b_c, b_b, is_cost=True),
            "ebitda": _variance("Δ EBITDA (H)", h_c, h_b),
            "netto": _variance("Δ Risultato Netto", net_c, net_b),
        },
        "energy": energy,
        "charts": compute_charts(totals, energy, mode=mode, families=families_data),
        "families": families_data,
    }
