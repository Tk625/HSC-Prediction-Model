import pandas as pd, sys, warnings; warnings.filterwarnings('ignore')

import yfinance as yf
from datetime import datetime, timezone, timedelta
IST=timezone(timedelta(hours=5,minutes=30)); ET=timezone(timedelta(hours=-5))
now_ist=datetime.now(IST); now_et=now_ist.astimezone(ET)
now_naive=now_et.replace(tzinfo=None)
L='/tmp/nvda_model/live_ledger.csv'
import os
if not os.path.exists(L):
    print('ledger empty'); sys.exit(0)
led=pd.read_csv(L,dtype=str)
if led.empty:
    print('ledger empty'); sys.exit(0)
df=yf.download('NVDA',interval='5m',period='5d',progress=False,auto_adjust=False)
df.columns=[c[0].lower() if isinstance(c,tuple) else c.lower() for c in df.columns]
df=df.reset_index().rename(columns={'Datetime':'ts','Date':'ts'})
df['ts']=pd.to_datetime(df['ts']).dt.tz_convert('America/New_York').dt.tz_localize(None)
df['bar_end']=df.ts+pd.Timedelta(minutes=5)
changed=False
for i,r in led.iterrows():
    if str(r.get('pred_A','')) in ('','nan'):
        continue
    tgt=pd.Timestamp(r['target_et'])
    age=(now_naive-tgt).total_seconds()
    if age < 300:
        continue
    bar=df[df.bar_end==tgt]
    if len(bar)==0:
        continue
    close=float(bar.iloc[-1]['close']); barlabel=str(bar.iloc[-1]['ts'])
    if str(r.get('score_read1','')) in ('','nan'):
        led.loc[i,'score_read1']=f'{close:.2f}'
        led.loc[i,'score_read1_at']=now_et.strftime('%Y-%m-%d %H:%M:%S')+f' (+{int(age)}s)'
        led.loc[i,'read1_bar_label']=barlabel
        led.loc[i,'scored']='1'; changed=True
    elif str(r.get('scored',''))=='1' and age>=1200:

        led.loc[i,'score_read2']=f'{close:.2f}'
        led.loc[i,'score_read2_at']=now_et.strftime('%Y-%m-%d %H:%M:%S')+f' (+{int(age)}s)'
        led.loc[i,'read2_bar_label']=barlabel
        led.loc[i,'revised']='YES' if abs(float(r['score_read1'])-round(close,2))>1e-9 else 'no'
        led.loc[i,'scored']='2'; changed=True
if changed: led.to_csv(L,index=False)

import os
if not os.path.exists(L):
    print('ledger empty'); sys.exit(0)
led=pd.read_csv(L,dtype=str)
m=led[(pd.to_datetime(led['target_et'])<=now_naive) & led['pred_A'].notna() & (led['pred_A']!='') & (led['pred_A']!='nan')].copy()
for _,r in m.iterrows():
    print(f"row target={r['target_et']} | preds A={r['pred_A']} B={r['pred_B']} ridge={r['pred_ridge']} pers={r['persistence']} | read1={r.get('score_read1','')} (bar {r.get('read1_bar_label','')}) at {r.get('score_read1_at','')} | read2={r.get('score_read2','')} (bar {r.get('read2_bar_label','')}) at {r.get('score_read2_at','')} | revised={r.get('revised','')}")
m=m[m['score_read1'].notna() & (m['score_read1']!='') & (m['score_read1']!='nan')]
if len(m):
    for col in ['pred_A','pred_B','pred_ridge','persistence']:
        err=(m[col].astype(float)-m['score_read1'].astype(float)).abs()/m['score_read1'].astype(float)*100
        print(col,'mean APE pct over',len(m),'scored:',round(float(err.mean()),4))
    print('revisions flagged:',(m['revised']=='YES').sum())
else:
    print('no compliantly scored rows yet')
print('scoring pass at',now_et.strftime('%Y-%m-%d %H:%M:%S'),'ET')
