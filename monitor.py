"""Run from the repository root. No network calls during dashboard startup."""
import csv, json, os, re, smtplib, ssl, subprocess, sys, time
from datetime import date
from email.message import EmailMessage
from pathlib import Path
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

DATA = Path("data/data.json")
ENV = os.environ

def fetch(url):
    time.sleep(.4)
    req = Request(url, headers={"User-Agent": ENV["SEC_USER_AGENT"]})
    with urlopen(req, timeout=60) as response:
        return response.read()

def parse(raw):
    docs = [ET.fromstring(x.strip()) for x in re.findall(rb"<XML>(.*?)</XML>", raw, re.S|re.I)]
    for doc in docs:
        for node in doc.iter():
            node.tag = node.tag.split("}")[-1]
    entries = [node for doc in docs for node in doc.iter("infoTable")]
    def field(key):
        return int(next(d.findtext(".//"+key) for d in docs if d.find(".//"+key) is not None))
    if not entries or len(entries) != field("tableEntryTotal"):
        raise ValueError("Incomplete holdings table")
    rows = {}
    for entry in entries:
        def get(key):
            return (entry.findtext(".//"+key) or "").upper().strip()
        c, name, title = get("cusip"), get("nameOfIssuer"), get("titleOfClass")
        value, units = int(get("value")), int(get("sshPrnamt"))
        if not c or not name or units <= 0 or value < 0:
            raise ValueError("Invalid position")
        option = get("putCall")
        exclude = option or get("sshPrnamtType") != "SH" or re.search(r"\b(PUT|CALL|WTS?|WARRANTS?|W EXP)\b", title)
        label = f"{name} {title}" + (f" {option} [EXCLUDED]" if exclude else "")
        row = rows.setdefault((c, label if exclude else ""), [c,label,0,0])
        row[2] += value
        row[3] += units
    if sum(r[2] for r in rows.values()) != field("tableValueTotal"):
        raise ValueError("SEC total mismatch")
    return list(rows.values())

def digest(snapshot, millions):
    q, filed, url, _ = snapshot
    with open("data/changes.csv") as f:
        moves = [r for r in csv.DictReader(f) if r["Quarter"] == q and abs(int(r["Proxy_USD"])) >= millions*1e6]
    lines = [f"Altimeter 13F | {q} | Filed {filed} | Minimum USD {millions}M"]
    for sign, heading in [(1,"Increases / new positions"),(-1,"Reductions / exits")]:
        group = sorted((r for r in moves if sign*int(r["Delta"])>0), key=lambda r:-abs(int(r["Proxy_USD"])))
        if group:
            lines.extend(["",heading])
        for r in group:
            lines.append(f'{r["Issuer"]} ({r["CUSIP"]}) | {r["Change"]} | {int(r["Delta"]):+,} shares | approx. USD {int(r["Proxy_USD"])/1e6:+,.1f}M')
    lines.extend(["","Quarterly net share changes at closing prices (prior price for exits). Check splits and corporate actions before inferring trades.",url])
    return len(moves), "\n".join(lines)

def send(subject, body):
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = subject, ENV["SMTP_USER"], ENV["ALERT_TO"]
    msg.set_content(body)
    with smtplib.SMTP_SSL(ENV.get("SMTP_HOST") or "smtp.gmail.com",465,context=ssl.create_default_context(),timeout=40) as smtp:
        smtp.login(ENV["SMTP_USER"], ENV["SMTP_PASSWORD"])
        smtp.send_message(msg)

def run():
    history = json.loads(DATA.read_text())
    limit = int(ENV.get("ALERT_MILLIONS") or 100)
    if limit < 0:
        raise ValueError("Negative threshold")
    if "--preview" in sys.argv:
        print(digest(history[-1],limit)[1])
        return
    if "--test" in sys.argv:
        send("TEST | Altimeter | "+history[-1][0],digest(history[-1],limit)[1])
        return
    recent = json.loads(fetch("https://data.sec.gov/submissions/CIK0001541617.json"))["filings"]["recent"]
    filings = sorted(zip(*(recent[k] for k in ("reportDate","filingDate","accessionNumber","form"))))
    for report, filed, acc, form in filings:
        if form not in ("13F-HR","13F-HR/A") or not report:
            continue
        dt = date.fromisoformat(report)
        index = dt.year*4 + dt.month//3
        last = history[-1][0]
        gap = index - (int(last[-4:])*4 + int(last[1]))
        root = f"https://www.sec.gov/Archives/edgar/data/1541617/{acc.replace('-','')}/"
        q = f"Q{dt.month//3} {dt.year}"
        if form.endswith("/A"):
            if report >= "2026-09-30" and root not in Path("data/reviewed.txt").read_text().splitlines():
                send("Altimeter amendment | Review "+q,root+"\nReview manually. No automatic replacement.")
                with open("data/reviewed.txt","a") as f:
                    print(root,file=f)
            continue
        if gap <= 0:
            continue
        if gap != 1:
            raise ValueError("Missing intervening quarter")
        url = root+acc+".txt"
        history.append([q, filed, url, parse(fetch(url))])
        DATA.write_text(json.dumps(history, separators=(",",":")))
        subprocess.run([sys.executable,"tracker.py"],check=True)
        count, body = digest(history[-1],limit)
        if count:
            send(f"Altimeter | {q} | {count} large changes",body)
        print(q, count, "alerts")

if __name__ == "__main__":
    run()
