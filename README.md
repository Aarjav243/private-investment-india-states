# What drives private investment in India? Evidence from major states

19 major states, 2005-06 to 2019-20, two-way (state and year) fixed effects in R.

- Report: [report/Private_Investment_Report.docx](report/Private_Investment_Report.docx)
- Results: [results/](results/)

## Data

- **Investment:** CMIE CapEx, private sector projects completed, by state. This is licensed data and is **not included** in this repository.
- **Explanatory variables:** Reserve Bank of India, *Handbook of Statistics on Indian States* (files in [data/rbi/](data/rbi/)). Source: Reserve Bank of India.

## How to run

You need your own CMIE file, saved as `cmie_data/capex_private_completed_2004_2020.csv` in your home folder, with columns `state`, `year`, `completed_rs_million`.

Needs R (`readxl`, `fixest`, `plm`), Python (`python-docx`, `matplotlib`) and `pdftotext` (comes with Git for Windows).

Run from the project folder, in this order:

```
Rscript code/01_cmie.R
Rscript code/02_panel.R
Rscript code/check_panel.R
Rscript code/03_models.R
Rscript code/04_checks.R
Rscript code/05_mundlak.R
python report/make_report.py
```

`code/demo.R` is a short class demo (main model, then two state clusters). Run it after `03_models.R`.

`data/rbi/` also holds Table 168 (state own tax revenue), added for a planned extra cause; the code does not use it yet.
