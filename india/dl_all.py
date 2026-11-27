import yfinance as yf, pandas as pd, sys, time, os
ticks = [l.strip() for l in open('all_tickers.txt') if l.strip()]
os.makedirs('pxall', exist_ok=True)
CH=150
start=int(sys.argv[1]); end=int(sys.argv[2])
for i in range(start, min(end, len(ticks)), CH):
    chunk = ticks[i:i+CH]
    t0=time.time()
    try:
        data = yf.download(chunk, period='3y', interval='1d', group_by='ticker', threads=True, auto_adjust=False, progress=False)
        data.to_pickle(f'pxall/chunk_{i}.pkl')
        ok = sum(1 for t in chunk if t in data.columns.get_level_values(0) and data[t].dropna(how='all').shape[0]>0)
        print(f'chunk {i}: {ok}/{len(chunk)} ok in {time.time()-t0:.0f}s', flush=True)
    except Exception as e:
        print(f'chunk {i}: FAILED {e}', flush=True)
    time.sleep(2)
print('DONE', flush=True)
