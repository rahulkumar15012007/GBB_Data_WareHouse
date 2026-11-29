"""GBB Data Warehouse Management System (MKT322 - CA2)
Self-contained Streamlit app: data lives in a local SQLite file (gbb_data.db).
On first run the table is filled from gbb_data_warehouse.csv (placed next to app.py).
Columns: Date, VchType, Party, Product, Qty, Rate, Amount, Month, Description."""
import sqlite3
import traceback
from datetime import date, datetime, timedelta
from pathlib import Path
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="GBB Data Warehouse Management System", page_icon="🛒", layout="wide")

BASE_DIR = Path(__file__).resolve().parent
DB_FILE = BASE_DIR / "gbb_data.db"                 # the database (created automatically)
SEED_CSV = BASE_DIR / "gbb_data_warehouse.csv"     # starting dataset, loaded only when the table is empty
TABLE = "gbb_data_warehouse"

# ======================================================================
# 0. THEME (colours + global CSS)
# ======================================================================
PALETTE = ["#4F46E5", "#06B6D4", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6", "#EC4899", "#64748B"]
GOOD, BAD = "#10B981", "#EF4444"

st.markdown("""<style>
.block-container{padding-top:3.6rem;padding-bottom:3rem}
div[data-testid="stWidgetLabel"] p{font-weight:600;color:#475569;margin-bottom:2px}
.topbar{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;
  background:linear-gradient(115deg,#0f172a 0%,#1e1b4b 55%,#4F46E5 100%);padding:22px 30px;border-radius:20px;
  margin-bottom:20px;box-shadow:0 10px 28px rgba(15,23,42,.28)}
.topbar .brand{font-size:2.7rem;font-weight:800;letter-spacing:-.02em;line-height:1.1;color:#fff;
  background:linear-gradient(90deg,#ffffff 30%,#a5f3fc 100%);-webkit-background-clip:text;background-clip:text;
  -webkit-text-fill-color:transparent}
.topbar .tag{font-size:.95rem;color:#c7d2fe;margin-top:6px;max-width:760px}
.topbar .chip{background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.25);color:#e0e7ff;
  padding:6px 14px;border-radius:999px;font-size:.8rem;font-weight:600;white-space:nowrap}
section[data-testid="stSidebar"]{background:linear-gradient(180deg,#0f172a 0%,#1e1b4b 100%);border-right:none}
section[data-testid="stSidebar"] *{color:#e2e8f0}
section[data-testid="stSidebar"] h1{font-size:1.35rem;font-weight:800;color:#fff;letter-spacing:-.01em}
section[data-testid="stSidebar"] div[data-testid="stWidgetLabel"] p{color:#94a3b8;text-transform:uppercase;
  font-size:.72rem;letter-spacing:.08em}
section[data-testid="stSidebar"] div[role="radiogroup"]{gap:6px}
section[data-testid="stSidebar"] div[role="radiogroup"] label{background:rgba(255,255,255,.06);
  border:1px solid rgba(255,255,255,.08);border-radius:12px;padding:10px 14px;width:100%;transition:all .15s}
section[data-testid="stSidebar"] div[role="radiogroup"] label:hover{background:rgba(255,255,255,.14);transform:translateX(3px)}
section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked){
  background:linear-gradient(90deg,#4F46E5,#7C3AED);border-color:transparent;box-shadow:0 6px 16px rgba(79,70,229,.45)}
section[data-testid="stSidebar"] div[role="radiogroup"] label > div:first-child{display:none}
section[data-testid="stSidebar"] div[role="radiogroup"] label p{font-weight:600;color:#fff}
section[data-testid="stSidebar"] .stButton button{background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.25);
  color:#fff;border-radius:12px;width:100%;font-weight:600}
section[data-testid="stSidebar"] .stButton button:hover{background:#4F46E5;border-color:#4F46E5;color:#fff}
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] *{color:#94a3b8 !important}
div[data-testid="stMetric"]{background:#ffffff;border:1px solid #e5e9f2;border-left:5px solid #4F46E5;
  padding:14px 16px;border-radius:14px;box-shadow:0 2px 8px rgba(30,41,59,.06)}
div[data-testid="stMetric"] label,div[data-testid="stMetric"] div{color:#0f172a !important}
div[data-testid="stMetricLabel"] p{color:#64748b !important;font-weight:600}
.hero{background:linear-gradient(120deg,#4F46E5 0%,#7C3AED 55%,#06B6D4 100%);color:#fff;padding:22px 28px;
  border-radius:18px;margin-bottom:18px;box-shadow:0 8px 24px rgba(79,70,229,.25)}
.hero h1{margin:0;font-size:1.9rem;color:#fff;padding:0}
.hero p{margin:6px 0 0 0;opacity:.92;font-size:.95rem;color:#fff}
.kpi{background:#fff;border:1px solid #e5e9f2;border-radius:16px;padding:14px 16px;margin-bottom:12px;
  box-shadow:0 2px 10px rgba(30,41,59,.07);border-top:4px solid var(--c);transition:transform .15s,box-shadow .15s}
.kpi:hover{transform:translateY(-3px);box-shadow:0 8px 18px rgba(30,41,59,.12)}
.kpi .l{font-size:.78rem;font-weight:700;letter-spacing:.04em;text-transform:uppercase;color:#64748b}
.kpi .v{font-size:1.55rem;font-weight:800;color:#0f172a;margin-top:4px;line-height:1.2}
.kpi .d{font-size:.8rem;font-weight:700;margin-top:4px;display:inline-block;padding:1px 8px;border-radius:999px}
.kpi .up{background:#d1fae5;color:#047857}.kpi .down{background:#fee2e2;color:#b91c1c}
.kpi .flat{background:#f1f5f9;color:#475569}.kpi .ico{float:right;font-size:1.3rem}
.sec{border-left:5px solid #4F46E5;padding:2px 0 2px 12px;margin:22px 0 8px 0}
.sec h3{margin:0;font-size:1.1rem;color:inherit;padding:0}
.sec span{font-size:.82rem;color:#64748b}
.stTabs [data-baseweb="tab-list"]{gap:6px;border-bottom:none}
.stTabs [data-baseweb="tab"]{background:#f1f5f9;border-radius:10px 10px 0 0;padding:10px 18px;font-weight:600;color:#334155}
.stTabs [aria-selected="true"]{background:#4F46E5 !important;color:#fff !important}
.stTabs [data-baseweb="tab-highlight"],.stTabs [data-baseweb="tab-border"]{display:none}
div[data-testid="stDataFrame"]{border:1px solid #e5e9f2;border-radius:12px;overflow:hidden}
</style>""", unsafe_allow_html=True)

# ======================================================================
# 1. CONSTANTS
# ======================================================================
VCH_TYPES = ["Sales", "Sales Return", "Purchase", "Purchase Return", "Payment", "Receipt"]
PRODUCT_TYPES = ["Sales", "Sales Return", "Purchase", "Purchase Return"]   # need product + qty
COLS = ["Date", "VchType", "Party", "Product", "Qty", "Rate", "Amount", "Month"]
ALL_COLS = COLS + ["Description"]
# Date / Month are TEXT columns, so the app detects how they are written and copies that style.
DATE_FORMATS = ["%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d", "%d-%b-%Y", "%d-%b-%y", "%d-%m-%y", "%d/%m/%y",
                "%d %b %Y", "%d-%B-%Y", "%Y-%m-%d %H:%M:%S", "%d-%m-%Y %H:%M:%S", "%m/%d/%Y"]
MONTH_FORMATS = ["%B", "%b", "%b-%Y", "%B-%Y", "%b %Y", "%B %Y", "%Y-%m", "%b-%y", "%B %y",
                 "%m-%Y", "%m", "%Y%m", "%b'%y"]


# ======================================================================
# 2. DATABASE LAYER (SQLite - built into Python, nothing to install)
# ======================================================================
def table() -> str:
    return TABLE


def get_conn():
    conn = sqlite3.connect(str(DB_FILE), timeout=30)
    conn.row_factory = sqlite3.Row
    return conn


def run_query(sql, params=None):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(sql, params or ())
        return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


def run_execute(sql, params=None):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(sql, params or ())
        conn.commit()
        return cur.lastrowid
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def import_df(df, replace=False):
    """Insert a dataframe (CSV content) into the table. replace=True wipes existing rows first."""
    canon = {x.lower(): x for x in ALL_COLS}
    df = df.rename(columns={c: canon[str(c).strip().lower()] for c in df.columns if str(c).strip().lower() in canon})
    missing = [c for c in COLS if c not in df.columns]
    if missing:
        raise ValueError(f"CSV is missing column(s): {', '.join(missing)}")
    if "Description" not in df.columns:
        df["Description"] = None
    df = df[ALL_COLS].copy()
    for c in ["Qty", "Rate", "Amount"]:
        df[c] = pd.to_numeric(df[c].astype(str).str.replace(",", "", regex=False), errors="coerce")
    df = df.astype(object).where(df.notna(), None)
    rows = list(df.itertuples(index=False, name=None))
    conn = get_conn()
    try:
        cur = conn.cursor()
        if replace:
            cur.execute(f"DELETE FROM `{TABLE}`")
        cur.executemany(f"INSERT INTO `{TABLE}` (`Date`,`VchType`,`Party`,`Product`,`Qty`,`Rate`,`Amount`,"
                        "`Month`,`Description`) VALUES (?,?,?,?,?,?,?,?,?)", rows)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return len(rows)


@st.cache_resource(show_spinner="Opening database…")
def init_db() -> str:
    """Creates the table if needed and fills it from gbb_data_warehouse.csv when it is empty.
    Returns the primary-key column name."""
    run_execute(f"CREATE TABLE IF NOT EXISTS `{TABLE}` (row_id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "Date TEXT, VchType TEXT, Party TEXT, Product TEXT, Qty REAL, Rate REAL, Amount REAL, "
                "Month TEXT, Description TEXT)")
    n = run_query(f"SELECT COUNT(*) AS n FROM `{TABLE}`")[0]["n"]
    if n == 0 and SEED_CSV.exists():
        import_df(pd.read_csv(SEED_CSV, dtype=str, encoding="utf-8-sig"))
    return "row_id"


@st.cache_data(ttl=600, show_spinner=False)
def detect_formats():
    """Figure out how Date and Month text is written in the table."""
    rows = run_query(f"SELECT `Date` AS d, `Month` AS m FROM `{TABLE}` WHERE `Date` IS NOT NULL LIMIT 300")

    def parse(s, f):
        try:
            return datetime.strptime(str(s).strip(), f)
        except ValueError:
            return None

    score = {f: sum(parse(r["d"], f) is not None for r in rows) for f in DATE_FORMATS}
    date_fmt = max(DATE_FORMATS, key=lambda f: score[f]) if any(score.values()) else "%d-%m-%Y"

    def hits(f):
        n = 0
        for r in rows:
            d = parse(r["d"], date_fmt)
            if d and r["m"] is not None and d.strftime(f) == str(r["m"]).strip():
                n += 1
        return n
    score = {f: hits(f) for f in MONTH_FORMATS}
    month_fmt = max(MONTH_FORMATS, key=lambda f: score[f]) if any(score.values()) else "%b-%Y"
    return date_fmt, month_fmt


@st.cache_data(ttl=300, show_spinner=False)
def load_data(pk: str, date_fmt: str) -> pd.DataFrame:
    """Whole table as a dataframe. Cache is cleared after every write => changes show instantly."""
    d = pd.DataFrame(run_query(f"SELECT * FROM `{TABLE}`"))
    canon = {x.lower(): x for x in ALL_COLS + [pk]}
    if d.empty:
        d = pd.DataFrame(columns=[pk] + ALL_COLS)
    d.columns = [canon.get(x.lower(), x) for x in d.columns]
    if "Description" not in d.columns:
        d["Description"] = None
    for col in ["Qty", "Amount"]:
        d[col] = pd.to_numeric(d[col], errors="coerce")
    d["Rate"] = pd.to_numeric(d["Rate"].astype(str).str.replace(",", "", regex=False), errors="coerce")
    s = d["Date"].astype(str).str.strip()
    dt = pd.to_datetime(s, format=date_fmt, errors="coerce")
    bad = dt.isna()
    if bad.any():                                   # fallback for odd rows
        dt[bad] = pd.to_datetime(s[bad], errors="coerce", dayfirst=True)
    d["_dt"] = dt
    return d


def save_row(row_id, v, date_fmt, month_fmt):
    """UPDATE a single row (or INSERT when row_id is None). Month text is derived from the date."""
    args = (v["date"].strftime(date_fmt), v["type"], v["party"], v["product"],
            v["qty"], v["rate"], v["amount"], v["date"].strftime(month_fmt), v.get("desc"))
    if row_id is None:
        run_execute(f"INSERT INTO `{TABLE}` (`Date`,`VchType`,`Party`,`Product`,`Qty`,`Rate`,`Amount`,`Month`,"
                    "`Description`) VALUES (?,?,?,?,?,?,?,?,?)", args)
    else:
        run_execute(f"UPDATE `{TABLE}` SET `Date`=?,`VchType`=?,`Party`=?,`Product`=?,`Qty`=?,"
                    f"`Rate`=?,`Amount`=?,`Month`=?,`Description`=? WHERE `{PK}`=?", args + (row_id,))


def save_voucher(v, lines, date_fmt, month_fmt):
    """Insert one row per product line (or one row for Payment/Receipt) in a single transaction."""
    d_txt, m_txt = v["date"].strftime(date_fmt), v["date"].strftime(month_fmt)
    rows = [(d_txt, v["type"], v["party"], l["product"], l["qty"], l["rate"], l["amount"], m_txt, v["desc"] or None)
            for l in lines]
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.executemany(f"INSERT INTO `{TABLE}` (`Date`,`VchType`,`Party`,`Product`,`Qty`,`Rate`,`Amount`,"
                        "`Month`,`Description`) VALUES (?,?,?,?,?,?,?,?,?)", rows)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ======================================================================
# 3. STREAMLIT UI
# ======================================================================
def flash(msg):
    st.session_state["flash"] = msg
    st.rerun()                      # rerun => table re-queried => change visible immediately


def safe(action, ok_msg):
    try:
        action()
    except (ValueError, sqlite3.Error) as e:
        st.error(f"Database error: {e}")
    else:
        load_data.clear()           # drop cached copy so the new data is read
        detect_formats.clear()
        flash(ok_msg)


def validate(vtype, party, product, qty, rate, amount):
    if not party:
        return "Party is required.", amount
    if vtype in PRODUCT_TYPES:
        if not product:
            return f"Product is required for {vtype} vouchers.", amount
        if qty <= 0:
            return "Quantity must be greater than 0.", amount
        if amount == 0:
            amount = round(qty * rate, 2)          # auto-calculate when left at 0
    if amount <= 0:
        return "Amount must be greater than 0.", amount
    return None, amount


def voucher_form(key, parties, products, rec=None):
    rec = rec or {}
    c1, c2 = st.columns(2)
    vdate = c1.date_input("Date*", rec.get("date", date.today()), min_value=date(2000, 1, 1),
                          max_value=date(2100, 12, 31), key=f"{key}d")
    vtype = c2.selectbox("Voucher Type (VchType)*", VCH_TYPES,
                         index=VCH_TYPES.index(rec["type"]) if rec.get("type") in VCH_TYPES else 0, key=f"{key}t")
    c3, c4 = st.columns(2)
    party_opts = parties or [""]
    party_sel = c3.selectbox("Party*", party_opts,
                             index=party_opts.index(rec["party"]) if rec.get("party") in party_opts else 0, key=f"{key}p")
    party_new = c4.text_input("…or type a NEW party", key=f"{key}pn")
    c5, c6 = st.columns(2)
    prod_opts = ["(none)"] + products
    prod_sel = c5.selectbox("Product (needed for Sales / Purchase types)", prod_opts,
                            index=prod_opts.index(rec["product"]) if rec.get("product") in prod_opts else 0, key=f"{key}r")
    prod_new = c6.text_input("…or type a NEW product", key=f"{key}rn")
    c7, c8, c9 = st.columns(3)
    qty = c7.number_input("Qty", min_value=0.0, value=float(rec.get("qty") or 0), step=1.0, key=f"{key}q")
    rate = c8.number_input("Rate (₹)", min_value=0.0, value=float(rec.get("rate") or 0), step=1.0, key=f"{key}rt")
    amount = c9.number_input("Amount (₹) – 0 = auto Qty×Rate", min_value=0.0,
                             value=float(rec.get("amount") or 0), step=1.0, key=f"{key}a")
    desc = st.text_area("Description / Narration", value=rec.get("desc") or "", max_chars=500, height=68, key=f"{key}ds")
    return dict(date=vdate, type=vtype, party=(party_new.strip() or party_sel),
                product=(prod_new.strip() or (None if prod_sel == "(none)" else prod_sel)),
                qty=qty, rate=rate, amount=amount, desc=desc.strip() or None)


def build_payload(f):
    err, amt = validate(f["type"], f["party"], f["product"], f["qty"], f["rate"], f["amount"])
    if err:
        st.error(err)
        return None
    if f["type"] in PRODUCT_TYPES:
        return dict(f, amount=amt)
    return dict(f, product=None, qty=None, rate=None, amount=amt)      # Payment / Receipt


def nice(x):
    return x if isinstance(x, str) and x else None


def pick_record(data, key):
    text = st.text_input("Search by ID, party or product", key=f"{key}s").strip()
    d = data
    if text:
        m = (d[PK].astype(str).eq(text)
             | d["Party"].astype(str).str.contains(text, case=False, na=False, regex=False)
             | d["Product"].astype(str).str.contains(text, case=False, na=False, regex=False))
        d = d[m]
    d = d.sort_values("_dt", ascending=False).head(200)
    if d.empty:
        st.warning("No matching records.")
        return None
    labels = {f"#{r[PK]} | {r['Date']} | {r['VchType']} | {r['Party']} | {nice(r['Product']) or '-'} | ₹{r['Amount']:,.2f}": r[PK]
              for _, r in d.iterrows()}
    choice = st.selectbox("Select record (latest 200 matches)", list(labels), key=f"{key}c")
    return d[d[PK] == labels[choice]].iloc[0]


# ======================================================================
# ANALYTICS DASHBOARD  (KPIs, trends, sales, inventory, finance, drill-down, data quality)
# ======================================================================
def show_df(d, **kw):
    try:
        st.dataframe(d, width="stretch", hide_index=True, **kw)
    except Exception:                       # older Streamlit versions
        st.dataframe(d, use_container_width=True, hide_index=True, **kw)


def show_chart(ch):
    ch = ch.configure_view(strokeWidth=0).configure_axis(gridColor="#e5e7eb", domain=False, labelFontSize=11)
    try:
        st.altair_chart(ch, width="stretch")
    except Exception:
        st.altair_chart(ch, use_container_width=True)


def section(title, sub=None):
    st.markdown(f'<div class="sec"><h3>{title}</h3>{f"<span>{sub}</span>" if sub else ""}</div>',
                unsafe_allow_html=True)


def kpi(col, label, value, delta=None, color=PALETTE[0], icon="", neutral=False):
    """Custom KPI card. delta is a string like '+12.3%'; neutral=True shows it in grey."""
    d_html = ""
    if delta:
        cls = "flat" if neutral else ("up" if delta.startswith("+") else "down")
        arrow = "▲" if delta.startswith("+") else "▼"
        d_html = f'<span class="d {cls}">{arrow} {delta.lstrip("+-")} vs prev.</span>'
    col.markdown(f'<div class="kpi" style="--c:{color}"><span class="ico">{icon}</span>'
                 f'<div class="l">{label}</div><div class="v">{value}</div>{d_html}</div>', unsafe_allow_html=True)


def line_chart(df, area=False, height=300):
    """Styled multi-series line / area chart from a Series or DataFrame indexed by period."""
    if isinstance(df, pd.Series):
        df = df.to_frame(str(df.name) if df.name is not None else "Value")
    if df is None or df.empty:
        st.info("No data for this chart.")
        return
    d = df.copy()
    d.columns.name = None
    d.index.name = "Period"
    d = d.reset_index().melt(id_vars="Period", var_name="Series", value_name="Value")
    d["Period"] = d["Period"].astype(str)
    base = alt.Chart(d).encode(
        x=alt.X("Period:N", sort=None, title=None, axis=alt.Axis(labelAngle=-30)),
        y=alt.Y("Value:Q", title=None),
        color=alt.Color("Series:N", scale=alt.Scale(range=PALETTE), legend=alt.Legend(orient="bottom", title=None)),
        tooltip=["Period", "Series", alt.Tooltip("Value:Q", format=",.1f")])
    if area:
        ch = base.mark_area(opacity=0.35, line={"strokeWidth": 3}, interpolate="monotone")
    else:
        ch = base.mark_line(point=alt.OverlayMarkDef(size=60), strokeWidth=3, interpolate="monotone")
    show_chart(ch.properties(height=height))


def vbar(s, posneg=False, height=280):
    """Styled vertical bar chart from a Series (index = category). posneg => green / red bars."""
    s = s.dropna()
    if s.empty:
        st.info("No data for this chart.")
        return
    d = s.rename("Value").rename_axis("Period").reset_index()
    d["Period"] = d["Period"].astype(str)
    color = (alt.condition(alt.datum.Value >= 0, alt.value(GOOD), alt.value(BAD)) if posneg
             else alt.Color("Value:Q", scale=alt.Scale(scheme="tealblues"), legend=None))
    show_chart(alt.Chart(d).mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6).encode(
        x=alt.X("Period:N", sort=None, title=None, axis=alt.Axis(labelAngle=-30)),
        y=alt.Y("Value:Q", title=None), color=color,
        tooltip=["Period", alt.Tooltip("Value:Q", format=",.1f")]).properties(height=height))


