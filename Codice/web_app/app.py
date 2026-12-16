"""Web app Flask + HTMX (stateless) per budgetAnalyzer."""

import hmac
import os
from pathlib import Path
import subprocess
from uuid import uuid4
from flask import Flask, jsonify, redirect, render_template, request, url_for

from engine import (
    SECTIONS,
    compute_presentation,
    compute_statement,
    format_it,
    get_demo_state,
    get_empty_state,
)

app = Flask(__name__)

# Permette di usare {{ fmt(val) }} e {{ fmt(val, 1) }} nei template Jinja2
app.jinja_env.globals["fmt"] = format_it
app.jinja_env.globals["SECTIONS"] = SECTIONS


def _read_form_state():
    """Legge lo stato corrente (mode, righe, parametri, calcoli custom) dal form HTMX."""
    form = request.form
    mode = "demo" if form.get("mode") == "demo" else "empty"
    auto_calc = form.get("auto_calc") == "1"

    ids = form.getlist("row_id")
    secs = form.getlist("row_section")
    voci = form.getlist("row_voce")
    cons = form.getlist("row_consuntivo")
    bgts = form.getlist("row_budget")
    notes = form.getlist("row_note")

    rows = [
        {
            "id": ids[i],
            "section": secs[i],
            "voce": voci[i] if i < len(voci) else "",
            "consuntivo": cons[i] if i < len(cons) else "0",
            "budget": bgts[i] if i < len(bgts) else "0",
            "note": notes[i] if i < len(notes) else "",
        }
        for i in range(min(len(ids), len(secs)))
    ]

    params = {
        key[6:]: val
        for key, val in form.items()
        if key.startswith("param_")
    }

    c_ids = form.getlist("calc_id")
    c_modes = form.getlist("calc_mode")
    c_signs = form.getlist("calc_sign")
    c_as = form.getlist("calc_a")
    c_bs = form.getlist("calc_b")
    c_refs = form.getlist("calc_ref")
    c_targets = form.getlist("calc_target")

    custom_calcs = []
    for i in range(len(c_ids)):
        c_mode = c_modes[i] if i < len(c_modes) else "mul"
        a_val = c_as[i] if i < len(c_as) else ""
        b_val = c_bs[i] if i < len(c_bs) else ""
        custom_calcs.append({
            "id": c_ids[i],
            "mode": c_mode,
            "sign": c_signs[i] if i < len(c_signs) else "-1",
            "a": a_val,
            "b": b_val,
            "ref": c_refs[i] if i < len(c_refs) else "sec:A",
            "qty": a_val,
            "unit_cost": b_val,
            "base": a_val,
            "pct": b_val,
            "target_row_id": c_targets[i] if i < len(c_targets) else "",
        })

    f_codes = form.getlist("fam_code")
    f_labels = form.getlist("fam_label")
    f_pcurs = form.getlist("fam_p_cur")
    f_ccurs = form.getlist("fam_c_cur")
    f_duties = set(form.getlist("fam_duty"))
    f_qcs = form.getlist("fam_q_cons")
    f_pcs = form.getlist("fam_p_cons")
    f_ccs = form.getlist("fam_c_cons")
    f_qs = form.getlist("fam_q_bgt")
    f_ps = form.getlist("fam_p_bgt")
    f_cs = form.getlist("fam_c_bgt")
    families = [
        {
            "code": f_codes[i],
            "label": f_labels[i] if i < len(f_labels) else "",
            "p_cur": f_pcurs[i] if i < len(f_pcurs) else "EUR",
            "c_cur": f_ccurs[i] if i < len(f_ccurs) else "EUR",
            "has_duty": f_codes[i] in f_duties,
            "q_cons": f_qcs[i] if i < len(f_qcs) else "0",
            "p_cons": f_pcs[i] if i < len(f_pcs) else "0",
            "c_cons": f_ccs[i] if i < len(f_ccs) else None,
            "q_bgt": f_qs[i] if i < len(f_qs) else "0",
            "p_bgt": f_ps[i] if i < len(f_ps) else "0",
            "c_bgt": f_cs[i] if i < len(f_cs) else "0",
        }
        for i in range(len(f_codes))
    ]

    return mode, auto_calc, rows, params, custom_calcs, families


def _build_context(rows, params, custom_calcs, mode, auto_calc=True, apply_params=False, families=None, apply_fam=False):
    """Calcola il CE e raggruppa le righe per sezione per i template."""
    data = compute_statement(
        rows,
        raw_params=params,
        custom_calcs=custom_calcs,
        apply_params=apply_params,
        mode=mode,
        raw_families=families,
        apply_fam=apply_fam,
    )
    rows_by_section = {code: [] for code, _, _ in SECTIONS}
    for row in data["rows"]:
        rows_by_section[row["section"]].append(row)

    return {
        "data": data,
        "rows_by_section": rows_by_section,
        "custom_calcs": custom_calcs,
        "auto_calc": auto_calc,
    }


