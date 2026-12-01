"""Build PMTiles vector tiles for the PR FIRM / ABFE viewer.

Inputs: FEMA FIRM database 72000C (2021-12-16) shapefiles + JP ABFE 1% and 0.2% exports.
Outputs: out/firm.pmtiles, out/abfe1.pmtiles, out/abfe02.pmtiles
"""
import gzip, math, sys, time
import numpy as np, pandas as pd, geopandas as gpd, shapely
from shapely.geometry import box
import mapbox_vector_tile as mvt
from pmtiles.writer import Writer
from pmtiles.tile import zxy_to_tileid, TileType, Compression

FIRM = "/mnt/user-data/uploads/FIRM/"
MAYA = "/mnt/user-data/uploads/72000C_20211216_MAYA/"
OUT = "out/"
WORLD = 20037508.342789244
NODATA = (-9999, -8888)


def clean(df, keep):
    df = df[keep + ["geometry"]].copy()
    for c in keep:
        if df[c].dtype.kind == "f":
            df[c] = df[c].where(~df[c].isin(NODATA)).round(2)
        elif df[c].dtype == object:
            df[c] = df[c].where(~df[c].isin(["", " ", "NP"]), None)
    df = df.to_crs(3857)
    df = df[~df.geometry.is_empty & df.geometry.notna()]
    return df.reset_index(drop=True)


def read(path, keep, rename=None):
    df = gpd.read_file(path, engine="pyogrio")
    if rename:
        df = df.rename(columns=rename)
    return clean(df, keep)


def load_firm():
    L = {}
    L["S_FLD_HAZ_AR"] = read(MAYA + "S_FLD_HAZ_AR.shp",
        ["FLD_AR_ID", "FLD_ZONE", "ZONE_SUBTY", "SFHA_TF", "STATIC_BFE", "DEPTH", "LEN_UNIT", "V_DATUM", "SOURCE_CIT"])
    xs = gpd.read_file(FIRM + "S_XS.shp", engine="pyogrio")
    el = pd.read_csv(FIRM + "tables/L_XS_ELEV.csv", encoding="utf-8-sig")[["XS_LN_ID", "WSEL"]]
    xs = xs.merge(el, on="XS_LN_ID", how="left")
    L["S_XS"] = clean(xs, ["XS_LN_ID", "WTR_NM", "STREAM_STN", "XS_LTR", "XS_LN_TYP", "WSEL_REG", "WSEL", "LEN_UNIT", "V_DATUM", "SOURCE_CIT"])
    L["S_BFE"] = read(FIRM + "S_BFE.shp", ["BFE_LN_ID", "ELEV", "LEN_UNIT", "V_DATUM", "SOURCE_CIT"])
    L["S_FLD_HAZ_LN"] = read(FIRM + "S_FLD_HAZ_LN.shp", ["LN_TYP", "SOURCE_CIT"])
    L["S_WTR_LN"] = read(FIRM + "S_WTR_LN.shp", ["WTR_NM", "SOURCE_CIT"])
    L["S_LEVEE"] = read(FIRM + "S_LEVEE.shp", ["LEVEE_NM", "LEVEE_TYP", "WTR_NM", "BANK_LOC", "OWNER", "SOURCE_CIT"])
    L["S_GEN_STRUCT"] = read(FIRM + "S_GEN_STRUCT.shp", ["STRUCT_TYP", "STRUCT_NM", "WTR_NM", "LOC_DESC", "SOURCE_CIT"])
    L["S_PROFIL_BASLN"] = read(FIRM + "S_PROFIL_BASLN.shp", ["WTR_NM", "SEGMT_NAME", "WATER_TYP", "R_ST_DESC", "R_END_DESC", "SOURCE_CIT"])
    L["S_TSCT_BASLN"] = read(FIRM + "S_TSCT_BASLN.shp", ["TBASE_TYP", "WTR_NM", "V_DATUM", "SOURCE_CIT"])
    L["S_CST_TSCT_LN"] = read(FIRM + "S_CST_TSCT_LN.shp", ["TRAN_NO", "WTR_NM", "METHOD", "SHORE_TYP", "LOC_DESC", "SOURCE_CIT"])
    L["S_STN_START"] = read(FIRM + "S_STN_START.shp", ["START_ID", "START_DESC", "SOURCE_CIT"])
    L["S_FIRM_PAN"] = read(FIRM + "S_FIRM_PAN.shp", ["FIRM_PAN", "PANEL", "SUFFIX", "EFF_DATE", "PANEL_TYP", "SCALE"])
    L["S_LOMR"] = read(FIRM + "S_LOMR.shp", ["CASE_NO", "EFF_DATE", "STATUS", "SOURCE_CIT"])
    L["S_POL_AR"] = read(FIRM + "S_POL_AR.shp", ["POL_NAME1", "CID", "COMM_NO", "ANI_TF"])
    L["S_BASE_INDEX"] = read(FIRM + "S_BASE_INDEX.shp", ["BASE_ID", "FILENAME", "BASE_DATE", "SOURCE_CIT"])
    L["S_SUBMITTAL_INFO"] = read(FIRM + "S_SUBMITTAL_INFO.shp", ["CASE_NO", "CASE_DESC", "STUDY_TYP", "EFF_DATE", "HYDRO_MDL", "HYDRA_MDL"])
    return L


# zoom range per layer (min zoom); max is always ZMAX, MapLibre overzooms beyond it
ZMAX = 14
MINZ = {"S_FLD_HAZ_AR": 7, "S_FIRM_PAN": 7, "S_POL_AR": 7, "S_BASE_INDEX": 8, "S_LOMR": 7, "S_SUBMITTAL_INFO": 7,
        "S_WTR_LN": 9, "S_FLD_HAZ_LN": 11, "S_LEVEE": 10, "S_PROFIL_BASLN": 10, "S_TSCT_BASLN": 10,
        "S_CST_TSCT_LN": 11, "S_XS": 11, "S_BFE": 11, "S_GEN_STRUCT": 12, "S_STN_START": 11,
        "abfe1": 7, "abfe02": 7}