def hbar(s):
    s = s.dropna()
    if s.empty:
        st.info("No data for this chart.")
        return
    d = s.reset_index()
    d.columns = ["Name", "Value"]
    show_chart(alt.Chart(d).mark_bar(cornerRadiusTopRight=6, cornerRadiusBottomRight=6).encode(
        x=alt.X("Value:Q", title=None), y=alt.Y("Name:N", sort="-x", title=None),
        color=alt.Color("Value:Q", scale=alt.Scale(scheme="tealblues"), legend=None),
        tooltip=["Name", alt.Tooltip("Value:Q", format=",.0f")]).properties(height=max(120, 28 * len(d))))


def render_dashboard(data, pk):
    valid = data.dropna(subset=["_dt"]).copy()
    if valid.empty:
        st.markdown('<div class="hero"><h1>📊 Analytics Dashboard</h1><p>No rows with a readable date yet.</p></div>',
                    unsafe_allow_html=True)
        return
    valid["Amt"] = valid["Amount"].abs()
    valid["Q"] = valid["Qty"].abs()
    valid["D"] = valid["_dt"].dt.date

    # ---------- period selector ----------
    c1, c2, c3 = st.columns([1, 1, 2])
    d1 = c1.date_input("From", valid["D"].min(), min_value=date(2000, 1, 1), max_value=date(2100, 12, 31), key="dash_from")
    d2 = c2.date_input("To", valid["D"].max(), min_value=date(2000, 1, 1), max_value=date(2100, 12, 31), key="dash_to")
    top_n = c3.slider("Top N for rankings", 5, 20, 10, key="dash_n")
    if d1 > d2:
        st.error("'From' date must be before 'To' date.")
        return
    cur = valid[(valid["D"] >= d1) & (valid["D"] <= d2)]
    if cur.empty:
        st.warning("No transactions in the selected period.")
        return
    span = (d2 - d1).days + 1
    p_end = d1 - timedelta(days=1)
    prev = valid[(valid["D"] >= p_end - timedelta(days=span - 1)) & (valid["D"] <= p_end)]
    upto = valid[valid["D"] <= d2]                       # for stock position

    # ---------- helpers ----------
    tot = lambda df, t, col="Amt": float(df.loc[df["VchType"] == t, col].sum())
    growth = lambda a, b: None if not b else f"{(a - b) / abs(b) * 100:+.1f}%"
    ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

    def gross_profit(df):
        """Estimated gross profit = net sales - (units sold x average purchase rate) for products with purchases."""
        buy = df[df["VchType"] == "Purchase"].groupby("Product").agg(pa=("Amt", "sum"), pq=("Q", "sum"))
        buy = buy[buy["pq"] > 0]
        cost = buy["pa"] / buy["pq"]
        sal = df[df["VchType"] == "Sales"].groupby("Product")[["Amt", "Q"]].sum()
        ret = df[df["VchType"] == "Sales Return"].groupby("Product")[["Amt", "Q"]].sum()
        net = sal.subtract(ret, fill_value=0)
        net = net[net.index.isin(cost.index)]
        if net.empty:
            return 0.0, 0.0
        return float((net["Amt"] - net["Q"] * cost.reindex(net.index)).sum()), float(net["Amt"].sum())

    # ---------- KPI calculations ----------
    s, sr, p, pr = tot(cur, "Sales"), tot(cur, "Sales Return"), tot(cur, "Purchase"), tot(cur, "Purchase Return")
    rc, py = tot(cur, "Receipt"), tot(cur, "Payment")
    net_s, net_p = s - sr, p - pr
    prev_s = tot(prev, "Sales") - tot(prev, "Sales Return")
    prev_p = tot(prev, "Purchase") - tot(prev, "Purchase Return")
    gp, rev = gross_profit(cur)
    gp_prev, _ = gross_profit(prev)
    sales_df = cur[cur["VchType"] == "Sales"]
    receivable, payable = net_s - rc, net_p - py

    # ---------- hero banner ----------
    st.markdown(f'<div class="hero"><h1>📊 Analytics Dashboard</h1>'
                f'<p>{d1:%d %b %Y} → {d2:%d %b %Y} &nbsp;•&nbsp; {span} days &nbsp;•&nbsp; {len(cur):,} transactions '
                f'&nbsp;•&nbsp; deltas compare with the previous {span} days</p></div>', unsafe_allow_html=True)

    k = st.columns(5)
    kpi(k[0], "Net Sales", f"₹ {net_s:,.0f}", growth(net_s, prev_s), PALETTE[0], "💰")
    kpi(k[1], "Net Purchase", f"₹ {net_p:,.0f}", growth(net_p, prev_p), PALETTE[1], "📦", neutral=True)
    kpi(k[2], "Est. Gross Profit", f"₹ {gp:,.0f}", growth(gp, gp_prev), PALETTE[2], "📈")
    kpi(k[3], "Gross Margin", f"{gp / rev * 100:.1f}%" if rev else "-", None, PALETTE[3], "🎯")
    kpi(k[4], "Sales Return Rate", f"{sr / s * 100:.1f}%" if s else "-", None, PALETTE[4], "↩️")
    k = st.columns(5)
    kpi(k[0], "Cash Collected", f"₹ {rc:,.0f}", None, PALETTE[2], "🏦")
    kpi(k[1], "Cash Paid", f"₹ {py:,.0f}", None, PALETTE[4], "💸")
    kpi(k[2], "Receivable", f"₹ {receivable:,.0f}", None, PALETTE[3], "🧾")
    kpi(k[3], "Payable", f"₹ {payable:,.0f}", None, PALETTE[5], "📑")
    kpi(k[4], "Collection Efficiency", f"{rc / net_s * 100:.1f}%" if net_s else "-", None, PALETTE[1], "✅")
    k = st.columns(5)
    kpi(k[0], "Active Retailers", f"{sales_df['Party'].nunique():,}", None, PALETTE[0], "🏪")
    kpi(k[1], "Active Suppliers", f"{cur[cur['VchType'] == 'Purchase']['Party'].nunique():,}", None, PALETTE[5], "🚚")
    kpi(k[2], "Avg Order Value", f"₹ {s / len(sales_df):,.0f}" if len(sales_df) else "-", None, PALETTE[6], "🛍️")
    kpi(k[3], "Net Units Sold", f"{tot(cur, 'Sales', 'Q') - tot(cur, 'Sales Return', 'Q'):,.0f}", None, PALETTE[2], "📦")
    kpi(k[4], "Transactions", f"{len(cur):,}", None, PALETTE[7], "🔢")
    st.caption("Gross profit is an estimate: units sold x average purchase rate of the same product.")

    # monthly table used by several tabs
    month = cur.assign(Month_Year=cur["_dt"].dt.strftime("%Y-%m"))
    mt = month.pivot_table(index="Month_Year", columns="VchType", values="Amt", aggfunc="sum").fillna(0)
    col = lambda n: mt[n] if n in mt.columns else pd.Series(0.0, index=mt.index)

    t_trend, t_sales, t_buy, t_fin, t_dd, t_dq = st.tabs(
        ["📈 Trends", "🛒 Sales", "📦 Purchase & Inventory", "💰 Finance", "🔎 Drill-down", "🧪 Data Quality"])

    # ================= TRENDS =================
    with t_trend:
        section("Monthly amount by voucher type", "How each voucher type moves month by month")
        line_chart(mt, height=320)
        net_m = (col("Sales") - col("Sales Return")).rename("Net Sales")
        a, b = st.columns(2)
        with a:
            section("Month-on-month growth in Net Sales (%)", "Green = growth, red = decline")
            g = (net_m.pct_change() * 100).replace([np.inf, -np.inf], np.nan).dropna()
            if len(g):
                vbar(g, posneg=True)
            else:
                st.info("Needs at least 2 months of data.")
        with b:
            section("Cumulative Net Sales", "Running total over the period")
            line_chart(net_m.cumsum(), area=True)
        a, b = st.columns(2)
        with a:
            section("Sales by weekday", "Which days sell the most")
            wd = sales_df.groupby(sales_df["_dt"].dt.day_name())["Amt"].sum().reindex(ORDER).fillna(0)
            vbar(wd)
        with b:
            section("Heatmap: weekday x month (Sales)", "Darker = higher sales")
            hm = sales_df.assign(Month_Year=sales_df["_dt"].dt.strftime("%Y-%m"), Weekday=sales_df["_dt"].dt.day_name())
            hm = hm.groupby(["Month_Year", "Weekday"], as_index=False)["Amt"].sum()
            show_chart(alt.Chart(hm).mark_rect(cornerRadius=4).encode(
                x=alt.X("Month_Year:O", title=None), y=alt.Y("Weekday:O", sort=ORDER, title=None),
                color=alt.Color("Amt:Q", title="Sales ₹", scale=alt.Scale(scheme="tealblues")),
                tooltip=["Month_Year", "Weekday", alt.Tooltip("Amt:Q", format=",.0f")]))

    # ================= SALES =================
    with t_sales:
        if sales_df.empty:
            st.info("No sales in this period.")
        else:
            ret_df = cur[cur["VchType"] == "Sales Return"]
            r = sales_df.groupby("Party").agg(Sales=("Amt", "sum"), Units=("Q", "sum"), Orders=("Amt", "size"), Last_Order=("D", "max"))
            r["Returns"] = ret_df.groupby("Party")["Amt"].sum().reindex(r.index).fillna(0)
            r["Net Sales"] = r["Sales"] - r["Returns"]
            r = r.sort_values("Net Sales", ascending=False)
            r["Share %"] = (r["Net Sales"] / (r["Net Sales"].sum() or 1) * 100).round(2)
            prior = r["Share %"].cumsum() - r["Share %"]
            r["ABC Class"] = np.select([prior < 80, prior < 95], ["A", "B"], default="C")
            r["Avg Order Value"] = (r["Sales"] / r["Orders"]).round(0)
            r["Days Since Last Order"] = r["Last_Order"].map(lambda x: (d2 - x).days)
            a, b = st.columns(2)
            with a:
                section(f"Top {top_n} retailers", "By Net Sales")
                hbar(r["Net Sales"].head(top_n))
            with b:
                section(f"Top {top_n} products", "By Sales amount")
                pr_amt = sales_df.groupby("Product")["Amt"].sum().sort_values(ascending=False)
                hbar(pr_amt.head(top_n))
            a, b = st.columns(2)
            with a:
                section("Product share of Sales", "Top 8 products + others")
                top = pr_amt.head(8).copy()
                if pr_amt.iloc[8:].sum() > 0:
                    top["Others"] = pr_amt.iloc[8:].sum()
                dd = top.rename_axis("Product").reset_index(name="Amt")
                show_chart(alt.Chart(dd).mark_arc(innerRadius=65, outerRadius=130, cornerRadius=4).encode(
                    theta="Amt:Q", color=alt.Color("Product:N", scale=alt.Scale(range=PALETTE), legend=alt.Legend(orient="right", title=None)),
                    tooltip=["Product", alt.Tooltip("Amt:Q", format=",.0f")]).properties(height=300))
            with b:
                section(f"Highest return rate by product (top {top_n})", "Returns as % of sales")
                rr = (ret_df.groupby("Product")["Amt"].sum() / pr_amt * 100).dropna().sort_values(ascending=False)
                hbar(rr.head(top_n).round(2))
            section("Retailer analysis: contribution, ABC class and activity")
            st.caption("ABC: A = retailers making the first 80% of sales, B = next 15%, C = last 5%. "
                       "Large 'Days Since Last Order' = retailer going inactive.")
            show_df(r.drop(columns=["Last_Order"]).assign(Last_Order=r["Last_Order"].astype(str)).reset_index())

    # ================= PURCHASE & INVENTORY =================
    with t_buy:
        buy_df = cur[cur["VchType"] == "Purchase"]
        a, b = st.columns(2)
        with a:
            section(f"Top {top_n} suppliers", "By Purchase amount")
            hbar(buy_df.groupby("Party")["Amt"].sum().sort_values(ascending=False).head(top_n))
        with b:
            section(f"Top {top_n} products purchased")
            hbar(buy_df.groupby("Product")["Amt"].sum().sort_values(ascending=False).head(top_n))

        qty_by = lambda df, t: df[df["VchType"] == t].groupby("Product")["Q"].sum()
        amt_by = lambda df, t: df[df["VchType"] == t].groupby("Product")["Amt"].sum()
        inv = pd.DataFrame({"Purchased": qty_by(upto, "Purchase"), "Purchase Returns": qty_by(upto, "Purchase Return"),
                            "Sold": qty_by(upto, "Sales"), "Sales Returns": qty_by(upto, "Sales Return")}).fillna(0)
        if inv.empty:
            st.info("No product movements yet.")
        else:
            inv["Stock"] = (inv["Purchased"] - inv["Purchase Returns"]) - (inv["Sold"] - inv["Sales Returns"])
            inv["Avg Buy Rate"] = (amt_by(upto, "Purchase") / qty_by(upto, "Purchase").replace(0, np.nan)).reindex(inv.index)
            inv["Avg Sell Rate"] = (amt_by(upto, "Sales") / qty_by(upto, "Sales").replace(0, np.nan)).reindex(inv.index)
            inv["Margin %"] = ((inv["Avg Sell Rate"] - inv["Avg Buy Rate"]) / inv["Avg Sell Rate"] * 100)
            sold_now = (qty_by(cur, "Sales").subtract(qty_by(cur, "Sales Return"), fill_value=0)).reindex(inv.index).fillna(0)
            inv["Stock Cover (days)"] = inv["Stock"] / (sold_now / span).replace(0, np.nan)
            inv["Status"] = np.select(
                [inv["Stock"] < 0, inv["Stock Cover (days)"] < 7, inv["Stock Cover (days)"] > 90],
                ["⚠️ Negative stock", "🔴 Low (<7 days)", "🟡 Overstock (>90 days)"], default="🟢 OK")
            inv = inv.round(2)
            k = st.columns(4)
            kpi(k[0], "Products tracked", f"{len(inv):,}", None, PALETTE[0], "🏷️")
            kpi(k[1], "Stock units (net)", f"{inv['Stock'].sum():,.0f}", None, PALETTE[1], "📦")
            kpi(k[2], "Low / negative stock", f"{int(inv['Status'].isin(['⚠️ Negative stock', '🔴 Low (<7 days)']).sum())}", None, PALETTE[4], "🚨")
            kpi(k[3], "Overstocked", f"{int((inv['Status'] == '🟡 Overstock (>90 days)').sum())}", None, PALETTE[3], "🟡")
            a, b = st.columns(2)
            with a:
                section(f"Highest stock (top {top_n})")
                hbar(inv["Stock"].sort_values(ascending=False).head(top_n))
            with b:
                section(f"Best margin % (top {top_n})")
                hbar(inv["Margin %"].dropna().sort_values(ascending=False).head(top_n))
            section("Product inventory summary", "Stock position up to the 'To' date")
            show_df(inv.sort_values("Stock").reset_index().rename(columns={"index": "Product"}))
            st.download_button("⬇️ Download inventory CSV", inv.to_csv(), "inventory_summary.csv", "text/csv")

    # ================= FINANCE =================
    with t_fin:
        by_party = lambda t: cur[cur["VchType"] == t].groupby("Party")["Amt"].sum()
        rec = pd.DataFrame({"Sales": by_party("Sales"), "Sales Returns": by_party("Sales Return"),
                            "Receipts": by_party("Receipt")}).fillna(0)
        rec = rec[(rec["Sales"] > 0) | (rec["Receipts"] > 0)]
        rec["Receivable"] = rec["Sales"] - rec["Sales Returns"] - rec["Receipts"]
        net_r = rec["Sales"] - rec["Sales Returns"]
        rec["Collection %"] = (rec["Receipts"] / net_r.replace(0, np.nan) * 100).round(1)
        pay = pd.DataFrame({"Purchases": by_party("Purchase"), "Purchase Returns": by_party("Purchase Return"),
                            "Payments": by_party("Payment")}).fillna(0)
        pay = pay[(pay["Purchases"] > 0) | (pay["Payments"] > 0)]
        pay["Payable"] = pay["Purchases"] - pay["Purchase Returns"] - pay["Payments"]
        a, b = st.columns(2)
        with a:
            section(f"Highest receivable (top {top_n})", "Retailers who owe you")
            hbar(rec["Receivable"].sort_values(ascending=False).head(top_n))
        with b:
            section(f"Highest payable (top {top_n})", "Suppliers you owe")
            hbar(pay["Payable"].sort_values(ascending=False).head(top_n))
        a, b = st.columns(2)
        with a:
            section("Sales vs Receipts (monthly)")
            line_chart(pd.DataFrame({"Sales": col("Sales"), "Receipt": col("Receipt")}))
        with b:
            section("Purchase vs Payments (monthly)")
            line_chart(pd.DataFrame({"Purchase": col("Purchase"), "Payment": col("Payment")}))
        section("Monthly collection efficiency", "Receipts / Net Sales %")
        eff = (col("Receipt") / (col("Sales") - col("Sales Return")).replace(0, np.nan) * 100).dropna()
        if len(eff):
            line_chart(eff.rename("Collection %"), area=True)
        section("Retailer receivable summary")
        show_df(rec.sort_values("Receivable", ascending=False).round(2).reset_index())
        section("Supplier payable summary")
        show_df(pay.sort_values("Payable", ascending=False).round(2).reset_index())

    # ================= DRILL-DOWN =================
    with t_dd:
        mode = st.radio("Analyse a", ["Party", "Product"], horizontal=True, key="dd_mode")
        names = sorted(cur[mode].dropna().astype(str).unique())
        if not names:
            st.info(f"No {mode.lower()} data in this period.")
        else:
            who = st.selectbox(mode, names, key=f"dd_{mode}")
            sub = cur[cur[mode].astype(str) == who]
            summ = sub.groupby("VchType").agg(Transactions=("Amt", "size"), Quantity=("Q", "sum"), Amount=("Amt", "sum")).round(2)
            k = st.columns(3)
            kpi(k[0], "Transactions", f"{len(sub):,}", None, PALETTE[0], "🔢")
            kpi(k[1], "Total Amount", f"₹ {sub['Amt'].sum():,.0f}", None, PALETTE[2], "💰")
            kpi(k[2], "Last activity", str(sub["D"].max()), None, PALETTE[3], "🕒")
            a, b = st.columns(2)
            with a:
                section("Summary by voucher type")
                show_df(summ.reset_index())
            with b:
                section("Monthly amount by voucher type")
                line_chart(sub.assign(M=sub["_dt"].dt.strftime("%Y-%m")).pivot_table(
                    index="M", columns="VchType", values="Amt", aggfunc="sum").fillna(0))
            if mode == "Party":
                section("Products handled")
                hbar(sub.groupby("Product")["Amt"].sum().sort_values(ascending=False).head(top_n))
            else:
                section("Average rate trend", "Amount / Qty")
                rt = sub[sub["Q"] > 0].assign(M=lambda x: x["_dt"].dt.strftime("%Y-%m"))
                if len(rt):
                    gr = rt.groupby(["M", "VchType"]).agg(A=("Amt", "sum"), Qs=("Q", "sum"))
                    line_chart((gr["A"] / gr["Qs"]).unstack())
                section("Top parties for this product")
                hbar(sub.groupby("Party")["Amt"].sum().sort_values(ascending=False).head(top_n))

    # ================= DATA QUALITY =================
    with t_dq:
        st.caption("Checks run on the whole table (not just the selected period).")
        dd = data
        prod_rows = dd["VchType"].isin(PRODUCT_TYPES)
        diff = (dd["Amount"].abs() - (dd["Qty"] * dd["Rate"]).abs()).abs()
        checks = {
            "Unreadable date": dd["_dt"].isna(),
            "Unknown voucher type": ~dd["VchType"].isin(VCH_TYPES),
            "Missing party": dd["Party"].isna() | (dd["Party"].astype(str).str.strip() == ""),
            "Zero / missing amount": dd["Amount"].fillna(0) == 0,
            "Negative amount or qty": (dd["Amount"] < 0) | (dd["Qty"] < 0),
            "Sales/Purchase row without product or qty": prod_rows & (dd["Product"].isna() | dd["Qty"].isna() | (dd["Qty"] == 0)),
            "Amount differs from Qty x Rate (>2%)": prod_rows & (diff > (dd["Amount"].abs() * 0.02).clip(lower=1)),
            "Possible duplicate rows": dd.duplicated(subset=["Date", "VchType", "Party", "Product", "Qty", "Rate", "Amount"], keep=False),
        }
        res = pd.DataFrame({"Check": list(checks), "Rows affected": [int(m.sum()) for m in checks.values()]})
        res["Status"] = np.where(res["Rows affected"] == 0, "✅ Pass", "⚠️ Review")
        score = 100 - (pd.concat(list(checks.values()), axis=1).any(axis=1).mean() * 100)
        k = st.columns(3)
        kpi(k[0], "Data quality score", f"{score:.1f}%", None, GOOD if score >= 95 else PALETTE[3], "🧪")
        kpi(k[1], "Checks passed", f"{int((res['Rows affected'] == 0).sum())} / {len(res)}", None, PALETTE[0], "✅")
        kpi(k[2], "Total rows in table", f"{len(dd):,}", None, PALETTE[7], "🗂️")
        show_df(res)
        pick = st.selectbox("Show the rows for a check", list(checks), key="dq_pick")
        bad = dd[checks[pick]]
        st.write(f"{len(bad):,} row(s)")
        if len(bad):
            show_df(bad[[pk] + COLS].head(500))


