# Documenti di riferimento

Il file di lavoro principale è condiviso online su Google Sheets / Google Drive:

- **Apri online (sempre aggiornato):** [scg_project.xlsx su Google Sheets](https://docs.google.com/spreadsheets/d/1Nr6dyMPFN7dcZ_JJpynxUnH8776TsAmE/edit?usp=sharing&ouid=105089809387000519410&rtpof=true&sd=true)
- **Download diretto `.xlsx`:** [Scarica ultima versione .xlsx](https://drive.google.com/uc?export=download&id=1Nr6dyMPFN7dcZ_JJpynxUnH8776TsAmE)
- **Copia locale nel repository:** [`scg_project.xlsx`](./scg_project.xlsx)
- **Traccia presentazione orale e glossario:** [`discorso_presentazione.md`](./discorso_presentazione.md)

## Sincronizzazione automatica su GitHub

Il workflow [`.github/workflows/sync-excel.yml`](../.github/workflows/sync-excel.yml) permette di aggiornare automaticamente `Documenti/scg_project.xlsx` dal link Google Drive:
- **Manuale:** scheda **Actions** su GitHub → *Sync Excel da Google Drive* → **Run workflow**.
- **Automatica:** ogni giorno alle `06:00 UTC` (esegue il commit solo se il file è effettivamente cambiato e valido).