def tile_bounds(z, x, y):
    n = 2 ** z; size = 2 * WORLD / n
    minx = -WORLD + x * size; maxy = WORLD - y * size
    return minx, maxy - size, minx + size, maxy


def tile_range(bounds, z):
    n = 2 ** z; size = 2 * WORLD / n
    x0 = int((bounds[0] + WORLD) // size); x1 = int((bounds[2] + WORLD) // size)
    y0 = int((WORLD - bounds[3]) // size); y1 = int((WORLD - bounds[1]) // size)
    return range(max(x0, 0), min(x1, n - 1) + 1), range(max(y0, 0), min(y1, n - 1) + 1)


def props(row, cols):
    out = {}
    for c in cols:
        v = row[c]
        if v is None or (isinstance(v, float) and math.isnan(v)):
            continue
        if isinstance(v, (np.integer,)): v = int(v)
        elif isinstance(v, (np.floating,)): v = float(v)
        elif not isinstance(v, (int, float, str)): v = str(v)
        out[c] = v
    return out


def build(layers, outfile):
    t0 = time.time()
    prepared = {}
    for name, df in layers.items():
        cols = [c for c in df.columns if c != "geometry"]
        prepared[name] = (df, cols, [props(r, cols) for _, r in df[cols].iterrows()])
    tiles = {}
    for z in range(min(MINZ[n] for n in layers), ZMAX + 1):
        res = 2 * WORLD / (256 * 2 ** z)  # m per pixel at 256-px tiles
        for name, (df, cols, P) in prepared.items():
            if z < MINZ[name]:
                continue
            geom = df.geometry.values
            if z < ZMAX:
                geom = shapely.simplify(geom, res * 0.6, preserve_topology=True)
            else:
                geom = shapely.simplify(geom, res * 0.1, preserve_topology=True)
            tree = shapely.STRtree(geom)
            gb = shapely.total_bounds(geom)
            xr, yr = tile_range(gb, z)
            for x in xr:
                for y in yr:
                    b = tile_bounds(z, x, y)
                    buf = (b[2] - b[0]) * 16 / 4096
                    idx = tree.query(box(*b))
                    if len(idx) == 0:
                        continue
                    clipped = shapely.clip_by_rect(geom[idx], b[0] - buf, b[1] - buf, b[2] + buf, b[3] + buf)
                    feats = []
                    for i, g in zip(idx, clipped):
                        if g is None or g.is_empty:
                            continue
                        if g.geom_type == "GeometryCollection":
                            parts = [p for p in g.geoms if p.geom_type in ("Polygon", "MultiPolygon", "LineString", "MultiLineString", "Point")]
                            if not parts: continue
                            g = parts[0] if len(parts) == 1 else shapely.union_all(parts)
                        if g.geom_type in ("Polygon", "MultiPolygon") and g.area < (res * res * 0.25) and z < ZMAX:
                            continue
                        feats.append({"geometry": g, "properties": P[i]})
                    if feats:
                        tiles.setdefault((z, x, y), []).append({"name": name, "features": feats})
        print(f"  z{z} done, {len(tiles)} tiles so far, {time.time()-t0:.0f}s", flush=True)
    with open(outfile, "wb") as f:
        w = Writer(f)
        for (z, x, y) in sorted(tiles, key=lambda k: zxy_to_tileid(*k)):
            b = tile_bounds(z, x, y)
            data = mvt.encode(tiles[(z, x, y)], default_options={"quantize_bounds": b, "extents": 4096, "y_coord_down": False})
            w.write_tile(zxy_to_tileid(z, x, y), gzip.compress(data))
        allb = np.array([shapely.total_bounds(d.geometry.values) for d, _, _ in prepared.values()])
        b = gpd.GeoSeries([box(allb[:, 0].min(), allb[:, 1].min(), allb[:, 2].max(), allb[:, 3].max())], crs=3857).to_crs(4326).total_bounds
        e7 = lambda v: int(v * 1e7)
        w.finalize(
            {"tile_type": TileType.MVT, "tile_compression": Compression.GZIP,
             "min_zoom": min(MINZ[n] for n in layers), "max_zoom": ZMAX,
             "min_lon_e7": e7(b[0]), "min_lat_e7": e7(b[1]), "max_lon_e7": e7(b[2]), "max_lat_e7": e7(b[3]),
             "center_zoom": 9, "center_lon_e7": e7((b[0] + b[2]) / 2), "center_lat_e7": e7((b[1] + b[3]) / 2)},
            {"vector_layers": [{"id": n, "fields": {c: "String" for c in prepared[n][1]}} for n in prepared]},
        )
    print(outfile, f"{len(tiles)} tiles", f"{time.time()-t0:.0f}s")


if __name__ == "__main__":
    import os; os.makedirs(OUT, exist_ok=True)
    which = sys.argv[1:] or ["abfe1", "abfe02", "firm"]
    if "abfe1" in which:
        build({"abfe1": read(FIRM + "Hosted_ABFE.shp", ["fld_zone", "st_bfe_m"])}, OUT + "abfe1.pmtiles")
    if "abfe02" in which:
        build({"abfe02": read(FIRM + "ABFE_02.shp", ["FLD_ZONE", "ST_BFE_m", "Depth_m", "V_DATUM", "FLD_ZN_2PC"])}, OUT + "abfe02.pmtiles")
    if "firm" in which:
        build(load_firm(), OUT + "firm.pmtiles")