# ---------------- start-up ----------------
try:
    PK = init_db()
    DATE_FMT, MONTH_FMT = detect_formats()
    data = load_data(PK, DATE_FMT)
except Exception as e:
    st.error(f"Cannot open the database - {type(e).__name__}: {e!r}")
    with st.expander("Technical details (send this if you need help)"):
        st.code(traceback.format_exc())
    st.stop()

parties = sorted(p for p in data["Party"].dropna().astype(str).unique() if p.strip())
products = sorted(p for p in data["Product"].dropna().astype(str).unique() if p.strip())

st.sidebar.title("🛒 GBB Data Warehouse Manager")
page = st.sidebar.radio("Navigate", ["📊 Analytics Dashboard", "👁️ View Records", "➕ Add Record", "✏️ Update Record",
                                     "🗑️ Delete Record", "💾 Backup & Restore"])
if st.sidebar.button("🔄 Refresh data"):
    load_data.clear()
    st.rerun()
st.sidebar.caption(f"Table `{table()}` • {len(data):,} rows • key `{PK}`")
st.sidebar.caption(f"Date text format: `{DATE_FMT}` • Month: `{MONTH_FMT}`")

st.markdown("""<div class="topbar"><div>
<div class="brand">GBB Data Warehouse</div>
<div class="tag">Turning every voucher into a decision: track sales momentum, stock cover, receivables and margins from one live source of truth.</div>
</div><div class="chip">🗄️ Built-in database</div></div>""", unsafe_allow_html=True)

