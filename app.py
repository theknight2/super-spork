"""
BOX SPREAD TAX & STRATEGY CALCULATOR
Streamlit App — Production Ready

Triple-verified against:
  IRC §1256 (mark-to-market, 60/40 split)
  IRC §1212(c) (§1256 loss carryback)
  IRC §163(d) (investment interest limitation)
  IRC §163(h)(3)(F) (mortgage interest cap)
  Form 6781, Schedule D
  CBOE, Schwab, SyntheticFi published methodology
"""

import streamlit as st
import datetime
from math import pow

# ────────────────────────────────────────────────────────────
# STATE TAX DATA — Top marginal rates on capital gains (2025)
# Sources: Tax Foundation, state revenue department websites
# Most states tax capital gains as ordinary income at top rate
# ────────────────────────────────────────────────────────────
STATE_TAXES = {
    "New York": 10.9,
    "New York (NYC resident)": 14.776,
    "California": 13.3,
    "Hawaii": 11.0,
    "District of Columbia": 10.75,
    "New Jersey": 10.75,
    "Oregon": 9.9,
    "Minnesota": 9.85,
    "Massachusetts": 9.0,
    "Vermont": 8.75,
    "Wisconsin": 7.65,
    "Maine": 7.15,
    "Washington": 7.0,
    "Connecticut": 6.99,
    "Montana": 6.75,
    "Delaware": 6.6,
    "South Carolina": 6.4,
    "Rhode Island": 5.99,
    "New Mexico": 5.9,
    "Nebraska": 5.84,
    "Idaho": 5.8,
    "Maryland": 5.75,
    "Virginia": 5.75,
    "Iowa": 5.7,
    "Kansas": 5.7,
    "Georgia": 5.39,
    "West Virginia": 5.12,
    "Alabama": 5.0,
    "Mississippi": 5.0,
    "Illinois": 4.95,
    "Missouri": 4.8,
    "Oklahoma": 4.75,
    "Utah": 4.65,
    "North Carolina": 4.5,
    "Colorado": 4.4,
    "Louisiana": 4.25,
    "Michigan": 4.25,
    "Kentucky": 4.0,
    "Arkansas": 3.9,
    "Ohio": 3.5,
    "Pennsylvania": 3.07,
    "Indiana": 3.05,
    "New Hampshire": 3.0,
    "Arizona": 2.5,
    "North Dakota": 2.5,
    "Alaska": 0.0,
    "Florida": 0.0,
    "Nevada": 0.0,
    "South Dakota": 0.0,
    "Tennessee": 0.0,
    "Texas": 0.0,
    "Wyoming": 0.0,
}

MULTIPLIER = 100


def days_between(d1, d2):
    return (d2 - d1).days


def compute(
    lower_strike, upper_strike, trade_price, contracts,
    trade_date, expiration_date,
    ltcg_rate, ordinary_rate, state_rate,
    mortgage_rate, margin_rate, margin_util,
):
    spread_width = upper_strike - lower_strike
    if spread_width <= 0 or trade_price <= 0 or contracts <= 0:
        return None
    if expiration_date <= trade_date:
        return None

    cash_per = (spread_width - trade_price) * MULTIPLIER
    repay_per = spread_width * MULTIPLIER
    total_cash = cash_per * contracts
    total_repayment = repay_per * contracts
    total_interest = total_repayment - total_cash
    total_days = days_between(trade_date, expiration_date)
    tenor_years = total_days / 365.25
    implied_rate = pow(total_repayment / total_cash, 1 / tenor_years) - 1

    # Year-by-year: boundary FV method for perfect reconciliation
    start_year = trade_date.year
    end_year = expiration_date.year

    boundary_dates = [trade_date]
    for yr in range(start_year, end_year + 1):
        boundary_dates.append(
            expiration_date if yr == end_year else datetime.date(yr, 12, 31)
        )

    boundary_fvs = []
    for d in boundary_dates:
        el = days_between(trade_date, d) / 365.25
        boundary_fvs.append(total_cash * pow(1 + implied_rate, el))

    schedule = []
    cum_ded = cum_sav = 0.0
    for i in range(1, len(boundary_dates)):
        yr = boundary_dates[i].year
        opening = boundary_fvs[i - 1]
        closing = boundary_fvs[i]
        accrued = closing - opening
        ltcl = accrued * 0.6
        stcl = accrued * 0.4
        sav = ltcl * ltcg_rate + stcl * ordinary_rate + accrued * state_rate
        cum_ded += accrued
        cum_sav += sav
        is_sett = boundary_dates[i] == expiration_date
        schedule.append({
            "year": f"{yr}{' (Settlement)' if is_sett else ''}",
            "opening": opening, "closing": closing,
            "accrued": accrued, "ltcl": ltcl, "stcl": stcl,
            "sav": sav, "cum": cum_sav,
        })

    bl_fed = 0.6 * ltcg_rate + 0.4 * ordinary_rate
    bl_tot = bl_fed + state_rate
    at_rate = implied_rate * (1 - bl_tot)

    # Comparisons
    m_int = total_cash * mortgage_rate * tenor_years
    m_tax = ordinary_rate + state_rate
    m_sav = m_int * m_tax
    m_eff = mortgage_rate * (1 - m_tax)

    mg_int = total_cash * margin_rate * tenor_years
    mg_sav = mg_int * margin_util * (ordinary_rate + state_rate)
    mg_eff = margin_rate * (1 - margin_util * (ordinary_rate + state_rate))

    return {
        "cash": total_cash, "repay": total_repayment, "interest": total_interest,
        "tenor": tenor_years, "days": total_days, "rate": implied_rate,
        "at_rate": at_rate, "bl_tot": bl_tot, "tot_sav": cum_sav,
        "schedule": schedule, "at_cost": total_interest - cum_sav,
        "m_rate": mortgage_rate, "m_int": m_int, "m_sav": m_sav,
        "m_cost": m_int - m_sav, "m_eff": m_eff,
        "mg_rate": margin_rate, "mg_int": mg_int, "mg_sav": mg_sav,
        "mg_cost": mg_int - mg_sav, "mg_eff": mg_eff,
    }


