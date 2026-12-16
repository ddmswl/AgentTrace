const fs = require('node:fs');
const path = require('node:path');
const {randomUUID} = require('node:crypto');
const {execFileSync, spawnSync} = require('node:child_process');

function git(root, ...args) {
  return execFileSync('git', ['-C', root, ...args], {encoding:'utf8', stdio:['ignore','pipe','pipe'], maxBuffer:8*1024*1024}).trimEnd();
}
function storage(root) {
  const top = git(root,'rev-parse','--show-toplevel');
  if (fs.realpathSync(top) !== fs.realpathSync(root)) throw Error('Git 저장소의 최상위 폴더를 열어주세요.');
  return path.resolve(root, git(root,'rev-parse','--git-path','agenttrace'));
}
function folder(root,id) {
  if (!/^[0-9a-f-]{36}$/.test(id)) throw Error('잘못된 카드 ID');
  return path.join(storage(root),id);
}
function clean(s) {
  return String(s).replace(/(Bearer\s+)\S+/gi,'$1[REDACTED]')
    .replace(/((?:token|password|api[_-]?key)["']?\s*[:=]\s*["']?)[^\s"'&,;]+/gi,'$1[REDACTED]')
    .replace(/\b(?:ghp_|sk-)[A-Za-z0-9_-]{10,}/g,'[REDACTED]');
}
function event(root,id,source,kind,data) {
  const item = {time:new Date().toISOString(), source, kind, ...data};
  const dir = folder(root,id);
  const tmp = path.join(dir,randomUUID()+'.tmp');
  fs.writeFileSync(tmp,JSON.stringify(item,(_,v)=> typeof v === 'string' ? clean(v) : v),{mode:0o600});
  fs.renameSync(tmp,tmp.slice(0,-4)+'.json');
}
function create(root,goal) {
  if (!goal.trim()) throw Error('목표가 비어 있습니다.');
  const base = git(root,'rev-parse','HEAD');
  const id = randomUUID();
  fs.mkdirSync(folder(root,id),{recursive:true,mode:0o700});
  event(root,id,'사용자','요청',{goal:goal.trim(),base});
  return id;
}
function read(root,id) {
  const dir = folder(root,id);
  return fs.readdirSync(dir).filter(f=>f.endsWith('.json')).map(f=>JSON.parse(fs.readFileSync(path.join(dir,f)))).sort((a,b)=>a.time.localeCompare(b.time));
}
function confirm(root,id) {event(root,id,'사용자','Why 확인',{});}
function capture(root,id,reason) {
  if (!reason.trim()) throw Error('결정 이유를 입력하세요.');
  const files = git(root,'-c','core.quotePath=false','status','--short','--untracked-files=all');
  const diff = git(root,'diff','--no-ext-diff','--no-textconv','HEAD','--');
  event(root,id,'에이전트 CLI','변경 초안',{reason,files,diff});
}
function test(root,id,argv) {
  if (!argv.length) throw Error('테스트 명령이 필요합니다.');
  const r = spawnSync(argv[0],argv.slice(1),{cwd:root,encoding:'utf8',timeout:120000,maxBuffer:1024*1024});
  event(root,id,'테스트 프로세스','검증',{command:argv,exit:r.status,result:r.error || r.signal ? '실행 오류' : r.status===0 ? '통과':'실패',output:[r.stdout,r.stderr,r.error?.message,r.signal].filter(Boolean).join('\n').slice(-4000)});
  return r.status ?? 1;
}
function link(root,id) {
  const base=read(root,id).find(e=>e.kind==='요청').base;
  const hash=git(root,'rev-parse','HEAD');
  if (hash===base || git(root,'rev-list','--count',base+'..'+hash)!=='1' || git(root,'rev-parse',hash+'^')!==base) throw Error('카드 시작 직후의 단일 커밋에서 연결하세요.');
  event(root,id,'Git','커밋',{hash,files:git(root,'-c','core.quotePath=false','diff','--name-status',base,hash),diff:git(root,'diff','--no-ext-diff','--no-textconv',base,hash)});
}
function remove(root,id) {fs.rmSync(folder(root,id),{recursive:true});}
function ids(root) {const dir=storage(root); return fs.existsSync(dir)?fs.readdirSync(dir).filter(x=>/^[0-9a-f-]{36}$/.test(x)):[];}
function render(events) {
  const has=k=>events.some(e=>e.kind===k);
  return ['목표  '+events.find(e=>e.kind==='요청').goal,'Why  '+(has('Why 확인')?'사용자 확인':'미확인'),'검증  '+(events.filter(e=>e.kind==='검증').at(-1)?.result ?? '미확인'),'커밋  '+(has('커밋')?'연결됨':'미연결'),'',
    ...events.map(({time,source,kind,...fields})=>[time+'  '+source+'  |  '+kind,...Object.entries(fields).map(([k,v])=>k+'  '+(Array.isArray(v)?JSON.stringify(v):v))].join('\n'))].join('\n\n');
}
module.exports={git,storage,create,read,confirm,capture,test,link,remove,ids,render};