if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"))
if data.empty and page != "💾 Backup & Restore":
    st.info("The database is empty. Add `gbb_data_warehouse.csv` next to app.py, or open "
            "**💾 Backup & Restore** and upload your CSV once.")

# =====================================================================
if page == "📊 Analytics Dashboard":
    render_dashboard(data, PK)

elif page == "👁️ View Records":
    st.title("👁️ View Records")
    if data.empty:
        st.info("The table is empty. Use ➕ Add Record."); st.stop()
    bad_dates = int(data["_dt"].isna().sum())
    if bad_dates:
        st.warning(f"{bad_dates} row(s) have a Date that could not be read; they are always shown.")
    valid = data["_dt"].dropna()
    lo, hi = (valid.min().date(), valid.max().date()) if len(valid) else (date.today(), date.today())
    f1, f2, f3 = st.columns(3)
    d1 = f1.date_input("From", lo, min_value=date(2000, 1, 1), max_value=date(2100, 12, 31))
    d2 = f2.date_input("To", hi, min_value=date(2000, 1, 1), max_value=date(2100, 12, 31))
    types = f3.multiselect("Voucher Type", VCH_TYPES)
    f4, f5, f6 = st.columns(3)
    sel_p = f4.multiselect("Party", parties)
    sel_pr = f5.multiselect("Product", products)
    text = f6.text_input("Search party / product")

    d = data
    d = d[d["_dt"].isna() | ((d["_dt"].dt.date >= d1) & (d["_dt"].dt.date <= d2))]
    if types:
        d = d[d["VchType"].isin(types)]
    if sel_p:
        d = d[d["Party"].isin(sel_p)]
    if sel_pr:
        d = d[d["Product"].isin(sel_pr)]
    if text:
        d = d[d["Party"].astype(str).str.contains(text, case=False, na=False, regex=False)
              | d["Product"].astype(str).str.contains(text, case=False, na=False, regex=False)]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Records", f"{len(d):,}")
    m2.metric("Total Amount", f"₹ {d['Amount'].abs().sum():,.0f}")
    m3.metric("Total Qty", f"{d['Qty'].abs().sum():,.0f}")
    m4.metric("Parties", d["Party"].nunique())
    shown = d.sort_values("_dt", ascending=False)[[PK] + COLS + ["Description"]]
    show_df(shown)
    if len(d):
        st.download_button("⬇️ Download CSV", shown.to_csv(index=False), "records.csv", "text/csv")
        g1, g2 = st.columns(2)
        with g1:
            section("Amount by Voucher Type")
            vbar(d.assign(A=d["Amount"].abs()).groupby("VchType")["A"].sum())
        with g2:
            section("Monthly Amount")
            t = d.dropna(subset=["_dt"]).assign(A=lambda x: x["Amount"].abs(), M=lambda x: x["_dt"].dt.strftime("%Y-%m"))
            if len(t):
                line_chart(t.pivot_table(index="M", columns="VchType", values="A", aggfunc="sum").fillna(0))

