# HSC Prediction Model

Short-horizon price forecasting models for stocks, built and tested in the open. Two engines live here:

- `us_nvda/` forecasts NVIDIA's price 20 minutes ahead, 15 times a trading day.
- `india/` forecasts the next day's opening price for every NSE equity stock.

Both engines use the same two models.

**Adaptive** uses 22 to 23 price, volume and volatility inputs. **Complex** adds a handful of extra inputs on top (RSI, distance from recent highs and lows, skew, recent max return for the India engine; same-time-yesterday move and first-30-minute move for the US engine). Each is a gradient boosted tree model with the same fixed settings, trained on recent history and refit on a schedule.

Everything here is paper testing. No real money was traded. Nothing in this repo is financial advice.

## Layout

```
us_nvda/
  live_nvda.py      issues a forecast for a grid target time and writes it to a ledger
  score_ledger.py   scores each ledger row against the real price afterwards
  paper_run.sh      runs one forecast and then a scoring pass
  slot_entry.sh     checks whether the latest price bar is ready before issuing
  record_skip.sh    records a skipped slot instead of faking a forecast
india/
  dl_all.py         downloads 3 years of daily bars for the NSE universe
  model_all.py      trains both models per stock and predicts tomorrow's open
RESULTS.md          real numbers from the ledgers
TRAINING.md         how the models are retrained and how changes are judged
requirements.txt    pinned versions
```

## Running it

```
pip install -r requirements.txt
```

US engine: `bash us_nvda/paper_run.sh 10:55` issues the forecast for the 10:55 ET target. The paths inside `live_nvda.py` and `paper_run.sh` point at `/tmp/nvda_model`, so change them to wherever you put the files.

India engine: put one Yahoo ticker per line in `all_tickers.txt`, run `python india/dl_all.py 0 2500`, then `python india/model_all.py 0 2500`. Edit the date cutoff in `model_all.py` to the latest trading day before you run it.

## Rules I follow

- The model settings are fixed before a test starts. They don't get tuned on the data I score them on.
- Forecasts are written to the ledger when they are issued and are never edited afterwards.
- Every model is compared with the simplest baseline: tomorrow equals today, or 20 minutes from now equals now.
- A change only counts if it does better on data it was not tuned on.

The honest read so far is in `RESULTS.md`. The short version: individual forecasts are often very close, and the models are about level with the simple baseline on average. I'd rather say that than oversell it.

## License

MIT, see `LICENSE`.
