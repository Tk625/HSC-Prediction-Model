import numpy as np, pandas as pd, json, sys, os, warnings; warnings.filterwarnings('ignore')

from sklearn.ensemble import HistGradientBoostingRegressor as HGB
from datetime import datetime, timezone, timedelta

GRID=list(range(655,936,20))
LEDGER='/tmp/nvda_model/live_ledger.csv'
IST=timezone(timedelta(hours=5,minutes=30)); ET=timezone(timedelta(hours=-5))
now_ist=datetime.now(IST); now_et=now_ist.astimezone(ET)
REPLAY=None
if '--replay-now' in sys.argv:
    rs=sys.argv[sys.argv.index('--replay-now')+1]
    REPLAY=datetime.strptime(rs,'%Y-%m-%d %H:%M:%S').replace(tzinfo=ET)
    now_et=REPLAY; now_ist=REPLAY.astimezone(IST)
    LEDGER='/tmp/replay_ledger.csv'

def load():
    import yfinance as yf, pickle
    cache=None
    if '--cache' in sys.argv: cache=sys.argv[sys.argv.index('--cache')+1]
    if cache and os.path.exists(cache):
        return pickle.load(open(cache,'rb'))
    out={}
    for t in ['NVDA','QQQ','AMD','MSFT','AVGO']:
        df=yf.download(t,interval='5m',period='60d',progress=False,auto_adjust=False)
        df.columns=[c[0].lower() if isinstance(c,tuple) else c.lower() for c in df.columns]
        df=df.reset_index().rename(columns={'Datetime':'ts','Date':'ts'})
        out[t]=df
    if cache: pickle.dump(out,open(cache,'wb'))
    return out

