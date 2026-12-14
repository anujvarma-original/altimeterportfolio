from pathlib import Path

import streamlit as st

st.set_page_config(page_title="Altimeter | Portfolio monitor",layout="wide")
st.caption("ALTIMETER CAPITAL MANAGEMENT   /   SEC FORM 13F")
st.title("Portfolio monitor")

import pandas as pd

@st.cache_data(show_spinner=False, max_entries=8)
def load_csv(name, modified):
    return pd.read_csv(Path(__file__).parent / "data" / (name+".csv"),dtype={"CUSIP":str})

def read(name):
    path = Path(__file__).parent / "data" / (name + ".csv")
    return load_csv(name, path.stat().st_mtime_ns)

q=read("quarters")
c=read("changes")
period=st.sidebar.selectbox("Reporting quarter",q.Quarter.tolist()[::-1])
limit=st.sidebar.number_input("Alert threshold ($ millions)",0,10000,100,10)
st.sidebar.caption(f"Bundled data through {q.Quarter.iloc[-1]}. Alerts are calculated in this session. Scheduled email uses a separate repository setting.")
i=q.index[q.Quarter==period][0]
r=q.iloc[i]
st.caption(f"{period}   ·   Filed {r.Filed}   ·   [SEC holdings table]({r.SEC})")
moves=c[(c.Quarter==period)&(c.Proxy_USD.abs()>=limit*1e6)].sort_values("Proxy_USD",key=abs,ascending=False)
a,b,d,e=st.columns(4)
a.metric("Long portfolio",f"${r.Stocks_USD/1e9:.2f}B")
for col,label,k in [(b,"Infrastructure","Infra_pct"),(d,"Semiconductors","Chips_pct")]:
    col.metric(label,f"{r[k]:.2f}%",f"{r[k]-q.iloc[i-1][k]:+.2f} pp" if i else None,delta_color="off")
e.metric("Large changes",len(moves) if i else "—")
view=st.radio("View", ["Exposure history","Large changes","Holdings"], horizontal=True)
if view=="Exposure history":
    st.subheader("Portfolio weight through "+period)
    st.caption("Semiconductors are part of infrastructure. Mixed platforms include Meta, Amazon, Alphabet and Microsoft.")
    chart = q.iloc[:i+1].set_index("Quarter")[["Infra_pct","Chips_pct","Apps_pct","Mixed_pct"]]
    chart.columns = ["Infrastructure","Semiconductors","Applications","Mixed platforms"]
    series = chart.reset_index().melt("Quarter", var_name="Exposure", value_name="Weight")
    st.vega_lite_chart(series, {
        "height": 320,
        "mark": {"type": "line", "point": True},
        "encoding": {
            "x": {"field": "Quarter", "type": "ordinal", "sort": chart.index.tolist(),
                  "axis": {"labelAngle": -35}, "title": None},
            "y": {"field": "Weight", "type": "quantitative", "title": "Weight (%)"},
            "color": {"field": "Exposure", "type": "nominal",
                      "scale": {"domain": chart.columns.tolist(),
                                "range": ["#008776","#20466B","#CB712D","#9376AE"]},
                      "legend": {"orient": "bottom", "columns": 2, "title": None}},
            "tooltip": [{"field": "Quarter", "type": "ordinal"},
                        {"field": "Exposure", "type": "nominal"},
                        {"field": "Weight", "type": "quantitative", "format": ".2f", "title": "Weight (%)"}]
        }
    }, width="stretch")
    st.dataframe(chart.iloc[::-1], column_config={
        name: st.column_config.NumberColumn(format="%.2f%%") for name in chart.columns
    })
    st.download_button("Download full history",q.to_csv(index=False),"quarters.csv")
elif view=="Large changes":
    st.subheader("Quarterly share changes")
    st.caption("Signed estimates use quarter-end prices or the previous price for exits. These are changes in disclosed holdings, not confirmed trades.")
    if not i:
        st.info("This is the baseline quarter. Choose a later quarter to compare.")
    elif moves.empty:
        st.info("No changes reached this threshold.")
    else:
        table=moves[["Issuer","Change","Prior_adjusted","Shares","Delta","Delta_pct","Proxy_USD"]].copy()
        table["Estimated $M"]=table.pop("Proxy_USD")/1e6
        st.dataframe(table, hide_index=True, column_config={
            "Estimated $M": st.column_config.NumberColumn(format="%+.1f"),
            "Delta_pct": st.column_config.NumberColumn(format="%+.1f%%"),
            **{name: st.column_config.NumberColumn(format="localized")
               for name in ["Delta", "Shares", "Prior_adjusted"]}
        })
        st.download_button("Download filtered alerts",moves.drop(columns="Alert").to_csv(index=False),"filtered.csv")
else:
    h=read("holdings")
    p=h[h.Quarter==period].sort_values("Reported_USD",ascending=False).copy()
    p["Weight %"]=(100*p.Reported_USD/r.Stocks_USD).where(p.Group!="Excluded").round(2)
    group=st.selectbox("Exposure",["All"]+sorted(p.Group.unique()))
    if group!="All":
        p=p[p.Group==group]
    st.caption("Excluded lines include puts and warrants. Put values describe underlying securities.")
    st.dataframe(p[["Issuer","Group","Units","Reported_USD","Weight %"]],hide_index=True)
    st.download_button("Download selected holdings",p.to_csv(index=False),"positions.csv")
with st.expander("Calculation notes"):
    st.write((Path(__file__).parent / "data" / "methodology.txt").read_text().split("alerts.csv")[0])
