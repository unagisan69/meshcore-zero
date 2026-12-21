'use strict';
let trafficRows = [], trafficCursor = 0, trafficPaused = false, trafficBusy = false;
let trafficType = '', trafficQuery = '', trafficRendered = '';
let trafficGeneration = 0;
async function loadTraffic() {
  if (view !== 'traffic') return;
  if (!$('traffic-feed')) {
    const controls = element('div', 'inline');
    const pause = element('button', '', trafficPaused ? 'Resume' : 'Pause');
    pause.type = 'button'; pause.onclick = () => {trafficPaused = !trafficPaused; pause.textContent = trafficPaused ? 'Resume' : 'Pause'; drawTraffic(); if (!trafficPaused) loadTraffic();};
    const types = element('select'); types.setAttribute('aria-label', 'Packet type');
    for (const name of ['', 'Advert', 'Channel message', 'Channel data', 'Direct message', 'Acknowledgement', 'Request', 'Response', 'Path', 'Trace', 'Anonymous request', 'Multipart', 'Control', 'Custom', 'Other']) {
      const option = element('option', '', name || 'All packet types'); option.value = name; types.append(option);
    }
    types.value = trafficType; types.onchange = () => {trafficType = types.value; drawTraffic();};
    const search = element('input'); search.type = 'search'; search.placeholder = 'Search type or route'; search.setAttribute('aria-label', search.placeholder); search.value = trafficQuery;
    search.oninput = () => {trafficQuery = search.value; drawTraffic();};
    const clear = element('button', '', 'Clear'); clear.type = 'button'; clear.onclick = () => {trafficRows = []; trafficGeneration++; drawTraffic();};
    const status = element('p', 'empty'); status.id = 'traffic-status'; status.setAttribute('role', 'status');
    const feed = element('div'); feed.id = 'traffic-feed';
    controls.append(pause, types, search, clear);
    $('content').replaceChildren(controls, element('p', 'empty', 'Received packets · newest first · last 500 in memory. Encrypted payloads remain private; direct routes are not carried in full. Repeated receptions appear separately.'), status, feed);
    drawTraffic();
  }
  if (trafficPaused || trafficBusy) return;
  trafficBusy = true;
  try {
    const generation = trafficGeneration;
    const data = await api('/api/traffic?since=' + trafficCursor);
    if (generation !== trafficGeneration) {trafficCursor = data.latest; return;}
    if (trafficPaused) return;
    if (data.latest < trafficCursor) trafficRows = []; // Receiver restarted.
    const ids = new Set(trafficRows.map(row => row.id));
    trafficRows = [...trafficRows, ...data.packets.filter(row => !ids.has(row.id))].slice(-500);
    trafficCursor = data.latest;
    if (view === 'traffic' && $('traffic-feed')) drawTraffic();
  } finally {trafficBusy = false;}
}
function drawTraffic() {
  if (view !== 'traffic' || !$('traffic-feed')) return;
  const rendered = JSON.stringify([trafficPaused, state?.online, trafficType, trafficQuery, trafficRows.length, trafficRows.at(-1)?.id]);
  if (trafficRendered === rendered && $('traffic-feed').childNodes.length) return;
  trafficRendered = rendered;
  const query = trafficQuery.toLowerCase();
  const rows = trafficRows.filter(p => (!trafficType || p.type === trafficType) && [p.type, p.route, ...(p.path || [])].join(' ').toLowerCase().includes(query)).reverse();
  $('traffic-status').textContent = `${trafficPaused ? 'Paused' : state?.online ? 'Listening' : 'Radio offline'} · ${rows.length} shown · ${trafficRows.length} buffered`;
  $('traffic-feed').replaceChildren(rows.length ? table(['Time', 'Packet', 'Route', 'Hops', 'Bytes', 'RSSI', 'SNR', 'Relay hashes'], rows.map(p => [new Date(p.time * 1000).toLocaleTimeString(), p.type, p.route || 'Unknown', unit(p.hops, ''), String(p.size), unit(p.rssi, ' dBm'), unit(p.snr, ' dB'), (p.path || []).join(' › ') || '—'])) : element('p', 'empty', 'No matching packets yet.'));
}
