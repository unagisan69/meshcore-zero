"""One bounded, device-local OSM street-map extract; no raster tile scraping."""
import asyncio
import gzip
import json
import math
import os
import shutil
from pathlib import Path
import tempfile
import threading
import time
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from .map_geometry import bounds,contains

ENDPOINT='https://overpass.private.coffee/api/interpreter'
SOURCES={'auto':'Auto (regional)','global':'Global · Private.coffee','na':'North America','ca':'Central America',
    'sa':'South America','eu':'Europe','as':'Asia','af':'Africa','oc':'Oceania'}

def service(centre,source='auto'):
    if not isinstance(source,str) or source not in SOURCES:raise ValueError('Unknown map provider region')
    if source=='auto':
        lat,lon=centre
        if lon<-30:
            source='oc' if lat<-10 and lon<-100 else 'ca' if 5<=lat<18 and -95<lon<-77 else 'sa' if lat<13 else 'na'
        elif lat<-10 and lon>100:source='oc'
        elif 35<=lat and -25<lon<45:source='eu'
        elif -36<=lat<35 and -20<=lon<=50:source='af'
        elif lon>=35:source='as'
        else:source='global'
    path='api' if source=='eu' else 'api-'+source
    return (ENDPOINT if source=='global' else 'https://ovp.dresel.systems/'+path+'/interpreter'),source

RADII=(1,5,10,25)
MAX_BYTES=16*1024*1024
MAX_POINTS=150000
MAX_FEATURES=15000
ATTRIBUTION='© OpenStreetMap contributors · ODbL'

def valid_point(point):
    return (isinstance(point,(list,tuple)) and len(point)==2 and
        all(type(v) in (float,int) and math.isfinite(v) for v in point) and -90<=point[0]<=90 and -180<=point[1]<=180)

def query(boxes):
    parts=[]
    for box in boxes:
        area='('+','.join(f'{v:.6f}' for v in box)+')'
        parts.extend([f'way[highway~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|service|pedestrian|track|path|footway|cycleway)(_link)?$"]{area};',
            f'way[natural=water]{area};',f'way[natural=coastline]{area};',f'way[waterway~"^(river|canal|stream)$"]{area};',
            f'node[place~"^(city|town|village|hamlet|suburb)$"]{area};'])
    return '[out:json][timeout:25][maxsize:33554432];('+''.join(parts)+');out geom;'

def convert(data,centre,radius):
    if not isinstance(data,dict) or data.get('remark') or not isinstance(data.get('elements'),list):raise ValueError('Map provider could not complete this area; try a smaller area later')
    features=[];count=0;boxes=bounds(centre,radius)
    for item in data['elements']:
        if len(features)>=MAX_FEATURES:raise ValueError('Area is too detailed; choose a smaller radius')
        if not isinstance(item,dict):continue
        tags=item.get('tags',{})
        if not isinstance(tags,dict):continue
        name=tags.get('name','')
        name=''.join(c for c in name if c.isprintable())[:80] if isinstance(name,str) else ''
        if item.get('type')=='node' and tags.get('place'):
            point=[item.get('lat'),item.get('lon')]
            if valid_point(point) and contains(boxes,point):
                count+=1
                if count>MAX_POINTS:raise ValueError('Area is too detailed; choose a smaller radius')
                features.append({'kind':'place','name':name,'points':[point]})
            continue
        highway=tags.get('highway','')
        if not isinstance(highway,str):continue
        kind='major' if highway.split('_link')[0] in ('motorway','trunk','primary','secondary','tertiary') else 'road' if highway else 'coastline' if tags.get('natural')=='coastline' else 'water' if tags.get('natural')=='water' else 'river' if tags.get('waterway') else None
        if not kind or item.get('type')!='way':continue
        # Split incomplete geometry; never draw a shortcut across missing points.
        segments=[];points=[]
        for point in item.get('geometry',[]):
            p=[point.get('lat'),point.get('lon')] if isinstance(point,dict) else None
            if not valid_point(p):
                if len(points)>1:segments.append(points)
                points=[];continue
            count+=1
            if count>MAX_POINTS:raise ValueError('Area is too detailed; choose a smaller radius')
            if not points or p!=points[-1]:points.append(p)
        if len(points)>1:segments.append(points)
        for points in segments:
            # Closed water rings only; incomplete rings stay outlines.
            features.append({'kind':kind,'name':name,'points':points,'closed':kind=='water' and points[0]==points[-1]})
        if len(features)>MAX_FEATURES:raise ValueError('Area is too detailed; choose a smaller radius')
    if not features:raise ValueError('No street-map data found in this area; previous map kept')
    return {'format':1,'centre':list(centre),'radius_km':radius,'bounds':boxes,'created':int(time.time()),
        'attribution':ATTRIBUTION,'features':features}

