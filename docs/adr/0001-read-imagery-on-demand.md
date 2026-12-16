# 0001 Read imagery on demand
**Decision:** read HLS COG windows from Microsoft Planetary Computer; store metadata only.
**Why:** no Earthdata credentials needed, tiny storage (fits a free database), real data.
**Cost:** runs depend on a third party and are slower than reading local files.
