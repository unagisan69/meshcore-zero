"""Shared north-up geometry; basemap features and node markers use one projection."""
import math

RADIUS=6378137.0
MERCATOR_LIMIT=85.05112878

def mercator(centre,point):
    """Web Mercator offset in approximate ground metres at the centre latitude."""
    lat,lon=point;clat,clon=centre
    if abs(lat)>MERCATOR_LIMIT or abs(clat)>MERCATOR_LIMIT:raise ValueError('Street maps are unavailable near the poles; use Radar')
    factor=math.cos(math.radians(clat))
    y=lambda value:math.log(math.tan(math.pi/4+math.radians(value)/2))
    return (RADIUS*math.radians((lon-clon+180)%360-180)*factor,
            RADIUS*(y(clat)-y(lat))*factor)

def bounds(centre,radius_km):
    lat,lon=centre
    if abs(lat)>80:raise ValueError('Download a street map between 80°S and 80°N')
    dy=radius_km/111.195;dx=dy/math.cos(math.radians(lat))
    west,east=lon-dx,lon+dx;south,north=max(-85,lat-dy),min(85,lat+dy)
    # Outward grid rounding avoids sending the exact selected/GPS centre.
    south=math.floor(south*100)/100;north=math.ceil(north*100)/100
    west=math.floor(west*100)/100;east=math.ceil(east*100)/100
    if west < -180:return [(south,west+360,north,180),(south,-180,north,east)]
    if east > 180:return [(south,west,north,180),(south,-180,north,east-360)]
    return [(south,west,north,east)]

def contains(boxes,point):
    return any(s<=point[0]<=n and w<=point[1]<=e for s,w,n,e in boxes)
