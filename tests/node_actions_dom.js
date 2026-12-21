'use strict';
const assert=require('assert'),fs=require('fs'),vm=require('vm');
class Element{
 constructor(tag){this.tag=tag;this.children=[];this.textContent='';}
 append(...children){this.children.push(...children);}
 replaceChildren(...children){this.children=children;}
 setAttribute(){} focus(){} select(){}
 *walk(){for(const child of this.children){yield child;yield* child.walk();}}
}
const content=new Element('main'),ids={content,title:new Element('h1'),compose:new Element('form'),notice:new Element('p')};
const ctx={console,view:'nodes',state:{},confirm:()=>true,draw:()=>{},leaveView:()=>content.replaceChildren(),element:(tag,cl='',text='')=>Object.assign(new Element(tag),{className:cl,textContent:text}),
 $:id=>ids[id]||[...content.walk()].find(e=>e.id===id),api:async()=>({}),open:()=>{},openRepeater:()=>{}};
vm.createContext(ctx);vm.runInContext(fs.readFileSync(process.argv[2],'utf8'),ctx);
(async()=>{
 const node={public_key:'ab'.repeat(32),name:'Fixture',adv_type:2};let resolveOld;
 ctx.api=()=>new Promise(r=>resolveOld=r);ctx.openNodeActions(node);
 const share=[...content.walk()].find(e=>e.textContent==='Share contact');
 ctx.api=async()=>({url:'meshcore://AA',key:node.public_key});await share.onclick();
 const result=ctx.$('node-action-result');assert.equal(result.children[0].textContent,'Share contact');
 resolveOld({key:node.public_key,job:1,state:'done',message:'Old ping'});await Promise.resolve();await Promise.resolve();
 assert.equal(result.children[0].textContent,'Share contact');
 let requests=0;ctx.api=async()=>{requests++;return {};};await ctx.loadNodeAction();assert.equal(requests,0);
 const reset=[...content.walk()].find(e=>e.textContent==='Reset path');ctx.confirm=()=>false;await reset.onclick();assert.equal(requests,0);
})().catch(e=>{console.error(e);process.exit(1);});
