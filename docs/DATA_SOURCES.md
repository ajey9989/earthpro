# Data sources

Generated from the adapter metadata.

## NASA Harmonized Landsat and Sentinel-2 (HLS v2.0)

- Key: `nasa_hls`
- https://hls.gsfc.nasa.gov/
- Licence: NASA open data policy; contains modified Copernicus Sentinel data
- Attribution: NASA LP DAAC HLS v2.0; access via Microsoft Planetary Computer
- Limitations: 30 m pixels; optical only, so clouds and shadows cause gaps; residual sensor differences remain after harmonisation.
- Credentials: none

## NASA POWER daily meteorology

- Key: `nasa_power`
- https://power.larc.nasa.gov/
- Licence: NASA open data
- Attribution: NASA Langley Research Center POWER Project
- Limitations: Model reanalysis on a ~0.5 degree grid: regional context only, not a rain-gauge measurement inside the study area.
- Credentials: none

## NASA GPM IMERG daily

- Key: `nasa_gpm`
- https://gpm.nasa.gov/
- Licence: NASA open data
- Attribution: NASA GES DISC, GPM IMERG
- Limitations: ~0.1 degree grid; only granule metadata is ingested.
- Credentials: EARTHDATA_TOKEN (download only)

## Copernicus DEM GLO-30

- Key: `copernicus_dem`
- https://registry.opendata.aws/copernicus-dem/
- Licence: Copernicus DEM free-of-charge licence
- Attribution: (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA
- Limitations: Surface model (includes canopy and buildings), so slope under forest is approximate.
- Credentials: none

## Global Biodiversity Information Facility

- Key: `gbif`
- https://www.gbif.org/
- Licence: Per record: CC0, CC BY or CC BY-NC (stored with each record)
- Attribution: GBIF.org occurrence search; cite contributing datasets
- Limitations: Opportunistic records with strong observer bias. Absence of records is not evidence that a species is absent.
- Credentials: none

## OpenStreetMap (Overpass API)

- Key: `openstreetmap`
- https://www.openstreetmap.org/
- Licence: ODbL 1.0
- Attribution: (c) OpenStreetMap contributors
- Limitations: Volunteer-mapped: coverage is incomplete and reflects the present map, not the analysis period. The public server is often busy.
- Credentials: none

## Global Forest Watch tree-cover loss (Hansen/UMD)

- Key: `global_forest_watch`
- https://www.globalforestwatch.org/
- Licence: CC BY 4.0
- Attribution: Hansen/UMD/Google/USGS/NASA, via Global Forest Watch
- Limitations: Annual product; loss includes plantation harvest and fire and is not equivalent to deforestation.
- Credentials: GFW_API_KEY

## Wildlife Insights (CSV export)

- Key: `wildlife_insights`
- https://www.wildlifeinsights.org/
- Licence: Per project (recorded from the export)
- Attribution: Wildlife Insights project owners
- Limitations: Camera traps sample specific points; no movement tracking.
- Credentials: Manual export by an authorised user

## Status
The 3D globe shows a night-lights image for orientation only; it is not analysis data.

Used by investigations: HLS, POWER, Copernicus DEM, GBIF, OpenStreetMap. GPM is metadata only.
Global Forest Watch (needs a key) and Wildlife Insights (manual CSV) have not been run against
real services or exports. The satellite basemap in the UI is the EOX 2016 cloudless mosaic
(CC BY 4.0) and is for orientation only, not analysis.
