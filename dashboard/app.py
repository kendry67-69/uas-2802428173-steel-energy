"""
Steel Plant Energy Dashboard — Enterprise Analytics Final Project
Run from the repository root:  pip install -r requirements.txt   then   streamlit run dashboard/app.py
Data: CSV files exported by the notebook (Step 5), stored in data/processed/.
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from packaging.version import Version

# ----------------------------------------------------------------------------- config
st.set_page_config(page_title="Steel Plant Energy Dashboard", page_icon="⚡", layout="wide")

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"   # files exported by the notebook
BLUE, ORANGE, GREEN, GREY = "#2a78d6", "#eb6834", "#008300", "#8a8984"
BAND_ORDER = ["Light_Load", "Medium_Load", "Maximum_Load"]
BAND_LABEL = {"Light_Load": "Light", "Medium_Load": "Medium", "Maximum_Load": "Maximum"}
BAND_COLOR = {"Light": "#86b3ea", "Medium": "#3d7fd3", "Maximum": "#173f80"}   # ordinal ramp, validated
DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
SEASONS = ["Winter", "Spring/Autumn", "Summer"]
NEW_ST = Version(st.__version__) >= Version("1.49")


def show(fig):
    """Render a Plotly figure at full container width (works on old and new Streamlit)."""
    if NEW_ST:
        st.plotly_chart(fig, width="stretch", config={"displaylogo": False})
    else:
        st.plotly_chart(fig, use_container_width=True, config={"displaylogo": False})


def table(df):
    if NEW_ST:
        st.dataframe(df, width="stretch", hide_index=True)
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)


def style(fig, height=340, title=None, legend=True):
    fig.update_layout(
        height=height, title=dict(text=title, x=0, font=dict(size=15)),   # no fixed text colours: follows light/dark theme
        margin=dict(l=10, r=10, t=55 if title else 20, b=10), font=dict(size=12),
        hoverlabel=dict(font_size=12), showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1, title=None),
    )
    fig.update_xaxes(showgrid=False, linecolor="rgba(128,128,128,0.5)")
    fig.update_traces(cliponaxis=False, selector=dict(type="bar"))
    fig.update_yaxes(gridcolor="rgba(128,128,128,0.2)", zeroline=False)
    return fig


# ----------------------------------------------------------------------------- data
@st.cache_data
def load_data():
    q = pd.read_csv(DATA_DIR / "dashboard_15min.csv", parse_dates=["date", "interval_start", "op_date"])
    q["band"] = q["Load_Type"].map(BAND_LABEL)
    q["day_type"] = q["WeekStatus"]
    daily = pd.read_csv(DATA_DIR / "dashboard_daily.csv", parse_dates=["op_date"])
    metrics = pd.read_csv(DATA_DIR / "model_metrics.csv")
    importance = pd.read_csv(DATA_DIR / "feature_importance.csv")
    opt = pd.read_csv(DATA_DIR / "optimization_daily.csv", parse_dates=["op_date"])
    opt_summary = pd.read_csv(DATA_DIR / "optimization_summary.csv")
    return q, daily, metrics, importance, opt, opt_summary


try:
    q, daily, metrics, importance, opt, opt_summary = load_data()
except FileNotFoundError as e:
    st.error(f"Data file not found: {e.filename}. Run the notebook first: it writes the CSV files to data/processed/.")
    st.stop()

SEASON_OF_MONTH = q.drop_duplicates("month").set_index("month")["season"].to_dict()

# ----------------------------------------------------------------------------- header
st.title("⚡ Steel Plant Energy Dashboard")
st.caption("DAEWOO Steel Co. Ltd, Gwangyang (South Korea) · 15-minute electricity data, 2018 · "
           "Source: UCI Machine Learning Repository #851 · Costs use the KEPCO Industrial (B) High-voltage A, "
           "Option II time-of-use tariff as an assumption")

tab_desc, tab_pred, tab_presc = st.tabs(["📊 Descriptive: consumption & cost",
                                         "📈 Predictive: day-ahead forecast",
                                         "🎯 Prescriptive: load-shifting optimisation"])

# ----------------------------------------------------------------------------- sidebar filters
with st.sidebar:
    st.header("Filters")
    st.caption("Apply to the Descriptive tab")
    dmin, dmax = q["op_date"].min().date(), q["op_date"].max().date()
    picked = st.date_input("Date range", value=(dmin, dmax), min_value=dmin, max_value=dmax)
    start, end = (picked if isinstance(picked, (list, tuple)) and len(picked) == 2 else (dmin, dmax))
    seasons = st.multiselect("Season", SEASONS, default=SEASONS)
    day_types = st.multiselect("Day type", ["Weekday", "Weekend"], default=["Weekday", "Weekend"])
    bands = st.multiselect("Tariff band (KEPCO)", ["Light", "Medium", "Maximum"], default=["Light", "Medium", "Maximum"])
    st.divider()
    st.caption("Light = off-peak, Medium = mid-peak, Maximum = peak price band.")

f = q[(q["op_date"].dt.date >= start) & (q["op_date"].dt.date <= end)
      & q["season"].isin(seasons) & q["day_type"].isin(day_types) & q["band"].isin(bands)]

# ============================================================================= TAB 1 — DESCRIPTIVE
with tab_desc:
    st.subheader("When, and in which tariff band, is consumption and cost concentrated?")
    if f.empty:
        st.warning("No data for the selected filters.")
    else:
        kwh, cost, co2 = f["Usage_kWh"].sum(), f["cost_krw"].sum(), f["CO2(tCO2)"].sum()
        max_share = f.loc[f["band"] == "Maximum", "cost_krw"].sum() / cost * 100 if cost else 0
        prod = f[f["Usage_kWh"] > 10]
        pf_low = (prod["Lagging_Current_Power_Factor"] < 90).mean() * 100 if len(prod) else 0
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Energy", f"{kwh / 1000:,.1f} MWh")
        c2.metric("Energy cost", f"KRW {cost / 1e6:,.1f} M")
        c3.metric("CO₂ emissions", f"{co2:,.1f} t")
        c4.metric("Cost in Maximum band", f"{max_share:.0f}%")
        c5.metric("Production intervals, PF < 90%", f"{pf_low:.0f}%",
                  help="Share of production intervals (>10 kWh) with a lagging power factor below 90%.")

        # daily trend
        d = f.groupby("op_date", as_index=False).agg(kWh=("Usage_kWh", "sum"), cost=("cost_krw", "sum"))
        d["7-day average"] = d["kWh"].rolling(7, min_periods=1).mean()
        fig = go.Figure()
        fig.add_bar(x=d["op_date"], y=d["kWh"], name="Daily kWh", marker_color="#b9d3f3",
                    hovertemplate="%{x|%a %d %b %Y}<br>%{y:,.0f} kWh<extra></extra>")
        fig.add_scatter(x=d["op_date"], y=d["7-day average"], name="7-day average", line=dict(color=BLUE, width=2),
                        hovertemplate="%{x|%d %b}<br>7-day avg %{y:,.0f} kWh<extra></extra>")
        show(style(fig, 320, "Daily electricity consumption"))

        col1, col2 = st.columns(2)
        with col1:
            b = f.groupby("band").agg(intervals=("Usage_kWh", "size"), kWh=("Usage_kWh", "sum"), cost=("cost_krw", "sum"))
            b = b.reindex([x for x in ["Light", "Medium", "Maximum"] if x in b.index])
            shares = pd.DataFrame({"Time": b["intervals"] / b["intervals"].sum() * 100,
                                   "Energy": b["kWh"] / b["kWh"].sum() * 100,
                                   "Cost": b["cost"] / b["cost"].sum() * 100}).reset_index().melt(
                id_vars="band", var_name="measure", value_name="share")
            fig = px.bar(shares, x="measure", y="share", color="band", barmode="group", text_auto=".0f",
                         color_discrete_map=BAND_COLOR, category_orders={"band": ["Light", "Medium", "Maximum"]},
                         labels={"share": "% of total", "measure": "", "band": "Band"})
            fig.update_traces(hovertemplate="%{x}: %{y:.1f}%<extra>%{fullData.name}</extra>", textposition="outside")
            show(style(fig, 360, "Share of time, energy and cost by tariff band"))
        with col2:
            p = f.groupby(["time_of_day", "day_type"], as_index=False)["Usage_kWh"].mean()
            fig = px.line(p, x="time_of_day", y="Usage_kWh", color="day_type",
                          color_discrete_map={"Weekday": BLUE, "Weekend": ORANGE},
                          labels={"time_of_day": "Hour of day", "Usage_kWh": "Mean kWh per 15 min", "day_type": ""})
            fig.update_traces(line_width=2, hovertemplate="%{x:.2f} h: %{y:.1f} kWh<extra>%{fullData.name}</extra>")
            fig.update_xaxes(dtick=2, range=[0, 24])
            show(style(fig, 360, "Average load profile by time of day"))

        col3, col4 = st.columns(2)
        with col3:
            h = f.pivot_table(index="Day_of_week", columns="hour", values="Usage_kWh", aggfunc="mean")
            h = h.reindex([x for x in DAY_ORDER if x in h.index])
            fig = px.imshow(h, color_continuous_scale="Blues", aspect="auto",
                            labels=dict(x="Hour of day", y="", color="kWh"))
            fig.update_traces(hovertemplate="%{y}, %{x}:00<br>%{z:.1f} kWh<extra></extra>")
            show(style(fig, 340, "Mean kWh per 15 min: day of week × hour", legend=False))
        with col4:
            m = f.groupby(["month", "band"], as_index=False)["cost_krw"].sum()
            m["cost_m"] = m["cost_krw"] / 1e6
            fig = px.bar(m, x="month", y="cost_m", color="band", color_discrete_map=BAND_COLOR,
                         category_orders={"band": ["Light", "Medium", "Maximum"]},
                         labels={"month": "Month", "cost_m": "Million KRW", "band": "Band"})
            fig.update_traces(marker_line_color="white", marker_line_width=1,
                              hovertemplate="Month %{x}: KRW %{y:.2f} M<extra>%{fullData.name}</extra>")
            fig.update_xaxes(dtick=1)
            show(style(fig, 340, "Monthly energy cost by tariff band"))

        st.info("**Key insights.** The Maximum band covers about one-fifth of the year's intervals but about half of the "
                "energy cost, because heavy production runs when power is most expensive. Load follows the shift pattern "
                "(jump at 08:00, lunch dip at 12:00, evening shift to about 21:00), and weekday consumption is roughly "
                "three times the weekend level.")

# ============================================================================= TAB 2 — PREDICTIVE
with tab_pred:
    st.subheader("Can we forecast next-day consumption for every 15-minute interval?")
    final = metrics.iloc[-1]
    linreg = metrics[metrics["model"].str.contains("Linear")].iloc[0]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Final model", "GBDT (tuned)", help="Gradient Boosted Decision Trees, tuned with time-series cross-validation")
    c2.metric("R² (test, Nov–Dec)", f"{final['R2']:.2f}", f"{final['R2'] - linreg['R2']:+.2f} vs linear regression")
    c3.metric("RMSE", f"{final['RMSE']:.2f} kWh", f"{final['RMSE'] - linreg['RMSE']:+.2f} kWh vs linear regression",
              delta_color="inverse")
    c4.metric("MAE", f"{final['MAE']:.2f} kWh")

    col1, col2 = st.columns([1.1, 1])
    with col1:
        mm = metrics.copy()
        mm["group"] = ["Final model" if i == mm.index[-1] else "Other models" for i in mm.index]
        fig = px.bar(mm, x="RMSE", y="model", orientation="h", text_auto=".2f",
                     color="group", color_discrete_map={"Final model": BLUE, "Other models": "#8a8984"},
                     labels={"model": "", "RMSE": "RMSE (kWh) — lower is better"})
        fig.update_traces(hovertemplate="%{y}<br>RMSE %{x:.2f} kWh<extra></extra>", textposition="outside")
        fig.update_yaxes(autorange="reversed")
        show(style(fig, 330, "Model comparison on the test period", legend=False))
    with col2:
        imp = importance.sort_values("importance_kWh")
        fig = px.bar(imp, x="importance_kWh", y="feature", orientation="h", color_discrete_sequence=[BLUE],
                     labels={"importance_kWh": "Increase in RMSE when shuffled (kWh)", "feature": ""})
        fig.update_traces(hovertemplate="%{y}: %{x:.2f} kWh<extra></extra>")
        show(style(fig, 330, "What drives the forecast (permutation importance)", legend=False))

    tq = q[q["forecast_kWh"].notna()]
    tmin, tmax = tq["op_date"].min().date(), tq["op_date"].max().date()
    default_window = (max(tmin, pd.Timestamp("2018-11-12").date()), min(tmax, pd.Timestamp("2018-11-18").date()))
    rng = st.slider("Test-period window", min_value=tmin, max_value=tmax, value=default_window, format="DD MMM")
    w = tq[(tq["op_date"].dt.date >= rng[0]) & (tq["op_date"].dt.date <= rng[1])]
    fig = go.Figure()
    fig.add_scatter(x=w["date"], y=w["Usage_kWh"], name="Actual", line=dict(color=BLUE, width=1.4),
                    hovertemplate="%{x|%a %d %b %H:%M}<br>Actual %{y:.1f} kWh<extra></extra>")
    fig.add_scatter(x=w["date"], y=w["forecast_kWh"], name="Day-ahead forecast", line=dict(color=ORANGE, width=1.4),
                    hovertemplate="%{x|%a %d %b %H:%M}<br>Forecast %{y:.1f} kWh<extra></extra>")
    fig.update_layout(hovermode="x unified")
    show(style(fig, 360, "Actual vs day-ahead forecast (15-minute intervals)"))

    dd = tq.groupby("op_date", as_index=False)[["Usage_kWh", "forecast_kWh"]].sum()
    dd["error_%"] = (dd["forecast_kWh"] - dd["Usage_kWh"]) / dd["Usage_kWh"] * 100
    wape = (dd["forecast_kWh"] - dd["Usage_kWh"]).abs().sum() / dd["Usage_kWh"].sum() * 100
    fig = go.Figure()
    fig.add_bar(x=dd["op_date"], y=dd["Usage_kWh"], name="Actual daily kWh", marker_color="#b9d3f3",
                hovertemplate="%{x|%a %d %b}<br>Actual %{y:,.0f} kWh<extra></extra>")
    fig.add_scatter(x=dd["op_date"], y=dd["forecast_kWh"], name="Forecast daily kWh", mode="lines+markers",
                    line=dict(color=ORANGE, width=2), marker=dict(size=8, line=dict(color="white", width=2)),
                    customdata=dd["error_%"],
                    hovertemplate="%{x|%a %d %b}<br>Forecast %{y:,.0f} kWh (error %{customdata:+.0f}%)<extra></extra>")
    show(style(fig, 320, f"Daily totals: actual vs forecast (WAPE {wape:.0f}%)"))

    st.info("**Key insights.** Gradient Boosted Trees beat linear regression and the seasonal-naïve benchmark. The KEPCO "
            "band and the previous day's consumption are the strongest drivers. The largest errors fall on irregular days "
            "(Christmas, New Year's Eve, some Saturdays), and short spikes above 100 kWh are under-predicted. A "
            "plant-calendar feature (holidays and planned shutdowns) is the next improvement.")

# ============================================================================= TAB 3 — PRESCRIPTIVE
with tab_presc:
    st.subheader("How should flexible load be redistributed to minimise cost, and how much can be saved?")
    scen_labels = {0.1: "10% flexible", 0.2: "20% flexible", 0.3: "30% flexible"}
    flex = st.radio("Share of load that can be shifted within a day", list(scen_labels), index=1,
                    format_func=lambda v: scen_labels[v], horizontal=True)
    o = opt[opt["flex"].round(2) == round(flex, 2)].copy()
    base, optimised = o["baseline_cost"].sum(), o["optimised_cost"].sum()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Baseline cost (year)", f"KRW {base / 1e6:,.1f} M")
    c2.metric("Optimised cost (year)", f"KRW {optimised / 1e6:,.1f} M", f"-{(base - optimised) / base * 100:.1f}%",
              delta_color="inverse")
    c3.metric("Annual saving", f"KRW {(base - optimised) / 1e6:,.1f} M")
    c4.metric("Energy shifted", f"{o['kwh_moved'].sum() / 1000:,.0f} MWh", help="Total energy and CO₂ stay the same; "
              "only the timing changes.")

    col1, col2 = st.columns(2)
    with col1:
        s = opt.groupby("flex", as_index=False)["saving"].sum()
        s["label"] = s["flex"].map(lambda v: scen_labels.get(round(v, 2), v))
        s["saving_m"] = s["saving"] / 1e6
        s["group"] = ["Selected" if round(v, 2) == round(flex, 2) else "Other" for v in s["flex"]]
        fig = px.bar(s, x="label", y="saving_m", text_auto=".1f", color="group",
                     color_discrete_map={"Selected": GREEN, "Other": "#8a8984"},
                     category_orders={"label": list(scen_labels.values())},   # keep 10/20/30% order when colours split traces
                     labels={"label": "", "saving_m": "Million KRW per year"})
        fig.update_traces(hovertemplate="%{x}: KRW %{y:.2f} M<extra></extra>", textposition="outside")
        show(style(fig, 330, "Annual saving by flexibility scenario", legend=False))
    with col2:
        o["season"] = o["op_date"].dt.month.map(SEASON_OF_MONTH)
        se = o.groupby("season", as_index=False)[["baseline_cost", "saving"]].sum()
        se["saving_%"] = se["saving"] / se["baseline_cost"] * 100
        fig = px.bar(se, x="season", y="saving_%", text_auto=".1f", color_discrete_sequence=[GREEN],
                     category_orders={"season": SEASONS}, labels={"season": "", "saving_%": "Saving (% of cost)"})
        fig.update_traces(hovertemplate="%{x}: %{y:.1f}% saving<extra></extra>", textposition="outside")
        show(style(fig, 330, "Saving rate by season (larger price gap → larger saving)", legend=False))

    mo = o.assign(month=o["op_date"].dt.month).groupby("month", as_index=False)["saving"].sum()
    mo["saving_m"] = mo["saving"] / 1e6
    fig = px.bar(mo, x="month", y="saving_m", color_discrete_sequence=[GREEN],
                 labels={"month": "Month", "saving_m": "Million KRW"})
    fig.update_traces(hovertemplate="Month %{x}: KRW %{y:.2f} M<extra></extra>")
    fig.update_xaxes(dtick=1)
    show(style(fig, 280, "Monthly saving", legend=False))

    st.markdown("**Optimal schedule for one day** (20%-flexible scenario)")
    day = st.date_input("Choose a day", value=pd.Timestamp("2018-07-11").date(),
                        min_value=q["op_date"].min().date(), max_value=q["op_date"].max().date(), key="day")
    g = q[q["op_date"].dt.date == day].sort_values("time_of_day")
    if g.empty:
        st.warning("No data for this day.")
    else:
        fig = go.Figure()
        seg = (g["band"] != g["band"].shift()).cumsum()            # shade each KEPCO band segment
        for _, s_ in g.groupby(seg):
            fig.add_vrect(x0=s_["time_of_day"].iloc[0], x1=s_["time_of_day"].iloc[-1] + 0.25,
                          fillcolor=BAND_COLOR[s_["band"].iloc[0]], opacity=0.12, line_width=0, layer="below")
        fig.add_scatter(x=g["time_of_day"], y=g["Usage_kWh"], name="Baseline", line=dict(color=BLUE, width=2, shape="hv"),
                        customdata=g[["band", "price_krw_kwh"]],
                        hovertemplate="%{x:.2f} h · %{customdata[0]} band (KRW %{customdata[1]:.1f}/kWh)<br>"
                                      "Baseline %{y:.1f} kWh<extra></extra>")
        fig.add_scatter(x=g["time_of_day"], y=g["optimised_kWh_20"], name="Optimised (20% flexible)",
                        line=dict(color=GREEN, width=2, shape="hv"),
                        hovertemplate="%{x:.2f} h<br>Optimised %{y:.1f} kWh<extra></extra>")
        fig.update_xaxes(title="Hour of day (shading: light → dark = Light → Maximum band)", dtick=2, range=[0, 24])
        fig.update_yaxes(title="kWh per 15 min")
        fig.update_layout(hovermode="x unified")
        b0 = (g["Usage_kWh"] * g["price_krw_kwh"]).sum()
        b1 = (g["optimised_kWh_20"] * g["price_krw_kwh"]).sum()
        title = f"{pd.Timestamp(day):%A %d %B %Y}: KRW {b0:,.0f} → KRW {b1:,.0f}"
        title += f" (saving {(b0 - b1) / b0 * 100:.1f}%)" if b0 else ""
        show(style(fig, 380, title))

    st.success("**Recommendation.** Move energy-intensive batches out of the weekday Maximum-band windows into the "
               "Light band (about 23:00–09:00), within plant capacity. Start with a 10% flexibility pilot on summer "
               "weekdays, where the price gap is largest, measure the realised saving, then scale up. Check night-time "
               "peaks against the contracted demand before implementation.")

st.divider()
st.caption("Model: Gradient Boosted Trees (scikit-learn HistGradientBoostingRegressor), trained Jan–Oct 2018, tested "
           "Nov–Dec 2018. Optimisation: daily linear programme (SciPy linprog / HiGHS) minimising energy cost subject to "
           "energy balance, flexibility and capacity constraints. Tariff prices are an assumption applied to the 2018 "
           "time bands, so absolute costs are indicative.")
