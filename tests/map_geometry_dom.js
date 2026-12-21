'use strict';
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const ctx={window:{addEventListener(){}},console};vm.createContext(ctx);vm.runInContext(fs.readFileSync(process.argv[2],'utf8'),ctx);
vm.runInContext("mapLayer='street';streetPack={};",ctx);
let xy=ctx.project([60,0],[60,.01]);assert(Math.abs(xy[0]*1000-556.597453966)<1e-5);assert(Math.abs(xy[1])<1e-8);
xy=ctx.project([0,179.9],[0,-179.9]);assert(Math.abs(xy[0]*1000-22263.89815865)<1e-4);
vm.runInContext("mapLayer='radar';",ctx);xy=ctx.project([0,0],[1,0]);assert(Math.abs(xy[1]+111.195080234)<1e-6);
vm.runInContext("mapData={nodes:[{lat:0,lon:179.9},{lat:0,lon:-179.9}]};",ctx);assert(Math.abs(ctx.mapCentre()[1])>179);

ctx.drawMap=()=>{};vm.runInContext("mapData={centre:[0,0],nodes:[{lat:1,lon:0},{lat:0,lon:2}]};",ctx);ctx.fitMapNodes();assert(vm.runInContext('mapZoom',ctx)>222);
// Download centres must follow panning, in both projections and across the date line.
ctx.$=()=>({dataset:{radius:10}});
for(const layer of ['street','radar']){
 vm.runInContext(`mapLayer='${layer}';streetPack={};mapData={centre:[24,-81],nodes:[]};mapZoom=10;`,ctx);
 const target=[24.02,-80.97],at=ctx.project([24,-81],target),scale=(600/2-24)/10;
 ctx.targetPan=[-at[0]*scale,-at[1]*scale];vm.runInContext('mapPan=targetPan;',ctx);
 const actual=ctx.viewCentre();assert(Math.abs(actual[0]-target[0])<1e-8);assert(Math.abs(actual[1]-target[1])<1e-8);
}
const ids={};ctx.$=id=>ids[id]||(ids[id]={dataset:{radius:10},setAttribute(){},replaceChildren(){},append(){}});
ctx.element=()=>({});ctx.drawOfflineControls=()=>{};ctx.view='map';
const oldMeta={centre:[0,0],radius_km:5,created:1,bytes:100,features:1},newMeta={centre:[1,2],radius_km:10,created:2,bytes:200,features:2};
const record=(meta,centre)=>({centre,source:'Manual',layer:'street',total:0,nodes:[],offline:{saved:meta,state:'done'}});
ctx.seed=record(oldMeta,[0,0]);ctx.oldMeta=oldMeta;
vm.runInContext("mapData=seed;streetKey=JSON.stringify(oldMeta);streetPack={radius_km:5};mapPan=[150,100];mapZoom=50;mapMode='manual';",ctx);
(async()=>{
 ctx.api=async path=>path==='/api/map/streets'?{radius_km:10,features:[]}:record(newMeta,path.includes('saved')?[1,2]:[0,0]);
 await ctx.loadMap();assert.equal(vm.runInContext('mapMode',ctx),'saved');assert.equal(vm.runInContext('mapZoom',ctx),null);
 assert.equal(JSON.stringify(vm.runInContext('mapPan',ctx)),'[0,0]');assert.equal(JSON.stringify(vm.runInContext('mapData.centre',ctx)),'[1,2]');
 // A subsequent poll must preserve a user's new pan, not keep snapping back.
 vm.runInContext('mapPan=[30,40];',ctx);await ctx.loadMap();assert.equal(JSON.stringify(vm.runInContext('mapPan',ctx)),'[30,40]');
 let oldResponse;ctx.api=()=>new Promise(resolve=>oldResponse=resolve);const stale=ctx.loadMap();
 ctx.api=async()=>record(newMeta,[1,2]);await ctx.loadMap();oldResponse(record(oldMeta,[0,0]));await stale;
 assert.equal(JSON.stringify(vm.runInContext('mapData.centre',ctx)),'[1,2]');
})().catch(e=>{console.error(e);process.exit(1);});
