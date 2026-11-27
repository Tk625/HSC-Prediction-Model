set -e
cd /tmp/nvda_model
TGT="$1"
if [ -f live_ledger.csv ] && grep -q " ${TGT}," live_ledger.csv; then
  echo "DUPLICATE"
  exit 0
fi
python3 - "$TGT" <<'PY'
import sys, subprocess
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import os
tgt=sys.argv[1]
et=ZoneInfo("America/New_York")
date_et=os.environ.get("DATE_ET") or datetime.now(et).strftime("%Y-%m-%d")
th,tm=map(int,tgt.split(":"))
target=datetime.strptime(f"{date_et} {th:02d}:{tm:02d}","%Y-%m-%d %H:%M").replace(tzinfo=et)
cutoff=target-timedelta(minutes=20)
now=os.environ.get("NOW_ET")
now=datetime.strptime(now,"%Y-%m-%d %H:%M:%S").replace(tzinfo=et) if now else datetime.now(et)
out=subprocess.run(["python3","-c","""
import yfinance as yf
df=yf.download("NVDA",period="2d",interval="5m",prepost=False,progress=False)
print(df.index[-1].tz_convert("America/New_York").strftime("%Y-%m-%d %H:%M:%S"))
"""],capture_output=True,text=True)
last=datetime.strptime(out.stdout.strip().splitlines()[-1],"%Y-%m-%d %H:%M:%S").replace(tzinfo=et)
last_end=last+timedelta(minutes=5)
horizon=(target-now).total_seconds()
if last_end>=cutoff:
    print("READY")
elif horizon<=900:
    print("FLOOR")
else:
    print(f"WAIT:{int((cutoff-last_end).total_seconds())}")
PY
