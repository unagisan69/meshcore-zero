'use strict';
let settingsData=null,settingsDirty=false,settingsSaving=false,settingsShown='',customEditing=false,settingsTouched=new Set();
function settingControl(form,key,label,choices,value) {
 const group=element('div','setting-control'),caption=element('label','',label),input=element(choices?'select':'input');
 input.id='setting-'+key;input.name=key;caption.htmlFor=input.id;
 if(choices)for(const [v,text] of choices){const o=element('option','',text);o.value=v;input.append(o);}
 input.value=String(value);input.oninput=()=>{settingsDirty=true;settingsTouched.add(key);};group.append(caption,input);form.append(group);return input;
}
// The custom-profile editor must not discard what the user changed in the main form.
function settingsDraft(){return Object.fromEntries([...settingsTouched].map(key=>[key,$('setting-'+key).value]));}
function restoreSettingsDraft(draft){
 const region=$('setting-region'),kept=new Set();
 if('region' in draft&&[...region.options].some(o=>o.value===draft.region&&!o.disabled)){region.value=draft.region;region.onchange();kept.add('region');}
 for(const [key,value] of Object.entries(draft)){
  const input=$('setting-'+key);
  if(key==='region'||!input||input.tagName==='SELECT'&&![...input.options].some(o=>o.value===value))continue;
  input.value=value;kept.add(key);
 }
 settingsTouched=kept;settingsDirty=kept.size>0;return settingsDirty;
}
async function reloadSettingsKeepingDraft(message){
 const draft=settingsDraft();customEditing=false;await loadSettings(true);
 const kept=restoreSettingsDraft(draft);$('settings-state').textContent=message+(kept?' · your other unsaved changes are kept':'');
}
async function loadSettings(force=false){
 const data=await api('/api/settings');if(view!=='settings')return;settingsData=data;
 if($('settings-state')&&!settingsDirty&&!settingsSaving)$('settings-state').textContent=data.restarting?'Applying radio settings…':data.restart_required?'Radio changes saved · apply them below':data.result||'Radio settings are active';
 const signature=JSON.stringify(Object.fromEntries(Object.entries(data).filter(([key])=>!['result','restarting','restart_required'].includes(key))));
 if($('settings-form')&&!force&&(settingsDirty||settingsSaving||customEditing||signature===settingsShown))return;
 settingsShown=signature;
 settingsDirty=false;settingsTouched=new Set();customEditing=false;
 const form=element('form','settings-form');form.id='settings-form';
 const intro=element('p','empty',data.desktop?'Radio changes are saved first; Apply radio settings briefly pauses LoRa reception.':'Preferences apply to the Cardputer too. Radio changes are saved first; Apply radio settings briefly pauses LoRa reception.');
 form.append(intro,element('h3','','Identity'));
 const name=settingControl(form,'name','Node name',null,data.name);name.maxLength=31;
 form.append(element('h3','','Radio & GPS'));
 const region=settingControl(form,'region','Region preset',data.options.map(p=>[p.id,p.title+(p.custom?' · custom':'')+(p.available?'':' · unsupported CAP')]),data.region);
 for(const option of region.options)option.disabled=!data.options.find(p=>p.id===option.value).available;
 const detail=element('p','empty');detail.id='settings-radio-detail';form.append(detail);
 const customBar=element('div','bar'),newCustom=element('button','plain','New custom profile'),editCustom=element('button','plain','Edit custom profile'),deleteCustom=element('button','plain','Delete custom profile');
 for(const button of [newCustom,editCustom,deleteCustom])button.type='button';
 customBar.append(newCustom,editCustom,deleteCustom);
 const editor=element('fieldset','settings-form custom-editor');editor.hidden=true;
 form.append(customBar,editor);
 function customField(key,label,choices,value){
  // No name attribute: custom fields must stay out of the main settings submission.
  const group=element('div','setting-control'),caption=element('label','',label),input=element(choices?'select':'input');
  input.id='custom-'+key;caption.htmlFor=input.id;
  if(choices)for(const [v,text] of choices){const o=element('option','',text);o.value=v;input.append(o);}
  input.value=String(value);group.append(caption,input);editor.append(group);return input;
 }
 function openEditor(p,editing){
  customEditing=true;const r=p?p.radio:{frequency:910525000,bandwidth:62500,spreading_factor:7,coding_rate:5};
  editor.replaceChildren(element('legend','',editing?'Edit custom profile':'New custom profile · starts from the selected region'));
  const title=customField('title','Profile name',null,editing?p.title:'');title.maxLength=32;
  const frequency=customField('frequency','Frequency (MHz)',null,String(+(r.frequency/1e6).toFixed(6)));frequency.inputMode='decimal';
  const bandwidth=customField('bandwidth','Bandwidth',[[62500,'62.5 kHz'],[125000,'125 kHz'],[250000,'250 kHz'],[500000,'500 kHz'],[31250,'31.25 kHz'],[15625,'15.625 kHz']],r.bandwidth);
  const sf=customField('spreading_factor','Spreading factor',[5,6,7,8,9,10,11,12].map(n=>[n,'SF'+n]),r.spreading_factor);
  const cr=customField('coding_rate','Coding rate',[5,6,7,8].map(n=>[n,'4/'+n]),p?p.coding_rate:r.coding_rate);
  const size=customField('path_bytes','Path hash',[[1,'1 byte'],[2,'2 bytes'],[3,'3 bytes']],p?p.path_bytes:1);
  const note=element('p','empty','TX power follows the app’s conservative band default. 868–923 MHz is supported; up to 928 MHz needs experimental confirmation when selected.');
  const bar=element('div','bar'),saveCustom=element('button','','Save custom profile'),cancel=element('button','plain','Cancel');
  saveCustom.type=cancel.type='button';bar.append(saveCustom,cancel);editor.append(note,bar);editor.hidden=false;title.focus();
  async function submit(){
   const profile={title:title.value,frequency:frequency.value.trim(),bandwidth:Number(bandwidth.value),spreading_factor:Number(sf.value),coding_rate:Number(cr.value),path_bytes:Number(size.value)};
   if(editing)profile.id=p.id;
   const body={profile};
   if(editing&&p.id===data.region&&parseFloat(profile.frequency)>923){if(!confirm('This frequency is above the CAP’s documented 868–923 MHz band. It may fail to tune or have reduced performance. Check local requirements. Continue?'))return;body.confirm_experimental=true;}
   saveCustom.disabled=true;
   try{const result=await api('/api/settings/custom',body);
    await reloadSettingsKeepingDraft(result.saved===data.region?'Custom profile saved · apply radio settings below':'Custom profile saved · choose it in Region preset and save to use it');}
   catch(error){status.textContent=error.message;}finally{saveCustom.disabled=false;}
  }
  saveCustom.onclick=submit;
  cancel.onclick=()=>{editor.replaceChildren();editor.hidden=true;customEditing=false;};
  for(const input of editor.querySelectorAll('input'))input.onkeydown=event=>{if(event.key==='Enter'){event.preventDefault();submit();}};
 }
 newCustom.onclick=()=>openEditor(data.options.find(p=>p.id===region.value),false);
 editCustom.onclick=()=>openEditor(data.options.find(p=>p.id===region.value),true);
 deleteCustom.onclick=async()=>{
  const p=data.options.find(p=>p.id===region.value);
  if(!confirm('Delete the custom profile “'+p.title+'”? Its saved scope and overrides are removed too.'))return;
  try{await api('/api/settings/custom/delete',{id:p.id});await reloadSettingsKeepingDraft('Custom profile deleted');}
  catch(error){status.textContent=error.message;}
 };
 function customButtons(){const p=data.options.find(p=>p.id===region.value);editCustom.hidden=deleteCustom.hidden=!p.custom;deleteCustom.disabled=p.id===data.region;deleteCustom.title=p.id===data.region?'Select and apply another region first':'';}
 const coding=settingControl(form,'coding_rate','Coding rate',[5,6,7,8].map(n=>[n,'4/'+n]),data.coding_rate);
 const scope=settingControl(form,'scope','Region scope · blank = unscoped',null,data.scope);scope.maxLength=31;
 const path=settingControl(form,'path_bytes','Path hash',[[1,'1 byte'],[2,'2 bytes'],[3,'3 bytes']],data.path_bytes);
 const gps=settingControl(form,'gps_broadcast','GPS broadcasting',[['off','Off · local only'],['on','On · share location']],data.gps_broadcast);
 function radioDetail(){const p=data.options.find(p=>p.id===region.value),r=p.radio;detail.textContent=`${(r.frequency/1e6).toFixed(3)} MHz · SF${r.spreading_factor} · BW${r.bandwidth/1000} kHz · ${r.tx_power} dBm`+(p.experimental?' · experimental':'');}
 radioDetail();customButtons();region.onchange=()=>{settingsDirty=true;customButtons();const p=data.options.find(p=>p.id===region.value);coding.value=String(p.coding_rate);scope.value=p.scope||'';path.value=String(p.path_bytes||1);radioDetail();};
 const announceBar=element('div','bar'),announce=element('button','plain','Announce this node');announce.type='button';
 announceBar.append(announce,element('small','','Sends a flood advert so nearby nodes and repeaters can find this node.'));form.append(announceBar);
 announce.onclick=async()=>{
  const note=$('settings-state');
  if(name.value.trim()!==data.name){note.textContent='Save your new node name first';return;}
  if(data.gps_broadcast==='on'&&!confirm('GPS broadcasting is on, so this announcement can include this device’s precise location. Send it?'))return;
  announce.disabled=true;note.textContent='Announcing…';
  try{await api('/api/settings/announce',{});note.textContent='Announcement sent';}
  catch(error){note.textContent=error.message;}finally{announce.disabled=false;}
 };
 form.append(element('h3','','Display & sound'));
 if(!data.desktop){
 settingControl(form,'auto_dim','Auto-dim',[['30','30 seconds'],['60','60 seconds'],['300','5 minutes'],['0','Never']],data.auto_dim);
 settingControl(form,'wake_current_channel','Wake on message',[['on','On · 10 seconds'],['off','Off']],data.wake_current_channel);
 settingControl(form,'battery_display','Battery display',[['icon','Battery icon'],['percent','Percentage']],data.battery_display);
 }
 settingControl(form,'message_sound','Message chime',[['on','On'],['off','Off']],data.message_sound);
 const actions=element('div','bar'),save=element('button','','Save settings');save.type='submit';
 const apply=element('button','plain','Apply radio settings');apply.type='button';
 apply.onclick=async()=>{if(settingsDirty){$('settings-state').textContent='Save your changes first';return;}if(!confirm('Restart the LoRa radio to apply saved settings? Reception pauses briefly.'))return;try{await api('/api/settings/restart',{confirm:true});await loadSettings();}catch(error){$('settings-state').textContent=error.message;}};
 const status=element('p');status.id='settings-state';status.setAttribute('role','status');status.textContent=data.restart_required?'Radio changes saved · apply them below':data.result||'Radio settings are active';
 actions.append(save,apply);form.append(actions,status,element('p','empty',data.desktop?'Display timeout and system power settings are managed by Linux. This preview provides the shared web-client features.':'Identity keys, encrypted backups, app updates, Wi-Fi access and low power mode remain on the device’s Settings screen.'));
 form.onsubmit=async event=>{
  event.preventDefault();if(settingsSaving)return;
  const values=Object.fromEntries(new FormData(form));values.coding_rate=Number(values.coding_rate);values.path_bytes=Number(values.path_bytes);
  const body={values},p=data.options.find(p=>p.id===values.region);
  if(values.gps_broadcast==='on'&&data.gps_broadcast!=='on'){if(!confirm('Broadcast this device’s precise GPS location over LoRa? Nearby nodes and repeaters may receive it.'))return;body.confirm_location=true;}
  if(p.experimental&&values.region!==data.region){if(!confirm(p.radio.frequency>923000000?'This preset is above the CAP’s documented 868–923 MHz band. It may fail to tune or have reduced performance. Check local requirements. Continue?':'Experimental preset: hardware certification and local suitability are not established. Continue?'))return;body.confirm_experimental=true;}
  settingsSaving=true;save.disabled=true;
  try{await api('/api/settings',body);settingsDirty=false;await loadSettings(true);await refresh();}
  catch(error){status.textContent=error.message;}finally{settingsSaving=false;save.disabled=false;}
 };
 $('content').replaceChildren(form);
}
