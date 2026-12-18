# budgetAnalyzer

Applicazione web per il **Controllo di Gestione** con Conto Economico Consuntivo / Budget modificabile, analisi degli scostamenti per famiglia di prodotto e presentazione direzionale a 6 slide esportabile in PDF.

## Funzionalità principali

- **Conto Economico Consuntivo / Budget:** inserimento e modifica delle voci (`A–O`) con aggiornamento automatico di `MOL`, `EBITDA`, `EBIT`, risultato ante imposte e risultato netto.
- **Budget Vendite per Famiglia:** gestione quantità, prezzi e costi per linea di prodotto con valuta `€` / `$`, dazio doganale e aggiornamento diretto del Conto Economico.
- **Parametri e simulazioni:** ricalcolo immediato di energia, quote `CO₂`, cambio `USD → EUR`, provvigioni, inflazione costi fissi, imposte e formule personalizzate.
- **Scostamenti e grafici:** scomposizione `Δ Volume`, `Δ Mix` e `Δ Prezzo / Altro`, Ponte EBITDA e analisi per famiglia.
- **Presentazione a 6 slide:** vista pronta per la discussione con supporto ai temi Chiaro, Scuro e stampa/esportazione in PDF.
- **Modalità `/demo` e `/`:** caso completo **FAR Polymers s.r.l. (2022)** su `/demo` e modello vuoto per qualsiasi azienda su `/`.

## Avvio rapido (Release pronta all'uso)

L'applicazione è già pubblicata online e utilizzabile direttamente dal browser senza installazione:

- **Presentazione FAR Polymers (2022):** https://aleben.pythonanywhere.com/demo
- **Editor dati FAR Polymers:** https://aleben.pythonanywhere.com/demo/dati
- **Modello generico vuoto:** https://aleben.pythonanywhere.com/

## Avvio da sorgente

Richiede **Python 3.11+** installato.

```powershell
git clone https://github.com/AleBenUni/budgetAnalyzer.git
cd budgetAnalyzer\Codice\web_app
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

*(Su Windows PowerShell, se l'attivazione del virtual environment è bloccata, esegui prima `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`.)*

Apri poi nel browser:
- `http://127.0.0.1:5000/` per il modello vuoto
- `http://127.0.0.1:5000/demo` per la presentazione FAR Polymers (2022)

## Compilazione locale

Non richiesta: l'applicazione è scritta in Python e viene eseguita direttamente da sorgente.

## Struttura essenziale della repository

```text
budgetAnalyzer/
├── .github/workflows/             # Automazioni deploy e sincronizzazione Excel
├── Codice/
│   ├── sketch/                    # Bozza grafica iniziale
│   └── web_app/                   # Applicazione web (server, motore di calcolo, stili e pagine)
├── Documenti/
│   ├── README.md                  # Collegamento al file Excel su Google Sheets
│   ├── discorso_presentazione.md  # Traccia presentazione orale e glossario
│   └── scg_project.xlsx           # File Excel di riferimento FAR Polymers s.r.l. (2022)
├── CHANGELOG.md
├── LICENSE
└── README.md
```

## Licenza e crediti

Distribuito con licenza **GNU General Public License v3.0 (GPLv3)** — vedi il file [LICENSE](./LICENSE) per il testo completo.  
Copyright © 2026 Alessandro Benigni.
