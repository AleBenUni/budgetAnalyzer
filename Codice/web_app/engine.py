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
    "cambio_usd_eur": 0.88230,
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
    {"id": "a_ricavi_pf", "section": "A", "voce": "Ricavi delle vendite di prodotti finiti", "consuntivo": 61294659.02, "budget": 68547247.09, "note": "PF − premio"},
    {"id": "a_ricavi_mp", "section": "A", "voce": "Ricavi vendite materie prime - Riaddebiti MP a Gamma", "consuntivo": 528226.63, "budget": 196584.24, "note": "Foglio2 (MP)"},
    {"id": "a_ricavi_pcl", "section": "A", "voce": "Ricavi conto lavorazione - Gamma e Polikemia", "consuntivo": 1877590.35, "budget": 2489618.96, "note": "Foglio2 (PCL)"},
    {"id": "a_altri_ricavi", "section": "A", "voce": "Altri ricavi e lavori in economia", "consuntivo": 120000.0, "budget": 25000.0, "note": "Spese trasporto (Foglio2)"},
    {"id": "a_var_pf", "section": "A", "voce": "Variazione prodotti finiti", "consuntivo": 500000.0, "budget": 0.0, "note": "Prodotto = venduto"},
    # B) Materie prime
    {"id": "b_acquisto_mp", "section": "B", "voce": "Acquisto materie prime", "consuntivo": -49370805.52, "budget": -52761972.69, "note": "CMP + cambio USD + dazio 6,5%"},
    {"id": "b_var_scorte", "section": "B", "voce": "Variazione scorte", "consuntivo": 2500000.0, "budget": 0.0, "note": "Prodotto = venduto"},
    # C) Costi variabili
    {"id": "c_energia", "section": "C", "voce": "Costo energia totale", "consuntivo": -5167840.01, "budget": -4992847.62, "note": "Da + Calcolo Energia"},
    {"id": "c_materiali", "section": "C", "voce": "Materiali di consumo", "consuntivo": -175000.0, "budget": -153750.0, "note": "+2,5% vs 2021"},
    {"id": "c_smaltimento", "section": "C", "voce": "Pulizia e smaltimento rifiuti", "consuntivo": -519959.95, "budget": -449211.75, "note": "10,24 €/t emulsioni"},
    # D) Costi di vendita
    {"id": "d_trasporti", "section": "D", "voce": "Trasporti e oneri di vendita + acquisto", "consuntivo": -1000000.0, "budget": -1476694.78, "note": "40 € × 1,08 / t"},
    {"id": "d_provvigioni", "section": "D", "voce": "Costo di vendita - Provvigioni - Enasarco", "consuntivo": -550000.0, "budget": -873922.04, "note": "2% su polveri"},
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
    {"id": "i_immateriali", "section": "I", "voce": "Ammortamenti immobilizzazioni immateriali", "consuntivo": -190000.0, "budget": -200000.0, "note": "Valore 2021"},
    {"id": "i_materiali", "section": "I", "voce": "Ammortamenti immobilizzazioni materiali", "consuntivo": -810000.0, "budget": -796875.0, "note": "2021 + 6,25% su 750k (1° anno)"},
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


