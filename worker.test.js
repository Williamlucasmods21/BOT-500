import test from 'node:test';
import assert from 'node:assert/strict';
import worker from './worker.js';
test('health endpoint reports worker', async()=>{
 const r=await worker.fetch(new Request('https://example.test/health'),{},{});
 assert.equal(r.status,200); assert.deepEqual(await r.json(),{ok:true,service:'BOT 500',mode:'webhook'});
});
test('wrong webhook path is not found',async()=>{
 const r=await worker.fetch(new Request('https://example.test/nope'),{WEBHOOK_PATH:'secret'},{});
 assert.equal(r.status,404);
});
test('webhook requires secret header',async()=>{
 const r=await worker.fetch(new Request('https://example.test/tg/p',{method:'POST',headers:{'content-type':'application/json'},body:'{}'}),{WEBHOOK_PATH:'p',WEBHOOK_SECRET:'s'},{});
 assert.equal(r.status,401);
});
