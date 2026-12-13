from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Altimeter | Portfolio monitor",layout="wide")
def read(name):
    return pd.read_csv(Path(__file__).parent / "data" / (name+".csv"),dtype={"CUSIP":str})

q=read("quarters")
h=read("holdings")
c=read("changes")
st.caption("ALTIMETER CAPITAL MANAGEMENT   /   SEC FORM 13F")
st.title("Portfolio monitor")
period=st.sidebar.selectbox("Reporting quarter",q.Quarter.tolist()[::-1])
limit=st.sidebar.number_input("Alert threshold ($ millions)",0,10000,100,10)
st.sidebar.caption(f"Bundled data through {q.Quarter.iloc[-1]}. Alerts are calculated in this session. No messages are sent.")
i=q.index[q.Quarter==period][0]
r=q.iloc[i]
st.caption(f"{period}   ·   Filed {r.Filed}   ·   [SEC holdings table]({r.SEC})")
moves=c[(c.Quarter==period)&(c.Proxy_USD.abs()>=limit*1e6)].sort_values("Proxy_USD",key=abs,ascending=False)
a,b,d,e=st.columns(4)
a.metric("Long portfolio",f"${r.Stocks_USD/1e9:.2f}B")
for col,label,k in [(b,"Infrastructure","Infra_pct"),(d,"Semiconductors","Chips_pct")]:
    col.metric(label,f"{r[k]:.2f}%",f"{r[k]-q.iloc[i-1][k]:+.2f} pp" if i else None,delta_color="off")
e.metric("Large changes",len(moves) if i else "—")
trend,alerts,positions=st.tabs(["Exposure history","Large changes","Holdings"])
with trend:
    st.subheader("Portfolio weight through "+period)
    st.caption("Semiconductors are part of infrastructure. Mixed platforms include Meta, Amazon, Alphabet and Microsoft.")
    chart=q.iloc[:i+1].copy()
    chart.index=pd.PeriodIndex([x[3:]+x[:2] for x in chart.Quarter],freq="Q").to_timestamp()
    chart=chart[["Infra_pct","Chips_pct","Apps_pct","Mixed_pct"]]
    chart.columns=["Infrastructure","Semiconductors","Applications","Mixed platforms"]
    st.line_chart(chart,color=["#008776","#20466B","#CB712D","#9376AE"],y_label="Weight (%)",height=320)
    st.dataframe(chart.set_axis(q.Quarter[:i+1]).iloc[::-1].style.format("{:.2f}%"))
    st.download_button("Download full history",q.to_csv(index=False),"quarters.csv")
with alerts:
    st.subheader("Quarterly share changes")
    st.caption("Signed estimates use quarter-end prices or the previous price for exits. These are changes in disclosed holdings, not confirmed trades.")
    if not i:
        st.info("This is the baseline quarter. Choose a later quarter to compare.")
    elif moves.empty:
        st.info("No changes reached this threshold.")
    else:
        table=moves[["Issuer","Change","Prior_adjusted","Shares","Delta","Delta_pct","Proxy_USD"]].copy()
        table["Estimated $M"]=table.pop("Proxy_USD")/1e6
        st.dataframe(table.style.format({"Estimated $M":"{:+,.1f}","Delta_pct":"{:+.1f}%","Delta":"{:+,}","Shares":"{:,}","Prior_adjusted":"{:,}"},na_rep="—"),hide_index=True)
        st.download_button("Download filtered alerts",moves.drop(columns="Alert").to_csv(index=False),"filtered.csv")
with positions:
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
