'use strict';
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const ctx={window:{addEventListener(){}},console};vm.createContext(ctx);vm.runInContext(fs.readFileSync(process.argv[2],'utf8'),ctx);
vm.runInContext("mapLayer='street';streetPack={};",ctx);
let xy=ctx.project([60,0],[60,.01]);assert(Math.abs(xy[0]*1000-556.597453966)<1e-5);assert(Math.abs(xy[1])<1e-8);
xy=ctx.project([0,179.9],[0,-179.9]);assert(Math.abs(xy[0]*1000-22263.89815865)<1e-4);
vm.runInContext("mapLayer='radar';",ctx);xy=ctx.project([0,0],[1,0]);assert(Math.abs(xy[1]+111.195080234)<1e-6);
vm.runInContext("mapData={nodes:[{lat:0,lon:179.9},{lat:0,lon:-179.9}]};",ctx);assert(Math.abs(ctx.mapCentre()[1])>179);

ctx.drawMap=()=>{};vm.runInContext("mapData={centre:[0,0],nodes:[{lat:1,lon:0},{lat:0,lon:2}]};",ctx);ctx.fitMapNodes();assert(vm.runInContext('mapZoom',ctx)>222);
