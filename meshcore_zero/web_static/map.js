'use strict';
// North-up; saved street data is served by the device. Panning never contacts a map provider.
let mapData = null, mapZoom = null, mapPan = [0, 0], mapPicked = '', mapShown = '';
let mapMode = 'auto',mapLayer=null,streetPack=null,streetKey='',offlineOpen=false,mapRequest=0;
const MAP_SIZE = 600;
let mapWidth = MAP_SIZE,streetGeometry=null,mapFrame=0;
function scheduleMap(){if(!mapFrame)mapFrame=requestAnimationFrame(()=>{mapFrame=0;if(view==='map')drawMap();});}

function kilometres(from, to) {
  const rad = Math.PI / 180, a = from[0] * rad, b = to[0] * rad, d = ((to[1] - from[1] + 540) % 360 - 180) * rad;
  const h = Math.sin((b - a) / 2) ** 2 + Math.cos(a) * Math.cos(b) * Math.sin(d / 2) ** 2;
  return 6371.0088 * 2 * Math.asin(Math.sqrt(Math.min(1, h)));
}
const distance = km => km < 1 ? Math.round(km * 1000) + ' m' : (km < 10 ? km.toFixed(1) : Math.round(km)) + ' km';
function project(centre, point) {
  if (mapLayer === 'street' && streetPack && Math.abs(centre[0])<=85) {
    const rad=Math.PI/180,lat=Math.max(-85.05112878,Math.min(85.05112878,point[0])),clat=Math.max(-85.05112878,Math.min(85.05112878,centre[0]));
    const factor=Math.cos(clat*rad),north=v=>Math.log(Math.tan(Math.PI/4+v*rad/2));
    return [6378.137*((point[1]-centre[1]+540)%360-180)*rad*factor,6378.137*(north(clat)-north(lat))*factor];
  }
  const rad=Math.PI/180,a=centre[0]*rad,c=point[0]*rad,d=(point[1]-centre[1])*rad;
  const bearing=Math.atan2(Math.sin(d)*Math.cos(c),Math.cos(a)*Math.sin(c)-Math.sin(a)*Math.cos(c)*Math.cos(d));
  const km=kilometres(centre,point);return [Math.sin(bearing)*km,-Math.cos(bearing)*km];
}

function viewCentre(){
  const centre=mapCentre();if(!centre)return null;
  const radius=mapZoom||Number($('map-detail').dataset.radius)||5,scale=(MAP_SIZE/2-24)/radius;
  const x=-mapPan[0]/scale,y=-mapPan[1]/scale,rad=Math.PI/180,a=centre[0]*rad;
  let lat,lon;
  if(mapLayer==='street'&&streetPack&&Math.abs(centre[0])<=85){
    const factor=Math.cos(a),north=Math.log(Math.tan(Math.PI/4+a/2))-y/(6378.137*factor);
    lat=(2*Math.atan(Math.exp(north))-Math.PI/2)/rad;lon=centre[1]+x/(6378.137*factor)/rad;
  }else{
    const d=Math.hypot(x,y)/6371.0088,b=Math.atan2(x,-y);
    lat=Math.asin(Math.max(-1,Math.min(1,Math.sin(a)*Math.cos(d)+Math.cos(a)*Math.sin(d)*Math.cos(b))));
    lon=centre[1]+Math.atan2(Math.sin(b)*Math.sin(d)*Math.cos(a),Math.cos(d)-Math.sin(a)*Math.sin(lat))/rad;lat/=rad;
  }
  return [lat,(lon+540)%360-180];
}

