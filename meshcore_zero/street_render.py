"""Minimal native street basemap. Marker coordinates use the same projection."""
from PIL import ImageDraw
from .map_geometry import mercator

def draw_streets(image,pack,centre,scale,text):
    d=ImageDraw.Draw(image);cx,cy=160,89;ratio=60/scale;labels=[]
    for kind in ('water','river','coastline','road','major','place'):
        for feature in pack['features']:
            if feature['kind']!=kind:continue
            points=[]
            for point in feature['points']:
                try:x,y=mercator(centre,point)
                except ValueError:continue
                points.append((cx+x*ratio,cy+y*ratio))
            if not points:continue
            if max(p[0] for p in points)<0 or min(p[0] for p in points)>320 or max(p[1] for p in points)<22 or min(p[1] for p in points)>151:continue
            color={'water':'#1f3b4a','river':'#355766','coastline':'#5b8a9b','road':'#34424d','major':'#617073','place':'#95a9b2'}[kind]
            if kind=='place':
                x,y=points[0]
                if 24<y<132 and 10<x<250 and not any(abs(y-ly)<13 and abs(x-lx)<90 for lx,ly in labels):
                    labels.append((x,y));text(x+2,y,feature['name'],color,8,False,90)
            elif len(points)>1:
                if kind=='water' and feature.get('closed'):d.polygon(points,fill=color)
                else:d.line(points,fill=color,width=1)
