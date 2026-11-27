# How the models are trained and improved

## Training

Both models are gradient boosted trees (scikit-learn `HistGradientBoostingRegressor`) with fixed settings, so the data does the learning and I don't keep re-tuning knobs.

US engine (`us_nvda/live_nvda.py`): the model is refit for every forecast on the first 44 of the most recent 60 sessions of 5-minute bars, about 10,900 rows. It predicts the 20-minute-ahead return, scaled by each stock's typical move, and the forecast price is the current price times the exponential of the predicted return. Settings: absolute-error loss, depth 3, learning rate 0.03, at most 150 iterations, at least 200 rows per leaf, L2 of 10.

India engine (`india/model_all.py`): one model per stock on three years of daily bars, retrained each run. It predicts the log of tomorrow's open divided by today's close. Settings: absolute-error loss, depth 3, learning rate 0.03, 150 iterations, at least 20 rows per leaf, L2 of 10.

## How it should get better

1. More data. Each trading day adds new rows to every training window. The US window rolls forward daily and the India history grows by one bar per stock.
2. Every forecast is logged before the real price is known, then scored, so the error trail can't be rewritten after the fact.
3. New inputs and settings are tried as new numbered versions. A version is judged only on sessions it was not tuned on, against the simple baseline, with an uncertainty range from resampling whole days.
4. A version replaces the current one only if it beats the baseline by more than that range. Otherwise it goes in the failed-ideas pile and the current model stays.
5. Next candidates: a news and catalyst filter for the India engine (large gaps are usually news driven), a volume screen, and a size-of-move model to attach an expected range to each forecast.

Getting the error down is the goal. I won't claim it's down until it shows up on data the model has not seen.