function niceScale(km) {
  const base = 10 ** Math.floor(Math.log10(km));
  return [1, 1.5, 2, 3, 5, 7, 10].map(n => n * base).find(n => n >= km);
}
function mapCentre() {
  if (mapData.centre) return mapData.centre;
  const mid = values => { const sorted = [...values].sort((a, b) => a - b); return sorted[Math.floor(sorted.length / 2)]; };
  if(!mapData.nodes.length)return null;
  const reference=mapData.nodes[0].lon,lon=mid(mapData.nodes.map(n=>reference+(n.lon-reference+540)%360-180));
  return [mid(mapData.nodes.map(n=>n.lat)),(lon+540)%360-180];
}
function age(seconds) {
  if (seconds === null) return 'time unknown';
  if (seconds < 3600) return `${Math.round(seconds / 60)} min ago`;
  return seconds < 86400 ? `${Math.round(seconds / 3600)} h ago` : `${Math.round(seconds / 86400)} d ago`;
}
const kindOf = type => ({1: 'Person', 2: 'Repeater', 3: 'Room', 4: 'Sensor'})[type] || 'Other';
// Shape carries the type and fill carries freshness, so neither relies on color.
function symbol(type, x, y, stale) {
  const look = 'mark ring' + (stale ? ' stale' : '');
  if (type === 2) return svg('path', {d: `M${x} ${y - 8}l8 14h-16z`, class: look});
  if (type === 1) return svg('circle', {cx: x, cy: y, r: 6, class: look});
  return svg('rect', {x: x - 6, y: y - 6, width: 12, height: 12, class: look});
}
function drawMap() {
  const plot = $('map-plot'), centre = mapCentre();
  mapWidth = window.matchMedia('(min-width:900px)').matches ? 1100 : MAP_SIZE;
  plot.setAttribute('viewBox', `0 0 ${mapWidth} ${MAP_SIZE}`);
  if (!centre) { plot.replaceChildren(); $('map-detail').textContent = 'No nodes have shared a location yet.'; return; }
  const places = mapData.nodes.map(node => ({node, at: project(centre, [node.lat, node.lon])}));
  const spans = places.map(p => Math.hypot(...p.at)).sort((a, b) => a - b);
  // Fit most nodes; one distant or mistaken position should not flatten the rest.
  const fit = niceScale(Math.max(0.5, spans[Math.floor((spans.length - 1) * 0.6)] || 5) * 1.1);
  const street=mapLayer==='street'&&streetPack&&Math.abs(centre[0])<=85;
  const radius = mapZoom || (street ? streetPack.radius_km : fit), scale = (MAP_SIZE / 2 - 24) / radius;
  const px = at => [mapWidth / 2 + at[0] * scale + mapPan[0], MAP_SIZE / 2 + at[1] * scale + mapPan[1]];
  const origin = px([0, 0]), parts = [];
  if(street){
    const key=JSON.stringify([streetKey,centre]);
    if(!streetGeometry||streetGeometry.key!==key)streetGeometry={key,features:streetPack.features.map(feature=>{
      const points=feature.points.map(p=>project(centre,p));
      const box=points.reduce((b,p)=>[Math.min(b[0],p[0]),Math.min(b[1],p[1]),Math.max(b[2],p[0]),Math.max(b[3],p[1])],[Infinity,Infinity,-Infinity,-Infinity]);
      return {...feature,points,box};
    })};
    for(const kind of ['water','water-outline','river','coastline','road','major','place']){
      let path='';const labels=[];
      for(const feature of streetGeometry.features){
        if((feature.kind==='water'&&!feature.closed?'water-outline':feature.kind)!==kind)continue;
        const [left,top]=px(feature.box.slice(0,2)),[right,bottom]=px(feature.box.slice(2));
        if(right<0||left>mapWidth||bottom<0||top>MAP_SIZE)continue;
        const points=feature.points.map(px);
        if(!points.length)continue;
        const box=points.reduce((b,p)=>[Math.min(b[0],p[0]),Math.min(b[1],p[1]),Math.max(b[2],p[0]),Math.max(b[3],p[1])],[Infinity,Infinity,-Infinity,-Infinity]);
        if(box[2]<0||box[0]>mapWidth||box[3]<0||box[1]>MAP_SIZE)continue;
        if(kind==='place'){
          const [x,y]=points[0];if(labels.length<24&&!labels.some(p=>Math.abs(p[0]-x)<110&&Math.abs(p[1]-y)<18)){
            labels.push([x,y]);parts.push(svg('text',{x,y,class:'street-place'},feature.name));
          }
        }else path+=points.map((p,i)=>(i?'L':'M')+p[0].toFixed(1)+' '+p[1].toFixed(1)).join(' ')+(feature.closed?'Z':'');
      }
      if(path)parts.push(svg('path',{d:path,class:'street-'+kind}));
    }
    parts.push(svg('path',{d:`M18 ${MAP_SIZE-22}h${radius/2*scale}`,class:'grid'}),svg('text',{x:18,y:MAP_SIZE-29},distance(radius/2)));
  }
  for (const share of (street ? [] : [1 / 4, 1 / 2, 3 / 4, 1])) {
    parts.push(svg('circle', {cx: origin[0], cy: origin[1], r: radius * share * scale, class: 'grid'}));
    parts.push(svg('text', {x: origin[0] + 4, y: origin[1] - radius * share * scale + 12}, distance(radius * share)));
  }
  if (mapData.centre) parts.push(svg('path', {d: `M${origin[0] - 8} ${origin[1]}h16M${origin[0]} ${origin[1] - 8}v16`, class: 'you'}),
    svg('text', {x: origin[0] + 10, y: origin[1] + 16}, mapData.centre_is_position===false?'Map centre':'You'));
  parts.push(svg('text', {x: mapWidth / 2, y: 14, 'text-anchor': 'middle', class: 'strong'}, 'N'));
  const labels = [];
  let hidden = 0;
  for (const {node, at} of places) {
    const [x, y] = px(at);
    if (x < -10 || y < -10 || x > mapWidth + 10 || y > MAP_SIZE + 10) { hidden++; continue; }
    const group = svg('g', {tabindex: 0, role: 'button', 'aria-label': node.name + ', ' + kindOf(node.type), class: 'place' + (node.key === mapPicked ? ' picked' : '')});
    group.append(svg('circle', {cx: x, cy: y, r: 14, class: 'hit'}), symbol(node.type, x, y, node.stale));
    if (node.key === mapPicked || !labels.some(l => Math.abs(l[0] - x) < 110 && Math.abs(l[1] - y) < 16)) {
      labels.push([x, y]);
      const right = x > mapWidth - 120;
      group.append(svg('text', {x: x + (right ? -18 : 18), y: y + 4, 'text-anchor': right ? 'end' : 'start'}, node.name.length > 20 ? node.name.slice(0, 19) + '…' : node.name));
    }
    const pick = () => { mapPicked = node.key; drawMap(); };
    group.onclick = pick;
    group.onkeydown = event => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); pick(); $('map-plot').querySelector('.picked')?.focus(); } };
    parts.push(group);
  }
  plot.replaceChildren(...parts);
  const picked = mapData.nodes.find(node => node.key === mapPicked);
  $('map-detail').textContent = picked ? [picked.name, kindOf(picked.type), mapData.centre ? distance(kilometres(mapData.centre, [picked.lat, picked.lon])) + ' away' : '',
    `${picked.lat.toFixed(5)}, ${picked.lon.toFixed(5)}`, 'Position '+age(picked.age), 'Heard '+age(picked.heard_age), 'Advertised location · precision not reported'].filter(Boolean).join(' · ')
    : `${mapData.nodes.length} of ${mapData.total} nodes share a location` + (hidden ? ` · ${hidden} outside this view` : '');
  $('map-detail').dataset.radius = radius;
  if($('map-attribution')){
    const outside=street&&!streetPack.bounds.some(b=>centre[0]>=b[0]&&centre[0]<=b[2]&&centre[1]>=b[1]&&centre[1]<=b[3]);
    $('map-attribution').hidden=!street;
    $('map-coverage').textContent=mapLayer==='street'&&!streetPack?'No street map saved — use Offline maps.':outside?'Outside the downloaded area · nodes still show at their reported coordinates.':'';
  }
}
function zoomMap(factor) {
  const now = mapZoom || Number($('map-detail').dataset.radius) || 10, next = Math.min(20000, Math.max(0.1, now * factor));
  mapPan = mapPan.map(value => value * now / next);
  mapZoom = next;
  drawMap();
}
function fitMapNodes(){
  const centre=mapCentre();mapPan=[0,0];
  mapZoom=centre&&mapData.nodes.length?niceScale(Math.max(.5,...mapData.nodes.map(n=>Math.hypot(...project(centre,[n.lat,n.lon]))))*1.1):null;
  drawMap();
}
function buildMap() {
  const bar = element('div', 'bar');
  for (const [label, name, action] of [['+', 'Zoom in', () => zoomMap(0.5)], ['−', 'Zoom out', () => zoomMap(2)], ['Fit', 'Fit nodes', fitMapNodes]]) {
    const button = element('button', 'plain', label);
    button.type = 'button'; button.setAttribute('aria-label', name); button.onclick = action;
    bar.append(button);
  }
  const gps = element('button', 'plain', 'Use device GPS'); gps.id = 'map-gps'; gps.type = 'button';
  gps.onclick = async () => { mapMode = 'gps'; mapPan = [0,0]; mapZoom = null; mapShown = ''; await loadMap().catch(error => { $('notice').textContent = error.message; }); };
  bar.append(gps);
  const area=element('button','plain','Saved area');area.id='map-saved-area';area.type='button';area.onclick=async()=>{mapMode='saved';mapPan=[0,0];mapZoom=null;mapShown='';await loadMap().catch(e=>$('notice').textContent=e.message);};bar.append(area);
  for(const [layer,label] of [['radar','Radar'],['street','Street map']]){
    const b=element('button','plain',label);b.id='map-layer-'+layer;b.type='button';
    b.onclick=async()=>{try{await api('/api/map/layer',{layer});mapLayer=layer;mapZoom=null;mapPan=[0,0];mapShown='';await loadMap();}catch(e){$('notice').textContent=e.message;}};bar.append(b);
  }
  const offline=element('button','plain','Offline maps');offline.type='button';offline.onclick=()=>{offlineOpen=!offlineOpen;drawOfflineControls();};bar.append(offline);
  bar.append(element('small', '', '● Person  ▲ Repeater  ■ Other · hollow: position old/unknown'));
  const plot = svg('svg', {viewBox: `0 0 ${MAP_SIZE} ${MAP_SIZE}`, id: 'map-plot', 'aria-label': 'Node map, north up'});
  let drag = null;
  plot.onpointerdown = event => { drag = {at: [event.clientX, event.clientY], pan: mapPan, moved: false}; };
  plot.onpointermove = event => {
    if (!drag || !event.buttons) { drag = null; return; }
    const ratio = mapWidth / plot.getBoundingClientRect().width, dx = (event.clientX - drag.at[0]) * ratio, dy = (event.clientY - drag.at[1]) * ratio;
    if (!drag.moved && Math.hypot(dx, dy) < 5) return;
    if (!drag.moved) plot.setPointerCapture(event.pointerId);
    drag.moved = true;
    mapPan = [drag.pan[0] + dx, drag.pan[1] + dy];
    scheduleMap();
  };
  plot.onpointerup = () => { drag = null; };
  plot.addEventListener('wheel', event => { event.preventDefault(); zoomMap(event.deltaY > 0 ? 1.25 : 0.8); }, {passive: false});
  const detail = element('p'); detail.id = 'map-detail'; detail.setAttribute('role', 'status');
  const form = element('form', 'inline'), input = element('input'), button = element('button', '', 'Set my position');
  input.placeholder = 'Latitude, longitude (blank clears)'; input.maxLength = 50; input.setAttribute('aria-label', 'My latitude and longitude');
  form.append(input, button);
  form.onsubmit = async event => {
    event.preventDefault();
    try { await api('/api/position', {text: input.value}); mapMode = input.value.trim() ? 'manual' : 'auto'; mapPan = [0,0]; input.value = ''; $('notice').textContent = ''; mapShown = ''; await loadMap(); }
    catch (error) { $('notice').textContent = error.message; }
  };
  const source = element('p', 'empty'); source.id = 'map-source';
  const coverage=element('p','empty');coverage.id='map-coverage';
  const attribution=element('p','empty');attribution.id='map-attribution';
  const credit=element('a','','© OpenStreetMap contributors · ODbL');credit.href='https://www.openstreetmap.org/copyright';credit.target='_blank';credit.rel='noopener noreferrer';attribution.append(credit);
  const manager=element('div');manager.id='offline-map-controls';
  const pick=element('select');pick.setAttribute('aria-label','Select positioned node');
  pick.onchange=()=>{mapPicked=pick.value;drawMap();};pick.id='map-node-picker';
  $('content').replaceChildren(bar, manager, plot, detail, pick, coverage, attribution, source, form);
}
async function loadMap() {
  const mine=++mapRequest;
  if (mapMode === 'gps') await api('/api/map/gps', {});
  let data = await api('/api/map?mode=' + mapMode);
  if (view !== 'map'||mine!==mapRequest) return;
  const nextStreetKey=data.offline?.saved?JSON.stringify(data.offline.saved):'';
  if(nextStreetKey!==streetKey){
    const pack=nextStreetKey?await api('/api/map/streets'):null;
    if(view!=='map'||mine!==mapRequest)return;
    const replaced=mapData!==null&&!!nextStreetKey;
    streetPack=pack;streetKey=nextStreetKey;streetGeometry=null;
    if(replaced){
      mapMode='saved';mapPan=[0,0];mapZoom=null;
      data=await api('/api/map?mode=saved');
      if(view!=='map'||mine!==mapRequest)return;
    }
  }
  mapLayer=data.layer||mapLayer||'radar';
  const key = JSON.stringify([data.centre, data.source, data.total, data.layer,data.offline, data.nodes.map(n => ({...n, age: n.age === null ? null : Math.floor(n.age / 60),heard_age:n.heard_age===null?null:Math.floor(n.heard_age/60)}))]);
  if (key === mapShown && $('map-plot')) return;
  mapShown = key;
  mapData = data;
  if (!$('map-plot')) buildMap();
  for(const layer of ['radar','street'])$('map-layer-'+layer).setAttribute('aria-pressed',String(mapLayer===layer));
  const picker=$('map-node-picker');picker.replaceChildren(element('option','','Select a positioned node'));
  for(const node of data.nodes){const opt=element('option','',node.name);opt.value=node.key;picker.append(opt);}picker.value=mapPicked;
  $('map-saved-area').disabled=!data.offline?.saved;
  drawOfflineControls();
  $('map-gps').setAttribute('aria-pressed', String(mapMode === 'gps'));
  $('map-source').textContent = mapMode === 'gps' && !data.centre ? data.source + ' · waiting for a fresh fix on the device (not this browser). Broadcasting stays unchanged.' : data.centre ? `Centre: ${data.source}. Node pins use advertised coordinates; precision is not reported. Map controls do not broadcast your position.` : 'Set your position to see distances. It is saved on the device and is not broadcast.';
  drawMap();
}

