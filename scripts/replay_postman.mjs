// Sanity-check collection request order and simple assertion scripts against the local HTTP API.
// This is a small independent runner, NOT Postman or Newman.
import fs from 'node:fs';import vm from 'node:vm';import assert from 'node:assert/strict';
const coll=JSON.parse(fs.readFileSync('postman/OrderFlow.postman_collection.json','utf8'));
const values=Object.fromEntries(coll.variable.map(x=>[x.key,x.value]));
if(process.env.BASE_URL) values.baseUrl=process.env.BASE_URL;
const expand=s=>s.replace(/\{\{([^{}]+)\}\}/g,(_,k)=>{if(values[k]===undefined)throw new Error('Missing collection variable '+k);return values[k]});
let requests=0,assertions=0,failures=0;
for(const item of coll.item){
 const req=item.request;
 const result=await fetch(expand(req.url),{method:req.method,headers:Object.fromEntries(req.header.map(h=>[h.key,expand(h.value)])),body:req.body?expand(req.body.raw):undefined});
 const body=await result.json();requests++;
 const pm={
  test(name,fn){assertions++;try{fn()}catch(e){failures++;console.log('FAIL',item.name,name,e.message)}},
  response:{json:()=>body,to:{have:{status:s=>assert.equal(result.status,s)}}},
  expect(actual){return {to:{eql:expected=>assert.deepEqual(actual,expected),include:expected=>assert.ok(actual.includes(expected))}}},
  collectionVariables:{set:(k,v)=>{values[k]=String(v)},get:k=>values[k]}
 };
 vm.runInNewContext(item.event[0].script.exec.join('\n'),{pm});
 console.log(result.status,item.name);
}
console.log(JSON.stringify({runner:"Independent Node HTTP replay of Postman collection scripts; not Newman",requests,assertions,failures}));
if(failures)process.exitCode=1;