def download(centre,radius,progress,cancel,source='auto'):
    body=urlencode({'data':query(bounds(centre,radius))}).encode()
    endpoint,source=service(centre,source)
    request=Request(endpoint,data=body,headers={'User-Agent':'MeshCore-Zero-offline-maps/1.0 (+https://github.com/unagisan69/meshcore-zero)','Content-Type':'application/x-www-form-urlencoded','Accept':'application/json'})
    with urlopen(request,timeout=40) as response:
        if not response.url.startswith('https://'):raise ValueError('Secure map download required')
        chunks=[];size=0
        while True:
            if cancel.is_set():raise ValueError('Map download cancelled')
            block=response.read(65536)
            if not block:break
            size+=len(block)
            if size>MAX_BYTES:raise ValueError('Map exceeds 16 MiB; choose a smaller area')
            chunks.append(block);progress(size)
    if cancel.is_set():raise ValueError('Map download cancelled')
    try:data=json.loads(b''.join(chunks))
    except (ValueError,UnicodeError):raise ValueError('Map provider returned an incomplete response; previous map kept') from None
    pack=convert(data,centre,radius);pack['provider']=source;return pack

async def run_download(centre,radius,progress,cancel,source='auto'):
    # A blocked network read must not make closing the app wait for the executor.
    loop=asyncio.get_running_loop();future=loop.create_future()
    def complete(result,error):
        if future.done():return
        if error:future.set_exception(error)
        else:future.set_result(result)
    def worker():
        try:result,error=download(centre,radius,progress,cancel,source),None
        except Exception as exc:result,error=None,exc
        try:loop.call_soon_threadsafe(complete,result,error)
        except RuntimeError:pass  # The app has already exited.
    threading.Thread(target=worker,name='offline-map-download',daemon=True).start()
    try:return await future
    finally:cancel.set()

def validate_pack(pack):
    if (not isinstance(pack,dict) or pack.get('format')!=1 or not valid_point(pack.get('centre')) or
        type(pack.get('radius_km')) is not int or pack['radius_km'] not in RADII or
        type(pack.get('created')) is not int or pack['created']<=0 or
        not isinstance(pack.get('features'),list) or not 0<len(pack['features'])<=MAX_FEATURES):raise ValueError('Invalid offline map')
    count=0
    for feature in pack['features']:
        if (not isinstance(feature,dict) or feature.get('kind') not in ('major','road','river','water','coastline','place') or
            not isinstance(feature.get('name'),str) or len(feature['name'])>80 or
            not isinstance(feature.get('points'),list) or not feature['points']):raise ValueError('Invalid offline map feature')
        count+=len(feature['points'])
        if count>MAX_POINTS or not all(valid_point(p) for p in feature['points']):raise ValueError('Invalid offline map coordinates')
    pack['bounds']=bounds(pack['centre'],pack['radius_km'])
    return pack