# ════════════════════════════════════════════
# STREAMLIT CONFIG
# ════════════════════════════════════════════

st.set_page_config(page_title="Box Spread Tax Calculator", page_icon="📊", layout="wide")

st.markdown("""
<style>
    .stApp { background-color: #0d1117; color: #c9d1d9; }
    #MainMenu, footer, header { visibility: hidden; }
    [data-testid="stSidebar"] { background-color: #111820; border-right: 1px solid #1c2430; }
    section[data-testid="stSidebar"] label, section[data-testid="stSidebar"] p { color: #8b949e !important; }
    .stNumberInput input, .stDateInput input { background-color: #0d1219 !important; color: #e6edf3 !important; border: 1px solid #1c2430 !important; font-family: 'IBM Plex Mono', monospace !important; }
    [data-testid="stSelectbox"] > div > div { background-color: #0d1219 !important; border: 1px solid #1c2430 !important; color: #e6edf3 !important; }
    div[data-testid="stExpander"] { background: #111820; border: 1px solid #1c2430; border-radius: 8px; }
    div[data-testid="stExpander"] summary { color: #8b949e; }
    .sec-hdr { font-size:11px; font-weight:600; color:#6b7a8d; text-transform:uppercase; letter-spacing:0.1em; margin-bottom:14px; padding-bottom:8px; border-bottom:1px solid #1c2430; }
    .mc { background:#111820; border:1px solid #1c2430; border-radius:8px; padding:16px 18px; }
    .mc-l { font-size:10px; font-weight:600; color:#6b7a8d; text-transform:uppercase; letter-spacing:0.06em; margin-bottom:6px; }
    .mc-v { font-family:'IBM Plex Mono',monospace; font-size:22px; font-weight:700; }
    .mc-s { font-size:10px; color:#6b7a8d; margin-top:3px; }
    .g { color:#22d68a; } .w { color:#e6edf3; } .b { color:#5ba8ef; } .a { color:#f59e42; } .gd { color:#f5d042; }
    .ct { width:100%; border-collapse:collapse; font-size:14px; }
    .ct th { text-align:right; padding:12px 16px; color:#6b7a8d; font-size:10px; text-transform:uppercase; letter-spacing:0.08em; font-weight:600; border-bottom:1px solid #253040; }
    .ct th:first-child { text-align:left; }
    .ct td { padding:14px 16px; text-align:right; font-family:'IBM Plex Mono',monospace; color:#c9d1d9; border-bottom:1px solid #0d1117; }
    .ct td:first-child { text-align:left; font-family:inherit; }
    .ct tr:nth-child(even) { background:#0d1219; }
    .ct .hl td:first-child { color:#22d68a; font-weight:700; }
    .ct .hl .ef { color:#22d68a; font-weight:700; }
    .ct .sv { color:#22d68a; }
    .st { width:100%; border-collapse:collapse; font-size:12px; }
    .st th { text-align:right; padding:10px; color:#6b7a8d; font-size:9px; text-transform:uppercase; letter-spacing:0.06em; font-weight:600; border-bottom:1px solid #253040; white-space:nowrap; }
    .st th:first-child { text-align:left; }
    .st td { padding:10px; text-align:right; font-family:'IBM Plex Mono',monospace; font-size:12px; color:#c9d1d9; border-bottom:1px solid #0a0e14; }
    .st td:first-child { text-align:left; font-weight:600; color:#e6edf3; }
    .st tr:nth-child(even) { background:#0d1219; }
    .st .lt { color:#5ba8ef; } .st .sc { color:#a87bef; } .st .ac { color:#f59e42; } .st .sv { color:#22d68a; font-weight:600; } .st .dm { color:#6b7a8d; }
    .st .tr td { border-top:2px solid #253040; font-weight:700; background:#0d1219; }
    .lg { background:#111820; border:1px solid #1c2430; border-radius:8px; padding:20px; font-size:12px; line-height:1.8; color:#6b7a8d; }
    .lg .ci { color:#22d68a; } .lg .lb { color:#5ba8ef; font-weight:600; } .lg .lo { color:#f5d042; font-weight:600; }
    .ft { font-size:11px; color:#4a5568; text-align:center; padding:16px 0; border-top:1px solid #1c2430; margin-top:30px; }
    .mt { font-size:10px; letter-spacing:0.18em; text-transform:uppercase; color:#22d68a; font-weight:700; font-family:'IBM Plex Mono',monospace; margin-bottom:4px; }
    .mh { font-size:26px; font-weight:700; color:#e6edf3; letter-spacing:-0.02em; margin-bottom:4px; }
</style>
""", unsafe_allow_html=True)