@app.route("/")
def index():
    """Pagina vuota (1 riga vuota per ogni sezione A-O e 1 famiglia vuota)."""
    state = get_empty_state()
    ctx = _build_context(state["rows"], state["params"], [], mode="empty", families=state["families"])
    return render_template("index.html", **ctx)


@app.route("/demo")
def demo():
    """Apre direttamente la Presentazione a 6 Slide di FAR Polymers s.r.l. 2022."""
    state = get_demo_state()
    ctx = _build_context(state["rows"], state["params"], [], mode="demo", families=state["families"])
    ctx["pres"] = compute_presentation(ctx["data"])
    return render_template("presentazione.html", **ctx)


@app.route("/demo/dati", methods=["GET", "POST"])
def demo_dati():
    """Editor completo di FAR Polymers (accetta POST dalla Presentazione per mantenere le modifiche)."""
    if request.method == "POST":
        mode, auto_calc, rows, params, custom_calcs, families = _read_form_state()
        ctx = _build_context(rows, params, custom_calcs, mode="demo", auto_calc=auto_calc, families=families)
    else:
        state = get_demo_state()
        ctx = _build_context(state["rows"], state["params"], [], mode="demo", families=state["families"])
    return render_template("index.html", **ctx)


@app.route("/dati", methods=["POST"])
def dati():
    """Ritorna all'editor (su / o /demo) preservando i dati inviati dalla Presentazione."""
    mode, auto_calc, rows, params, custom_calcs, families = _read_form_state()
    ctx = _build_context(rows, params, custom_calcs, mode=mode, auto_calc=auto_calc, families=families)
    return render_template("index.html", **ctx)


@app.route("/presentazione", methods=["GET", "POST"])
def presentazione():
    """Apre la Presentazione a 6 Slide con i dati correnti inviati dall'editor."""
    if request.method == "GET":
        return redirect(url_for("demo"))
    mode, auto_calc, rows, params, custom_calcs, families = _read_form_state()
    ctx = _build_context(rows, params, custom_calcs, mode=mode, auto_calc=auto_calc, families=families)
    ctx["pres"] = compute_presentation(ctx["data"])
    return render_template("presentazione.html", **ctx)


@app.route("/calcola", methods=["POST"])
def calcola():
    """Ricalcola totali, margini e scostamenti senza sovrascrivere il Budget manuale."""
    mode, auto_calc, rows, params, custom_calcs, families = _read_form_state()
    ctx = _build_context(rows, params, custom_calcs, mode=mode, auto_calc=auto_calc, families=families)
    if request.args.get("full") == "1":
        return render_template("partials/workspace.html", **ctx)
    return render_template("partials/oob_updates.html", **ctx)


@app.route("/applica", methods=["POST"])
def applica():
    """Applica i parametri di '+ Calcolo' e i blocchi '+ Nuovo calcolo' al Budget."""
    mode, auto_calc, rows, params, custom_calcs, families = _read_form_state()
    ctx = _build_context(rows, params, custom_calcs, mode=mode, auto_calc=auto_calc, apply_params=True, families=families)
    return render_template("partials/workspace.html", **ctx)


@app.route("/famiglie/applica", methods=["POST"])
def applica_famiglie():
    """Propaga il Budget per famiglia (Mini Foglio2) su volumi, ricavi e costi CE."""
    mode, auto_calc, rows, params, custom_calcs, families = _read_form_state()
    ctx = _build_context(rows, params, custom_calcs, mode=mode, auto_calc=auto_calc, families=families, apply_fam=True)
    return render_template("partials/workspace.html", **ctx)


@app.route("/famiglia/add", methods=["POST"])
def add_famiglia():
    """Aggiunge una nuova famiglia di prodotto."""
    mode, auto_calc, rows, params, custom_calcs, families = _read_form_state()
    families.append({
        "code": f"fam_{uuid4().hex[:6]}",
        "label": "",
        "p_cur": "EUR",
        "c_cur": "EUR",
        "has_duty": False,
        "q_cons": "0",
        "p_cons": "0",
        "c_cons": "0",
        "q_bgt": "0",
        "p_bgt": "0",
        "c_bgt": "0",
    })
    ctx = _build_context(rows, params, custom_calcs, mode=mode, auto_calc=auto_calc, families=families)
    return render_template("partials/workspace.html", **ctx)


@app.route("/famiglia/delete/<code>", methods=["POST"])
def delete_famiglia(code):
    """Rimuove una famiglia di prodotto."""
    mode, auto_calc, rows, params, custom_calcs, families = _read_form_state()
    families = [f for f in families if f["code"] != code]
    ctx = _build_context(rows, params, custom_calcs, mode=mode, auto_calc=auto_calc, families=families)
    return render_template("partials/workspace.html", **ctx)


@app.route("/row/add/<section>", methods=["POST"])
def add_row(section):
    """Aggiunge una nuova riga editabile nella sezione richiesta (A-O)."""
    mode, auto_calc, rows, params, custom_calcs, families = _read_form_state()
    sec = section.strip().upper()
    rows.append({
        "id": f"row_{sec.lower()}_{uuid4().hex[:6]}",
        "section": sec,
        "voce": "",
        "consuntivo": "0",
        "budget": "0",
        "note": "",
    })
    ctx = _build_context(rows, params, custom_calcs, mode=mode, auto_calc=auto_calc, families=families)
    return render_template("partials/workspace.html", **ctx)


