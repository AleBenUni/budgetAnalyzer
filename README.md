# budgetAnalyzer

Bozza grafica per il **Controllo di Gestione** (Conto Economico Consuntivo / Budget modificabile, pannello parametri e analisi degli scostamenti) realizzata in **HTML + CSS (Bootstrap 6)**.

## Struttura attuale

```text
budgetAnalyzer/
├── Codice/
│   ├── sketch/
│   │   ├── index.html   # Bozza grafica HTML + CSS (apribile direttamente nel browser)
│   │   └── style.css    # Foglio di stile separato (temi Auto / Chiaro / Scuro)
│   └── web_app/
│       ├── app.py           # Entrypoint Flask (vuoto, da completare)
│       ├── engine.py        # Motore di calcolo Python (vuoto, da completare)
│       ├── requirements.txt # Dipendenze Python (Flask)
│       ├── static/
│       │   └── style.css    # Foglio di stile web app (vuoto, da completare)
│       └── templates/
│           └── index.html   # Template Flask + HTMX (vuoto, da completare)
└── Documenti/
    └── scg_project.xlsx # Dati di esempio di riferimento
```

## Funzionalità della bozza

- **CE Consuntivo 2022 / Budget**: righe editabili per Voce, Consuntivo (`€`), Budget (`€`) e Note, con segni `-` sui costi e controlli per aggiunta/rimozione voci.
- **`+ Calcolo`**: parametri specifici precaricati (*Energia e Quote CO₂*, *Cambi, Dazi e Costi*, *Volumi & Aliquota*).
- **Scostamenti & Grafici**: riepilogo varianze e grafici placeholder con supporto ai temi **Auto / Chiaro / Scuro** in puro CSS.
