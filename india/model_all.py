import pandas as pd, numpy as np, sys, glob, warnings
warnings.filterwarnings('ignore')
from sklearn.ensemble import HistGradientBoostingRegressor
PARAMS = dict(loss='absolute_error', max_depth=3, max_iter=150,
              learning_rate=0.03, min_samples_leaf=20, l2_regularization=10.0)
def rsi(close, n=14):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    rs = up / dn.replace(0, np.nan)
    return 100 - 100/(1+rs)
def features(df):
    O,H,L,C,V = df['Open'],df['High'],df['Low'],df['Close'],df['Volume']
    r1 = np.log(C/C.shift(1))
    f = pd.DataFrame(index=df.index)
    f['ret1']=r1; f['ret2']=np.log(C/C.shift(2)); f['ret3']=np.log(C/C.shift(3))
    f['ret5']=np.log(C/C.shift(5)); f['ret10']=np.log(C/C.shift(10)); f['ret20']=np.log(C/C.shift(20))
    gap = np.log(O/C.shift(1))
    f['gap']=gap; f['gap_ma5']=gap.rolling(5).mean(); f['intraday']=np.log(C/O)
    f['range_hl']=np.log(H/L); f['close_pos']=((C-L)/(H-L)).clip(0,1)
    vma20=V.rolling(20).mean()
    f['vol_chg']=np.log((V/vma20).clip(lower=1e-6))
    f['vol_ma5_chg']=np.log((V.rolling(5).mean()/vma20).clip(lower=1e-6))
    tr = pd.concat([H-L,(H-C.shift(1)).abs(),(L-C.shift(1)).abs()],axis=1).max(axis=1)
    f['atr_pct']=tr.rolling(14).mean()/C
    f['sigma5']=r1.rolling(5).std(); f['sigma20']=r1.rolling(20).std()
    f['dev_sma5']=C/C.rolling(5).mean()-1; f['dev_sma10']=C/C.rolling(10).mean()-1
    f['dev_sma20']=C/C.rolling(20).mean()-1; f['dev_sma50']=C/C.rolling(50).mean()-1
    f['gap_ma20']=gap.rolling(20).mean()
    dow = df.index.dayofweek
    f['dow_sin']=np.sin(2*np.pi*dow/5); f['dow_cos']=np.cos(2*np.pi*dow/5)
    ADAPT = list(f.columns)
    f['rsi14']=rsi(C)/100
    f['dist_high20']=C/H.rolling(20).max()-1; f['dist_low20']=C/L.rolling(20).min()-1
    f['skew20']=r1.rolling(20).skew(); f['max_ret10']=r1.rolling(10).max()
    return f, ADAPT, list(f.columns)
start,end = int(sys.argv[1]), int(sys.argv[2])
ticks = [l.strip() for l in open('all_tickers.txt') if l.strip()]
res=[]; skipped={'short':0,'stale':0,'novol':0,'err':0}
for i in range(start, min(end,len(ticks))):
    t=ticks[i]
    ci=(i//150)*150
    try: data=pd.read_pickle(f'pxall/chunk_{ci}.pkl')
    except Exception: skipped['err']+=1; continue
    try:
        df=data[t].dropna(how='all')
        if len(df)<250: skipped['short']+=1; continue
        if df.index[-1] < pd.Timestamp('2026-11-27'): skipped['stale']+=1; continue
        if df['Volume'].iloc[-1]<=0: skipped['novol']+=1; continue
        f,ADAPT,CX=features(df)
        y=np.log(df['Open'].shift(-1)/df['Close'])
        D=f.join(y.rename('y')).dropna()
        if len(D)<200: skipped['short']+=1; continue
        last_close=float(df['Close'].iloc[-1])
        row={'ticker':t[:-3],'close':round(last_close,2),
             'today_pct':round(float((df['Close'].iloc[-1]/df['Close'].iloc[-2]-1)*100),2),
             'vol_ratio':round(float(df['Volume'].iloc[-1]/df['Volume'].rolling(20).mean().iloc[-1]),2)}
        for name,cols in [('A',ADAPT),('B',CX)]:
            m=HistGradientBoostingRegressor(**PARAMS)
            m.fit(D[cols],D['y'])
            g=float(m.predict(f[cols].iloc[[-1]].fillna(0))[0])
            row[f'gap_{name}']=round(g*100,2)
            row[f'open_{name}']=round(last_close*np.exp(g),2)
        res.append(row)
    except Exception:
        skipped['err']+=1
pd.DataFrame(res).to_csv(f'full_{start}_{end}.csv', index=False)
print(f'{start}-{end}: scored={len(res)} skipped={skipped}', flush=True)
