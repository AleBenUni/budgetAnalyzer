# budgetAnalyzer

Web app per il **Controllo di Gestione** (Conto Economico Consuntivo / Budget modificabile, Budget Vendite per Famiglia con cambio USD → EUR e dazio, analisi degli scostamenti e presentazione direzionale a 6 slide esportabile in PDF) realizzata in **Python (Flask) + HTMX + Bootstrap 6 CSS**.

## Struttura del repository

```text
budgetAnalyzer/
├── .github/
│   └── workflows/
│       ├── deploy-pythonanywhere.yml # Deploy automatico su PythonAnywhere ad ogni push su main
│       └── sync-excel.yml            # GitHub Action per sincronizzare scg_project.xlsx da Google Drive
├── Codice/
│   ├── sketch/
│   │   ├── index.html             # Prima bozza grafica statica HTML + CSS
│   │   └── style.css              # Foglio di stile bozza
│   └── web_app/
│       ├── app.py                 # Server Flask + HTMX (`/`, `/demo`, `/demo/dati`, `/presentazione`)
│       ├── engine.py              # Motore di calcolo Python (CE, Famiglie, Scostamenti, Grafici, Slide)
│       ├── requirements.txt       # Dipendenze Python (Flask)
│       ├── static/
│       │   └── style.css          # Foglio di stile web app + Presentazione (temi Auto / Chiaro / Scuro)
│       └── templates/
│           ├── index.html         # Editor completo (CE + Calcolo + Famiglie + Scostamenti + Grafici)
│           ├── presentazione.html # Presentazione direzionale a 6 slide (100vh, zero scroll, stampa PDF)
│           └── partials/          # Frammenti HTMX aggiornati senza reload
└── Documenti/
    ├── README.md                  # Link diretto al file Excel online e istruzioni sync
    ├── discorso_presentazione.md  # Traccia presentazione orale (6 slide) e glossario etichette
    └── scg_project.xlsx           # File Excel di riferimento FAR Polymers s.r.l. 2022
```

## Percorsi della web app

- **`/demo`**: apre direttamente la **Presentazione direzionale a 6 Slide** precompilata con i dati di **FAR Polymers s.r.l. (2022)** (*1. Sintesi KPI & Margini*, *2. Ponte EBITDA Waterfall*, *3. Famiglie: Volume, Prezzo, Costo u. MP e Margine*, *4. Energia Consuntivo vs Budget & Volumi*, *5. Conclusioni e Piano d'Azione*, *6. Rischi Principali*), navigabile con tab, pulsanti, frecce `←` / `→` ed esportabile in PDF tramite stampa.
- **`/demo/dati`**: apre l'editor completo di FAR Polymers (raggiungibile anche dal pulsante **Modifica dati** nella Presentazione, preservando eventuali modifiche).
- **`/`**: versione generica vuota per costruire e simulare il Conto Economico di qualsiasi azienda, con il pulsante **Apri Presentazione ▶** per proiettare le 6 slide sui propri dati.

## Excel di riferimento (Google Sheets / Drive)

- **File online sempre aggiornato:** [Apri `scg_project.xlsx` su Google Sheets](https://docs.google.com/spreadsheets/d/1Nr6dyMPFN7dcZ_JJpynxUnH8776TsAmE/edit?usp=sharing&ouid=105089809387000519410&rtpof=true&sd=true)
- **Sync su GitHub:** dalla scheda **Actions** del repository puoi avviare **Sync Excel da Google Drive** (oltre al controllo automatico giornaliero) per tenere allineata la copia in `Documenti/scg_project.xlsx`.

## Funzionalità principali

- **CE Consuntivo / Budget**: righe editabili su tutte le sezioni `A–O` con segni `-` sui costi, calcolo live senza reload via HTMX e aggiunta/rimozione voci.
- **`+ Calcolo` & `+ Nuovo calcolo`**: su `/demo` tutti i 12 parametri FAR Polymers (*Energia e CO₂*, *Cambio USD → EUR*, *Dazio MP*, *Provvigioni*, *Inflazione costi fissi*, *Volumi* e *Aliquota imposte*); su `/` solo i parametri generali + blocchi personalizzabili (`Quantità × Costo`, `Base ± %`, `% su sezione / voce CE`).
- **Budget Vendite per Famiglia**: selettori `€` / `$` separati per prezzo di vendita e costo MP, checkbox `Dazio` per riga, propagazione al Conto Economico (Budget e Consuntivo) tramite **Applica Famiglie al CE**, calcolo live e scomposizione `Δ Volume + Δ Prezzo = Δ Ricavi`.
- **Grafici dinamici & Presentazione**: grafici SVG generati lato server in Python (incluso *Ponte EBITDA Waterfall*) con supporto ai temi **Auto / Chiaro / Scuro**.