elif page == "➕ Add Record":
    st.title("➕ Add Record")
    ver = st.session_state.setdefault("add_ver", 0)         # bumping this resets every widget after a save
    TAB_LABELS = {"Sales": "🟢 Sales", "Sales Return": "↩️ Sales Return", "Purchase": "🛒 Purchase",
                  "Purchase Return": "↩️ Purchase Return", "Payment": "💸 Payment", "Receipt": "🏦 Receipt"}
    HINTS = {"Sales": "Goods sold to a retailer. Add one row per product.",
             "Sales Return": "Goods returned by a retailer. Add one row per product.",
             "Purchase": "Goods bought from a supplier. Add one row per product.",
             "Purchase Return": "Goods sent back to a supplier. Add one row per product.",
             "Payment": "Money paid to a supplier or party.",
             "Receipt": "Money received from a retailer or party."}

    def add_voucher_tab(vtype):
        k = lambda n: f"add{ver}_{vtype}_{n}"
        st.caption(HINTS[vtype])
        c1, c2 = st.columns(2)
        vdate = c1.date_input("Date*", date.today(), min_value=date(2000, 1, 1),
                              max_value=date(2100, 12, 31), key=k("d"))
        party_opts = parties or [""]
        party_sel = c2.selectbox("Party*", party_opts, key=k("p"))
        c3, c4 = st.columns([1, 1])
        party_new = c3.text_input("…or type a NEW party", key=k("pn"))
        desc = c4.text_area("Description / Narration", max_chars=500, height=68,
                            placeholder="e.g. Bill no. 245, delivered by truck, due in 30 days", key=k("ds"))

        multi = vtype in PRODUCT_TYPES
        grid = None
        if multi:
            st.markdown("**Product lines**  \nUse the empty row at the bottom of the table to add more lines. "
                        "Tick a row's left box and press Delete to remove it.")
            new_prods = st.text_input("New product names (comma-separated). They appear in the Product dropdown below.",
                                      key=k("np"))
            extra = [x.strip() for x in new_prods.split(",") if x.strip()]
            opts = sorted(set(products) | set(extra))
            grid = st.data_editor(
                pd.DataFrame([{"Product": None, "Qty": 0.0, "Rate": 0.0, "Amount": 0.0}]),
                num_rows="dynamic", hide_index=True, key=k("grid"),
                column_config={
                    "Product": st.column_config.SelectboxColumn("Product", options=opts, width="large"),
                    "Qty": st.column_config.NumberColumn("Qty", min_value=0.0, format="%.2f"),
                    "Rate": st.column_config.NumberColumn("Rate (₹)", min_value=0.0, format="%.2f"),
                    "Amount": st.column_config.NumberColumn("Amount (₹)", min_value=0.0, format="%.2f",
                                                            help="Leave 0 to use Qty × Rate"),
                })
            g = grid.copy()
            g = g[g["Product"].notna() & (g["Product"].astype(str).str.strip() != "")]
            g[["Qty", "Rate", "Amount"]] = g[["Qty", "Rate", "Amount"]].fillna(0)
            g["Calc"] = np.where(g["Amount"] > 0, g["Amount"], (g["Qty"] * g["Rate"]).round(2))
            st.markdown(f"**{len(g)} line(s)  •  Voucher total: ₹ {g['Calc'].sum():,.2f}**")
        else:
            amt_in = st.number_input("Amount (₹)*", min_value=0.0, step=1.0, key=k("a"))

        if st.button(f"Save {vtype}", type="primary", key=k("save")):
            party = party_new.strip() or party_sel
            err, payload = None, []
            if not party:
                err = "Party is required."
            elif multi:
                for _, r in grid.iterrows():
                    prod = r["Product"] if isinstance(r["Product"], str) and r["Product"].strip() else None
                    q = 0.0 if pd.isna(r["Qty"]) else float(r["Qty"])
                    rt = 0.0 if pd.isna(r["Rate"]) else float(r["Rate"])
                    am = 0.0 if pd.isna(r["Amount"]) else float(r["Amount"])
                    if prod is None:
                        if q or rt or am:
                            err = "A line has Qty / Rate / Amount but no Product."
                            break
                        continue                                    # fully blank row - ignore
                    n = len(payload) + 1
                    if q <= 0:
                        err = f"Line {n} ({prod}): Quantity must be greater than 0."
                        break
                    am = am if am > 0 else round(q * rt, 2)
                    if am <= 0:
                        err = f"Line {n} ({prod}): enter a Rate or an Amount."
                        break
                    payload.append(dict(product=prod.strip(), qty=q, rate=rt, amount=am))
                if not err and not payload:
                    err = "Add at least one product line."
            else:
                if amt_in <= 0:
                    err = "Amount must be greater than 0."
                else:
                    payload = [dict(product=None, qty=None, rate=None, amount=float(amt_in))]
            if err:
                st.error(err)
            else:
                v = dict(date=vdate, type=vtype, party=party, desc=desc.strip())

                def _save():
                    save_voucher(v, payload, DATE_FMT, MONTH_FMT)
                    st.session_state["add_ver"] += 1                # clear all tabs for the next entry
                safe(_save, f"{vtype}: {len(payload)} line(s) added for {party} ✅")

    for tab, vt in zip(st.tabs([TAB_LABELS[x] for x in VCH_TYPES]), VCH_TYPES):
        with tab:
            add_voucher_tab(vt)

