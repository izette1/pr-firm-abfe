import geopandas as gpd, numpy as np
import build_tiles as bt
df = gpd.read_file('/home/claude/rq/rios_quebradas.shp', engine='pyogrio')
m1, m2 = df.MINOR1, df.MINOR2
cls = np.select(
    [(m1 == 412) & (m2 == 610), m1 == 412, m1 == 414, m1.isin([605, 606]), m1.isin([200, 201, 202, 203, 204])],
    ['Stream, intermittent', 'Stream', 'Ditch or canal', 'River bank (double-line river)', 'Shoreline / water body edge'],
    default='Other hydrographic feature')
df['CLASS'] = cls
df['DLG_CODE'] = df.MAJOR1.astype(str).str.zfill(3) + '-' + m1.astype(str).str.zfill(4) + np.where(m2 > 0, '/' + m2.astype(str).str.zfill(4), '')
print(df.CLASS.value_counts().to_dict())
bt.MINZ['rios_quebradas'] = 7
bt.build({'rios_quebradas': bt.clean(df, ['NAME', 'CLASS', 'DLG_CODE'])}, 'out/rios_quebradas.pmtiles')