def build_feat(data):
    STOCKS=['NVDA','AMD','MSFT','AVGO']; H=4
    def bars5(name):
        d=data[name].copy()
        d['ts']=pd.to_datetime(d['ts']).dt.tz_convert('America/New_York').dt.tz_localize(None)
        d=d.set_index('ts')[['open','high','low','close','volume']].astype('float64')
        d=d[~d.index.duplicated()]
        d=d[(d.index.hour*60+d.index.minute>=570)&(d.index.hour*60+d.index.minute<=955)]
        d['d']=d.index.strftime('%Y-%m-%d'); return d
    idx=bars5('QQQ'); rows=[]
    today_d=str(now_et.date())

    for s in STOCKS:
        b=bars5(s)
        for d,g in b.groupby('d'):
            if len(g)<(13 if d==today_d else 70): continue
            gi=idx[idx.d==d].reindex(g.index)
            if gi.close.isna().mean()>.05: continue
            c=np.log(g.close.values); n=np.log(gi.close.ffill().values); v=g.volume.values.astype(float)
            rg_=np.log(g.high.values/g.low.values)
            for i in range(12,len(c)):
                ts=g.index[i]
                if i+1<len(c):
                    if g.index[i+1]-ts!=pd.Timedelta(minutes=5): continue
                elif ts-g.index[i-1]!=pd.Timedelta(minutes=5):
                    continue
                r=np.diff(c[i-12:i+1]); rn=np.diff(n[i-12:i+1])
                if np.isnan(r).any() or np.isnan(rn).any(): continue
                tod=(ts.hour*60+ts.minute-570)/390
                rows.append(dict(c0=c[i],s=s,d=d,ts=ts,bar_i=i,y=(c[i+H]-c[i] if i+H<len(c) else np.nan),
                  r1=r[-1],r2=r[-2],r3=r[-3],r4=r[-4],r5_8=r[-8:-4].sum(),r9_12=r[-12:-8].sum(),
                  n1=rn[-1],n2=rn[-2],n3_4=rn[-4:-2].sum(),n5_12=rn[-12:-4].sum(),
                  rel=(c[i]-c[i-12])-(n[i]-n[i-12]),vol=np.sqrt((r**2).mean()),rng=rg_[i-2:i+1].mean(),
                  vr=np.log1p(v[i-2:i+1].mean())-np.log1p(v[max(0,i-24):i+1].mean()),
                  tod=tod,tod2=(tod-.5)**2,sess=c[i]-c[0]))
    df=pd.DataFrame(rows); df=df[df.vol>0].copy()
    df['r4s']=df.r1+df.r2+df.r3+df.r4
    pv=df.pivot_table(index='ts',columns='s',values=['r1','r4s'])
    for nm,col in[('x_r1','r1'),('x_r4','r4s')]:
        df[nm]=[np.nanmean([pv[(col,x)].get(t,np.nan) for x in STOCKS if x!=s]) for s,t in zip(df.s,df.ts)]
    df[['x_r1','x_r4']]=df[['x_r1','x_r4']].fillna(0)
    df['c_first']=df.c0-df.sess
    g=df.dropna(subset=['y']).copy(); g['c_end']=g.c0+g.y
    gg=g.groupby(['s','d']).agg(cf=('c_first','first'),ce=('c_end','last')).reset_index().sort_values(['s','d'])
    gg['pce']=gg.groupby('s').ce.shift(1); gg['pcf']=gg.groupby('s').cf.shift(1)
    gg['gap']=(gg.cf-gg.pce); gg['pret']=(gg.pce-gg.pcf)
    df=df.merge(gg[['s','d','gap','pret']],on=['s','d'],how='left')
    df[['gap','pret']]=df[['gap','pret']].fillna(0)
    df['mkt60']=df.n1+df.n2+df.n3_4+df.n5_12
    df=df.sort_values(['s','d','bar_i']).reset_index(drop=True)
    slot=df.pivot_table(index=['s','d'],columns='bar_i',values='y')
    day_list=sorted(df.d.unique()); dpos={d:k for k,d in enumerate(day_list)}
    h1=[];h25=[]
    for s,d,i in zip(df.s,df.d,df.bar_i):
        k=dpos[d]
        v1=slot.loc[(s,day_list[k-1])].get(i,np.nan) if k>=1 else np.nan
        prev=[slot.loc[(s,day_list[k-m])].get(i,np.nan) for m in range(2,6) if k>=m]
        h1.append(0.0 if pd.isna(v1) else v1); h25.append(np.nanmean(prev) if prev else 0.0)
    df['hks1']=h1; df['hks2_5']=h25
    fh_map={}
    for s in STOCKS:
        b=bars5(s)
        for d,gg2 in b.groupby('d'):
            if len(gg2)<(13 if d==today_d else 70): continue
            cc=np.log(gg2.close.values); fh_map[(s,d)]=cc[5]-cc[0]
    df['fh']=df.apply(lambda r: fh_map.get((r.s,r.d),0.0),axis=1)
    df['dow']=pd.to_datetime(df.d).dt.dayofweek.astype(float)
    r24=[]
    for (s,d),gg3 in df.groupby(['s','d']):
        gg3=gg3.sort_values('bar_i'); cvals={r.bar_i:r.c0 for r in gg3.itertuples()}
        for r in gg3.itertuples():
            i=r.bar_i
            r24.append(cvals.get(i-12,np.nan)-cvals.get(i-24,np.nan) if (i-12 in cvals and i-24 in cvals) else 0.0)
    df['r13_24']=r24
    return df

BASE=['r1','r2','r3','r4','r5_8','r9_12','n1','n2','n3_4','n5_12','rel','vol','rng','vr','tod','tod2','sess']
EXT=BASE+['x_r1','x_r4','gap','pret','mkt60']
CPLX=EXT+['hks1','hks2_5','fh','dow','r13_24']
SC=['r1','r2','r3','r4','r5_8','r9_12','n1','n2','n3_4','n5_12','rel','sess','x_r1','x_r4','gap','pret','mkt60','hks1','hks2_5','fh','r13_24']
def prep(df,fitmask,F):
    med=df[fitmask].groupby('s').vol.median(); sc=np.maximum(df.vol.values,0.5*df.s.map(med).values)
    X=df[F].copy()
    for c in SC:
        if c in X: X[c]=X[c]/sc
    return np.clip(X.values,-6,6),df.y.values/sc,sc
