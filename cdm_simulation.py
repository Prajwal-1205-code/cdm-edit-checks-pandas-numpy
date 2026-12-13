"""
Clinical Data Management Simulation (pandas, NumPy)
All data is SIMULATED for practice. No real patients, no real study.

Workflow: edit checks -> query log -> site responses -> corrections ->
rerun all checks -> deviation log.
"""
import numpy as np
import pandas as pd

ULN = 40  # simulated protocol: ALT must be <= 2 x ULN (80 U/L)

# ---------------------------------------------------------------
# Simulated protocol rules
# 1. Age 18-75 at screening
# 2. ICF signed on or before the screening visit
# 3. Day 1 within 14 days after screening
# 4. Week 4 visit is Day 29, window Day 26-32 (Day 1 = Day 1, no Day 0)
# 5. Screening ALT <= 2 x ULN
# 6. All fields above are mandatory
# ---------------------------------------------------------------

df = pd.DataFrame({
    'subject':   ['S01', 'S02', 'S03', 'S04', 'S05'],
    'age':       [45, 17, 52, 61, 48],
    'icf_date':  ['2026-01-05', '2026-01-06', '2026-01-10', '2026-01-11', None],
    'scr_date':  ['2026-01-05', '2026-01-08', '2026-01-08', '2026-01-11', '2026-01-12'],
    'day1_date': ['2026-01-12', '2026-01-15', '2026-01-20', '2026-02-10', '2026-01-19'],
    'wk4_date':  ['2026-02-09', '2026-02-12', '2026-02-25', '2026-03-10', '2026-02-16'],
    'alt_scr':   [32, 28, 95, None, 40],
})


def run_checks(data):
    """Derive study days and flag every rule. Missing is tested first."""
    d = data.copy()

    raw_cols = ['icf_date', 'scr_date', 'day1_date', 'wk4_date']
    dt_cols = ['icf_dt', 'scr_dt', 'day1_dt', 'wk4_dt']
    for raw, dt in zip(raw_cols, dt_cols):
        d[dt] = pd.to_datetime(d[raw], format='%Y-%m-%d', errors='coerce')

    # Plain interval (no +1) for the screening window
    d['scr_to_day1'] = (d['day1_dt'] - d['scr_dt']).dt.days

    # Study day with the CDISC "no Day 0" rule
    def calc_study_day(row):
        if pd.isna(row['wk4_dt']) or pd.isna(row['day1_dt']):
            return np.nan
        diff = (row['wk4_dt'] - row['day1_dt']).days
        return diff if diff < 0 else diff + 1

    d['wk4_study_day'] = d.apply(calc_study_day, axis=1)

    d['chk_age'] = np.select(
        [d['age'].isna(), (d['age'] < 18) | (d['age'] > 75)],
        ['Missing', 'Fail'], default='OK')

    d['chk_icf_missing'] = np.where(d['icf_date'].isna(), 'Missing', 'OK')

    d['chk_icf_order'] = np.select(
        [d['icf_dt'].isna() | d['scr_dt'].isna(),
         d['icf_dt'] <= d['scr_dt']],
        ['Missing', 'OK'], default='Fail')

    d['chk_scr_window'] = np.select(
        [d['scr_to_day1'].isna(),
         (d['scr_to_day1'] >= 0) & (d['scr_to_day1'] <= 14)],
        ['Missing', 'OK'], default='Fail')

    d['chk_wk4_window'] = np.select(
        [d['wk4_study_day'].isna(),
         (d['wk4_study_day'] >= 26) & (d['wk4_study_day'] <= 32)],
        ['Missing', 'OK'], default='Fail')

    d['chk_alt_elig'] = np.select(
        [d['alt_scr'].isna(), d['alt_scr'] <= 2 * ULN],
        ['Missing', 'OK'], default='Fail')

    chk_cols = ['chk_age', 'chk_icf_missing', 'chk_icf_order',
                'chk_scr_window', 'chk_wk4_window', 'chk_alt_elig']

    def list_findings(row):
        failed = [c for c in chk_cols if row[c] != 'OK']
        return ', '.join(failed) if failed else 'None'

    d['findings'] = d.apply(list_findings, axis=1)
    return d


# ---------------- First run ----------------
first_run = run_checks(df)
print('--- First run ---')
print(first_run[['subject', 'scr_to_day1', 'wk4_study_day', 'findings']])

