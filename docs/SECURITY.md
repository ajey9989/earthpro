# Security

- Passwords: Argon2id. Access tokens: 15-minute JWT. Refresh tokens: random, stored hashed,
  rotated on use; reuse revokes every session of that user.
- Roles enforced server-side; other users' objects return 404.
- Login and register are limited to 20 requests per minute per client (in-process memory, so it
  is per instance).
- Key actions are written to `audit_logs`.
- WebSocket token is sent as the first message, never in the URL.
- Geometry is validated and size-limited; external data is parsed into typed models; map popups
  use `textContent`.
- Threatened species coordinates are coarsened on ingestion and never mapped.
- Secrets live only in `.env` (git-ignored). Production refuses to start with a weak `JWT_SECRET`.
- The browser keeps the refresh token in localStorage. An XSS bug would expose it; an httpOnly
  cookie with CSRF protection is the stronger design for a public deployment.

## Third-party assets
The landing page loads its planet model and textures from `api.getlayers.ai` (from the supplied
design concept) and the DRACO decoder from `gstatic.com`. **The licence of the planet assets is
unknown.** Confirm it, or replace them, before publishing.

The Earth-map globe textures (`frontend/public/textures`) are the NASA-derived example images
from the `three-globe` library (MIT).

## If a database password is exposed
Reset the role password in the Neon console and update `.env`.