def ridge(Xa,ya,lam=10):
    mu=Xa.mean(0);sd=Xa.std(0)+1e-9;Z=(Xa-mu)/sd
    b=np.linalg.solve(Z.T@Z+lam*len(Z)*np.eye(Z.shape[1]),Z.T@(ya-ya.mean())); return lambda Xb:((Xb-mu)/sd)@b+ya.mean()

def emit(obj, ledger_row=None):
    print(json.dumps(obj,indent=1))
    if ledger_row is not None:
        hdr=not os.path.exists(LEDGER)
        with open(LEDGER,'a') as f:
            if hdr: f.write(','.join(ledger_row.keys())+'\n')
            f.write(','.join(str(v) for v in ledger_row.values())+'\n')

data=load()
if REPLAY is not None:
    forming='--replay-include-forming' in sys.argv
    for t in data:
        d0=data[t]; ts0=pd.to_datetime(d0['ts'])
        cut=(ts0<=REPLAY) if forming else (ts0+pd.Timedelta(minutes=5)<=REPLAY)
        data[t]=d0[cut].reset_index(drop=True)
df=build_feat(data)
if '--check-train-invariance' in sys.argv:
    mx=df.groupby(['s','d']).bar_i.transform('max')
    old=df[df.bar_i<mx].dropna(subset=['y']); new=df.dropna(subset=['y'])
    print(json.dumps(dict(labelled_old=len(old),labelled_new=len(new),
        y_sum_absdiff=float(abs(old.y.sum()-new.y.sum())),
        same=bool(len(old)==len(new) and abs(old.y.sum()-new.y.sum())<1e-12))))
    sys.exit(0)
nv=df[df.s=='NVDA'].sort_values('ts')
now_naive=now_et.replace(tzinfo=None)

nv2=nv.copy(); nv2['bar_end']=nv2.ts+pd.Timedelta(minutes=5)
closed=nv2[nv2.bar_end<=now_naive]
if len(closed)==0:
    emit(dict(status='SKIP',reason='no fully closed bar available',now_et=str(now_et))); sys.exit(0)
last=closed.iloc[-1]
feed_lag_sec=(now_naive-last.bar_end).total_seconds()

for_target=None
if '--for-target' in sys.argv:
    hh,mm=sys.argv[sys.argv.index('--for-target')+1].split(':'); for_target=int(hh)*60+int(mm)
cut_end_min=last.bar_end.hour*60+last.bar_end.minute
tgt_min=cut_end_min+20
if for_target is not None and for_target!=tgt_min:

    req_cut_end=for_target-20
    row=nv2[(nv2.bar_end.dt.hour*60+nv2.bar_end.dt.minute==req_cut_end)&(nv2.d==str(now_naive.date()))]
    if len(row)==0 or row.iloc[-1].bar_end>now_naive:
        emit(dict(status='SKIP',reason=f'required cutoff bar ending {req_cut_end//60:02d}:{req_cut_end%60:02d} ET for target {for_target//60:02d}:{for_target%60:02d} not yet available/closed; not issuing from a stale bar',
                  now_et=str(now_et),latest_closed_bar_end=str(last.bar_end))); sys.exit(0)
    last=row.iloc[-1]; tgt_min=for_target; cut_end_min=req_cut_end
horizon_min=(last.bar_end+pd.Timedelta(minutes=20)-now_naive).total_seconds()/60.0
if horizon_min<=0:
    emit(dict(status='SKIP',reason='target time already passed at issuance; never backdate',now_et=str(now_et),
              cutoff_bar_end=str(last.bar_end))); sys.exit(0)
if horizon_min<15.0:
    emit(dict(status='SKIP',reason=f'effective horizon {horizon_min:.1f} min is below the 15-min usefulness floor; skipped rather than issue a near-zero-horizon forecast',
              now_et=str(now_et),cutoff_bar_end=str(last.bar_end))); sys.exit(0)
if horizon_min>25.0 or str(last.d)!=str(now_naive.date()):
    emit(dict(status='SKIP',reason='outside active session (market closed or next target not imminent); wait for the next grid slot',
              now_et=str(now_et),cutoff_bar_end=str(last.bar_end),horizon_min=round(horizon_min,1))); sys.exit(0)