# ---------------- Query log ----------------
query_log = pd.DataFrame({
    'query_id': ['Q001', 'Q002', 'Q003', 'Q004'],
    'subject': ['S03', 'S03', 'S03', 'S05'],
    'form_field': [
        'Informed Consent, ICF date / Screening visit date',
        'Day 1 visit date / Week 4 visit date',
        'Screening Laboratory, ALT',
        'Informed Consent, ICF date',
    ],
    'check_ref': ['chk_icf_order', 'chk_wk4_window', 'chk_alt_elig',
                  'chk_icf_missing, chk_icf_order'],
    'query_text': [
        "The ICF signature date is 10-Jan-2026, but the Screening visit is recorded as 08-Jan-2026. "
        "Please verify both dates against the signed ICF and the screening visit source record. "
        "Confirm the dates are correct, or provide the corrected date(s).",
        "Day 1 is recorded as 20-Jan-2026 and Week 4 as 25-Feb-2026. The Week 4 visit falls on Day 37, "
        "outside the Day 26-32 window. Please verify both dates against the visit source records. "
        "Confirm the dates are correct, or provide the corrected date(s).",
        "The recorded Screening ALT is 95 U/L. The protocol limit is at or below 2 x ULN "
        "(80 U/L, with ULN 40 U/L). Please verify the ALT value and the ULN against the source "
        "laboratory report. Confirm the values are correct, or provide the corrected value(s).",
        "The informed consent date is blank. Screening is recorded as 12-Jan-2026. Please verify "
        "against the signed ICF and provide the date of informed consent. "
        "If the date cannot be provided, please state the reason.",
    ],
    'date_raised': pd.to_datetime(['2026-03-16'] * 4),  # simulated date
    'status': ['Open'] * 4,
    'site_response': [None] * 4,
    'outcome': [None] * 4,
})


def update(qid, status, response, outcome):
    m = query_log['query_id'] == qid
    query_log.loc[m, 'status'] = status
    query_log.loc[m, 'site_response'] = response
    query_log.loc[m, 'outcome'] = outcome


# ---------------- Simulated site responses ----------------
update('Q001', 'Closed',
       'ICF 10-Jan and screening 08-Jan confirmed; screening bloods and vitals done 08-Jan',
       'Data confirmed')
update('Q002', 'Closed', 'Day 1 corrected to 28-Jan-2026; Week 4 confirmed', 'Data corrected')
update('Q003', 'Closed', 'ALT 95 U/L and ULN 40 U/L confirmed against lab report', 'Data confirmed')
update('Q004', 'Closed', 'ICF date missed at entry; signed ICF dated 11-Jan-2026', 'Data corrected')

# Apply corrections to the RAW columns, then rerun ALL checks
df.loc[df['subject'] == 'S03', 'day1_date'] = '2026-01-28'
df.loc[df['subject'] == 'S05', 'icf_date'] = '2026-01-11'
second_run = run_checks(df)
print('\n--- After corrections (all checks rerun) ---')
print(second_run[['subject', 'scr_to_day1', 'wk4_study_day', 'findings']])

# The correction to S03 Day 1 created a new finding -> new query
new_q = pd.DataFrame({
    'query_id': ['Q005'],
    'subject': ['S03'],
    'form_field': ['Day 1 visit / Dosing'],
    'check_ref': ['chk_scr_window'],
    'query_text': [
        "Day 1 was corrected to 28-Jan-2026 (Q002), and Screening is recorded as 08-Jan-2026. "
        "The interval is 20 days, which is outside the 14-day window. Please verify the Day 1 date "
        "against the dosing record and Day 1 visit source record. Confirm the date is correct, "
        "or provide the corrected date."
    ],
    'date_raised': pd.to_datetime(['2026-03-20']),  # simulated date
    'status': ['Open'],
    'site_response': [None],
    'outcome': [None],
})
query_log = pd.concat([query_log, new_q], ignore_index=True)
print('\n--- Query log ---')
print(query_log[['query_id', 'subject', 'check_ref', 'status', 'outcome']])

# ---------------- Deviation log ----------------
deviation_log = pd.DataFrame({
    'dev_id': ['D001', 'D002', 'D003'],
    'subject': ['S03', 'S03', 'S03'],
    'description': [
        'Informed consent was signed on 10-Jan-2026. Screening procedures (bloods and vitals) '
        'were performed on 08-Jan-2026, before consent. Dates confirmed by the site (Q001).',
        'Screening ALT is 95 U/L, which exceeds the protocol limit of 80 U/L (2 x ULN of 40 U/L). '
        'Value confirmed against the laboratory report (Q003). The subject was dosed on 28-Jan-2026.',
        'Screening was on 08-Jan-2026 and Day 1 was recorded as 28-Jan-2026 (corrected, Q002). '
        'The interval is 20 days, which exceeds the 14-day window. '
        'Pending confirmation of the Day 1 date (Q005).',
    ],
    'protocol_rule': [
        'Rule 2: ICF on or before first study procedure',
        'Rule 5: ALT <= 2 x ULN (80 U/L)',
        'Rule 3: Day 1 within 14 days of screening',
    ],
    'source_query': ['Q001', 'Q003', 'Q005'],
    'date_identified': pd.to_datetime(['2026-03-20'] * 3),  # simulated
    'proposed_class': [
        'Potential major, pending sponsor review',
        'Potential major, pending sponsor review',
        'Potential minor, pending confirmation and sponsor review',
    ],
    'status': ['Open - escalated to study team'] * 3,
})
print('\n--- Deviation log ---')
print(deviation_log[['dev_id', 'source_query', 'proposed_class', 'status']])

# Optional exports for the portfolio
# second_run.to_csv('checks_after_corrections.csv', index=False)
# query_log.to_csv('query_log.csv', index=False)
# deviation_log.to_csv('deviation_log.csv', index=False)
