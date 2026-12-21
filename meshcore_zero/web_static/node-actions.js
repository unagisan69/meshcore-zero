'use strict';
let actionNode=null,nodeJob=null,nodeIntent=0;
function openNodeActions(node){
 leaveView();view='node-actions';actionNode={...node};nodeJob=null;nodeIntent++;
 $('title').textContent=node.name||node.public_key.slice(0,8);$('compose').hidden=true;if(state)draw();
 const box=$('content'),bar=element('div','bar'),back=element('button','plain','Back to nodes');
 back.onclick=()=>{leaveView();view='nodes';$('title').textContent='Nodes';if(state)draw();loadNodes();};bar.append(back);box.append(bar);
 const actions=element('div','bar');
 if(node.adv_type===1){const chat=element('button','','Open chat');chat.onclick=async()=>{try{open((await api('/api/dm',{key:node.public_key})).chat);}catch(e){$('notice').textContent=e.message;}};actions.append(chat);}
 if(node.adv_type===2){const status=element('button','','Request status');status.onclick=()=>openRepeater(node);actions.append(status);}
 for(const [action,label] of [['ping','Ping'],['trace','Trace route'],['reset','Reset path'],['share','Share contact']]){
  const b=element('button','plain',label);b.type='button';b.onclick=async()=>{
   if(action==='share'){nodeJob=-1;await showNodeShare(node,++nodeIntent);return;}
   if(action==='reset'&&!confirm('Reset this node’s learned route? The next DM will use flood discovery.'))return;
   const intent=++nodeIntent;b.disabled=true;
   try{const result=await api('/api/node-action',{key:node.public_key,action,confirm:action==='reset'});if(view!=='node-actions'||actionNode.public_key!==node.public_key||intent!==nodeIntent)return;nodeJob=result.job;await loadNodeAction();}
   catch(e){if(intent===nodeIntent)$('notice').textContent=e.message;}finally{b.disabled=false;}
  };actions.append(b);
 }
 box.append(actions,element('p','empty','Ping discovers a route; Trace tests a learned relay route. Both transmit over LoRa. Reset path and Share contact do not transmit.'));
 const result=element('div');result.id='node-action-result';result.setAttribute('role','status');box.append(result);loadNodeAction();
}
async function loadNodeAction(){
 const node=actionNode,intent=nodeIntent;if(nodeJob===-1)return;if(view!=='node-actions'||!node)return;
 const result=await api('/api/node-action');
 if(view!=='node-actions'||actionNode!==node||intent!==nodeIntent||!$('node-action-result'))return;
 if(result.key!==node.public_key||(nodeJob!==null&&result.job!==nodeJob))return;
 nodeJob=result.job;const box=$('node-action-result');box.replaceChildren(element('p','',result.state==='busy'?'Waiting for reply…':result.message||result.state));
 if(result.rtt_ms!==undefined)box.append(element('p','empty',`Reply in ${(result.rtt_ms/1000).toFixed(2)} s · ${result.path_bytes} byte trace/path hashes`));
 if(result.out_path)box.append(element('p','','Out: '+(result.out_path.join(' → ')||'Direct')),element('p','','Back: '+(result.in_path.join(' → ')||'Direct')));
 if(result.hops)for(const [i,hop] of result.hops.entries())box.append(element('p','',`${i+1}. ${hop.hash} · SNR ${hop.snr} dB`));
}
async function showNodeShare(node,intent){
 try{
  const share=await api('/api/node-share?key='+encodeURIComponent(node.public_key));
  if(view!=='node-actions'||actionNode.public_key!==node.public_key||intent!==nodeIntent)return;
  const box=$('node-action-result');box.replaceChildren(element('h3','','Share contact'));
  if(share.url){const qr=element('img');qr.src='/api/node-share.png?key='+encodeURIComponent(node.public_key);qr.alt='MeshCore contact QR code';qr.width=240;qr.height=240;qr.className='node-share-qr';box.append(qr,element('p','empty','Contains this node’s signed public advert.'));}
  else box.append(element('p','empty','No signed advert is saved yet. Share the public key, or wait for this node to announce before sharing a QR.'));
  const value=element('textarea');value.readOnly=true;value.className='node-share-link';value.value=share.url||share.key;value.setAttribute('aria-label',share.url?'Contact link':'Public key');box.append(value);
  const select=element('button','plain','Select to copy');select.onclick=()=>{value.focus();value.select();};box.append(select);
  nodeJob=-1;
 }catch(e){$('notice').textContent=e.message;}
}