elif page == "✏️ Update Record":
    st.title("✏️ Update Record")
    r = pick_record(data, "up")
    if r is not None:
        rid = int(r[PK])
        rec = dict(date=r["_dt"].date() if pd.notna(r["_dt"]) else date.today(), type=r["VchType"],
                   party=r["Party"], product=nice(r["Product"]),
                   qty=0 if pd.isna(r["Qty"]) else r["Qty"], rate=0 if pd.isna(r["Rate"]) else r["Rate"],
                   amount=0 if pd.isna(r["Amount"]) else abs(r["Amount"]), desc=nice(r["Description"]))
        with st.form(f"upd_{rid}"):
            vals = voucher_form(f"u{rid}", parties, products, rec)
            if st.form_submit_button("Save changes", type="primary"):
                payload = build_payload(vals)
                if payload:
                    safe(lambda: save_row(rid, payload, DATE_FMT, MONTH_FMT), f"Record #{rid} updated ✅")

elif page == "🗑️ Delete Record":
    st.title("🗑️ Delete Record")
    r = pick_record(data, "del")
    if r is not None:
        rid = int(r[PK])
        st.json({k: str(v) for k, v in r.drop("_dt").items()})
        sure = st.checkbox("I confirm I want to permanently delete this record")
        if st.button("Delete record", type="primary", disabled=not sure):
            safe(lambda: run_execute(f"DELETE FROM `{TABLE}` WHERE `{PK}`=?", (rid,)), f"Record #{rid} deleted 🗑️")

