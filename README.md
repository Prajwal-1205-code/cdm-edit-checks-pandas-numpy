# cdm-edit-checks-pandas-numpy

> **All data in this repository is simulated for learning.** No real patients, no real study, and no commercial EDC system was used.

<img width="1080" height="1350" alt="project5_linkedin_image" src="https://github.com/user-attachments/assets/6e50482d-b1ce-48dd-805b-c73432b19dc8" />

## Problem statement
Practise the core data-cleaning cycle of a clinical data manager: run programmatic edit checks, raise site queries, apply responses, rerun the checks, and separate data errors from potential protocol deviations.

## Dataset
Five simulated subjects (S01-S05) with age, informed consent (ICF) date, screening date, Day 1 date, Week 4 visit date and screening ALT. Errors were planted deliberately so that each edit check has something to find.

## Simulated protocol rules
1. Age 18-75 at screening
2. ICF signed on or before the screening visit
3. Day 1 within 14 days after screening
4. Week 4 visit on Day 29, window Day 26-32 (Day 1 = Day 1, no Day 0)
5. Screening ALT at or below 2 x ULN (ULN = 40 U/L, so 80 U/L)
6. All listed fields are mandatory

## Method
1. Convert dates and derive the screening interval and Week 4 study day.
2. Flag each rule in its own column using NumPy (`np.select`, `np.where`): `chk_age`, `chk_icf_missing`, `chk_icf_order`, `chk_scr_window`, `chk_wk4_window`, `chk_alt_elig`. Missing values are tested before any comparison, so a blank never passes as OK.
3. Summarise failed checks per subject in a `findings` column.
4. Write neutral site queries: quote the values, name the source record, allow either "confirmed" or "corrected" as the answer.
5. Apply simulated site responses to the raw data and rerun **all** checks.
6. Log confirmed rule breaches in a deviation log with a *proposed* class only. The sponsor makes the final classification.

## Results (simulated)
| Subject | First run | After corrections |
|---|---|---|
| S01 | None | None |
| S02 | chk_age | chk_age (open) |
| S03 | chk_icf_order, chk_wk4_window, chk_alt_elig | chk_icf_order, chk_scr_window, chk_alt_elig |
| S04 | chk_scr_window, chk_alt_elig | chk_scr_window, chk_alt_elig (open) |
| S05 | chk_icf_missing, chk_icf_order | None |

Key observations:
- A missing value is a query. A confirmed rule breach becomes a potential deviation.
- One blank ICF date triggered two checks, so one query was sent, not two.
- Correcting S03's Day 1 date resolved the Week 4 window finding but created a new screening-window finding (20 days against a 14-day limit). Rerunning every check after each correction is what exposed it.

## Files
- `cdm_simulation.py`: full script (checks, query log, corrections, rerun, deviation log)

## Limitations
- Five subjects and six rules only. Real studies have hundreds of checks across many forms.
- Same-day consent and screening is treated as compliant because the dataset has no time field. A real check would compare consent time with the first procedure time.
- Queries are tracked in a pandas DataFrame, not an EDC system.
- S02 (age 17) and S04 (blank ALT, 30-day screening window) are left as open findings; their queries are not yet written.
- Deviation classes are proposals for practice, not sponsor decisions.
