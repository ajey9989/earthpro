# Algorithms

Composites: up to `max_scenes` HLS scenes per year (favouring coverage and low cloud), Fmask
cloud/shadow/snow removed, per-pixel median.

| Analysis | Method | Defaults |
|---|---|---|
| Vegetation | NDVI z-score against the same window in previous years; decline needs baseline vegetation, z and absolute drop; land now under water is reported separately | z ≤ −2, Δ ≤ −0.15, baseline NDVI ≥ 0.4, std floor 0.05 |
| Water | MNDWI mask; permanent water = wet in most observed baseline years; gain and loss | MNDWI > 0 |
| Flood | New water excluding steep slopes (Copernicus DEM) | slope ≤ 5° |
| Climate | Window rainfall and temperature against up to 10 previous years; z-scores; longest dry spell | needs ≥ 80 % daily coverage and 3 years |
| Habitat | NDVI patches, graph connectivity, least-cost corridor between the two largest | NDVI ≥ 0.6, patch ≥ 5 ha, gap ≤ 300 m |
| Infrastructure | OSM road length and buildings within a buffer of change polygons | 100 m |
| Wildlife | Counts by species, class and month | threatened records never mapped |
| Forecast | Last value, historical mean, linear trend; lowest rolling-origin MAE; 80 % empirical error interval | ≥ 6 values |
| Simulation | Remove largest habitat patches, or buffer current water | geometric what-if, not physical modelling |

Thresholds are reasonable starting points and have **not** been validated against field data.
