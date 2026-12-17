const {test} = require("node:test");
const assert = require("node:assert/strict");
const {valid, segment, paletteTime, defaultSeconds} = require("../frontend/winterline.js");
test("default holds for 895 seconds, travels for five, then switches",()=>{
 assert.equal(defaultSeconds,900);
 assert.equal(segment(178,900).part,16);
 assert.equal(segment(179,900).part,18);
 assert.equal(segment(180,900).station,1);
 assert.equal(segment(540,900).station,0);
});
test("reject invalid settings",()=>{
 for(const t of [NaN,Infinity,-10,0,5,11,45.5,86405])assert.equal(valid(t),false);
});
test("continuous source timestamps, palette and route when changing intervals",()=>{
 for (const t of [10,15,30,90,120,300,900,3600,86400]){
  assert.ok(valid(t));
  for(let i=0;i<6*t/5;i++){
   const {part,offset,station}=segment(i,t,2);
   assert.equal(offset+5*part,i*5);
   assert.equal(station,(2+Math.floor(i*5/t))%3);
   assert.equal(part===18,(i+1)%(t/5)===0);
   assert.equal(paletteTime(i*5+2,t,2,2700000),station*900000+(part===18?897000:0));
  }
 }
});