else:
    st.title("💾 Backup & Restore")
    st.caption("All changes you make are stored in the built-in database file. Download a backup regularly: "
               "on free hosting the file can reset when the app restarts or is redeployed.")
    section("Download backup", "Full table including Description")
    full = data[ALL_COLS] if len(data) else pd.DataFrame(columns=ALL_COLS)
    st.download_button("⬇️ Download gbb_data_warehouse.csv", full.to_csv(index=False),
                       "gbb_data_warehouse.csv", "text/csv", type="primary")
    section("Restore / import from CSV", "Columns needed: Date, VchType, Party, Product, Qty, Rate, Amount, Month")
    up = st.file_uploader("Choose a CSV file", type=["csv"], key="restore_file")
    mode_replace = st.radio("What should happen to the existing rows?",
                            ["Replace all existing rows with this file", "Keep existing rows and add this file's rows"],
                            key="restore_mode")
    replace = mode_replace.startswith("Replace")
    sure = st.checkbox("I understand this changes the database", key="restore_sure")
    if st.button("Import CSV", type="primary", disabled=(up is None or not sure)):
        try:
            n = import_df(pd.read_csv(up, dtype=str, encoding="utf-8-sig"), replace=replace)
        except Exception as e:
            st.error(f"Import failed: {e}")
        else:
            load_data.clear()
            detect_formats.clear()
            flash(f"Imported {n:,} row(s) ✅")
