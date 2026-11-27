cd /tmp/nvda_model || exit 1
TGT="$1"
TODAY_ET=$(TZ=America/New_York date '+%Y-%m-%d')
echo "=== paper_run target=${TGT} ET at $(date '+%Y-%m-%d %H:%M:%S %Z') ===" >> paper_run_log.txt
if [ -f live_ledger.csv ] && grep -q ",${TODAY_ET} ${TGT}," live_ledger.csv; then
  echo "ALREADY ISSUED for target ${TGT} ET today - dedup guard: scoring only" >> paper_run_log.txt
  echo "ALREADY ISSUED for ${TGT} ET (dedup); running scoring pass only"
  python3 score_ledger.py 2>&1 | tee -a paper_run_log.txt
  [ -f live_ledger.csv ] && cp live_ledger.csv ledgers/live_ledger_latest.csv
  exit 0
fi
python3 live_nvda.py --for-target "$TGT" > /tmp/issue_out.json 2>&1
cat /tmp/issue_out.json >> paper_run_log.txt
python3 score_ledger.py > /tmp/score_out.txt 2>&1
cat /tmp/score_out.txt >> paper_run_log.txt
[ -f live_ledger.csv ] && cp live_ledger.csv ledgers/live_ledger_latest.csv
echo "--- status ---"
python3 - <<'PYEOF'
import json
try:
    o=json.load(open('/tmp/issue_out.json'))
except Exception:
    print('RUNNER OUTPUT UNPARSEABLE:'); print(open('/tmp/issue_out.json').read()[:800]); raise SystemExit
if o.get('status')=='ISSUED':
    print(f"ISSUED target={o['forecast_target_et']} ET | issued_at_et={o['issued_at_et']} | cutoff_bar_end={o['cutoff_bar_end_et']} | horizon={o['effective_horizon_min']}m ({o['horizon_label']}) | feed_lag={o['feed_lag_seconds']}s")
    print(f"NVDA at cutoff={o['nvda_price_at_cutoff']} | A={o['pred_A_hsc_spec']} B={o['pred_B_complex']} ridge={o['pred_ridge']} persistence={o['persistence']} | on_grid={o['on_grid']}")
else:
    print(f"SKIP: {o.get('reason')} | now_et={o.get('now_et')}")
PYEOF
echo "--- scoring ---"
cat /tmp/score_out.txt