def _fx_factors(f, params, mode="empty"):
    """Restituisce (fx_ricavi, fx_costi, molt_dazio) dalle valute P/C e dalla spunta dazio."""
    p = params or {}
    rate = max(0.0, p.get("cambio_usd_eur", 1.0))
    if mode == "demo" and round(rate, 5) == DEMO_PARAMS["cambio_usd_eur"]:
        rate = 1.0 / 1.1334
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
    fx_rev, fx_cost, duty = _fx_factors(f, params, mode=mode)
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

    raw = str(value).replace("\u2212", "-").replace("\u2013", "-").replace("\u2014", "-")
    text = re.sub(r"[^0-9+\-,.]", "", raw)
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
        if re.fullmatch(r"\d{1,3}(\.\d{3})+", text):
            text = text.replace(".", "")
    elif "." in text:
        head, tail = text.split(".", 1)
        if len(tail) == 3 and 1 <= len(head) <= 3 and head.isdigit() and tail.isdigit() and head != "0":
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
            "a_ricavi_pf": round(rev_g["PF_P"] + rev_g["PF_A"] + rev_g["PF_V"] + extra_rev - 227_771.85, 2),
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

        # Propaga anche il Consuntivo (ricavi e consumo MP da famiglie, preservando le rettifiche di bilancio 2022)
        groups = ("PF_P", "PF_A", "PF_V", "PCL", "MP")
        rev_c = {g: 0.0 for g in groups}
        extra_rev_c = 0.0
        tot_cost_c = 0.0
        cost_c_changed = len(families) != len(DEMO_RAW_FAM)
        for f in families:
            code = f["code"]
            rc_eur = eff[code][4]
            matched = next((g for g in groups if code == g or code.startswith(g + "_")), None)
            if matched:
                rev_c[matched] += rc_eur
            else:
                extra_rev_c += rc_eur
            raw = DEMO_RAW_FAM.get(code)
            if raw:
                qc_same = round(f["q_cons"], 2) == round(raw["q_cons"], 2)
                cc_same = round(f["c_cons"], 2) == round(raw["c_cons"] / raw["q_cons"], 2)
                if qc_same and cc_same:
                    tot_cost_c += raw["c_cons"]
                else:
                    tot_cost_c += f["q_cons"] * f["c_cons"]
                    cost_c_changed = True
            else:
                tot_cost_c += f["q_cons"] * f["c_cons"]
                cost_c_changed = True

        ce_cons_updates = {
            "a_ricavi_pf": round(rev_c["PF_P"] + rev_c["PF_A"] + rev_c["PF_V"] + extra_rev_c + 66_957.51, 2),
            "a_ricavi_mp": round(rev_c["MP"], 2),
            "a_ricavi_pcl": round(rev_c["PCL"], 2),
        }
        if cost_c_changed:
            var_scorte_c = by_id["b_var_scorte"]["consuntivo"] if "b_var_scorte" in by_id else 0.0
            ce_cons_updates["b_acquisto_mp"] = round(-(tot_cost_c + var_scorte_c), 2)
        for row_id, val in ce_cons_updates.items():
            if row_id in by_id:
                by_id[row_id]["consuntivo"] = val
        return updated_rows, updated_params, energy

    # Modalità generica (/): scrive totale Ricavi su prima riga A e -Costi Variabili su prima riga B (Budget + Consuntivo se compilati)
    updated_params["prodotti_venduti_t"] = round(sum(v[0] for v in eff.values()), 2)
    tot_rev = round(sum(v[2] for v in eff.values()), 2)
    tot_rev_cons = round(sum(v[4] for v in eff.values()), 2)
    tot_cost_neg = round(-tot_cost, 2)
    tot_cost_cons_neg = round(-sum(eff[f["code"]][1] * f["c_cons"] for f in families), 2)
    first_a = next((r for r in updated_rows if r["section"] == "A"), None)
    first_b = next((r for r in updated_rows if r["section"] == "B"), None)
    has_cons_input = any(f["q_cons"] > 0 or f["p_cons"] > 0 or f["c_cons"] > 0 for f in families)
    if first_a is not None:
        first_a["budget"] = tot_rev
        if has_cons_input:
            first_a["consuntivo"] = tot_rev_cons
    elif tot_rev or has_cons_input:
        updated_rows.insert(0, {"id": "row_a_auto", "section": "A", "voce": "Ricavi vendite", "consuntivo": tot_rev_cons, "budget": tot_rev, "note": "Da famiglie"})
    if first_b is not None:
        first_b["budget"] = tot_cost_neg
        if has_cons_input:
            first_b["consuntivo"] = tot_cost_cons_neg
    elif tot_cost_neg or has_cons_input:
        updated_rows.append({"id": "row_b_auto", "section": "B", "voce": "Costi variabili / MP", "consuntivo": tot_cost_cons_neg, "budget": tot_cost_neg, "note": "Da famiglie"})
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
            "a_ricavi_pf": round(rev_g["PF_P"] + rev_g["PF_A"] + rev_g["PF_V"] + extra_rev - 227_771.85, 2),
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
        fx_rev, _, _ = _fx_factors(f, p, mode=mode)
        p_bgt_e = (r_bgt / q_bgt_e) if q_bgt_e else f["p_bgt"] * fx_rev
        p_cons_e = (r_cons / q_cons_e) if q_cons_e else f["p_cons"]
        delta_r = round(r_cons - r_bgt, 2)
        delta_vol = round((q_cons_e - q_bgt_e) * p_bgt_e, 2)
        delta_price = round(delta_r - delta_vol, 2) if q_cons_e else round(r_cons - r_bgt - delta_vol, 2)
        raw = DEMO_RAW_FAM.get(f["code"]) if mode == "demo" else None
        if raw and round(f["q_cons"], 2) == round(raw["q_cons"], 2) and round(f["c_cons"], 2) == round(raw["c_cons"] / raw["q_cons"], 2):
            c_cons_tot = raw["c_cons"]
        else:
            c_cons_tot = q_cons_e * f["c_cons"]
        def _fmt_qty_input(v):
            if mode == "demo" or abs(v - round(v, 2)) < 1e-9:
                return format_it(v, 2)
            s = f"{float(v):.6f}".rstrip("0").rstrip(".")
            dec = len(s.split(".")[1]) if "." in s else 0
            return format_it(v, max(2, dec))

        out.append({
            "code": f["code"],
            "label": f["label"],
            "p_cur": f.get("p_cur", "EUR"),
            "c_cur": f.get("c_cur", "EUR"),
            "has_duty": bool(f.get("has_duty", False)),
            "q_cons": round(f["q_cons"], 2) if mode == "demo" else f["q_cons"],
            "q_cons_fmt": _fmt_qty_input(f["q_cons"]),
            "p_cons": round(f["p_cons"], 2),
            "p_cons_eur": round(p_cons_e, 2),
            "c_cons": round(f["c_cons"], 2),
            "q_bgt": round(f["q_bgt"], 2) if mode == "demo" else f["q_bgt"],
            "q_bgt_fmt": _fmt_qty_input(f["q_bgt"]),
            "p_bgt": round(f["p_bgt"], 2),
            "p_bgt_eur": round(p_bgt_e, 2),
            "c_bgt": round(f["c_bgt"], 2),
            "r_bgt": round(r_bgt, 2),
            "r_cons": round(r_cons, 2),
            "cost_bgt": round(c_bgt, 2),
            "cost_cons": round(c_cons_tot, 2),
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


def compute_presentation(data):
    """Prepara i dati ad alto impatto visivo per le 6 slide della vista Presentazione."""
    totals = data["totals"]
    params = data["params"]
    mode = data["mode"]
    fams = data["families"]

    def _signed_short(val, euro=False):
        return ("+" if val > 0 else "") + _short_eur(val, euro=euro)

    def _margin_pct(num, den):
        return None if abs(den) < 0.005 else round(num / den * 100, 1)

    def _fmt_pct_signed(val, base):
        if base is None or abs(base) < 1e-6:
            return None
        pct = round(val / abs(base) * 100.0, 1)
        return f"{'+' if pct > 0 else ''}{format_it(pct, 1)}%"

    def _kpi_card(label, val, sub="", pill="", css="neutral"):
        return {"label": label, "val": val, "sub": sub, "pill": pill, "css": css}

    # --- SLIDE 1: 4 KPI principali (Ricavi, MOL, EBITDA, Risultato Netto) + Confronto grande ---
    slide1_kpis = [
        _variance("Ricavi Produzione (A)", totals["A"]["consuntivo"], totals["A"]["budget"]),
        _variance("Margine Op. Lordo (MOL)", totals["E"]["consuntivo"], totals["E"]["budget"]),
        _variance("Reddito Operativo (EBITDA)", totals["H"]["consuntivo"], totals["H"]["budget"]),
        _variance("Risultato Netto", totals["NETTO"]["consuntivo"], totals["NETTO"]["budget"]),
    ]
    for k in slide1_kpis:
        k["cons_short"] = _short_eur(k["consuntivo"], euro=True)
        k["bgt_short"] = _short_eur(k["budget"], euro=True)
        k["delta_short"] = _signed_short(k["delta"])
        pct_txt = "n.d." if k["delta_pct"] is None else f"{'+' if k['delta_pct'] > 0 else ''}{format_it(k['delta_pct'], 1)}%"
        k["val"] = k["cons_short"]
        k["sub"] = f"Bgt {k['bgt_short']}"
        k["pill"] = f"{k['delta_short']} ({pct_txt})"

    margins = [
        {
            "label": "MOL % su Ricavi",
            "cons": _margin_pct(totals["E"]["consuntivo"], totals["A"]["consuntivo"]),
            "bgt": _margin_pct(totals["E"]["budget"], totals["A"]["budget"]),
        },
        {
            "label": "EBITDA % su Ricavi",
            "cons": _margin_pct(totals["H"]["consuntivo"], totals["A"]["consuntivo"]),
            "bgt": _margin_pct(totals["H"]["budget"], totals["A"]["budget"]),
        },
        {
            "label": "Netto % su Ricavi",
            "cons": _margin_pct(totals["NETTO"]["consuntivo"], totals["A"]["consuntivo"]),
            "bgt": _margin_pct(totals["NETTO"]["budget"], totals["A"]["budget"]),
        },
    ]

    fissi_c = abs(totals["F"]["consuntivo"] + totals["G"]["consuntivo"])
    fissi_b = abs(totals["F"]["budget"] + totals["G"]["budget"])
    cmp_items = [
        ("Ricavi (A)", totals["A"]["consuntivo"], totals["A"]["budget"]),
        ("Mat. Prime (B)", abs(totals["B"]["consuntivo"]), abs(totals["B"]["budget"])),
        ("MOL (E)", totals["E"]["consuntivo"], totals["E"]["budget"]),
        ("Costi Fissi (F+G)", fissi_c, fissi_b),
        ("EBITDA (H)", totals["H"]["consuntivo"], totals["H"]["budget"]),
    ]
    max_cmp = max((max(0.0, c, b) for _, c, b in cmp_items), default=0.0)
    min_cmp = min((min(0.0, c, b) for _, c, b in cmp_items), default=0.0)
    top_cmp = _nice_top(max_cmp)
    bot_cmp = _nice_top(abs(min_cmp)) if min_cmp < -0.005 else 0.0
    scale_ref = max(top_cmp, bot_cmp)
    div, unit = (1_000_000.0, "M€") if scale_ref >= 1_000_000 else ((1_000.0, "k€") if scale_ref >= 1_000 else (1.0, "€"))
    top_scaled = top_cmp / div
    bot_scaled = bot_cmp / div
    def _fmt_tick(val, base_dec=0):
        if abs(val) < 1e-9:
            return "0"
        dec = base_dec
        while dec < 4 and abs(round(val, dec)) < 1e-9:
            dec += 1
        if dec == 0 and abs(val - round(val)) > 1e-6:
            dec = 1
        return format_it(val, dec)

    tick_dec = 0 if (top_scaled >= 4 and top_scaled % 4 == 0) else 1
    y_top1, y_bot1 = 30.0, 236.0
    h_tot1 = y_bot1 - y_top1
    if bot_cmp > 0:
        y_base1 = round(y_top1 + (top_cmp / (top_cmp + bot_cmp)) * h_tot1, 1)
        h_pos1 = max(1.0, y_base1 - y_top1)
        h_neg1 = max(1.0, y_bot1 - y_base1)
        pos_dec = 1 if (top_scaled % 3 != 0 and tick_dec == 0) else tick_dec
        cmp_ticks = [
            {"y": round(y_top1 + i * (h_pos1 / 3), 1), "label": _fmt_tick(top_scaled * (3 - i) / 3, pos_dec)}
            for i in range(4)
        ]
        if h_neg1 >= 12.0:
            cmp_ticks.append({"y": round(y_base1 + h_neg1, 1), "label": f"-{_fmt_tick(bot_scaled, tick_dec)}"})
    else:
        y_base1 = y_bot1
        h_pos1 = h_tot1
        h_neg1 = 0.0
        cmp_ticks = [
            {"y": round(y_top1 + i * (h_pos1 / 4), 1), "label": _fmt_tick(top_scaled * (4 - i) / 4, tick_dec)}
            for i in range(5)
        ]
    cmp_bars = []
    for idx, (lbl, cv, bv) in enumerate(cmp_items):
        cx = 128.0 + idx * 140.0
        if cv < 0 and bot_cmp > 0:
            hc = max(4.0, round(abs(cv) / bot_cmp * h_neg1, 1))
            yc = y_base1
            tc_y = round(y_base1 + hc + 13.0, 1)
        else:
            hc = round(max(0.0, cv) / top_cmp * h_pos1, 1) if top_cmp else 0.0
            yc = round(y_base1 - hc, 1)
            tc_y = max(15.0, round(yc - 7.0, 1))
        if bv < 0 and bot_cmp > 0:
            hb = max(4.0, round(abs(bv) / bot_cmp * h_neg1, 1))
            yb = y_base1
            tb_y = round(y_base1 + hb + 13.0, 1)
        else:
            hb = round(max(0.0, bv) / top_cmp * h_pos1, 1) if top_cmp else 0.0
            yb = round(y_base1 - hb, 1)
            tb_y = max(15.0, round(yb - 7.0, 1))
        cmp_bars.append({
            "label": lbl, "cx": cx,
            "x_cons": cx - 45.0, "y_cons": yc, "h_cons": hc,
            "cls_cons": "pres-bar-neg" if cv < 0 else "pres-bar-cons",
            "txt_cons_y": tc_y,
            "lbl_cons": _short_eur(cv),
            "x_bgt": cx + 3.0, "y_bgt": yb, "h_bgt": hb,
            "cls_bgt": "pres-bar-neg" if bv < 0 else "pres-bar-bgt",
            "txt_bgt_y": tb_y,
            "lbl_bgt": _short_eur(bv),
            "cons": cv, "bgt": bv,
        })

    a_c_safe = totals["A"]["consuntivo"]
    a_b_safe = totals["A"]["budget"]
    pct_raw = [
        (
            lbl,
            round(cv / a_c_safe * 100, 1) if abs(a_c_safe) > 0.005 else 0.0,
            round(bv / a_b_safe * 100, 1) if abs(a_b_safe) > 0.005 else 0.0,
        )
        for lbl, cv, bv in cmp_items
    ]
    min_pct = min((min(0.0, pc, pb) for _, pc, pb in pct_raw), default=0.0)
    bot_pct = _nice_top(abs(min_pct)) if min_pct < -0.05 else 0.0
    if bot_pct > 0:
        y_base_p = round(y_top1 + (100.0 / (100.0 + bot_pct)) * h_tot1, 1)
        h_pos_p = max(1.0, y_base_p - y_top1)
        h_neg_p = max(1.0, y_bot1 - y_base_p)
        pct_ticks = [
            {"y": round(y_top1 + i * (h_pos_p / 2), 1), "label": str(100 - i * 50)}
            for i in range(3)
        ]
        if h_neg_p >= 12.0:
            pct_ticks.append({"y": round(y_base_p + h_neg_p, 1), "label": f"-{_fmt_tick(bot_pct, 0)}"})
    else:
        y_base_p = y_bot1
        h_pos_p = h_tot1
        h_neg_p = 0.0
        pct_ticks = [
            {"y": round(y_top1 + i * (h_pos_p / 4), 1), "label": str(100 - i * 25)}
            for i in range(5)
        ]
    pct_bars = []
    for idx, (lbl, pc, pb) in enumerate(pct_raw):
        cx = 128.0 + idx * 140.0
        if pc < 0 and bot_pct > 0:
            hc = max(4.0, round(min(bot_pct, abs(pc)) / bot_pct * h_neg_p, 1))
            yc = y_base_p
            tc_y = round(y_base_p + hc + 13.0, 1)
        else:
            hc = round(min(100.0, max(0.0, pc)) / 100.0 * h_pos_p, 1)
            yc = round(y_base_p - hc, 1)
            tc_y = max(15.0, round(yc - 7.0, 1))
        if pb < 0 and bot_pct > 0:
            hb = max(4.0, round(min(bot_pct, abs(pb)) / bot_pct * h_neg_p, 1))
            yb = y_base_p
            tb_y = round(y_base_p + hb + 13.0, 1)
        else:
            hb = round(min(100.0, max(0.0, pb)) / 100.0 * h_pos_p, 1)
            yb = round(y_base_p - hb, 1)
            tb_y = max(15.0, round(yb - 7.0, 1))
        pct_bars.append({
            "label": lbl, "cx": cx,
            "x_cons": cx - 45.0, "y_cons": yc, "h_cons": hc,
            "cls_cons": "pres-bar-neg" if pc < 0 else "pres-bar-cons",
            "txt_cons_y": tc_y,
            "lbl_cons": f"{format_it(pc, 1)}%",
            "x_bgt": cx + 3.0, "y_bgt": yb, "h_bgt": hb,
            "cls_bgt": "pres-bar-neg" if pb < 0 else "pres-bar-bgt",
            "txt_bgt_y": tb_y,
            "lbl_bgt": f"{format_it(pb, 1)}%",
            "cons": pc, "bgt": pb,
        })
    # Insight Slide 1
    rows_by_id = {r["id"]: r for r in data["rows"]}
    scorte_delta = (
        rows_by_id["b_var_scorte"]["consuntivo"] - rows_by_id["b_var_scorte"]["budget"]
        if "b_var_scorte" in rows_by_id else 0.0
    )
    da = totals["A"]["consuntivo"] - totals["A"]["budget"]
    db = totals["B"]["consuntivo"] - totals["B"]["budget"]
    dh = totals["H"]["consuntivo"] - totals["H"]["budget"]
    if totals["A"]["budget"] == 0 and totals["A"]["consuntivo"] == 0:
        s1_insight = "Inserisci i valori nel Modello Dati per visualizzare la sintesi dei margini e gli scostamenti principali."
    elif dh < 0:
        if da < 0 and db > 0:
            scorte_note = f", inclusi {_signed_short(scorte_delta, True)} di variazione scorte" if scorte_delta > 0.005 else ""
            s1_detail = f"i minori costi delle Materie Prime ({_signed_short(db, True)}{scorte_note}) attenuano solo in parte il calo dei ricavi ({_signed_short(da, True)})."
        else:
            s1_detail = "gli scostamenti sui costi e sui ricavi riducono la marginalità operativa rispetto al target."
        s1_insight = (
            f"EBITDA a {_short_eur(totals['H']['consuntivo'], True)} ({_signed_short(dh, True)} vs Budget) e Risultato Netto a "
            f"{_short_eur(totals['NETTO']['consuntivo'], True)}: {s1_detail}"
        )
    else:
        s1_insight = (
            f"Risultato operativo sopra il Budget: EBITDA a {_short_eur(totals['H']['consuntivo'], True)} "
            f"({_signed_short(dh, True)}) e Risultato Netto a {_short_eur(totals['NETTO']['consuntivo'], True)}."
        )

    # --- SLIDE 2: Ponte EBITDA (Waterfall) ---
    eb_bgt = totals["H"]["budget"]
    eb_cons = totals["H"]["consuntivo"]
    deltas_wf = [
        ("Δ Ricavi (A)", totals["A"]["consuntivo"] - totals["A"]["budget"]),
        ("Δ Mat. Prime (B)", totals["B"]["consuntivo"] - totals["B"]["budget"]),
        ("Δ Variabili (C)", totals["C"]["consuntivo"] - totals["C"]["budget"]),
        ("Δ Vendita (D)", totals["D"]["consuntivo"] - totals["D"]["budget"]),
        ("Δ Fissi (F+G)", (totals["F"]["consuntivo"] + totals["G"]["consuntivo"]) - (totals["F"]["budget"] + totals["G"]["budget"])),
    ]
    raw_steps = [("EBITDA Budget", 0.0, eb_bgt, eb_bgt, "anchor_bgt")]
    running = eb_bgt
    for lbl, dval in deltas_wf:
        nxt = running + dval
        raw_steps.append((lbl, running, nxt, dval, "delta"))
        running = nxt
    raw_steps.append(("EBITDA Cons.", 0.0, eb_cons, eb_cons, "anchor_cons"))

    all_pts = [0.0] + [p for _, s, e, _, _ in raw_steps for p in (s, e)]
    wf_min, wf_max = min(all_pts), max(all_pts)
    if abs(wf_max - wf_min) < 1e-6:
        wf_min, wf_max = -100.0, 100.0
    wy_top, wy_bot = 42.0, 248.0
    wh = wy_bot - wy_top

    def _wf_y(val):
        return round(wy_top + (wf_max - val) / (wf_max - wf_min) * wh, 1)

    def _wf_drill(lbl, val, kind):
        sec_map = {
            "Δ Ricavi (A)": ("A",),
            "Δ Mat. Prime (B)": ("B",),
            "Δ Variabili (C)": ("C",),
            "Δ Vendita (D)": ("D",),
            "Δ Fissi (F+G)": ("F", "G"),
        }
        if kind in ("anchor_bgt", "anchor_cons"):
            col = "budget" if kind == "anchor_bgt" else "consuntivo"
            items = [
                {"label": "A) Ricavi", "val": _short_eur(totals["A"][col], True), "css": "neutral"},
                {"label": "E) MOL", "val": _short_eur(totals["E"][col], True), "css": "neutral"},
                {"label": "F+G) Costi Fissi", "val": _short_eur(-(abs(totals["F"][col] + totals["G"][col])), True), "css": "neutral"},
                {"label": "H) EBITDA", "val": _short_eur(totals["H"][col], True), "css": "pos" if totals["H"][col] >= 0 else "neg"},
            ]
            return {"title": f"{lbl}: {_short_eur(val, True)}", "sub": f"Netto: {_short_eur(totals['NETTO'][col], True)}", "items": items}
        secs = sec_map.get(lbl, ())
        sec_rows = [r for r in data["rows"] if r["section"] in secs and (abs(r["consuntivo"]) > 0.005 or abs(r["budget"]) > 0.005)]
        sec_rows.sort(key=lambda r: abs(r["consuntivo"] - r["budget"]), reverse=True)
        items = []
        for r in sec_rows[:4]:
            d = round(r["consuntivo"] - r["budget"], 2)
            items.append({
                "label": r["voce"] or r["id"],
                "val": _signed_short(d, True),
                "css": "pos" if d > 0 else ("neg" if d < 0 else "neutral"),
            })
        c_sum = sum(totals[s]["consuntivo"] for s in secs)
        b_sum = sum(totals[s]["budget"] for s in secs)
        return {
            "title": f"{lbl}: {_signed_short(val, True)}",
            "sub": f"Cons {_short_eur(c_sum, True)} vs Bgt {_short_eur(b_sum, True)}",
            "items": items,
        }

    wf_zero_y = _wf_y(0.0)
    wf_bars = []
    for idx, (lbl, st, en, val, kind) in enumerate(raw_steps):
        cx = 102.0 + idx * 108.0
        y1, y2 = _wf_y(st), _wf_y(en)
        ry = min(y1, y2)
        rh = max(3.0, round(abs(y2 - y1), 1))
        if kind == "anchor_bgt":
            cls = "pres-bar-bgt"
            v_txt = _short_eur(val)
            is_up = val >= 0
        elif kind == "anchor_cons":
            cls = "pres-bar-cons"
            v_txt = _short_eur(val)
            is_up = val >= 0
        else:
            cls = "pres-bar-pos" if val >= 0 else "pres-bar-neg"
            v_txt = _signed_short(val)
            is_up = val >= 0
        wf_bars.append({
            "label": lbl, "cx": cx, "x": cx - 32.0, "w": 64.0,
            "y": ry, "h": rh, "cls": cls,
            "val_txt": v_txt,
            "val_y": round(ry - 9.0, 1) if is_up else round(ry + rh + 15.0, 1),
            "val_cls": "pres-val-strong" if kind != "delta" else ("pres-val-pos" if val >= 0 else "pres-val-neg"),
            "end_y": y2, "val": val,
            "drill": _wf_drill(lbl, val, kind),
        })
    wf_connectors = [
        {"x1": wf_bars[i]["x"] + 64.0, "x2": wf_bars[i + 1]["x"], "y": wf_bars[i]["end_y"]}
        for i in range(len(wf_bars) - 1)
    ]
    best_pos = max(deltas_wf, key=lambda x: x[1])
    worst_neg = min(deltas_wf, key=lambda x: x[1])
    wf_bgt_map = {
        "Δ Ricavi (A)": totals["A"]["budget"],
        "Δ Mat. Prime (B)": totals["B"]["budget"],
        "Δ Variabili (C)": totals["C"]["budget"],
        "Δ Vendita (D)": totals["D"]["budget"],
        "Δ Fissi (F+G)": totals["F"]["budget"] + totals["G"]["budget"],
    }
    s2_net_pct = _fmt_pct_signed(dh, eb_bgt) or "n.d."
    s2_neg_pct = _fmt_pct_signed(worst_neg[1], wf_bgt_map.get(worst_neg[0])) or "n.d."
    s2_pos_pct = _fmt_pct_signed(best_pos[1], wf_bgt_map.get(best_pos[0])) or "n.d."
    s2_kpis = [
        _kpi_card(
            "Scostamento Netto EBITDA",
            _signed_short(dh, True),
            f"Bgt {_short_eur(eb_bgt, True)} → Cons {_short_eur(eb_cons, True)}",
            s2_net_pct,
            "pos" if dh > 0 else ("neg" if dh < 0 else "neutral"),
        ),
        _kpi_card(
            "Impatto Negativo Principale",
            _signed_short(worst_neg[1], True),
            worst_neg[0],
            s2_neg_pct,
            "neg" if worst_neg[1] < 0 else ("pos" if worst_neg[1] > 0 else "neutral"),
        ),
        _kpi_card(
            "Compensazione Principale",
            _signed_short(best_pos[1], True),
            best_pos[0],
            s2_pos_pct,
            "pos" if best_pos[1] > 0 else ("neg" if best_pos[1] < 0 else "neutral"),
        ),
    ]
    if wf_max == 100.0 and wf_min == -100.0 and eb_bgt == 0 and eb_cons == 0:
        s2_insight = "Nessuno scostamento registrato sull'EBITDA: compila Consuntivo e Budget per attivare il ponte."
    else:
        s2_insight = (
            f"L'EBITDA passa da {_short_eur(eb_bgt, True)} (Budget) a {_short_eur(eb_cons, True)} (Consuntivo, {_signed_short(dh, True)}). "
            f"Impatto negativo principale: {worst_neg[0]} ({_signed_short(worst_neg[1], True)}); "
            f"principale compensazione: {best_pos[0]} ({_signed_short(best_pos[1], True)})."
        )

    # --- SLIDE 3: Famiglie (Δ Volume, Δ Prezzo e Δ Costo Unitario MP / Margine) ---
    fam_rows = fams["rows"] if fams else []
    if mode == "demo":
        macro_labels = {
            "PF_P": "PF Polveri",
            "PF_A": "PF Acriliche",
            "PF_V": "PF Viniliche",
            "PCL": "Conto Lav.",
            "MP": "Mat. Prime",
        }
        agg = []
        idx_map = {}
        for r in fam_rows:
            mkey = next((k for k in macro_labels if r["code"] == k or r["code"].startswith(k + "_")), None)
            key = mkey or r["code"]
            lbl = macro_labels[mkey] if mkey else (r["label"] or "Altro")
            if key not in idx_map:
                idx_map[key] = len(agg)
                agg.append({
                    "label": lbl, "q_bgt": 0.0, "q_cons": 0.0,
                    "r_bgt": 0.0, "r_cons": 0.0, "c_bgt": 0.0, "c_cons": 0.0,
                    "dvol": 0.0, "dprice": 0.0, "dr": 0.0, "curs": set(),
                })
            slot = agg[idx_map[key]]
            slot["q_bgt"] += r["q_bgt"]
            slot["q_cons"] += r["q_cons"]
            slot["r_bgt"] += r["r_bgt"]
            slot["r_cons"] += r.get("r_cons", r["q_cons"] * r["p_cons_eur"])
            slot["c_bgt"] += r["cost_bgt"]
            slot["c_cons"] += r.get("cost_cons", 0.0)
            slot["dr"] += r["delta_r"]
            slot["curs"].add(r["p_cur"])
            slot["curs"].add(r["c_cur"])
        for slot in agg:
            if slot["q_bgt"] > 0 and slot["q_cons"] > 0:
                p_bgt_u = slot["r_bgt"] / slot["q_bgt"]
                p_cons_u = slot["r_cons"] / slot["q_cons"]
                slot["dvol"] = round((slot["q_cons"] - slot["q_bgt"]) * p_bgt_u, 2)
                slot["dprice"] = round((p_cons_u - p_bgt_u) * slot["q_cons"], 2)
            else:
                slot["dvol"] = round(slot["r_cons"] - slot["r_bgt"], 2)
                slot["dprice"] = 0.0
        fam_items = agg
    else:
        fam_items = [
            {
                "label": (r["label"][:16] + "…" if len(r["label"]) > 17 else r["label"]) if r["label"] else f"Famiglia {i + 1}",
                "q_bgt": r["q_bgt"], "q_cons": r["q_cons"],
                "r_bgt": r["r_bgt"], "r_cons": r.get("r_cons", r["q_cons"] * r["p_cons_eur"]),
                "c_bgt": r["cost_bgt"], "c_cons": r.get("cost_cons", 0.0),
                "dvol": r["delta_vol"], "dprice": r["delta_price"], "dr": r["delta_r"],
                "curs": {r["p_cur"], r["c_cur"]},
            }
            for i, r in enumerate(fam_rows)
            if (r["q_bgt"] > 0 or r["q_cons"] > 0)
        ]

    has_fams = len(fam_items) > 0
    has_cost_eff = any(x["c_cons"] > 0.005 for x in fam_items)
    tot_q_bgt_raw = sum(x["q_bgt"] for x in fam_items)
    tot_q_cons_raw = sum(x["q_cons"] for x in fam_items)
    for x in fam_items:
        if tot_q_bgt_raw > 0 and x["q_bgt"] > 0:
            p_bgt_u = x["r_bgt"] / x["q_bgt"]
            bgt_vol_eff = tot_q_cons_raw * p_bgt_u * (x["q_bgt"] / tot_q_bgt_raw)
            x["dvol_puro"] = round(bgt_vol_eff - x["r_bgt"], 2)
            x["dmix"] = round(x["dvol"] - x["dvol_puro"], 2)
        else:
            x["dvol_puro"] = 0.0
            x["dmix"] = 0.0
        if has_cost_eff:
            x["dmarg"] = round((x["r_cons"] - x["c_cons"]) - (x["r_bgt"] - x["c_bgt"]), 2)
            if x["q_bgt"] > 0 and x["q_cons"] > 0:
                cb_u = x["c_bgt"] / x["q_bgt"]
                cc_u = x["c_cons"] / x["q_cons"]
                x["dcost"] = round((cb_u - cc_u) * x["q_cons"], 2)
            else:
                x["dcost"] = 0.0
        else:
            x["dcost"] = 0.0
            x["dmarg"] = x["dr"]

    tot_dvol = round(sum(x["dvol"] for x in fam_items), 2)
    tot_dvol_puro = round(sum(x["dvol_puro"] for x in fam_items), 2)
    tot_dmix = round(sum(x["dmix"] for x in fam_items), 2)
    tot_dprice = round(sum(x["dprice"] for x in fam_items), 2)
    tot_dcost = round(sum(x["dcost"] for x in fam_items), 2)
    tot_dmarg = round(sum(x["dmarg"] for x in fam_items), 2)
    tot_dr = round(sum(x["dr"] for x in fam_items), 2)
    tot_q_bgt = round(tot_q_bgt_raw, 0)
    tot_q_cons = round(tot_q_cons_raw, 0)
    vol_split_sub = f"Vol {_signed_short(tot_dvol_puro)} · Mix {_signed_short(tot_dmix)}" if tot_q_bgt_raw > 0 else ""
    tot_r_fam_bgt = sum(x["r_bgt"] for x in fam_items)
    tot_c_fam_bgt = sum(x["c_bgt"] for x in fam_items)
    tot_m_fam_bgt = tot_r_fam_bgt - tot_c_fam_bgt

    if has_cost_eff:
        s3_kpis = [
            _kpi_card(
                "Effetto Volume + Mix",
                _signed_short(tot_dvol, True),
                vol_split_sub or "Su Ricavi Famiglie",
                _fmt_pct_signed(tot_dvol, tot_r_fam_bgt) or "n.d.",
                "pos" if tot_dvol > 0 else ("neg" if tot_dvol < 0 else "neutral"),
            ),
            _kpi_card(
                "Effetto Prezzo",
                _signed_short(tot_dprice, True),
                f"Ricavi Bgt {_short_eur(tot_r_fam_bgt, True)}",
                _fmt_pct_signed(tot_dprice, tot_r_fam_bgt) or "n.d.",
                "pos" if tot_dprice > 0 else ("neg" if tot_dprice < 0 else "neutral"),
            ),
            _kpi_card(
                "Effetto Costo u. MP",
                _signed_short(tot_dcost, True),
                f"Costi MP Bgt {_short_eur(tot_c_fam_bgt, True)}",
                _fmt_pct_signed(tot_dcost, tot_c_fam_bgt) or "n.d.",
                "pos" if tot_dcost > 0 else ("neg" if tot_dcost < 0 else "neutral"),
            ),
            _kpi_card(
                "Δ Margine MP Famiglie",
                _signed_short(tot_dmarg, True),
                f"Marg. Bgt {_short_eur(tot_m_fam_bgt, True)}",
                _fmt_pct_signed(tot_dmarg, tot_m_fam_bgt) or "n.d.",
                "pos" if tot_dmarg > 0 else ("neg" if tot_dmarg < 0 else "neutral"),
            ),
        ]
    else:
        em_b = fams["emulsioni_bgt"] if fams else None
        em_c = fams["emulsioni_cons"] if fams else None
        if em_b is not None:
            q_lbl, q_val = "Emulsioni (Bgt → Cons)", f"{format_it(em_b, 0)} → {format_it(em_c, 0)} t"
            q_delta, q_base = em_c - em_b, em_b
        else:
            q_lbl, q_val = "Volumi Totali (Bgt → Cons)", f"{format_it(tot_q_bgt, 0)} → {format_it(tot_q_cons, 0)} t"
            q_delta, q_base = tot_q_cons - tot_q_bgt, tot_q_bgt
        s3_kpis = [
            _kpi_card(
                "Effetto Volume + Mix",
                _signed_short(tot_dvol, True),
                vol_split_sub or "Su Ricavi Famiglie",
                _fmt_pct_signed(tot_dvol, tot_r_fam_bgt) or "n.d.",
                "pos" if tot_dvol > 0 else ("neg" if tot_dvol < 0 else "neutral"),
            ),
            _kpi_card(
                "Effetto Prezzo Totale",
                _signed_short(tot_dprice, True),
                f"Ricavi Bgt {_short_eur(tot_r_fam_bgt, True)}",
                _fmt_pct_signed(tot_dprice, tot_r_fam_bgt) or "n.d.",
                "pos" if tot_dprice > 0 else ("neg" if tot_dprice < 0 else "neutral"),
            ),
            _kpi_card(
                q_lbl,
                q_val,
                "Scostamento volumi",
                _fmt_pct_signed(q_delta, q_base) or "n.d.",
                "pos" if q_delta > 0 else ("neg" if q_delta < 0 else "neutral"),
            ),
        ]

    fam_bars = []
    fy_top, fy_bot = 42.0, 238.0
    fh = fy_bot - fy_top
    all_fv = [0.0] + [
        v for x in fam_items
        for v in ((x["dvol"], x["dprice"], x["dcost"]) if has_cost_eff else (x["dvol"], x["dprice"]))
    ]
    f_min, f_max = min(all_fv), max(all_fv)
    if abs(f_max - f_min) < 1e-6:
        f_min, f_max = -100.0, 100.0

    def _f_y(val):
        return round(fy_top + (f_max - val) / (f_max - f_min) * fh, 1)

    def _fam_drill(item):
        dq = round(item["q_cons"] - item["q_bgt"], 0)
        dq_str = f"{'+' if dq > 0 else ''}{format_it(dq, 0)} t"
        pb_u = item["r_bgt"] / item["q_bgt"] if item["q_bgt"] > 0 else 0.0
        pc_u = item["r_cons"] / item["q_cons"] if item["q_cons"] > 0 else 0.0
        items = [
            {"label": "Volumi", "val": f"{format_it(item['q_bgt'], 0)} → {format_it(item['q_cons'], 0)} t ({dq_str})", "css": "pos" if dq > 0 else ("neg" if dq < 0 else "neutral")},
            {"label": "Ricavi", "val": f"{_short_eur(item['r_bgt'], True)} → {_short_eur(item['r_cons'], True)} ({_signed_short(item['dr'], True)})", "css": "pos" if item["dr"] > 0 else ("neg" if item["dr"] < 0 else "neutral")},
            {"label": "Prezzo medio", "val": f"{format_it(pb_u, 0)} → {format_it(pc_u, 0)} €/t", "css": "pos" if pc_u >= pb_u else "neg"},
        ]
        if has_cost_eff and item["q_bgt"] > 0 and item["q_cons"] > 0:
            cb_u = item["c_bgt"] / item["q_bgt"]
            cc_u = item["c_cons"] / item["q_cons"]
            mb = item["r_bgt"] - item["c_bgt"]
            mc = item["r_cons"] - item["c_cons"]
            items.append({"label": "Costo u. MP", "val": f"{format_it(cb_u, 0)} → {format_it(cc_u, 0)} €/t ({_signed_short(item['dcost'], True)})", "css": "pos" if item["dcost"] >= 0 else "neg"})
            items.append({"label": "Margine MP", "val": f"{_short_eur(mb, True)} → {_short_eur(mc, True)} ({_signed_short(item['dmarg'], True)})", "css": "pos" if item["dmarg"] >= 0 else "neg"})
        cur_txt = " · Valuta: " + "/".join(sorted(item.get("curs") or {"EUR"}))
        vol_txt = (
            f"Vol puro {_signed_short(item['dvol_puro'])} · Mix {_signed_short(item['dmix'])}"
            if tot_q_bgt_raw > 0 else f"Δ Vol {_signed_short(item['dvol'], True)}"
        )
        return {"title": item["label"], "sub": f"{vol_txt} · Δ Prz {_signed_short(item['dprice'], True)}{cur_txt}", "items": items}

    fam_zero_y = _f_y(0.0)
    marg_bars = []
    marg_ticks = []
    marg_mode_label = "Margine MP (€)" if has_cost_eff else "Ricavi (€)"
    if has_fams:
        n_f = len(fam_items)
        step = 730.0 / n_f
        bw = round(min(32.0, max(14.0, step * 0.22)), 1) if has_cost_eff else round(min(44.0, max(16.0, step * 0.28)), 1)
        for idx, item in enumerate(fam_items):
            cx = round(58.0 + (idx + 0.5) * step, 1)
            yv_end, yp_end = _f_y(item["dvol"]), _f_y(item["dprice"])
            yv = min(fam_zero_y, yv_end)
            hv = max(3.0, round(abs(yv_end - fam_zero_y), 1)) if abs(item["dvol"]) > 0.005 else 0.0
            yp = min(fam_zero_y, yp_end)
            hp = max(3.0, round(abs(yp_end - fam_zero_y), 1)) if abs(item["dprice"]) > 0.005 else 0.0
            drill = _fam_drill(item)

            if has_cost_eff:
                yc_end = _f_y(item["dcost"])
                yc = min(fam_zero_y, yc_end)
                hc = max(3.0, round(abs(yc_end - fam_zero_y), 1)) if abs(item["dcost"]) > 0.005 else 0.0
                gap = 4.0
                x_vol = round(cx - bw * 1.5 - gap, 1)
                x_price = round(cx - bw / 2.0, 1)
                x_cost = round(cx + bw / 2.0 + gap, 1)

                tv_y = round(yv - 7.0, 1) if item["dvol"] >= 0 else round(yv + hv + 13.0, 1)
                tp_y = round(yp - 7.0, 1) if item["dprice"] >= 0 else round(yp + hp + 13.0, 1)
                tc_y = round(yc - 7.0, 1) if item["dcost"] >= 0 else round(yc + hc + 13.0, 1)

                tv_x, anc_v = round(x_vol + bw / 2.0, 1), "middle"
                tp_x, anc_p = cx, "middle"
                tc_x, anc_c = round(x_cost + bw / 2.0, 1), "middle"

                # Evita collisioni tra etichette vicine sullo stesso lato dello zero
                same_vp = abs(tv_y - tp_y) < 16.0
                same_pc = abs(tp_y - tc_y) < 16.0
                if same_vp and same_pc:
                    tv_x, anc_v = round(cx - 8.0, 1), "end"
                    tc_x, anc_c = round(cx + 8.0, 1), "start"
                    tp_y = round(tp_y - 16.0, 1) if item["dprice"] >= 0 else round(tp_y + 16.0, 1)
                elif same_vp:
                    tv_y = round(tv_y - 16.0, 1) if item["dvol"] >= 0 else round(tv_y + 16.0, 1)
                elif same_pc:
                    tc_y = round(tc_y - 16.0, 1) if item["dcost"] >= 0 else round(tc_y + 16.0, 1)

                fam_bars.append({
                    "label": item["label"], "cx": cx, "bw": bw,
                    "x_vol": x_vol, "y_vol": yv, "h_vol": hv,
                    "lbl_vol": _signed_short(item["dvol"]), "txt_vol_x": tv_x, "anc_vol": anc_v, "txt_vol_y": tv_y,
                    "x_price": x_price, "y_price": yp, "h_price": hp,
                    "lbl_price": _signed_short(item["dprice"]), "txt_price_x": tp_x, "anc_price": anc_p, "txt_price_y": tp_y,
                    "x_cost": x_cost, "y_cost": yc, "h_cost": hc,
                    "lbl_cost": _signed_short(item["dcost"]), "txt_cost_x": tc_x, "anc_cost": anc_c, "txt_cost_y": tc_y,
                    "dvol": item["dvol"], "dprice": item["dprice"], "dcost": item["dcost"],
                    "dmarg": item["dmarg"], "dmarg_lbl": _signed_short(item["dmarg"]),
                    "dmarg_cls": "pres-val-pos" if item["dmarg"] > 0 else ("pres-val-neg" if item["dmarg"] < 0 else "pres-axis-tick"),
                    "dr": item["dr"], "q_bgt": round(item["q_bgt"], 0), "q_cons": round(item["q_cons"], 0),
                    "drill": drill,
                })
            else:
                tv_y = round(yv - 8.0, 1) if item["dvol"] >= 0 else round(yv + hv + 14.0, 1)
                tp_y = round(yp - 8.0, 1) if item["dprice"] >= 0 else round(yp + hp + 14.0, 1)
                close_pair = abs(tv_y - tp_y) < 16.0
                fam_bars.append({
                    "label": item["label"], "cx": cx, "bw": bw,
                    "x_vol": round(cx - bw - 3.0, 1), "y_vol": yv, "h_vol": hv,
                    "lbl_vol": _signed_short(item["dvol"]),
                    "txt_vol_x": round(cx - 5.0, 1) if close_pair else round(cx - bw / 2 - 3.0, 1),
                    "anc_vol": "end" if close_pair else "middle", "txt_vol_y": tv_y,
                    "x_price": round(cx + 3.0, 1), "y_price": yp, "h_price": hp,
                    "lbl_price": _signed_short(item["dprice"]),
                    "txt_price_x": round(cx + 5.0, 1) if close_pair else round(cx + bw / 2 + 3.0, 1),
                    "anc_price": "start" if close_pair else "middle", "txt_price_y": tp_y,
                    "x_cost": 0.0, "y_cost": 0.0, "h_cost": 0.0,
                    "lbl_cost": "", "txt_cost_x": 0.0, "anc_cost": "middle", "txt_cost_y": 0.0,
                    "dvol": item["dvol"], "dprice": item["dprice"], "dcost": 0.0,
                    "dmarg": item["dr"], "dmarg_lbl": "", "dmarg_cls": "pres-axis-tick",
                    "dr": item["dr"], "q_bgt": round(item["q_bgt"], 0), "q_cons": round(item["q_cons"], 0),
                    "drill": drill,
                })

        # Vista alternativa Slide 3: Margine MP (o Ricavi) Consuntivo vs Budget
        m_pairs = [
            (
                item,
                (item["r_cons"] - item["c_cons"]) if has_cost_eff else item["r_cons"],
                (item["r_bgt"] - item["c_bgt"]) if has_cost_eff else item["r_bgt"],
            )
            for item in fam_items
        ]
        m_top = _nice_top(max((max(0.0, mc, mb) for _, mc, mb in m_pairs), default=0.0))
        m_div, _ = (1_000_000.0, "M") if m_top >= 1_000_000 else ((1_000.0, "k") if m_top >= 1_000 else (1.0, ""))
        m_scaled = m_top / m_div
        m_dec = 0 if (m_scaled >= 4 and m_scaled % 4 == 0) else 1
        my_top, my_base, mh = 34.0, 240.0, 206.0
        marg_ticks = [
            {"y": round(my_top + i * (mh / 4), 1), "label": format_it(m_scaled * (4 - i) / 4, m_dec) + (" M" if m_div == 1_000_000 else (" k" if m_div == 1_000 else ""))}
            for i in range(5)
        ]
        mbw = round(min(44.0, max(18.0, step * 0.28)), 1)
        for idx, (item, mc, mb) in enumerate(m_pairs):
            cx = round(58.0 + (idx + 0.5) * step, 1)
            hc = round(max(0.0, mc) / m_top * mh, 1) if m_top else 0.0
            hb = round(max(0.0, mb) / m_top * mh, 1) if m_top else 0.0
            yc = my_base if mc < 0 else round(my_base - hc, 1)
            yb = my_base if mb < 0 else round(my_base - hb, 1)
            dm_val = round(mc - mb, 2)
            marg_bars.append({
                "label": item["label"], "cx": cx, "bw": mbw,
                "x_cons": round(cx - mbw - 3.0, 1), "y_cons": yc, "h_cons": 6.0 if mc < 0 else hc,
                "cls_cons": "pres-bar-neg" if mc < 0 else "pres-bar-cons",
                "lbl_cons": _short_eur(mc), "txt_cons_y": max(16.0, round(yc - 7.0, 1)),
                "x_bgt": round(cx + 3.0, 1), "y_bgt": yb, "h_bgt": 6.0 if mb < 0 else hb,
                "cls_bgt": "pres-bar-neg" if mb < 0 else "pres-bar-bgt",
                "lbl_bgt": _short_eur(mb), "txt_bgt_y": max(16.0, round(yb - 7.0, 1)),
                "dmarg_lbl": _signed_short(dm_val),
                "dmarg_cls": "pres-val-pos" if dm_val > 0 else ("pres-val-neg" if dm_val < 0 else "pres-axis-tick"),
                "drill": fam_bars[idx]["drill"],
            })

    # Riconciliazione Δ Ricavi CE vs Δ Ricavi Famiglie
    reconcile_diff = round(da - tot_dr, 2)
    reconcile_note = ""
    if has_fams and abs(reconcile_diff) >= 1.0:
        reconcile_note = (
            f"Riconciliazione Ricavi: Δ Ricavi CE {_signed_short(da, True)} vs Famiglie {_signed_short(tot_dr, True)} "
            f"(differenza {_signed_short(reconcile_diff, True)} dovuta ad Altri ricavi, Variazione PF e premi/trasporti non allocati alle singole famiglie)."
        )

    if not has_fams:
        s3_insight = "Nessuna famiglia compilata: inserisci quantità e prezzi in Budget Vendite per Famiglia per scomporre Δ Volume e Δ Prezzo."
    elif has_cost_eff:
        worst_marg = min(fam_items, key=lambda x: x["dmarg"])
        if tot_dprice < 0 and tot_dcost > 0:
            s3_insight = (
                f"Il calo dei prezzi ({_signed_short(tot_dprice, True)}) è in gran parte compensato dal calo del costo unitario MP "
                f"({_signed_short(tot_dcost, True)}): l'impatto netto sul margine MP si riduce a {_signed_short(tot_dmarg, True)} "
                f"(area più critica: {worst_marg['label']}, {_signed_short(worst_marg['dmarg'], True)})."
            )
        else:
            s3_insight = (
                f"Effetto Prezzo ({_signed_short(tot_dprice, True)}) ed Effetto Costo unitario MP ({_signed_short(tot_dcost, True)}) "
                f"portano a uno scostamento netto sul margine MP di {_signed_short(tot_dmarg, True)} "
                f"(area più critica: {worst_marg['label']}, {_signed_short(worst_marg['dmarg'], True)})."
            )
    else:
        top_vol = max(fam_items, key=lambda x: abs(x["dvol"]))
        s3_insight = (
            f"Effetto Volume complessivo {_signed_short(tot_dvol, True)} (trainato da {top_vol['label']}: {_signed_short(top_vol['dvol'], True)}) "
            f"contro un Effetto Prezzo di {_signed_short(tot_dprice, True)}, per uno scostamento ricavi netto di {_signed_short(tot_dr, True)}."
        )

    # Ponte EBITDA Budget Flessibile (Δ Volume puro -> Δ Mix -> Δ Prezzo/Altro)
    flex_wf = None
    if has_fams and tot_q_bgt_raw > 0:
        vol_ratio = tot_q_cons_raw / tot_q_bgt_raw
        r_fam_bgt = sum(x["r_bgt"] for x in fam_items)
        r_vol_eff = r_fam_bgt * vol_ratio
        r_mix_eff = sum(x["q_cons"] * (x["r_bgt"] / x["q_bgt"]) for x in fam_items if x["q_bgt"] > 0)
        dv_ric = r_vol_eff - r_fam_bgt
        dmix_ric = r_mix_eff - r_vol_eff

        b_bgt = totals["B"]["budget"]
        c_fam_bgt = sum(x["c_bgt"] for x in fam_items)
        mp_vol_eff = b_bgt * vol_ratio
        if c_fam_bgt > 0:
            mp_scale = abs(b_bgt) / c_fam_bgt
            mp_mix_eff = -sum(x["q_cons"] * (x["c_bgt"] / x["q_bgt"]) for x in fam_items if x["q_bgt"] > 0) * mp_scale
        else:
            mp_mix_eff = mp_vol_eff
        dv_mp = mp_vol_eff - b_bgt
        dmix_mp = mp_mix_eff - mp_vol_eff

        dv_c = totals["C"]["budget"] * (vol_ratio - 1.0)
        dmix_c = 0.0
        if mode == "demo" and "c_energia" in rows_by_id:
            en_bgt = rows_by_id["c_energia"]["budget"]
            ee_fixed = (3_950_000.0 * 0.41 / 8_997_222.22) * (1 + params["var_ee_pct"] / 100.0) * 3_300_000.0
            en_vol_eff = (en_bgt + ee_fixed) * vol_ratio - ee_fixed
            dv_c = (en_vol_eff - en_bgt) + (totals["C"]["budget"] - en_bgt) * (vol_ratio - 1.0)

            fam_by_lbl = {x["label"]: x for x in fam_items}
            q_a_c = (fam_by_lbl.get("PF Acriliche", {}).get("q_cons", 0.0) + fam_by_lbl.get("Conto Lav.", {}).get("q_cons", 0.0))
            q_p_c = fam_by_lbl.get("PF Polveri", {}).get("q_cons", 0.0)
            q_v_c = fam_by_lbl.get("PF Viniliche", {}).get("q_cons", 0.0) + 1.67 * q_p_c
            vap_c = q_a_c * (80.0 / 86.0) + q_v_c * (55.0 / 86.0)
            smc_c = q_a_c * 80.0 + q_v_c * 55.0 + q_p_c * 125.0
            kwh_c = q_a_c * 65.0 + q_v_c * 60.0 + q_p_c * 140.0 + 3_300_000.0
            en_mix_eff = compute_energy(params, smc=smc_c, kwh=kwh_c, vapore=vap_c, mode="demo")["totale"]
            dmix_en = en_mix_eff - en_vol_eff
            dmix_smalt = 0.0
            if "c_smaltimento" in rows_by_id:
                smalt_bgt = rows_by_id["c_smaltimento"]["budget"]
                dmix_smalt = (-10.24 * (q_a_c + q_v_c)) - (smalt_bgt * vol_ratio)
            dmix_c = dmix_en + dmix_smalt

        dv_d = totals["D"]["budget"] * (vol_ratio - 1.0)
        dmix_d = 0.0
        if "d_provvigioni" in rows_by_id:
            prov_bgt = rows_by_id["d_provvigioni"]["budget"]
            pf_p_slot = next((x for x in fam_items if x["label"] == "PF Polveri"), None)
            if pf_p_slot and pf_p_slot["q_bgt"] > 0:
                dmix_d = prov_bgt * (pf_p_slot["q_cons"] / pf_p_slot["q_bgt"] - vol_ratio)

        eb_dv = round(dv_ric + dv_mp + dv_c + dv_d, 2)
        eb_dmix = round(dmix_ric + dmix_mp + dmix_c + dmix_d, 2)
        eb_flex_vol = round(eb_bgt + eb_dv, 2)
        eb_flex_mix = round(eb_flex_vol + eb_dmix, 2)
        eb_dprz = round(eb_cons - eb_flex_mix, 2)

        dprz_ric = (totals["A"]["consuntivo"] - totals["A"]["budget"]) - dv_ric - dmix_ric
        dprz_mp = (totals["B"]["consuntivo"] - totals["B"]["budget"]) - dv_mp - dmix_mp
        dprz_cd = ((totals["C"]["consuntivo"] + totals["D"]["consuntivo"]) - (totals["C"]["budget"] + totals["D"]["budget"])) - dv_c - dmix_c - dv_d - dmix_d
        dprz_fg = (totals["F"]["consuntivo"] + totals["G"]["consuntivo"]) - (totals["F"]["budget"] + totals["G"]["budget"])

        f_steps = [
            ("EBITDA Budget", 0.0, eb_bgt, eb_bgt, "anchor_bgt", {
                "title": f"EBITDA Budget: {_short_eur(eb_bgt, True)}",
                "sub": f"Volumi Budget: {format_it(tot_q_bgt_raw, 0)} t",
                "items": [
                    {"label": "A) Ricavi Bgt", "val": _short_eur(totals["A"]["budget"], True), "css": "neutral"},
                    {"label": "E) MOL Bgt", "val": _short_eur(totals["E"]["budget"], True), "css": "neutral"},
                    {"label": "F+G) Fissi Bgt", "val": _short_eur(totals["F"]["budget"] + totals["G"]["budget"], True), "css": "neutral"},
                ],
            }),
            ("Δ Volume puro", eb_bgt, eb_flex_vol, eb_dv, "delta", {
                "title": f"Δ Volume puro: {_signed_short(eb_dv, True)}",
                "sub": f"EBITDA a volumi effettivi: {_short_eur(eb_flex_vol, True)} (+{format_it((vol_ratio - 1) * 100, 1)}% ton)",
                "items": [
                    {"label": "Ricavi", "val": _signed_short(dv_ric, True), "css": "pos" if dv_ric >= 0 else "neg"},
                    {"label": "Acquisto MP", "val": _signed_short(dv_mp, True), "css": "pos" if dv_mp >= 0 else "neg"},
                    {"label": "Variabili (C)", "val": _signed_short(dv_c, True), "css": "pos" if dv_c >= 0 else "neg"},
                    {"label": "Vendita (D)", "val": _signed_short(dv_d, True), "css": "pos" if dv_d >= 0 else "neg"},
                ],
            }),
            ("Δ Mix prodotti", eb_flex_vol, eb_flex_mix, eb_dmix, "delta", {
                "title": f"Δ Mix prodotti: {_signed_short(eb_dmix, True)}",
                "sub": f"EBITDA a mix effettivo: {_short_eur(eb_flex_mix, True)}",
                "items": [
                    {"label": "Ricavi (Mix)", "val": _signed_short(dmix_ric, True), "css": "pos" if dmix_ric >= 0 else "neg"},
                    {"label": "Consumo MP (Mix)", "val": _signed_short(dmix_mp, True), "css": "pos" if dmix_mp >= 0 else "neg"},
                    {"label": "Energia / Smalt. (Mix)", "val": _signed_short(dmix_c, True), "css": "pos" if dmix_c >= 0 else "neg"},
                    {"label": "Provvigioni (Mix)", "val": _signed_short(dmix_d, True), "css": "pos" if dmix_d >= 0 else "neg"},
                ],
            }),
            ("Δ Prezzo / Altro", eb_flex_mix, eb_cons, eb_dprz, "delta", {
                "title": f"Δ Prezzo / Costi / Altro: {_signed_short(eb_dprz, True)}",
                "sub": f"Da {_short_eur(eb_flex_mix, True)} (mix eff.) a {_short_eur(eb_cons, True)} (Cons.)",
                "items": [
                    {"label": "Ricavi / Premi", "val": _signed_short(dprz_ric, True), "css": "pos" if dprz_ric >= 0 else "neg"},
                    {"label": "MP + Scorte", "val": _signed_short(dprz_mp, True), "css": "pos" if dprz_mp >= 0 else "neg"},
                    {"label": "Energia / Var / Vend", "val": _signed_short(dprz_cd, True), "css": "pos" if dprz_cd >= 0 else "neg"},
                    {"label": "Fissi (F+G)", "val": _signed_short(dprz_fg, True), "css": "pos" if dprz_fg >= 0 else "neg"},
                ],
            }),
            ("EBITDA Cons.", 0.0, eb_cons, eb_cons, "anchor_cons", {
                "title": f"EBITDA Consuntivo: {_short_eur(eb_cons, True)}",
                "sub": f"Scostamento netto: {_signed_short(dh, True)} vs Budget · Netto {_short_eur(totals['NETTO']['consuntivo'], True)}",
                "items": [
                    {"label": "Vol + Mix", "val": _signed_short(eb_dv + eb_dmix, True), "css": "pos" if (eb_dv + eb_dmix) >= 0 else "neg"},
                    {"label": "Prezzo / Altro", "val": _signed_short(eb_dprz, True), "css": "pos" if eb_dprz >= 0 else "neg"},
                    {"label": "EBITDA Mix Eff.", "val": _short_eur(eb_flex_mix, True), "css": "neutral"},
                ],
            }),
        ]

        f_pts = [0.0] + [p for _, st, en, _, _, _ in f_steps for p in (st, en)]
        fl_min, fl_max = min(f_pts), max(f_pts)
        if abs(fl_max - fl_min) < 1e-6:
            fl_min, fl_max = -100.0, 100.0

        def _fl_y(val):
            return round(wy_top + (fl_max - val) / (fl_max - fl_min) * wh, 1)

        fl_zero_y = _fl_y(0.0)
        fl_bars = []
        for idx, (lbl, st, en, val, kind, drill) in enumerate(f_steps):
            cx = 122.0 + idx * 144.0
            y1, y2 = _fl_y(st), _fl_y(en)
            ry = min(y1, y2)
            rh = max(3.0, round(abs(y2 - y1), 1))
            if kind == "anchor_bgt":
                cls, v_txt = "pres-bar-bgt", _short_eur(val)
            elif kind == "anchor_cons":
                cls, v_txt = "pres-bar-cons", _short_eur(val)
            else:
                cls = "pres-bar-pos" if val >= 0 else "pres-bar-neg"
                v_txt = _signed_short(val)
            fl_bars.append({
                "label": lbl, "cx": cx, "x": cx - 40.0, "w": 80.0,
                "y": ry, "h": rh, "cls": cls,
                "val_txt": v_txt,
                "val_y": round(ry - 9.0, 1) if val >= 0 else round(ry + rh + 15.0, 1),
                "val_cls": "pres-val-strong" if kind != "delta" else ("pres-val-pos" if val >= 0 else "pres-val-neg"),
                "end_y": y2, "val": val, "drill": drill,
            })
        fl_connectors = [
            {"x1": fl_bars[i]["x"] + 80.0, "x2": fl_bars[i + 1]["x"], "y": fl_bars[i]["end_y"]}
            for i in range(len(fl_bars) - 1)
        ]
        flex_wf = {
            "zero_y": fl_zero_y, "bars": fl_bars, "connectors": fl_connectors,
            "eb_flex_mix": eb_flex_mix, "eb_flex_mix_lbl": _short_eur(eb_flex_mix, True),
        }

    # --- SLIDE 4: Energia & Struttura Costi (incluso Consuntivo vs Budget Energia su /demo) ---
    ch_en = data["charts"]["energy"]
    ch_bd = data["charts"]["breakdown"]
    en_compare = None
    if mode == "demo":
        c_tot_c = abs(totals["C"]["consuntivo"])
        en_row = rows_by_id.get("c_energia")
        en_bgt_abs = abs(en_row["budget"]) if en_row else abs(data["energy"]["totale"])
        en_cons_abs = abs(en_row["consuntivo"]) if en_row else 0.0
        en_delta = round(en_bgt_abs - en_cons_abs, 2)  # negativo se Cons > Bgt (sfavorevole)
        en_pct = round((en_cons_abs - en_bgt_abs) / en_bgt_abs * 100, 1) if en_bgt_abs > 0 else None
        en_max = max(en_cons_abs, en_bgt_abs, 1.0)
        en_compare = {
            "delta": en_delta,
            "cons_lbl": _short_eur(en_cons_abs, True),
            "bgt_lbl": _short_eur(en_bgt_abs, True),
            "delta_lbl": _signed_short(en_delta, True),
            "pct_lbl": None if en_pct is None else f"{'+' if en_pct > 0 else ''}{format_it(en_pct, 1)}%",
            "css": "pos" if en_delta > 0 else ("neg" if en_delta < 0 else "neutral"),
            "cons_w": round(en_cons_abs / en_max * 100, 1),
            "bgt_w": round(en_bgt_abs / en_max * 100, 1),
        }
        en_share = round(en_cons_abs / c_tot_c * 100, 1) if c_tot_c > 0 else 0.0
        co2_share = round(data["energy"]["co2"] / en_bgt_abs * 100, 1) if en_bgt_abs > 0 else 0.0
        s4_pills = [
            _kpi_card("Energia Consuntivo", en_compare["cons_lbl"], f"Bgt {en_compare['bgt_lbl']}", f"{format_it(en_share, 1)}% Costi C", "neutral"),
            _kpi_card(
                "Scostamento Energia",
                en_compare["delta_lbl"],
                "Consuntivo vs Budget",
                f"{en_compare['pct_lbl']} costo" if en_compare["pct_lbl"] else "n.d.",
                en_compare["css"],
            ),
            _kpi_card(
                "Var. Metano / EE (Bgt)",
                f"{'+' if params['var_metano_pct'] > 0 else ''}{format_it(params['var_metano_pct'], 1)}% / {'+' if params['var_ee_pct'] > 0 else ''}{format_it(params['var_ee_pct'], 1)}%",
                "Ipotesi prezzi Budget",
                "Parametri",
                "neutral",
            ),
            _kpi_card(
                "Quote CO₂ (Bgt)",
                _short_eur(data["energy"]["co2"], True),
                f"{format_it(params['costo_co2'], 0)} €/t · {format_it(params['quote_pagamento_pct'], 0)}% pag.",
                f"{format_it(co2_share, 1)}% En.",
                "neutral",
            ),
        ]
        s4_insight = (
            f"A Consuntivo l'energia è {en_compare['cons_lbl']} vs {en_compare['bgt_lbl']} a Budget "
            f"({en_compare['delta_lbl']}{', ' + en_compare['pct_lbl'] if en_compare['pct_lbl'] else ''}), "
            f"ma il Consuntivo non include le quote CO₂ ({_short_eur(data['energy']['co2'], True)} a Budget): "
            f"il Metano resta la prima voce ({format_it(ch_en['rows'][0]['pct'], 1)}%)."
        )
    else:
        tot_costs_b = (
            abs(min(0.0, totals["B"]["budget"]))
            + abs(min(0.0, totals["C"]["budget"]))
            + abs(min(0.0, totals["D"]["budget"]))
            + abs(min(0.0, totals["F"]["budget"]))
            + abs(min(0.0, totals["G"]["budget"]))
            + abs(min(0.0, totals["I"]["budget"]))
        )
        inc_pct = _margin_pct(tot_costs_b, totals["A"]["budget"])
        s4_pills = [
            _kpi_card("Costi Operativi Bgt", _short_eur(tot_costs_b, True), "Totale costi a Budget", f"{format_it(inc_pct, 1)}% Ric." if inc_pct is not None else "", "neutral"),
            _kpi_card("Incidenza su Ricavi", f"{format_it(inc_pct, 1)}%" if inc_pct is not None else "n.d.", "Costi Bgt / Ricavi Bgt", "", "neutral"),
            _kpi_card("Aliquota Imposte", f"{format_it(params['aliquota_imposte_pct'], 1)}%", "Parametro fiscale", "", "neutral"),
        ]
        if tot_costs_b > 0:
            dom = max(ch_en["rows"], key=lambda r: r["pct"])
            s4_insight = (
                f"Costi operativi a Budget pari a {_short_eur(tot_costs_b, True)}: la quota maggiore è "
                f"{dom['label']} ({format_it(dom['pct'], 1)}%, {dom['val']})."
            )
        else:
            s4_insight = "Inserisci i costi a Budget nel Modello Dati per visualizzare la composizione percentuale per area."

    # --- SLIDE 5: Conclusioni e Azioni Management (dinamiche sui dati) ---
    d_fg = (totals["F"]["consuntivo"] + totals["G"]["consuntivo"]) - (totals["F"]["budget"] + totals["G"]["budget"])
    d_net = totals["NETTO"]["consuntivo"] - totals["NETTO"]["budget"]
    var_pf_delta = (
        rows_by_id["a_var_pf"]["consuntivo"] - rows_by_id["a_var_pf"]["budget"]
        if "a_var_pf" in rows_by_id else 0.0
    )
    s5_kpis = [
        _kpi_card(
            "EBITDA Consuntivo",
            _short_eur(totals["H"]["consuntivo"], True),
            f"{_signed_short(dh, True)} vs Bgt",
            _fmt_pct_signed(dh, totals["H"]["budget"]) or "n.d.",
            "pos" if dh > 0 else ("neg" if dh < 0 else "neutral"),
        ),
        _kpi_card(
            "Δ Margine MP Famiglie" if has_cost_eff else "Δ Ricavi (A)",
            _signed_short(tot_dmarg if has_cost_eff else da, True),
            f"Prz {_signed_short(tot_dprice)} · Cost {_signed_short(tot_dcost)}" if has_cost_eff else f"Bgt {_short_eur(totals['A']['budget'], True)}",
            (_fmt_pct_signed(tot_dmarg, tot_m_fam_bgt) if has_cost_eff else _fmt_pct_signed(da, totals["A"]["budget"])) or "n.d.",
            ("pos" if tot_dmarg > 0 else ("neg" if tot_dmarg < 0 else "neutral")) if has_cost_eff else ("pos" if da > 0 else ("neg" if da < 0 else "neutral")),
        ),
        _kpi_card(
            "Scostamento Energia" if en_compare else "Scostamento Fissi (F+G)",
            en_compare["delta_lbl"] if en_compare else _signed_short(d_fg, True),
            f"Cons {en_compare['cons_lbl']} vs {en_compare['bgt_lbl']}" if en_compare else f"Cons {_short_eur(fissi_c, True)}",
            (f"{en_compare['pct_lbl']} costo" if en_compare["pct_lbl"] else "n.d.") if en_compare else (_fmt_pct_signed(d_fg, fissi_b) or "n.d."),
            en_compare["css"] if en_compare else ("pos" if d_fg > 0 else ("neg" if d_fg < 0 else "neutral")),
        ),
        _kpi_card(
            "Risultato Netto",
            _short_eur(totals["NETTO"]["consuntivo"], True),
            f"{_signed_short(d_net, True)} vs Bgt",
            _fmt_pct_signed(d_net, totals["NETTO"]["budget"]) or "n.d.",
            "pos" if d_net > 0 else ("neg" if d_net < 0 else "neutral"),
        ),
    ]

    d_fin = round(totals["M"]["consuntivo"] - totals["M"]["budget"], 2)
    d_str = round(totals["O"]["consuntivo"] - totals["O"]["budget"], 2)
    d_fin_str = round(d_fin + d_str, 2)
    tot_mag = round(scorte_delta + var_pf_delta, 2)
    usd_rev_bgt = round(sum(r["r_bgt"] for r in fam_rows if r.get("p_cur") == "USD"), 2)
    usd_rev_pct = round(usd_rev_bgt / totals["A"]["budget"] * 100.0, 1) if totals["A"]["budget"] > 0 else 0.0
    co2_bgt = round(data["energy"]["co2"], 2)
    mag_vs_eb = (
        round(tot_mag / totals["H"]["consuntivo"] * 100.0, 0)
        if totals["H"]["consuntivo"] > 0.005 and tot_mag > 0.005
        else None
    )

    s5_actions = []
    if has_fams and has_cost_eff:
        worst_m = min(fam_items, key=lambda x: x["dmarg"])
        best_m = max(fam_items, key=lambda x: x["dmarg"])
        a1_high = tot_dmarg < 0
        if a1_high:
            a1_text = f"Alzare i prezzi e ridurre gli sconti su {worst_m['label']} e aree in perdita; spingere le vendite sui prodotti più redditizi ({best_m['label']})."
        elif worst_m["dmarg"] < 0:
            a1_text = f"Margine complessivo sopra budget: consolidare la crescita su {best_m['label']} e recuperare lo scostamento residuo su {worst_m['label']}."
        else:
            a1_text = f"Tutte le famiglie sopra budget: difendere i listini e spingere il mix sulle linee più redditizie ({best_m['label']})."
        s5_actions.append({
            "priority": "Priorità Alta" if a1_high else "Opportunità",
            "sev": "high" if a1_high else "low",
            "title": "Pricing, Spread e Mix",
            "owner": "Commerciale & Acquisti · Breve termine",
            "hero": _signed_short(worst_m["dmarg"], True) if worst_m["dmarg"] < 0 else _signed_short(tot_dmarg, True),
            "hero_sub": f"{worst_m['label']} (peggiore) · {best_m['label']} {_signed_short(best_m['dmarg'], True)}",
            "action": a1_text,
            "_impact": abs(tot_dmarg),
        })
    else:
        a1_high = da < 0
        a1_text = (
            "Rivedere prezzi e sconti per linea di prodotto per recuperare il calo sul margine operativo lordo."
            if a1_high
            else "Ricavi sopra budget: difendere listini e mix commerciale per consolidare il margine operativo lordo."
        )
        s5_actions.append({
            "priority": "Priorità Alta" if a1_high else "Monitoraggio",
            "sev": "high" if a1_high else "low",
            "title": "Ricavi e Tenuta Margini",
            "owner": "Commerciale · Breve termine",
            "hero": _signed_short(da, True),
            "hero_sub": f"Δ Ricavi · MOL {_short_eur(totals['E']['consuntivo'], True)}",
            "action": a1_text,
            "_impact": abs(da),
        })

    if tot_mag > 0.005:
        if scorte_delta > 0.005 and var_pf_delta > 0.005:
            mag_action = f"Ridurre i nuovi acquisti per consumare le scorte MP ({_short_eur(scorte_delta, True)}) e vendere i PF già in casa ({_short_eur(var_pf_delta, True)}), liberando liquidità."
        elif scorte_delta > 0.005:
            mag_action = f"Ridurre i nuovi acquisti per consumare le scorte di materie prime già in magazzino ({_short_eur(scorte_delta, True)}), liberando liquidità."
        else:
            mag_action = f"Allineare la produzione agli ordini per vendere i prodotti finiti già in magazzino ({_short_eur(var_pf_delta, True)}), liberando liquidità."
        s5_actions.append({
            "priority": "Priorità Alta",
            "sev": "high",
            "title": "Scorte e Circolante",
            "owner": "Produzione & Supply Chain · Breve termine",
            "hero": _signed_short(tot_mag, True),
            "hero_sub": f"MP {_signed_short(scorte_delta)} · PF {_signed_short(var_pf_delta)}",
            "action": mag_action,
            "_impact": abs(tot_mag),
        })
    else:
        s5_actions.append({
            "priority": "Monitoraggio",
            "sev": "info",
            "title": "Materie Prime e Scorte",
            "owner": "Acquisti & Supply Chain · Continuo",
            "hero": _short_eur(abs(totals["B"]["consuntivo"]), True),
            "hero_sub": f"Scostamento {_signed_short(db, True)} vs Budget",
            "action": "Allineare acquisti e consumi di materie prime per proteggere margini e liquidità.",
            "_impact": abs(db),
        })

    if en_compare:
        a3_neg = en_compare["css"] == "neg"
        a3_text = (
            "Bloccare parte dei prezzi di gas e luce con contratti fissi e ridurre i consumi di vapore per pagare meno CO₂."
            if a3_neg
            else "Spesa energetica sotto budget: consolidare l'efficienza sul vapore e bloccare parte delle tariffe gas/luce contro futuri rincari."
        )
        s5_actions.append({
            "priority": "Priorità Media" if a3_neg else "Monitoraggio",
            "sev": "med" if a3_neg else "low",
            "title": "Energia e Quote CO₂",
            "owner": "Operations & Acquisti · Medio termine",
            "hero": en_compare["delta_lbl"],
            "hero_sub": f"Cons {en_compare['cons_lbl']} vs Bgt {en_compare['bgt_lbl']}",
            "action": a3_text,
            "_impact": abs(en_compare["delta"]),
        })
    else:
        dc = totals["C"]["consuntivo"] - totals["C"]["budget"]
        a3_neg = dc < 0
        a3_text = (
            "Ridurre gli sprechi su energia, materiali di consumo e lavorazioni per recuperare efficienza."
            if a3_neg
            else "Costi variabili sotto budget: mantenere il presidio su energia, consumabili e lavorazioni per consolidare l'efficienza."
        )
        s5_actions.append({
            "priority": "Priorità Media" if a3_neg else "Monitoraggio",
            "sev": "med" if a3_neg else "low",
            "title": "Efficienza Costi Variabili",
            "owner": "Operations · Medio termine",
            "hero": _signed_short(dc, True),
            "hero_sub": "Scostamento Costi Variabili (C)",
            "action": a3_text,
            "_impact": abs(dc),
        })

    if mode == "demo":
        usd_clause = (
            f"; proteggere con coperture sul cambio il {format_it(usd_rev_pct, 1)}% di vendite a budget in dollari."
            if usd_rev_pct > 0.05
            else "."
        )
        a4_text = (
            f"Tenere sotto controllo costi fissi e interessi bancari{usd_clause}"
            if (d_fg + d_fin) < 0
            else f"Costi fissi e oneri finanziari sotto budget: mantenere la disciplina sui costi di struttura{usd_clause}"
        )
        s5_actions.append({
            "priority": "Presidio Continuo",
            "sev": "info",
            "title": "Fissi, Finanza e USD",
            "owner": "Finanza & Direzione · Continuo",
            "hero": _signed_short(d_fg + d_fin, True),
            "hero_sub": f"Fissi {_signed_short(d_fg)} · Interessi {_signed_short(d_fin)} · USD Bgt {format_it(usd_rev_pct, 1)}%",
            "action": a4_text,
            "_impact": abs(d_fg + d_fin),
        })
    else:
        a4_med = (d_fg < 0 or d_fin < 0)
        a4_text = (
            "Tenere sotto controllo i costi fissi di struttura e il peso degli interessi bancari sull'utile netto."
            if a4_med
            else "Costi fissi e interessi sotto budget: preservare la leva operativa e la solidità finanziaria."
        )
        s5_actions.append({
            "priority": "Priorità Media" if a4_med else "Monitoraggio",
            "sev": "med" if a4_med else "low",
            "title": "Costi Fissi e Finanza",
            "owner": "Finanza & Direzione · Continuo",
            "hero": _signed_short(d_fg + d_fin, True),
            "hero_sub": f"Fissi {_signed_short(d_fg)} · Interessi {_signed_short(d_fin)}",
            "action": a4_text,
            "_impact": abs(d_fg + d_fin),
        })

    _sev_rank = {"high": 0, "med": 1, "info": 2, "low": 3}
    s5_actions.sort(key=lambda item: (_sev_rank.get(item.get("sev"), 9), -item.get("_impact", 0.0)))

    if totals["A"]["budget"] == 0 and totals["A"]["consuntivo"] == 0:
        s5_insight = "Compila il Conto Economico nel Modello Dati per generare automaticamente il piano d'azione manageriale."
    elif dh < 0:
        flex_note = (
            f"volumi e mix avrebbero portato l'EBITDA a {flex_wf['eb_flex_mix_lbl']}; "
            if flex_wf and flex_wf["eb_flex_mix"] > totals["H"]["budget"] else ""
        )
        net_phrase = (
            f"l'azienda resta in utile ({_short_eur(totals['NETTO']['consuntivo'], True)})"
            if totals["NETTO"]["consuntivo"] > 0
            else f"l'azienda chiude in perdita ({_short_eur(totals['NETTO']['consuntivo'], True)})"
        )
        s5_insight = (
            f"Sintesi direzionale: {flex_note}{net_phrase}, "
            f"ma per riportare l'EBITDA verso il target ({_short_eur(totals['H']['budget'], True)}) servono interventi mirati su spread prezzi/MP, rotazione scorte ed efficienza energetica."
        )
    else:
        s5_insight = (
            f"Sintesi direzionale: risultati superiori al Budget (EBITDA {_short_eur(totals['H']['consuntivo'], True)}, "
            f"Netto {_short_eur(totals['NETTO']['consuntivo'], True)}); consolidare mix commerciale e presidio dei costi variabili."
        )

    # --- SLIDE 6: Rischi e Mitigazioni (dinamica sui dati) ---
    worst_m_s6 = min(fam_items, key=lambda x: x["dmarg"]) if (has_fams and has_cost_eff) else None

    s6_kpis = [
        _kpi_card(
            "Compressione Margine MP" if has_cost_eff else "Esposizione Ricavi (A)",
            _signed_short(tot_dmarg if has_cost_eff else da, True),
            f"{worst_m_s6['label']} {_signed_short(worst_m_s6['dmarg'], True)}" if worst_m_s6 else f"Bgt {_short_eur(totals['A']['budget'], True)}",
            (_fmt_pct_signed(tot_dmarg, tot_m_fam_bgt) if has_cost_eff else _fmt_pct_signed(da, totals["A"]["budget"])) or "n.d.",
            ("pos" if tot_dmarg > 0 else ("neg" if tot_dmarg < 0 else "neutral")) if has_cost_eff else ("pos" if da > 0 else ("neg" if da < 0 else "neutral")),
        ),
        _kpi_card(
            "Capitale in Magazzino" if tot_mag > 0.005 else "Scostamento Mat. Prime (B)",
            _signed_short(tot_mag, True) if tot_mag > 0.005 else _signed_short(db, True),
            f"MP {_signed_short(scorte_delta)} · PF {_signed_short(var_pf_delta)}" if tot_mag > 0.005 else f"Cons {_short_eur(abs(totals['B']['consuntivo']), True)}",
            (f"{format_it(mag_vs_eb, 0)}% EBITDA" if mag_vs_eb is not None else "Assorbe cassa") if tot_mag > 0.005 else (_fmt_pct_signed(db, totals["B"]["budget"]) or "n.d."),
            "neg" if tot_mag > 0.005 else ("pos" if db > 0 else ("neg" if db < 0 else "neutral")),
        ),
        _kpi_card(
            "Energia & Rischio CO₂" if en_compare else "Scostamento Costi Fissi",
            en_compare["cons_lbl"] if en_compare else _signed_short(d_fg, True),
            f"CO₂ Bgt {_short_eur(co2_bgt, True)}" if en_compare else f"F+G Cons {_short_eur(fissi_c, True)}",
            (f"{en_compare['pct_lbl']} vs Bgt" if en_compare["pct_lbl"] else "n.d.") if en_compare else (_fmt_pct_signed(d_fg, fissi_b) or "n.d."),
            en_compare["css"] if en_compare else ("pos" if d_fg > 0 else ("neg" if d_fg < 0 else "neutral")),
        ),
        _kpi_card(
            "Esposizione Ricavi USD" if usd_rev_bgt > 0.005 else "Gestione Fin. & Straord.",
            _short_eur(usd_rev_bgt, True) if usd_rev_bgt > 0.005 else _signed_short(d_fin_str, True),
            f"Bgt · Cambio {format_it(params['cambio_usd_eur'], 5)}" if usd_rev_bgt > 0.005 else f"Fin {_signed_short(d_fin)} · Str {_signed_short(d_str)}",
            f"{format_it(usd_rev_pct, 1)}% Ric. Bgt" if usd_rev_bgt > 0.005 else (_fmt_pct_signed(d_fin_str, totals["H"]["budget"]) or "n.d."),
            "neutral" if usd_rev_bgt > 0.005 else ("pos" if d_fin_str > 0 else ("neg" if d_fin_str < 0 else "neutral")),
        ),
    ]

    s6_risks = []
    if has_fams and has_cost_eff and worst_m_s6:
        r1_high = tot_dmarg < 0
        s6_risks.append({
            "title": "Spread Prezzi / MP",
            "level": "Rischio Alto" if r1_high else "Rischio Basso",
            "sev": "high" if r1_high else "low",
            "origin": "Misto · Commerciale & Acquisti",
            "hero": _signed_short(tot_dmarg, True),
            "hero_sub": f"{worst_m_s6['label']} {_signed_short(worst_m_s6['dmarg'], True)} · Prz {_signed_short(tot_dprice)}",
            "desc": (
                f"Se i prezzi di vendita continuano a scendere più in fretta delle materie prime (critico su {worst_m_s6['label']}), il margine sparisce e si va in perdita."
                if r1_high
                else "Margine MP sopra budget, ma se i prezzi tornano a scendere più in fretta delle materie prime la redditività si comprime rapidamente."
            ),
            "_impact": abs(tot_dmarg),
        })
    else:
        r1_high = da < 0
        s6_risks.append({
            "title": "Tenuta Ricavi e Margini",
            "level": "Rischio Alto" if r1_high else "Monitoraggio",
            "sev": "high" if r1_high else "low",
            "origin": "Misto · Commerciale",
            "hero": _signed_short(da, True),
            "hero_sub": f"MOL Consuntivo {_short_eur(totals['E']['consuntivo'], True)}",
            "desc": (
                "Un ulteriore calo di volumi o prezzi riduce rapidamente il margine operativo e mette a rischio la copertura dei costi fissi."
                if r1_high
                else "Ricavi sopra budget: un'inversione di volumi o prezzi comprimerebbe rapidamente il margine operativo."
            ),
            "_impact": abs(da),
        })

    if tot_mag > 0.005:
        if scorte_delta > 0.005 and var_pf_delta > 0.005:
            mag_what = "scorte MP e PF"
        elif scorte_delta > 0.005:
            mag_what = "materie prime ferme a scorta"
        else:
            mag_what = "prodotti finiti invenduti"
        s6_risks.append({
            "title": "Liquidità e Scorte",
            "level": "Rischio Alto",
            "sev": "high",
            "origin": "Endogeno · Produzione & Supply Chain",
            "hero": f"{format_it(mag_vs_eb, 0)}% EBITDA" if mag_vs_eb is not None else _signed_short(tot_mag, True),
            "hero_sub": f"Stock {_signed_short(tot_mag, True)} (MP {_signed_short(scorte_delta)} · PF {_signed_short(var_pf_delta)})",
            "desc": f"{_short_eur(tot_mag, True)} di {mag_what} in magazzino bloccano liquidità vitale ed espongono l'azienda al rischio di svalutazione.",
            "_impact": abs(tot_mag),
        })
    else:
        r2_high = db < 0
        s6_risks.append({
            "title": "Volatilità Mat. Prime",
            "level": "Rischio Alto" if r2_high else "Monitoraggio",
            "sev": "high" if r2_high else "info",
            "origin": "Esogeno · Acquisti",
            "hero": _signed_short(db, True),
            "hero_sub": f"Cons {_short_eur(abs(totals['B']['consuntivo']), True)}",
            "desc": (
                "Costi materie prime sopra budget: ulteriori rincari non trasferiti sui listini comprimono direttamente la marginalità lorda."
                if r2_high
                else "Costi materie prime sotto budget, ma rincari improvvisi non trasferiti sui listini comprimono subito la marginalità lorda."
            ),
            "_impact": abs(db),
        })

    if en_compare:
        r3_high = en_compare["css"] == "neg"
        r3_desc = (
            f"Spesa energetica sopra budget ({en_compare['delta_lbl']}): restando esposti a gas, luce e permessi CO₂ ({_short_eur(co2_bgt, True)} a budget), nuovi rincari erodono subito l'utile."
            if r3_high
            else f"Spesa energetica sotto budget ({en_compare['delta_lbl']}), ma l'esposizione a gas, luce e permessi CO₂ ({_short_eur(co2_bgt, True)} a budget) resta sensibile a nuovi rincari."
        )
        s6_risks.append({
            "title": "Energia e Quote CO₂",
            "level": "Rischio Alto" if r3_high else "Rischio Medio",
            "sev": "high" if r3_high else "med",
            "origin": "Esogeno · Operations & Acquisti",
            "hero": en_compare["cons_lbl"],
            "hero_sub": f"{en_compare['delta_lbl']} vs Bgt · CO₂ Bgt {_short_eur(co2_bgt, True)}",
            "desc": r3_desc,
            "_impact": abs(en_compare["delta"]),
        })
    else:
        dc = totals["C"]["consuntivo"] - totals["C"]["budget"]
        r3_high = dc < 0
        s6_risks.append({
            "title": "Deriva Costi Variabili",
            "level": "Rischio Medio" if r3_high else "Monitoraggio",
            "sev": "med" if r3_high else "low",
            "origin": "Misto · Operations",
            "hero": _signed_short(dc, True),
            "hero_sub": "Scostamento Costi Variabili (C)",
            "desc": (
                "Costi variabili sopra budget: ulteriori aumenti unitari su energia, consumabili o lavorazioni riducono subito il margine per unità."
                if r3_high
                else "Costi variabili sotto budget: monitorare energia, consumabili e lavorazioni per evitare derive nei costi unitari."
            ),
            "_impact": abs(dc),
        })

    if usd_rev_bgt > 0.005:
        net_c = totals["NETTO"]["consuntivo"]
        net_tail = (
            f"l'utile netto ({_short_eur(net_c, True)}) si azzera."
            if net_c > 0
            else f"la perdita netta ({_short_eur(net_c, True)}) si aggrava ulteriormente."
        )
        s6_risks.append({
            "title": "Cambio USD e Oneri",
            "level": "Rischio Medio",
            "sev": "med",
            "origin": "Esogeno · Finanza & Direzione",
            "hero": f"{format_it(usd_rev_pct, 1)}% Ric. Bgt",
            "hero_sub": f"{_short_eur(usd_rev_bgt, True)} USD Bgt · Fin./Str. {_signed_short(d_fin_str, True)}",
            "desc": f"Il {format_it(usd_rev_pct, 1)}% del fatturato a budget ({_short_eur(usd_rev_bgt, True)}) è in dollari: se il dollaro si indebolisce o salgono gli interessi bancari, {net_tail}",
            "_impact": abs(usd_rev_bgt),
        })
    else:
        r4_med = (d_fg < 0 or d_fin_str < 0)
        s6_risks.append({
            "title": "Fissi e Gest. Finanziaria",
            "level": "Rischio Medio" if r4_med else "Monitoraggio",
            "sev": "med" if r4_med else "low",
            "origin": "Endogeno · Finanza & Direzione",
            "hero": _signed_short(d_fg + d_fin_str, True),
            "hero_sub": f"Fissi {_signed_short(d_fg)} · Fin./Str. {_signed_short(d_fin_str)}",
            "desc": (
                "Costi fissi e oneri finanziari sopra budget riducono il margine di sicurezza e comprimono rapidamente l'utile netto."
                if r4_med
                else "Costi fissi e gestione finanziaria sotto budget: preservare la disciplina di struttura per proteggere l'utile netto."
            ),
            "_impact": abs(d_fg + d_fin_str),
        })

    s6_pairs = sorted(
        zip(s6_risks, s6_kpis),
        key=lambda pair: (_sev_rank.get(pair[0].get("sev"), 9), -pair[0].get("_impact", 0.0)),
    )
    s6_risks = [pair[0] for pair in s6_pairs]
    s6_kpis = [pair[1] for pair in s6_pairs]

    if totals["A"]["budget"] == 0 and totals["A"]["consuntivo"] == 0:
        s6_insight = "Compila il Conto Economico nel Modello Dati per identificare automaticamente i rischi principali e le relative azioni di mitigazione."
    elif dh < 0:
        mag_phrase = f"proteggere la cassa dall'accumulo scorte ({_signed_short(tot_mag, True)}) e " if tot_mag > 0.005 else ""
        net_s6 = (
            f"l'azienda chiude in utile ({_short_eur(totals['NETTO']['consuntivo'], True)}) ma con margine di sicurezza ridotto"
            if totals["NETTO"]["consuntivo"] > 0
            else f"l'azienda chiude in perdita ({_short_eur(totals['NETTO']['consuntivo'], True)})"
        )
        s6_insight = (
            f"Profilo di rischio: {net_s6}; "
            f"priorità a {mag_phrase}stabilizzare spread prezzi/MP, coperture energetiche e gestione finanziaria."
        )
    else:
        s6_insight = (
            f"Profilo di rischio sotto controllo: EBITDA sopra Budget ({_short_eur(totals['H']['consuntivo'], True)}); "
            f"mantenere presidio attivo su scorte, volatilità materie prime/energia ed esposizione finanziaria."
        )

    net_c = totals["NETTO"]["consuntivo"]
    net_b = totals["NETTO"]["budget"]
    ng_scale = max(abs(net_c), abs(net_b), 1.0)
    if net_c > 0.005:
        ng_status, ng_css = "IN UTILE", "pos"
        ng_fill_w = max(3.5, min(50.0, round(net_c / ng_scale * 50.0, 1)))
        ng_fill_left = 50.0
        ng_note = f"{format_it(round(net_c / net_b * 100.0, 1), 1)}% del Bgt" if net_b > 0.005 else "Sopra pareggio"
    elif net_c < -0.005:
        ng_status, ng_css = "IN PERDITA", "neg"
        ng_fill_w = max(3.5, min(50.0, round(abs(net_c) / ng_scale * 50.0, 1)))
        ng_fill_left = round(50.0 - ng_fill_w, 1)
        ng_note = "Sotto pareggio"
    else:
        ng_status, ng_css = "PAREGGIO", "neutral"
        ng_fill_w, ng_fill_left = 0.0, 50.0
        ng_note = "Risultato nullo"
    if net_b > 0.005:
        ng_bgt_x = min(98.0, round(50.0 + net_b / ng_scale * 50.0, 1))
    elif net_b < -0.005:
        ng_bgt_x = max(2.0, round(50.0 - abs(net_b) / ng_scale * 50.0, 1))
    else:
        ng_bgt_x = None
    net_gauge = {
        "status": ng_status,
        "css": ng_css,
        "val_lbl": _signed_short(net_c, True) if abs(net_c) > 0.005 else "0 €",
        "bgt_lbl": _short_eur(net_b, True),
        "fill_left": ng_fill_left,
        "fill_w": ng_fill_w,
        "bgt_x": ng_bgt_x,
        "note": ng_note,
    }

    return {
        "slide1": {"kpis": slide1_kpis, "margins": margins, "net_gauge": net_gauge, "unit": unit, "zero_y": y_base1, "ticks": cmp_ticks, "bars": cmp_bars, "pct_zero_y": y_base_p, "pct_ticks": pct_ticks, "pct_bars": pct_bars, "insight": s1_insight},
        "slide2": {
            "kpis": s2_kpis,
            "zero_y": wf_zero_y, "bars": wf_bars, "connectors": wf_connectors,
            "flex": flex_wf,
            "best_pos": {"label": best_pos[0], "val": _signed_short(best_pos[1], True)},
            "worst_neg": {"label": worst_neg[0], "val": _signed_short(worst_neg[1], True)},
            "net_delta": _signed_short(dh, True),
            "net_css": "pos" if dh > 0 else ("neg" if dh < 0 else "neutral"),
            "insight": s2_insight,
        },
        "slide3": {
            "kpis": s3_kpis,
            "has_fams": has_fams, "has_cost_eff": has_cost_eff, "zero_y": fam_zero_y, "bars": fam_bars,
            "marg_ticks": marg_ticks, "marg_bars": marg_bars, "marg_mode_label": marg_mode_label,
            "tot_dvol": _signed_short(tot_dvol, True), "tot_dvol_css": "pos" if tot_dvol > 0 else ("neg" if tot_dvol < 0 else "neutral"),
            "vol_split_sub": vol_split_sub,
            "tot_dprice": _signed_short(tot_dprice, True), "tot_dprice_css": "pos" if tot_dprice > 0 else ("neg" if tot_dprice < 0 else "neutral"),
            "tot_dcost": _signed_short(tot_dcost, True), "tot_dcost_css": "pos" if tot_dcost > 0 else ("neg" if tot_dcost < 0 else "neutral"),
            "tot_dmarg": _signed_short(tot_dmarg, True), "tot_dmarg_css": "pos" if tot_dmarg > 0 else ("neg" if tot_dmarg < 0 else "neutral"),
            "tot_dr": _signed_short(tot_dr, True), "tot_dr_css": "pos" if tot_dr > 0 else ("neg" if tot_dr < 0 else "neutral"),
            "tot_q_bgt": tot_q_bgt, "tot_q_cons": tot_q_cons,
            "emulsioni_bgt": fams["emulsioni_bgt"] if fams else None,
            "emulsioni_cons": fams["emulsioni_cons"] if fams else None,
            "reconcile_note": reconcile_note,
            "insight": s3_insight,
        },
        "slide4": {"donut": ch_en, "breakdown": ch_bd, "pills": s4_pills, "en_compare": en_compare, "insight": s4_insight},
        "slide5": {"kpis": s5_kpis, "actions": s5_actions, "insight": s5_insight},
        "slide6": {"kpis": s6_kpis, "risks": s6_risks, "insight": s6_insight},
    }