class OfflineMaps:
    def __init__(self,ui):
        self.ui=ui;self.path=ui.store.directory/'maps'/'area.json.gz';self.pack=None;self.stamp=None;self.task=None
        self.state='idle';self.message='';self.received=0;self.cancel=threading.Event();self.last_attempt=float('-inf')
    def load(self):
        stamp=None
        try:
            stat=self.path.stat();stamp=(stat.st_mtime_ns,stat.st_size)
            if self.stamp==stamp:return self.pack
            with gzip.open(self.path,'rb') as f:raw=f.read(MAX_BYTES+1)
            if len(raw)>MAX_BYTES:raise ValueError()
            pack=json.loads(raw)
            validate_pack(pack);self.pack=pack;self.stamp=stamp
        except (OSError,ValueError,TypeError,KeyError,AttributeError):self.pack=None;self.stamp=stamp
        return self.pack
    def snapshot(self):
        pack=self.load()
        return {'state':self.state,'message':self.message,'received':self.received,'limit':MAX_BYTES,
            'saved':{'centre':pack['centre'],'radius_km':pack['radius_km'],'created':pack['created'],
                     'bytes':self.path.stat().st_size,'features':len(pack['features'])} if pack else None,
            'attribution':ATTRIBUTION,'providers':SOURCES,'provider':self.ui.store.get('map_provider','auto')}
    def start(self,centre,radius,confirmed=False,source=None):
        if confirmed is not True:raise ValueError('Confirm sending the map area to the selected Overpass provider')
        if not valid_point(centre):raise ValueError('Set a GPS or manual map centre first')
        if type(radius) is not int or radius not in RADII:raise ValueError('Choose a 1, 5, 10 or 25 km radius')
        bounds(centre,radius)
        source=source if source is not None else self.ui.store.get('map_provider','auto');service(centre,source)
        if self.task and not self.task.done():raise ValueError('A map download is already running')
        if time.monotonic()-self.last_attempt<60:raise ValueError('Please wait a minute between map downloads')
        if shutil.disk_usage(self.ui.store.directory).free<MAX_BYTES*2:raise ValueError('Free at least 32 MiB of storage before downloading')
        self.last_attempt=time.monotonic();self.cancel=threading.Event();self.received=0;self.state='downloading';self.message='Downloading '+SOURCES[service(centre,source)[1]]+' map…';self.ui.store.set('map_provider',source)
        self.task=asyncio.create_task(self.work(tuple(centre),radius,source));self.ui.tasks.add(self.task);self.task.add_done_callback(self.ui.tasks.discard)
        return self.snapshot()
    async def work(self,centre,radius,source):
        temporary=None
        try:
            pack=await run_download(centre,radius,lambda n:setattr(self,'received',n),self.cancel,source)
            validate_pack(pack)
            raw=json.dumps(pack,separators=(',',':'),ensure_ascii=False).encode()
            if len(raw)>MAX_BYTES:raise ValueError('Map exceeds storage limit; choose a smaller area')
            self.path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            fd,temporary=tempfile.mkstemp(prefix='.area-',dir=self.path.parent)
            with os.fdopen(fd,'wb') as f:f.write(gzip.compress(raw));f.flush();os.fsync(f.fileno())
            os.replace(temporary,self.path);temporary=None;self.stamp=None;self.load()
            self.state='done';self.message='Offline map saved';self.ui.store.set('map_layer','street')
            self.ui.map_ui.saved_centre=True;self.ui.map_ui.manual_centre=False;self.ui.map_ui.zoom=None;self.ui.map_ui.street_cache=None
        except asyncio.CancelledError:
            self.cancel.set();self.state='cancelled';self.message='Download cancelled · previous map kept';raise
        except Exception as exc:
            self.state='error'
            if isinstance(exc,HTTPError):self.message='Map provider busy · try again later; previous map kept' if exc.code in (429,502,503,504) else f'Map provider refused download (HTTP {exc.code}); previous map kept'
            else:self.message=str(exc) if isinstance(exc,ValueError) else 'Map download failed · check Internet and try later; previous map kept'
        finally:
            if temporary:Path(temporary).unlink(missing_ok=True)
    def stop(self):
        self.cancel.set()
        if self.task and not self.task.done():self.task.cancel()
        self.state='cancelled';self.message='Download cancelled · previous map kept'
        return self.snapshot()
    def remove(self,confirmed=False):
        if confirmed is not True:raise ValueError('Confirm removing the saved map')
        if self.task and not self.task.done():raise ValueError('Wait for the current download to finish')
        self.path.unlink(missing_ok=True);self.pack=None;self.stamp=None;self.state='idle';self.message='Offline map removed';self.ui.store.set('map_layer','radar')
        return self.snapshot()
