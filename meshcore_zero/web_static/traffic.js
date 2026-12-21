'use strict';
const trafficKinds = {0:'REQ',1:'RESP',2:'TXT',3:'ACK',4:'ADVT',5:'GRPT',6:'GRP',7:'AREQ',8:'PATH',9:'TRAC',10:'MULT',11:'CTRL',15:'CUST'};
const trafficFilters = {'ALL':null, 'TXT':[2], 'GRP':[5,6], 'ADVERT':[4], 'ACK':[3], 'REQ':[0,7], 'RESP':[1], 'CONTROL':[11], 'PATH':[8], 'TRACE':[9]};
let trafficRows=[], trafficCursor=0, trafficPaused=false, trafficBusy=false;
let trafficType='ALL', trafficQuery='', trafficDedupe=false, trafficRendered='';
let trafficGeneration=0, trafficClearId=0;
async function loadTraffic() {
  if (view !== 'traffic') return;
  if (!$('traffic-feed')) {
    const controls=element('div','traffic-controls');
    for (const [label,kinds] of Object.entries(trafficFilters)) {
      const button=element('button','traffic-filter '+(kinds?'traffic-kind-'+kinds[0]:''),label);
      button.type='button'; button.dataset.trafficFilter=label;
      button.setAttribute('aria-pressed',String(trafficType===label));
      button.onclick=()=>{trafficType=label;drawTraffic();}; controls.append(button);
    }
    const dedupe=element('button','traffic-filter','DEDUPE'); dedupe.type='button'; dedupe.id='traffic-dedupe';
    dedupe.title='Group repeated receptions of the same packet';
    dedupe.onclick=()=>{trafficDedupe=!trafficDedupe;drawTraffic();};
    const pause=element('button','traffic-filter',trafficPaused?'▶':'Ⅱ'); pause.type='button'; pause.id='traffic-pause';
    pause.setAttribute('aria-label',trafficPaused?'Resume traffic':'Pause traffic');
    pause.onclick=()=>{trafficPaused=!trafficPaused;pause.textContent=trafficPaused?'▶':'Ⅱ';pause.setAttribute('aria-label',trafficPaused?'Resume traffic':'Pause traffic');drawTraffic();if(!trafficPaused)loadTraffic();};
    controls.append(dedupe,pause);
    const tools=element('div','traffic-tools'),search=element('input'); search.type='search'; search.placeholder='Search node, content or route'; search.setAttribute('aria-label',search.placeholder);search.value=trafficQuery;
    search.oninput=()=>{trafficQuery=search.value;drawTraffic();};
    const clear=element('button','plain','Clear');clear.type='button';clear.onclick=()=>{trafficClearId=Math.max(trafficClearId,...trafficRows.map(p=>p.id));trafficRows=[];trafficGeneration++;drawTraffic();};
    const status=element('span','empty');status.id='traffic-status';status.setAttribute('role','status');
    tools.append(search,status,clear);
    const feed=element('div','traffic-feed');feed.id='traffic-feed';feed.setAttribute('aria-label','Received MeshCore traffic');
    $('content').replaceChildren(controls,tools,feed,element('p','empty traffic-help','Last 500 receptions in memory. Content appears only when normally readable by this app. D = no observed relays; nR = observed relay count. Sender names in channel text are self-reported.'));
    drawTraffic();
  }
  if(trafficPaused||trafficBusy)return;
  trafficBusy=true;
  try {
    const generation=trafficGeneration,data=await api('/api/traffic?since='+trafficCursor);
    if(generation!==trafficGeneration){trafficCursor=data.latest;return;}
    if(trafficPaused)return;
    if(data.latest<trafficCursor){trafficRows=[];trafficClearId=0;}
    const rows=new Map(trafficRows.map(p=>[p.id,p]));
    for(const row of data.packets)if(row.id>trafficClearId)rows.set(row.id,row);
    trafficRows=[...rows.values()].sort((a,b)=>a.id-b.id).slice(-500);trafficCursor=data.latest;
    if(view==='traffic'&&$('traffic-feed'))drawTraffic();
  }finally{trafficBusy=false;}
}
function drawTraffic(){
  if(view!=='traffic'||!$('traffic-feed'))return;
  const rendered=JSON.stringify([trafficPaused,state?.online,trafficType,trafficQuery,trafficDedupe,trafficRows.map(p=>[p.id,p.revision])]);
  if(trafficRendered===rendered&&$('traffic-feed').childNodes.length)return;trafficRendered=rendered;
  for(const button of document.querySelectorAll('[data-traffic-filter]'))button.setAttribute('aria-pressed',String(button.dataset.trafficFilter===trafficType));
  $('traffic-dedupe').setAttribute('aria-pressed',String(trafficDedupe));
  const query=trafficQuery.toLowerCase(),kinds=trafficFilters[trafficType];
  let rows=trafficRows.filter(p=>(!kinds||kinds.includes(p.kind))&&[p.type,p.node,p.content,p.route,...(p.path||[])].join(' ').toLowerCase().includes(query)).reverse();
  if(trafficDedupe){const grouped=new Map();for(const row of rows){const key=row.hash||'row-'+row.id;if(grouped.has(key))grouped.get(key).copies++;else grouped.set(key,{...row,copies:1});}rows=[...grouped.values()];}
  $('traffic-status').textContent=`${trafficPaused?'Paused':state?.online?'Listening':'Radio offline'} · ${rows.length} shown · ${trafficRows.length} buffered`;
  const feed=$('traffic-feed'),head=element('div','traffic-line traffic-heading');
  head.append(...['TIME','TYPE','NODE','RT','CONTENT','SIGNAL'].map(t=>element('span','',t)));
  const children=[head];let day='';
  for(const p of rows){
    const date=new Date(p.time*1000),label=date.toLocaleDateString(undefined,{year:'numeric',month:'short',day:'numeric'});
    if(label!==day){children.push(element('div','traffic-day',label));day=label;}
    const line=element('div','traffic-line traffic-kind-'+p.kind);line.title=`${p.type} · ${p.route} · ${p.size} bytes`;
    const stamp=element('time','traffic-time',date.toLocaleTimeString([],{hour12:false}));stamp.dateTime=date.toISOString();
    const type=element('span','traffic-type',trafficKinds[p.kind]||'OTHER');type.title=p.type;
    const node=element('span','traffic-node',p.node||'Unknown');node.title=p.node||'Unknown';
    const direct=p.route==='Direct'||p.hops===0;
    const route=element('span','traffic-route '+(direct?'direct':''),p.hops==null?'—':direct?'D':p.hops+'R');route.title=p.route+' · '+(p.hops??'unknown')+' observed relays'+((p.path||[]).length?' · '+p.path.join(' › '):'');
    const content=element('span','traffic-content',p.content||p.type);content.title=p.content||p.type;
    if(p.copies>1)content.append(element('small','traffic-copies',' ×'+p.copies));
    const signal=element('span','traffic-signal',unit(p.rssi,'')+' / '+unit(p.snr,''));signal.title='RSSI (dBm) / SNR (dB)';
    line.append(stamp,type,node,route,content,signal);children.push(line);
  }
  if(!rows.length)children.push(element('p','empty','No matching packets yet.'));
  feed.replaceChildren(...children);
}
