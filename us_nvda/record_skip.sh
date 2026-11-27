set -e
cd /tmp/nvda_model
TGT="$1"
REASON="${2:-cutoff bar unavailable at 15-min floor (hard stop)}"
DATE_ET=$(TZ=America/New_York date '+%Y-%m-%d')
if [ -f live_ledger.csv ] && grep -q ",${DATE_ET} ${TGT}," live_ledger.csv; then
  echo "SKIP already recorded for ${DATE_ET} ${TGT} - no change"
  exit 0
fi
python3 - "$TGT" "$DATE_ET" "$REASON" <<'PY'
import sys, csv, os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
tgt, date_et, reason = sys.argv[1], sys.argv[2], sys.argv[3]
et=ZoneInfo("America/New_York"); ist=ZoneInfo("Asia/Calcutta")
now_et=datetime.now(et); now_ist=now_et.astimezone(ist)
th,tm=map(int,tgt.split(":"))
target=datetime.strptime(f"{date_et} {th:02d}:{tm:02d}","%Y-%m-%d %H:%M").replace(tzinfo=et)
cutoff=target-timedelta(minutes=20)
horizon=round((target-now_et).total_seconds()/60,1)
hdr="issued_at_ist,issued_at_et,cutoff_bar_label_et,cutoff_bar_end_et,target_et,horizon_min,horizon_label,on_grid,nvda_price,pred_A,pred_B,pred_ridge,persistence,train_min,train_max,n_train,model_fp,scored,score_read1,score_read1_at,score_read2,score_read2_at,revised,read1_bar_label,read2_bar_label".split(",")
row={k:"" for k in hdr}
row.update({
 "issued_at_ist": now_ist.strftime("%Y-%m-%d %H:%M:%S"),
 "issued_at_et": now_et.strftime("%Y-%m-%d %H:%M:%S"),
 "cutoff_bar_end_et": cutoff.strftime("%Y-%m-%d %H:%M:%S"),
 "target_et": f"{date_et} {tgt}",
 "horizon_min": str(horizon),
 "horizon_label": "SKIP - "+reason,
 "on_grid": "True"})
new=not os.path.exists("live_ledger.csv")
with open("live_ledger.csv","a",newline="") as f:
    w=csv.DictWriter(f,fieldnames=hdr)
    if new: w.writeheader()
    w.writerow(row)
print(f"SKIP row recorded for {date_et} {tgt} (horizon at record: {horizon}m)")
PY
