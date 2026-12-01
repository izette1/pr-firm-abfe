import geopandas as gpd, shapely, time
t=time.time()
a=gpd.read_file('/mnt/user-data/uploads/FIRM/Hosted_ABFE.shp').to_crs(32161)
b=gpd.read_file('/mnt/user-data/uploads/FIRM/ABFE_02.shp').to_crs(32161)
ga=shapely.make_valid(shapely.set_precision(a.geometry.values,0.01)); gb=shapely.make_valid(shapely.set_precision(b.geometry.values,0.01))
ua=shapely.union_all(ga); ub=shapely.union_all(gb)
inter=ua.intersection(ub); ring=ub.difference(ua); out1=ua.difference(ub)
print('1%% %.0f km2 | 0.2%% %.0f km2 | 1%% inside 0.2%%: %.1f%% | 0.2%%-only %.0f km2 | 1%% outside 0.2%% %.1f km2' % (ua.area/1e6, ub.area/1e6, 100*inter.area/ua.area, ring.area/1e6, out1.area/1e6), flush=True)
r=gpd.GeoDataFrame({'geometry':[ring]},crs=32161).explode(index_parts=False)
r=r[r.area>25]
r.to_file('ring.gpkg'); print('saved', len(r), time.time()-t)
