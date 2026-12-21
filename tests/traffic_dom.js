'use strict';
const assert=require('assert'),fs=require('fs'),vm=require('vm');
class Element{
 constructor(tag){this.tag=tag;this.children=[];this.textContent='';this.dataset={};this.attributes={};}
 append(...nodes){this.children.push(...nodes);}replaceChildren(...nodes){this.children=nodes;}
 get childNodes(){return this.children;}setAttribute(k,v){this.attributes[k]=v;}
 *walk(){for(const child of this.children){yield child;yield*child.walk();}}
}
const content=new Element('main'),ctx={view:'traffic',state:{online:true},
 element:(tag,className='',textContent='')=>Object.assign(new Element(tag),{className,textContent}),
 $:id=>id==='content'?content:[...content.walk()].find(e=>e.id===id),
 document:{querySelectorAll:()=>[...content.walk()].filter(e=>e.dataset.trafficFilter)},
 unit:(v,s)=>v==null?'–':v+s};
vm.createContext(ctx);vm.runInContext(fs.readFileSync(process.argv[2],'utf8'),ctx);
const packet={id:1,revision:1,time:1,kind:5,type:'Channel message',hash:'abc',route:'Flood',hops:2,path:['12','34'],size:40,rssi:-80,snr:2,node:'Unknown',content:'Encrypted'};
(async()=>{
 ctx.api=async()=>({latest:1,packets:[packet]});await ctx.loadTraffic();
 const text=()=>[...content.walk()].map(e=>e.textContent).join('|');
 assert(text().includes('Encrypted'));assert(text().includes('2R'));
 ctx.api=async()=>({latest:2,packets:[{...packet,revision:2,node:'Alice',content:'#testing: <script>hello</script>'}]});await ctx.loadTraffic();
 assert(text().includes('Alice'));assert(text().includes('<script>hello</script>'));assert(!text().includes('Encrypted'));
 ctx.api=async()=>({latest:3,packets:[{...packet,id:2,revision:3,node:'Alice',content:'#testing: <script>hello</script>'}]});await ctx.loadTraffic();
 ctx.$('traffic-dedupe').onclick();assert(text().includes('×2'));assert(ctx.$('traffic-status').textContent.includes('1 shown'));
 const search=[...content.walk()].find(e=>e.tag==='input');search.value='nomatch';search.oninput();assert(text().includes('No matching'));search.value='';search.oninput();
 ctx.$('traffic-pause').onclick();assert(ctx.$('traffic-status').textContent.includes('Paused'));
 let calls=0;ctx.api=async()=>{calls++;return {latest:3,packets:[]};};await ctx.loadTraffic();assert.equal(calls,0);
 ctx.$('traffic-pause').onclick();await Promise.resolve();await Promise.resolve();
 [...content.walk()].find(e=>e.textContent==='Clear').onclick();
 ctx.api=async()=>({latest:4,packets:[{...packet,revision:4}]});await ctx.loadTraffic();assert(text().includes('No matching'));
})().catch(e=>{console.error(e);process.exit(1);});
