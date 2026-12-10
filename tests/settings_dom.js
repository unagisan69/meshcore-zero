// Drives the real web_static/settings.js against a minimal DOM and a stub API.
// Run by test_web_settings_draft.py; exits non-zero on the first failed assertion.
'use strict';
const assert=require('assert'),fs=require('fs'),vm=require('vm');

class Element{
 constructor(tag){Object.assign(this,{tagName:tag.toUpperCase(),children:[],id:'',name:'',className:'',hidden:false,disabled:false,textContent:'',type:'',title:'',_value:''});}
 append(...nodes){this.children.push(...nodes);}
 replaceChildren(...nodes){this.children=[...nodes];}
 setAttribute(){}
 focus(){}
 *walk(){for(const child of this.children){yield child;yield* child.walk();}}
 querySelectorAll(tag){return [...this.walk()].filter(e=>e.tagName===tag.toUpperCase());}
 get options(){return this.children.filter(e=>e.tagName==='OPTION');}
 get value(){
  if(this.tagName!=='SELECT')return this._value;
  const match=this.options.find(o=>o._value===this._value);return match?match._value:'';
 }
 set value(v){this._value=String(v);}
}
const root=new Element('main');root.id='content';
const document={createElement:tag=>new Element(tag)};
const byId=id=>id==='content'?root:[...root.walk()].find(e=>e.id===id)||null;
class FormData{
 constructor(form){this.entries=[...form.walk()].filter(e=>e.name&&!e.disabled&&['INPUT','SELECT'].includes(e.tagName)).map(e=>[e.name,e.value]);}
 [Symbol.iterator](){return this.entries[Symbol.iterator]();}
}
function element(tag,className,text){const node=document.createElement(tag);if(className)node.className=className;if(text!==undefined)node.textContent=text;return node;}

// Server stand-in: the same option shape that /api/settings returns.
const radio=(frequency,sf,cr)=>({frequency,bandwidth:62500,spreading_factor:sf,coding_rate:cr,tx_power:20});
const option=(id,title,r,extra={})=>({id,title,radio:r,coding_rate:r.coding_rate,path_bytes:1,scope:'',available:true,experimental:false,custom:false,...extra});
const server={name:'Saved name',region:'US',scope:'',path_bytes:1,coding_rate:5,radio:radio(910525000,7,5),
 options:[option('US','USA',radio(910525000,7,5)),option('US_SAC','USA · Sacramento-Foothills',radio(909875000,9,5))],
 auto_dim:'30',battery_display:'icon',message_sound:'on',wake_current_channel:'on',gps_broadcast:'off',
 restart_required:false,restarting:false,result:''};
const calls=[];
async function api(path,body){
 calls.push([path,body]);
 if(path==='/api/settings/custom'){
  const p=body.profile,id=p.id||'CUSTOM_0000000'+(server.options.length);
  const r={frequency:Math.round(parseFloat(p.frequency)*1e6),bandwidth:p.bandwidth,spreading_factor:p.spreading_factor,coding_rate:p.coding_rate,tx_power:20};
  const row=option(id,p.title,r,{custom:true,coding_rate:p.coding_rate,path_bytes:p.path_bytes});
  server.options=[row,...server.options.filter(o=>o.id!==id)];return {...server,saved:id};
 }
 if(path==='/api/settings/custom/delete'){server.options=server.options.filter(o=>o.id!==body.id);return server;}
 if(path==='/api/settings')return JSON.parse(JSON.stringify(server));
 throw new Error('unexpected '+path);
}
const context=vm.createContext({document,FormData,element,$:byId,api,view:'settings',refresh:async()=>{},confirm:()=>true,console});
vm.runInContext(fs.readFileSync(process.argv[2],'utf8'),context);
const state=()=>vm.runInContext("({dirty:settingsDirty,editing:typeof customEditing!=='undefined'&&customEditing})",context);
const button=text=>[...root.walk()].find(e=>e.tagName==='BUTTON'&&e.textContent===text&&!e.hidden);
const type=(id,value)=>{const e=byId(id);e.value=value;e.oninput&&e.oninput();};
const choose=(id,value)=>{type(id,value);byId(id).onchange&&byId(id).onchange();};

(async()=>{
 await context.loadSettings();
 // Cancel keeps an unrelated name draft.
 type('setting-name','Draft name');
 button('New custom profile').onclick();assert.ok(state().editing);
 byId('custom-title').value='Hilltop';button('Cancel').onclick();
 await new Promise(resolve=>setTimeout(resolve,10));  // Let any reload Cancel started finish.
 assert.strictEqual(byId('setting-name').value,'Draft name');assert.ok(state().dirty);assert.ok(!state().editing);
 assert.strictEqual(byId('custom-title'),null);
 // A background refresh while the editor is open leaves it and the draft alone.
 button('New custom profile').onclick();byId('custom-title').value='Hilltop';
 server.result='changed elsewhere';await context.loadSettings();
 assert.strictEqual(byId('custom-title').value,'Hilltop');assert.strictEqual(byId('setting-name').value,'Draft name');
 // Save reloads the profile list but keeps the draft, and only what the user changed.
 type('setting-message_sound','off');
 await button('Save custom profile').onclick();
 assert.strictEqual(byId('setting-name').value,'Draft name');assert.strictEqual(byId('setting-message_sound').value,'off');
 assert.ok(state().dirty);assert.ok(!state().editing);assert.strictEqual(byId('custom-title'),null);
 assert.ok(byId('setting-region').options.some(o=>o._value==='CUSTOM_00000002'));
 assert.match(byId('settings-state').textContent,/other unsaved changes are kept/);
 // Selecting the new profile, then editing its coding rate: the edited value wins over the old auto-filled one.
 choose('setting-region','CUSTOM_00000002');assert.strictEqual(byId('setting-coding_rate').value,'5');
 button('Edit custom profile').onclick();byId('custom-coding_rate').value='7';
 await button('Save custom profile').onclick();
 assert.strictEqual(byId('setting-region').value,'CUSTOM_00000002');assert.strictEqual(byId('setting-coding_rate').value,'7');
 assert.strictEqual(byId('setting-name').value,'Draft name');
 // Deleting the drafted region falls back to the saved one and keeps the rest.
 await button('Delete custom profile').onclick();
 assert.strictEqual(byId('setting-region').value,'US');assert.strictEqual(byId('setting-name').value,'Draft name');
 // The main submission never includes custom-editor fields.
 assert.ok(calls.filter(([path])=>path==='/api/settings/custom').every(([,body])=>!('values' in body)));
 // With no draft, saving a profile leaves the form clean.
 await context.loadSettings(true);assert.ok(!state().dirty);
 button('New custom profile').onclick();byId('custom-title').value='Clean';
 // With a clean main form, only the editor guard stops a background change from wiping the editor.
 server.auto_dim='60';await context.loadSettings();assert.strictEqual(byId('custom-title').value,'Clean');
 await button('Save custom profile').onclick();assert.strictEqual(byId('setting-auto_dim').value,'60');
 assert.ok(!state().dirty);assert.doesNotMatch(byId('settings-state').textContent,/other unsaved/);
 console.log('ok');
})().catch(error=>{console.error(error);process.exit(1);});
