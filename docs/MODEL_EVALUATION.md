# Model evaluation

**No trained machine-learning model ships and no accuracy is claimed.** There is no labelled
dataset for a study area.

Available tooling:
- `ml/metrics.py`: precision, recall, F1, IoU, Dice, MAE, RMSE.
- `ml/landcover.py`: random forest with spatial-block cross-validation against a majority-class baseline.
- `ml/forecasting.py`: baseline forecasters compared by rolling-origin backtest.

To evaluate the change detectors: collect labelled polygons dated to the analysis window,
split by spatial block (not by pixel), report the metrics above next to a simple NDVI-difference
baseline, and record dataset, preprocessing and metrics in `model_registry`.

Deep models (U-Net, Siamese, TCN) are deliberately not implemented until such labels exist.
