# pr-firm-abfe

Interactive, mobile-friendly map of Puerto Rico's effective FEMA FIRM and the 2018 Advisory Base Flood Elevations (ABFE).

**Layers**
- `S_FLD_HAZ_AR`: FIRM flood zones, colored by `FLD_ZONE`, `ZONE_SUBTY`, `SFHA_TF` or `STATIC_BFE`
- ABFE 1% (JP `Hosted/ABFE`) and ABFE 0.2% (JP `ABFE_02pct`), colored by zone or elevation
- Other FIRM layers: `S_BFE`, `S_XS` (joined to `L_XS_ELEV`), `S_FLD_HAZ_LN`, `S_WTR_LN`, `S_LEVEE`, `S_GEN_STRUCT`, `S_PROFIL_BASLN`, `S_CST_TSCT_LN`, `S_TSCT_BASLN`, `S_STN_START`, `S_FIRM_PAN`, `S_LOMR`, `S_POL_AR`, `S_BASE_INDEX`, `S_SUBMITTAL_INFO`

**Data**
- Ríos y quebradas: USGS 1:20,000 Digital Line Graph (DLG) hydrography for Puerto Rico (digitized 1988–90 by the USGS Caribbean District from the 7.5-minute topographic quadrangles)
- FEMA FIRM database 72000C, 12/16/2021 (FIRM elevations in meters, MSL)
- JP ABFE services, 2026 (elevations in meters, PRVD02)

Tiles are PMTiles in `data/`, built with `build_tiles.py`. The site is static and runs on GitHub Pages (Settings → Pages → Deploy from branch → `main` / root).

Visualization by Dr. Luisa I. Feliciano-Cruz, Department of Civil Engineering and Surveying, University of Puerto Rico at Mayagüez (UPRM).

**Not an official product.** This map is not produced, provided or endorsed by FEMA or the Junta de Planificación, and it is not a flood zone determination. For official maps, use FEMA's Flood Map Service Center (https://msc.fema.gov) and the JP.
