import json, os, shutil, sys, tempfile
from pathlib import Path
from unittest.mock import patch
root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import monitor as m
raw = b"""<XML><cover><tableEntryTotal>1</tableEntryTotal><tableValueTotal>300000000</tableValueTotal></cover></XML>
<XML><informationTable xmlns="urn:test"><infoTable><cusip>123456789</cusip><nameOfIssuer>Test</nameOfIssuer><titleOfClass>COM</titleOfClass><value>300000000</value><shrsOrPrnAmt><sshPrnamt>1000</sshPrnamt><sshPrnamtType>SH</sshPrnamtType></shrsOrPrnAmt></infoTable></informationTable></XML>"""
try:
    m.parse(raw.replace(b'>1<', b'>2<'))
    raise AssertionError("accepted incomplete filing")
except ValueError:
    pass
with tempfile.TemporaryDirectory() as tmp:
    shutil.copytree(root/'data',Path(tmp)/'data')
    shutil.copy(root/'tracker.py',tmp)
    os.chdir(tmp)
    snap = next(s for s in json.loads(m.DATA.read_text()) if s[0]=="Q3 2026")
    assert m.digest(snap,100)[0]==10 and m.digest(snap,500)[0]==1
    m.DATA.write_text(json.dumps([snap]))
    Path("data/reviewed.txt").write_text("")
    listing = json.dumps(dict(filings=dict(recent=dict(reportDate=['2026-12-31']*2, filingDate=['2027-02-10']*2,accessionNumber=['001','002'],form=['13F-HR','13F-HR/A']))))
    with patch.object(m,'fetch',side_effect=[listing,raw,listing]), patch.object(m,'send') as send, patch.dict(os.environ,ALERT_MILLIONS='100'):
        m.run()
        assert send.call_count==2 and "TEST COM" in send.call_args_list[0].args[1]
        m.run()
        assert send.call_count==2
    os.chdir(root)
print("Replay, validation, amendment and duplicate tests passed")
