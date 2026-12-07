# budgetAnalyzer

Bozza grafica per il **Controllo di Gestione** (Conto Economico Consuntivo / Budget modificabile, pannello parametri e analisi degli scostamenti) realizzata in **HTML + CSS (Bootstrap 6)**.

## Struttura attuale

```text
budgetAnalyzer/
├── .github/
│   └── workflows/
│       └── sync-excel.yml   # GitHub Action per sincronizzare scg_project.xlsx da Google Drive
├── Codice/
│   ├── sketch/
│   │   ├── index.html       # Bozza grafica HTML + CSS (apribile direttamente nel browser)
│   │   └── style.css        # Foglio di stile separato (temi Auto / Chiaro / Scuro)
│   └── web_app/
│       ├── app.py           # Server Flask + HTMX (`/` vuoto, `/demo` FAR Polymers)
│       ├── engine.py        # Motore di calcolo Python (CE, + Calcolo, Scostamenti)
│       ├── requirements.txt # Dipendenze Python (Flask)
│       ├── static/
│       │   └── style.css    # Foglio di stile web app (temi Auto / Chiaro / Scuro)
│       └── templates/
│           ├── index.html   # Pagina principale Flask + HTMX
│           └── partials/    # Frammenti HTML aggiornati senza reload
└── Documenti/
    ├── README.md            # Link diretto al file Excel online e istruzioni sync
    └── scg_project.xlsx     # Dati di esempio di riferimento (sincronizzabile da Google Drive)
```

## Excel di riferimento (Google Sheets / Drive)

- **File online sempre aggiornato:** [Apri `scg_project.xlsx` su Google Sheets](https://docs.google.com/spreadsheets/d/1Nr6dyMPFN7dcZ_JJpynxUnH8776TsAmE/edit?usp=sharing&ouid=105089809387000519410&rtpof=true&sd=true)
- **Sync su GitHub:** dalla scheda **Actions** del repository puoi avviare **Sync Excel da Google Drive** (oltre al controllo automatico giornaliero) per tenere allineata la copia in `Documenti/scg_project.xlsx`.

## Funzionalità della bozza

- **CE Consuntivo 2022 / Budget**: righe editabili per Voce, Consuntivo (`€`), Budget (`€`) e Note su tutte le sezioni `A–O` (incluse `M` e `O` multi-riga), con segni `-` sui costi e controlli per aggiunta/rimozione voci.
- **`+ Calcolo`**: parametri specifici precaricati (*Energia e Quote CO₂*, *Cambi, Dazi e Costi*, *Volumi & Aliquota*).
- **Scostamenti & Grafici**: riepilogo varianze macro-voci CE, dettaglio commerciale per famiglia di prodotto (`PF_P`, `PF_A`, `PF_V`, `PCL`, `MP`) e grafici placeholder con supporto ai temi **Auto / Chiaro / Scuro** in puro CSS.
