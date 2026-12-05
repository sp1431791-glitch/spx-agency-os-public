# kb-free-maps-stack
Use when: reference for free maps stack (copied from our own verified knowledge note roles/knowledge/free-maps-stack.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# Free maps stack (verified live from our sandbox, 2026-12-02)
- Tiles: Esri World Imagery + Reference labels (satellite), OSM standard tiles (street, every lane at z19). OSM tile policy: fine for a personal dashboard, not heavy commercial use.
- Routing: Valhalla at valhalla1.openstreetmap.de (FOSSGIS) - POST /route, CORS open, drive/walk/bike/scooter, turn-by-turn in English AND Hindi (hi-IN tested). Backup: OSRM demo (router.project-osrm.org, routing.openstreetmap.de foot/bike). OSRM wiki: demo servers are for reasonable NON-COMMERCIAL use, max 1 req/s, no uptime guarantee. No live traffic anywhere: times are estimates.
- Geocoding: Photon (photon.komoot.io) for autocomplete, Nominatim for reverse lookup/fallback (policy: 1 req/s, identify app).
- Limits: all keyless public servers - a CLIENT-FACING product needs self-hosting or a paid/own-key provider; do not ship this to a client at volume.