# ════════════ HEADER ════════════

c_t, c_b = st.columns([3, 1])
with c_t:
    st.markdown('<div class="mt">IRC §1256 · SPX Index Options · Form 6781</div>', unsafe_allow_html=True)
    st.markdown('<div class="mh">Box Spread Tax & Strategy Calculator</div>', unsafe_allow_html=True)
with c_b:
    st.markdown('<div style="text-align:right;font-size:10px;color:#6b7a8d;font-family:\'IBM Plex Mono\',monospace;line-height:1.7;padding-top:4px;">Section 1256 · 60/40 Rule<br>Mark-to-Market Annual Deductions</div>', unsafe_allow_html=True)

st.markdown("---")

# ════════════ TRADE PARAMS ════════════

st.markdown('<div class="sec-hdr">Trade Parameters</div>', unsafe_allow_html=True)
c1, c2, c3, c4, c5, c6 = st.columns(6)
with c1:
    tp = st.number_input("Trade Price (pts)", value=195.2, step=0.1, format="%.1f")
with c2:
    sw = st.number_input("Spread Width (pts)", value=1000, step=25)
with c3:
    ct = st.number_input("Contracts", value=16, step=1, min_value=1)
with c4:
    td = st.date_input("Trade Date", value=datetime.date(2026, 2, 15))
with c5:
    ed = st.date_input("Expiration Date", value=datetime.date(2030, 12, 20))
with c6:
    ls = st.number_input("Lower Strike", value=6000, step=100)
us = ls + sw

# ════════════ TAX RATES ════════════

st.markdown("---")
st.markdown('<div class="sec-hdr">Tax Rate Assumptions</div>', unsafe_allow_html=True)
t1, t2, t3, t4 = st.columns(4)
with t1:
    fl = st.number_input("Federal LTCG Rate (%)", value=20.0, step=0.1, format="%.1f")
with t2:
    fo = st.number_input("Federal Ordinary Rate (%)", value=37.0, step=0.1, format="%.1f")
with t3:
    sn = st.selectbox("State", list(STATE_TAXES.keys()), index=0)
    sr = STATE_TAXES[sn]
with t4:
    ni = st.number_input("NIIT Rate (%)", value=3.8, step=0.1, format="%.1f")

ltcg_c = (fl + ni) / 100
ord_c = fo / 100
st_c = sr / 100

st.markdown(f'<div style="font-size:11px;color:#6b7a8d;margin-top:-8px;">Federal LTCG + NIIT = <span style="color:#22d68a;">{fl+ni:.1f}%</span> · State: <span style="color:#22d68a;">{sn} @ {sr}%</span></div>', unsafe_allow_html=True)

