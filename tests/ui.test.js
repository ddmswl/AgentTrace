const {test}=require('node:test');
const assert=require('node:assert/strict');
const {render}=require('../ui');
test('untrusted repository text is escaped in headings and events',()=>{
  const attack='<img src=x onerror="alert(1)">';
  const html=render({card:{id:'test',goal:attack,repo:'/tmp',events:[{kind:'decision',reason:attack}]},branch:'main',status:{label:'진행 중',complete:false,flags:{why:false},missing:[attack]}});
  assert.ok(!html.includes(attack));
  assert.ok(html.includes('&lt;img'));
  assert.match(html,/default-src 'none'/);
  assert.match(html,/script-src 'nonce-/);
  assert.ok(!html.includes('unsafe-inline'));
});
test('complete state renders six traceability stages and real evidence fields',()=>{
  const flags=Object.fromEntries(['why','decision','capture','verification','review','commit'].map(k=>[k,true]));
  const html=render({card:{id:'test',goal:'목표',repo:'/tmp',events:[{kind:'verification',result:'failed',exit_code:4,output:'실패 근거'}]},branch:'main',status:{label:'완료',complete:true,flags,missing:[]}});
  assert.match(html,/실패 근거/);assert.match(html,/exit_code/);
  assert.equal((html.match(/class="step ok"/g)||[]).length,6);
});
