"""Run python tracker.py in extracted folder. Append comparable SEC snapshots to data.json for later periods."""
import json,csv
from pathlib import Path
base=Path(__file__).resolve().parent / "data"
limit=100_000_000
groups={
'Chips':'NVIDIA ASTERA TAIWAN ARM BROADCOM MICRON QUALCOMM CEREBRAS',
'Chip tools':'SYNOPSYS KLA LAM APPLIED',
'Compute and data':'COREWEAVE DELL SNOWFLAKE CONFLUENT SANDISK',
'Applications':'SALESFORCE DUOLINGO SAMSARA SERVICETITAN AXON',
'Mixed platforms':'AMAZON MICROSOFT ALPHABET META',
'Excluded':'GRAB VANECK INVESCO'}
def save(name,head,rows):
 with (base/(name+'.csv')).open('w',newline='') as f:
  w=csv.writer(f);w.writerow(head.split());w.writerows(rows)
history=[];changes=[];summary=[];prev={}
for q,date,url,rows in json.loads((base/'data.json').read_text()):
 now={};s=dict.fromkeys(groups,0);s['Other']=0
 for c,n,v,h in rows:
  key=n.split()[0]
  g=next((k for k,t in groups.items() if key in t.split()),'Other')
  if (int(q[-4:]),int(q[1])) > (2026,3):
   if g=="Excluded":g="Other"
   if n.endswith("[EXCLUDED]"):g="Excluded"
  history.append([q,date,c,n,g,v,h,url])
  if g=="Excluded":continue
  s[g]+=v
  assert c not in now
  now[c]=(n,v,h)
 total=sum(s.values())
 infra=sum(list(s.values())[:3])
 summary.append([q,date,total,infra,*list(s.values())[:5],*[round(100*x/total,2) for x in [infra,*list(s.values())[:5]]],url])
 print(q,round(total/1e9,3),summary[-1][9:15])
 if prev:
  for c in sorted(now.keys()|prev.keys()):
   n,v,h=now.get(c,('',0,0));old,p,b=prev.get(c,('',0,0))
   if q=='Q2 2024' and c=='67066G104':b*=10
   delta=h-b
   if not delta:continue
   proxy=round(delta*(v/h if h else p/b))
   action='New' if not b else 'Exit' if not h else 'Add' if delta>0 else 'Trim'
   flag=abs(proxy)>=limit
   changes.append([q,n or old,c,action,b,h,delta,round(100*delta/b,2) if b else '',proxy,flag,url])
   if q=='Q3 2026':print(n or old,b,h,proxy)
 prev=now
save('quarters','Quarter Filed Stocks_USD Infrastructure Chips Chip_tools Compute_data Apps Mixed Infra_pct Chips_pct Tools_pct Compute_data_pct Apps_pct Mixed_pct SEC',summary)
save('holdings','Quarter Filed CUSIP Issuer Group Reported_USD Units SEC',history)
head='Quarter Issuer CUSIP Change Prior_adjusted Shares Delta Delta_pct Proxy_USD Alert SEC'
save('changes',head,changes)
save('alerts',head,[r for r in changes if r[-2]])