window.addEventListener('resize', () => { if (view === 'map' && mapData && $('map-plot')) drawMap(); });

function drawOfflineControls(){
 const box=$('offline-map-controls');if(!box)return;box.hidden=!offlineOpen;if(!offlineOpen)return;
 // Keep a user-selected radius while status polling updates.
 if(!$('offline-map-radius')){
   const radius=element('select');radius.id='offline-map-radius';radius.setAttribute('aria-label','Offline map radius');
   for(const km of [1,5,10,25]){const o=element('option','',km+' km radius');o.value=String(km);radius.append(o);}radius.value='5';
   const provider=element('select');provider.id='offline-map-provider';provider.setAttribute('aria-label','Map source region');
   for(const [id,label] of Object.entries(mapData.offline?.providers||{auto:'Auto (regional)'})){const o=element('option','',label);o.value=id;provider.append(o);}provider.value=mapData.offline?.provider||'auto';
   const download=element('button','','Download area');download.id='offline-map-download';download.type='button';
   download.onclick=async()=>{
     const centre=viewCentre();if(!centre){$('notice').textContent='Set a GPS or manual centre first';return;}
     const km=Number(radius.value);
     if(!confirm(`Download ${km} km around ${centre[0].toFixed(4)}, ${centre[1].toFixed(4)}? The rounded area is sent to the selected Overpass provider (Dresel regional or Private.coffee global). The previous map is replaced only after success.`))return;
     try{await api('/api/map/offline',{centre,radius:km,confirm:true,provider:provider.value});mapShown='';await loadMap();}catch(e){$('notice').textContent=e.message;}
   };
   const remove=element('button','plain','Remove saved map');remove.id='offline-map-remove';remove.type='button';
   remove.onclick=async()=>{if(!confirm('Remove the downloaded street map?'))return;try{await api('/api/map/offline/delete',{confirm:true});mapShown='';await loadMap();}catch(e){$('notice').textContent=e.message;}};
   const cancel=element('button','plain','Cancel download');cancel.id='offline-map-cancel';cancel.type='button';cancel.onclick=async()=>{try{await api('/api/map/offline/cancel',{});mapShown='';await loadMap();}catch(e){$('notice').textContent=e.message;}};
   const status=element('p','empty');status.id='offline-map-status';box.replaceChildren(radius,provider,download,cancel,remove,status);
 }
 const info=mapData.offline||{},busy=info.state==='downloading',saved=info.saved;
 $('offline-map-cancel').hidden=!busy;
 $('offline-map-download').disabled=busy;$('offline-map-remove').disabled=busy||!saved;
 $('offline-map-status').textContent=[busy?`Downloading ${(info.received/1048576).toFixed(2)} MiB · 16 MiB limit`:info.message||'',
   saved?`Saved ${saved.radius_km} km radius · ${(saved.bytes/1048576).toFixed(2)} MiB`:'No map saved',
   'Stored on this device; one area at a time.'].filter(Boolean).join(' · ');
}