st.markdown("---")

with st.expander("⚙️ Financing Comparison Parameters", expanded=False):
    f1, f2, f3 = st.columns(3)
    with f1:
        mr = st.number_input("Mortgage Rate (%)", value=6.75, step=0.25, format="%.2f")
    with f2:
        mgr = st.number_input("Margin Rate (%)", value=6.50, step=0.25, format="%.2f")
    with f3:
        mu = st.number_input("Margin Deduction Utilization (%)", value=50.0, step=5.0, help="% of margin interest deductible against net investment income per §163(d)")

# ════════════ COMPUTE ════════════

r = compute(ls, us, tp, ct, td, ed, ltcg_c, ord_c, st_c, mr/100, mgr/100, mu/100)

if r is None:
    st.error("Invalid parameters. Check spread width, trade price, and dates.")
    st.stop()

def fmt(n):
    if abs(n) >= 1e6:
        return f"${n/1e6:,.2f}M"
    return f"${n:,.0f}"

def fd(n):
    return f"${n:,.2f}"

# ════════════ SUMMARY CARDS ════════════

m1, m2, m3, m4, m5, m6 = st.columns(6)
cards = [
    ("Cash Received", fmt(r["cash"]), "g"),
    ("Total Repayment", fmt(r["repay"]), "w"),
    ("Total Interest", fmt(r["interest"]), "w"),
    ("Implied Rate", f'{r["rate"]*100:.4f}%', "b"),
    ("After-Tax Rate", f'{r["at_rate"]*100:.4f}%', "g"),
    ("Total Tax Savings", fmt(r["tot_sav"]), "g"),
]
for col, (label, val, clr) in zip([m1, m2, m3, m4, m5, m6], cards):
    with col:
        st.markdown(f'<div class="mc"><div class="mc-l">{label}</div><div class="mc-v {clr}">{val}</div></div>', unsafe_allow_html=True)

# ════════════ SCHEDULE TABLE ════════════

st.markdown("")
sl, sb = st.columns([3, 1])
with sl:
    st.markdown('<div class="sec-hdr" style="border:none;margin-bottom:4px;">Annual 60/40 Deduction Schedule</div>', unsafe_allow_html=True)
with sb:
    st.markdown('<div style="text-align:right;margin-top:4px;"><span style="background:#1c2430;color:#22d68a;padding:4px 10px;border-radius:4px;font-size:10px;font-family:\'IBM Plex Mono\',monospace;font-weight:600;border:1px solid #253040;">§1256 Mark-to-Market</span></div>', unsafe_allow_html=True)

rows = ""
ta = tl = ts_= tsv = 0
for row in r["schedule"]:
    ta += row["accrued"]; tl += row["ltcl"]; ts_ += row["stcl"]; tsv += row["sav"]
    rows += f'<tr><td>{row["year"]}</td><td>{fd(row["opening"])}</td><td>{fd(row["closing"])}</td><td class="ac">{fd(row["accrued"])}</td><td class="lt">{fd(row["ltcl"])}</td><td class="sc">{fd(row["stcl"])}</td><td class="sv">{fd(row["sav"])}</td><td class="dm">{fd(row["cum"])}</td></tr>'

rows += f'<tr class="tr"><td>TOTAL</td><td></td><td></td><td class="ac">{fd(ta)}</td><td class="lt">{fd(tl)}</td><td class="sc">{fd(ts_)}</td><td class="sv">{fd(tsv)}</td><td></td></tr>'

st.markdown(f"""
<div style="background:#111820;border:1px solid #1c2430;border-radius:8px;overflow:hidden;">
<div style="overflow-x:auto;">
<table class="st">
<thead><tr><th style="text-align:left;">Year</th><th>Opening Value</th><th>Closing Value</th><th>Accrued Interest</th><th>60% LTCL</th><th>40% STCL</th><th>Tax Savings</th><th>Cumulative</th></tr></thead>
<tbody>{rows}</tbody>
</table></div></div>
""", unsafe_allow_html=True)

# ════════════ COMPARISON TABLE ════════════

st.markdown("")
st.markdown(f'<div class="sec-hdr">Financing Comparison (Over {r["tenor"]:.1f} Years on {fmt(r["cash"])})</div>', unsafe_allow_html=True)