@app.route("/row/delete/<row_id>", methods=["POST"])
def delete_row(row_id):
    """Rimuove una riga dal Conto Economico e ricalcola."""
    mode, auto_calc, rows, params, custom_calcs, families = _read_form_state()
    rows = [r for r in rows if r["id"] != row_id]
    for c in custom_calcs:
        if c.get("target_row_id") == row_id:
            c["target_row_id"] = ""
    ctx = _build_context(rows, params, custom_calcs, mode=mode, auto_calc=auto_calc, families=families)
    return render_template("partials/workspace.html", **ctx)


@app.route("/calc/add", methods=["POST"])
def add_calc():
    """Aggiunge un blocco personalizzato in '+ Nuovo calcolo'."""
    mode, auto_calc, rows, params, custom_calcs, families = _read_form_state()
    default_target = rows[0]["id"] if rows else ""
    custom_calcs.append({
        "id": f"calc_{uuid4().hex[:6]}",
        "mode": "mul",
        "sign": "-1",
        "a": "",
        "b": "",
        "ref": "sec:A",
        "qty": "",
        "unit_cost": "",
        "base": "",
        "pct": "",
        "target_row_id": default_target,
    })
    ctx = _build_context(rows, params, custom_calcs, mode=mode, auto_calc=auto_calc, families=families)
    return render_template("partials/workspace.html", **ctx)


@app.route("/calc/delete/<calc_id>", methods=["POST"])
def delete_calc(calc_id):
    """Rimuove un blocco personalizzato da '+ Nuovo calcolo'."""
    mode, auto_calc, rows, params, custom_calcs, families = _read_form_state()
    custom_calcs = [c for c in custom_calcs if c["id"] != calc_id]
    ctx = _build_context(rows, params, custom_calcs, mode=mode, auto_calc=auto_calc, families=families)
    return render_template("partials/workspace.html", **ctx)


@app.route("/ripristina", methods=["POST"])
def ripristina():
    """Ripristina lo stato iniziale della modalità attiva ('/' vuoto o '/demo')."""
    mode = "demo" if request.form.get("mode") == "demo" else "empty"
    state = get_demo_state() if mode == "demo" else get_empty_state()
    ctx = _build_context(state["rows"], state["params"], [], mode=mode, auto_calc=True, families=state["families"])
    return render_template("partials/workspace.html", **ctx)


@app.route("/_deploy", methods=["POST"])
def deploy_webhook():
    """Aggiorna il repo da GitHub e ricarica la web app su PythonAnywhere."""
    expected = os.environ.get("DEPLOY_TOKEN", "").strip()
    provided = request.headers.get("X-Deploy-Token", "").strip()
    if not expected or not hmac.compare_digest(provided, expected):
        return jsonify({"ok": False, "error": "Forbidden"}), 403

    wsgi_path = os.environ.get("WSGI_PATH", "/var/www/aleben_pythonanywhere_com_wsgi.py")
    if not os.path.exists(wsgi_path):
        return jsonify({"ok": False, "error": f"WSGI_PATH non trovato: {wsgi_path}"}), 500

    repo_dir = Path(__file__).resolve().parents[2]
    target_sha = request.headers.get("X-Deploy-Sha", "").strip()
    if target_sha:
        if len(target_sha) != 40 or any(ch not in "0123456789abcdefABCDEF" for ch in target_sha):
            return jsonify({"ok": False, "error": "Invalid X-Deploy-Sha"}), 400
        fetch = subprocess.run(
            ["git", "fetch", "origin", "main"],
            cwd=str(repo_dir),
            capture_output=True,
            text=True,
            timeout=45,
        )
        if fetch.returncode != 0:
            return jsonify({"ok": False, "error": (fetch.stderr or fetch.stdout).strip()}), 500
        anc = subprocess.run(
            ["git", "merge-base", "--is-ancestor", "HEAD", target_sha],
            cwd=str(repo_dir),
            capture_output=True,
            text=True,
            timeout=15,
        )
        if anc.returncode != 0:
            return jsonify({"ok": False, "error": "Target SHA is not a descendant of current HEAD"}), 409
        res = subprocess.run(
            ["git", "merge", "--ff-only", target_sha],
            cwd=str(repo_dir),
            capture_output=True,
            text=True,
            timeout=45,
        )
    else:
        res = subprocess.run(
            ["git", "pull", "--ff-only"],
            cwd=str(repo_dir),
            capture_output=True,
            text=True,
            timeout=45,
        )
    if res.returncode != 0:
        return jsonify({"ok": False, "error": (res.stderr or res.stdout).strip()}), 500

    os.utime(wsgi_path, None)
    return jsonify({"ok": True, "git": res.stdout.strip(), "reloaded": True})


if __name__ == "__main__":
    app.run(debug=True)