days=sorted(df.d.unique()); DEV=set(days[:44])
labelled=df.dropna(subset=['y']); tr=labelled.d.isin(DEV).values
HP=dict(loss='absolute_error',max_depth=3,learning_rate=0.03,max_iter=150,min_samples_leaf=200,l2_regularization=10,random_state=0)
Xa,Ya,_=prep(labelled,tr,EXT); mA=HGB(**HP).fit(Xa[tr],Ya[tr])
Xc,Yc,_=prep(labelled,tr,CPLX); mB=HGB(**HP).fit(Xc[tr],Yc[tr])
mR=ridge(Xa[tr][:,:len(BASE)],Ya[tr])
med=labelled[tr].groupby('s').vol.median()
def one(row,F):
    sc=max(row.vol,0.5*med['NVDA']); X=row[F].copy()
    for c in SC:
        if c in X.index: X[c]=X[c]/sc
    return np.clip(X.values.astype(float),-6,6).reshape(1,-1),sc
X1,sc1=one(last,EXT); X2,sc2=one(last,CPLX); X3=X1[:,:len(BASE)]
pA=float(mA.predict(X1)[0])*sc1; pB=float(mB.predict(X2)[0])*sc2; pR=float(mR(X3)[0])*sc1
cur=float(np.exp(last.c0))
tgt=last.bar_end+pd.Timedelta(minutes=20)
shortened=horizon_min<18.0

import hashlib
trd=sorted(labelled[tr].d.unique())
rngp=np.random.RandomState(7)
prE=np.clip(rngp.normal(0,1,(16,len(EXT))),-6,6); prC=np.clip(rngp.normal(0,1,(16,len(CPLX))),-6,6)
fps=repr((np.round(mA.predict(prE),8).tolist(),np.round(mB.predict(prC),8).tolist(),np.round(mR(prE[:,:len(BASE)]),8).tolist()))
model_fp=hashlib.md5(fps.encode()).hexdigest()[:12]
out=dict(status='ISSUED',
         issued_at_ist=now_ist.strftime('%Y-%m-%d %H:%M:%S'),issued_at_et=now_et.strftime('%Y-%m-%d %H:%M:%S'),
         cutoff_bar_label_et=str(last.ts),cutoff_bar_end_et=str(last.bar_end),
         feed_lag_seconds=round(feed_lag_sec,1),
         forecast_target_et=tgt.strftime('%Y-%m-%d %H:%M'),effective_horizon_min=round(horizon_min,1),
         horizon_label=(f'SHORTENED ({round(horizon_min,1)}m actual)' if shortened else f'on-time ({round(horizon_min,1)}m actual)'),
         on_grid=bool(tgt_min in GRID),
         nvda_price_at_cutoff=round(cur,2),
         pred_A_hsc_spec=round(cur*float(np.exp(pA)),2),pred_B_complex=round(cur*float(np.exp(pB)),2),
         pred_ridge=round(cur*float(np.exp(pR)),2),persistence=round(cur,2),
         protocol='fixed hyperparameters/config; weights refit per issue on rolling 60d window, DEV=first 44 days',
         train_date_min=trd[0],train_date_max=trd[-1],n_train_rows=int(tr.sum()),model_fp=model_fp,
         replay_mode=bool(REPLAY),
         note='paper test only; no edge established; not trading advice')
row=dict(issued_at_ist=out['issued_at_ist'],issued_at_et=out['issued_at_et'],cutoff_bar_label_et=out['cutoff_bar_label_et'],
         cutoff_bar_end_et=out['cutoff_bar_end_et'],target_et=out['forecast_target_et'],horizon_min=out['effective_horizon_min'],
         horizon_label=out['horizon_label'],on_grid=out['on_grid'],nvda_price=out['nvda_price_at_cutoff'],
         pred_A=out['pred_A_hsc_spec'],pred_B=out['pred_B_complex'],pred_ridge=out['pred_ridge'],persistence=out['persistence'],
         train_min=out['train_date_min'],train_max=out['train_date_max'],n_train=out['n_train_rows'],model_fp=out['model_fp'],
         scored='',score_read1='',score_read1_at='',score_read2='',score_read2_at='',revised='')
emit(out,row)