st.markdown(f"""
<div style="background:#111820;border:1px solid #1c2430;border-radius:8px;overflow:hidden;">
<table class="ct">
<thead><tr><th style="text-align:left;">Method</th><th>Nominal Rate</th><th>Total Interest</th><th>Tax Savings</th><th>After-Tax Cost</th><th>Effective Rate</th></tr></thead>
<tbody>
<tr class="hl"><td>SPX Box Spread</td><td>{r["rate"]*100:.2f}%</td><td>{fmt(r["interest"])}</td><td class="sv">{fmt(r["tot_sav"])}</td><td>{fmt(r["at_cost"])}</td><td class="ef">{r["at_rate"]*100:.2f}%</td></tr>
<tr><td>Mortgage</td><td>{mr:.2f}%</td><td>{fmt(r["m_int"])}</td><td class="sv">{fmt(r["m_sav"])}</td><td>{fmt(r["m_cost"])}</td><td>{r["m_eff"]*100:.2f}%</td></tr>
<tr><td>Margin Loan</td><td>{mgr:.2f}%</td><td>{fmt(r["mg_int"])}</td><td class="sv">{fmt(r["mg_sav"])}</td><td>{fmt(r["mg_cost"])}</td><td>{r["mg_eff"]*100:.2f}%</td></tr>
</tbody></table>
<div style="padding:10px 16px;border-top:1px solid #1c2430;font-size:11px;color:#6b7a8d;">
Mortgage: interest deductible at ordinary rate, subject to $750K TCJA cap. Margin: investment interest expense per IRC §163(d), deductible only against net investment income (assumed {mu:.0f}% utilization).
</div></div>
""", unsafe_allow_html=True)

# ════════════ LEGAL NOTES ════════════

st.markdown("")
lc, rc = st.columns(2)

with lc:
    st.markdown("""
<div class="lg">
<div style="font-weight:700;color:#e6edf3;margin-bottom:12px;text-transform:uppercase;font-size:10px;letter-spacing:0.1em;">§1256 Tax Treatment</div>
<p>SPX Index Options are <strong style="color:#e6edf3;">Section 1256 contracts</strong> under the IRC. Gains and losses follow the <span class="lb">60/40 rule</span>: 60% long-term capital loss, 40% short-term capital loss, regardless of holding period.</p>
<p>Under <strong style="color:#e6edf3;">mark-to-market</strong> rules (<span class="ci">IRC §1256(a)(1)</span>), each contract is treated as sold at fair market value on the last business day of the taxable year. Accrued interest is recognized annually as a capital loss, even though the loan settles at maturity.</p>
<p><span class="lo">§1256 Loss Carryback:</span> Under <span class="ci">IRC §1212(c)</span>, individuals may elect to carry back net Section 1256 contract losses to the three preceding taxable years. This can offset prior Section 1256 gains and generate an immediate tax refund via <span class="ci">Form 6781, Box D</span> and <span class="ci">Form 1045</span>.</p>
</div>""", unsafe_allow_html=True)

with rc:
    st.markdown("""
<div class="lg">
<div style="font-weight:700;color:#e6edf3;margin-bottom:12px;text-transform:uppercase;font-size:10px;letter-spacing:0.1em;">Structural Advantages</div>
<p><span class="lb">No Deduction Cap vs. Gains:</span> Unlike mortgage interest (capped at $750K principal per <span class="ci">IRC §163(h)(3)(F)</span>), capital losses from box spreads have no dollar limit when offsetting capital gains (<span class="ci">IRC §1211</span>).</p>
<p><span class="lb">No Investment Income Limit:</span> Unlike margin loan interest which is limited to net investment income (<span class="ci">IRC §163(d)</span>), box spread losses are capital in nature and bypass this restriction entirely.</p>
<p><span class="lb">Purpose-Agnostic:</span> Box spread "interest" is deductible as a capital loss regardless of how loan proceeds are used. Mortgage interest requires a qualified residence; margin interest requires investment purpose.</p>
<p><span class="lb">Straddle Exemption:</span> Per <span class="ci">IRC §1256(a)(4)</span>, all-§1256 straddles are exempt from loss deferral rules of §1092.</p>
</div>""", unsafe_allow_html=True)

# ════════════ FOOTER ════════════

st.markdown("""
<div class="ft">
<span style="color:#6b7a8d;">Sources: SyntheticFi · BoxTrades · CBOE Quoted Spread Book · IRC §1256, §1212(c), §163(d), §163(h)</span><br>
Tax treatment per IRS Publication 550 and Form 6781. Consult a qualified tax advisor for specific guidance.
</div>""", unsafe_allow_html=True)
