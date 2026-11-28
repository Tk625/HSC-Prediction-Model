# Results

Every number below comes from the ledgers produced by the code in this repo. The US ledgers are the files written by `live_nvda.py` and scored by `score_ledger.py`. Error is mean absolute percentage error (APE): how far the forecast was from the real price, in percent of the price. Lower is better.

These are paper forecasts. No trades were made.

## NVIDIA, 20-minute-ahead forecasts

Four sessions with every slot scored:

| Session | Slots | Adaptive | Complex |
|---|---|---|---|
| Nov 18 | 15 | 0.401% | 0.410% |
| Nov 24 | 15 | 0.379% | 0.390% |
| Nov 25 | 15 | 0.647% | 0.617% |
| Nov 27 (early close) | 7 | 0.357% | 0.409% |

So a typical forecast lands within about 0.35% to 0.65% of the real price 20 minutes out.

### Closest individual calls (Adaptive)

| Target | Forecast | Actual | Error |
|---|---|---|---|
| Nov 25, 11:55 ET | $141.87 | $141.88 | 0.007% |
| Nov 18, 13:55 ET | $152.13 | $152.21 | 0.053% |
| Nov 27, 12:55 ET | $149.16 | $149.24 | 0.054% |
| Nov 27, 11:55 ET | $149.30 | $149.48 | 0.120% |
| Nov 25, 11:35 ET | $142.23 | $142.03 | 0.141% |

## India, next-day open forecasts

Both models forecast every NSE equity stock with enough history. About 2,036 of the 2,419 symbols scored. On Nov 27 I checked the forecasts against the actual opens.

Tightest misses between forecast and actual open:

| Stock | Miss |
|---|---|
| Thomas Scott | 0.06% |
| Dalmia Bharat | 0.09% |
| Avadh Sugar | 0.17% |
| ACE | 0.18% |
| Siemens Energy | 0.30% |

Biggest directional hit: Jupiter Wagons. The forecast was +3.0% on the open and the stock opened +5.6%, so the direction and the size of the move were right.

Equal money across the 21 candidates at the previous close would have been up about 0.7% at the open (16 up, 5 down). That is one session before costs, so I only treat it as a first read.

### A note on timing

The India forecasts are frozen at 9 PM the night before, so anything that happens after that can't be in them. Whirlpool is an example I looked at. The forecast was +0.4% at the 9 PM freeze and the stock opened +0.1%. A sale of about 2% of LG Electronics India by its promoter was reported at 6:39 PM on Nov 25, before the freeze, and it was executed the next morning. It may have been sector context for white-goods stocks that day, but I haven't established that it caused the miss.

The freeze cuts both ways. Anything after 9 PM, like morning news, overnight global moves or early sentiment, can push the open away from the forecast in either direction, and the forecast can't see any of it. I don't have a verified cause for any of the misses, so I'm not putting reasons on the results.

## Disclaimer

This is a personal experiment. Everything here is paper testing only. I did not trade any real money, and I'm not saying anyone should trade on these forecasts. TRAINING.md covers how the models get retrained and improved.
