# Limitations

## Science
- Thresholds are not validated against field data. No accuracy is claimed.
- Optical imagery only: cloud hides events, including flood peaks. No Sentinel-1 radar.
- "Habitat" means dense green vegetation, which includes plantations.
- Climate data is a coarse reanalysis grid, not local rain gauges.
- Occurrence records reflect where people looked. Absence means nothing.
- OpenStreetMap is current-day and incomplete.
- No trained ML models; no U-Net, Siamese or temporal networks (no labelled data).

## Product
- GPM rainfall: metadata only. Global Forest Watch and Wildlife Insights: written, never run
  against real services or exports.
- The optional language-model summary has not been run against the live API.
- Alerts appear in the app only; no email or webhook delivery.
- No Playwright end-to-end suite. The browser check was a scripted manual pass.
- Rate limiting is per process.
- Inline jobs are lost if the server restarts.
- Reloading in the middle of a token refresh can still end the session.
- A run over about 1,000 ha took about 4 minutes, mostly reading imagery.

## Deployment
- Both images build and the backend container starts; the full Compose stack, the Celery
  profile and the CI workflow have **not been run locally**.
- Not deployed to any cloud host. The database can be Neon; the app itself runs where you start it.

## Assets
- The licence of the landing-page planet model and textures is unknown. See SECURITY.md.
- Without WebGL or those assets the page shows its plain background.
