// Render the actual demo's JSON as an exact result image and the shared UI preview.
const fs=require('node:fs');
const path=require('node:path');
const {render,escape}=require('../ui');
const input=process.argv[2];
if(!input)throw Error('사용법: node tools/render_demo.js <demo.py 출력 폴더>');
const summary=JSON.parse(fs.readFileSync(path.join(input,'result.json'),'utf8'));
const complete=JSON.parse(fs.readFileSync(path.join(input,'complete.json'),'utf8'));
const root=path.resolve(__dirname,'..');
fs.mkdirSync(path.join(root,'docs/images'),{recursive:true});
fs.mkdirSync(path.join(root,'docs/evidence'),{recursive:true});
const text=(x,y,s,size=18,color='#dbe6ee')=>`<text x="${x}" y="${y}" font-size="${size}" fill="${color}">${escape(s)}</text>`;
const rect=(x,y,w,h,fill)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="10" fill="${fill}"/>`;
const names={why:'목표 확인',decision:'결정 확인',capture:'변경 수집',verification:'검증',review:'사람 검토',commit:'커밋 연결'};
let svg=`<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="690" viewBox="0 0 1100 690"><rect width="1100" height="690" fill="#10161d"/><g font-family="-apple-system,BlinkMacSystemFont,Segoe UI,sans-serif">`;
svg+=text(42,47,'AGENTTRACE / EXECUTED DEMO',14,'#7edac3');
svg+=text(42,91,'목표에서 검증·커밋까지, 하나의 기록으로',30);
svg+=text(42,123,'실제 Git / CLI 실행 결과 · 자동 시연의 사람 확인은 모의 동작입니다.',15,'#a4b6c5');
let n=0;for(const[k,ok]of Object.entries(summary.complete_status.flags)){const x=42+(n%3)*340,y=153+Math.floor(n/3)*74;svg+=rect(x,y,322,60,'#1c2c32')+text(x+18,y+36,`${ok?'✓':'○'} ${names[k]}`,19,ok?'#9de8d2':'#f3ce83');n++;}
svg+=rect(42,321,1002,106,'#192630')+text(62,351,'테스트 이력 / 실패를 보존하고 수정 후 다시 검증',19)+text(62,383,`첫 실행: ${summary.failed_test.result} (exit ${summary.failed_test.exit_code}) → 수정 후: ${summary.passed_test.result} (exit ${summary.passed_test.exit_code})`,17,'#a4b6c5')+text(62,410,'연결 커밋: '+summary.commit,14,'#7edac3');
svg+=rect(42,447,484,151,'#202a35')+text(62,481,'미검증 카드',21)+text(62,518,`완료: ${summary.incomplete_status.complete} · 누락 ${summary.incomplete_status.missing.length}개`,18,'#f3ce83')+text(62,555,'확인·검증 없는 작업은 완료로 표시하지 않음',16,'#a4b6c5');
svg+=rect(544,447,500,151,'#2b2921')+text(564,481,'테스트 이후 코드 변경',21)+text(564,518,`상태: ${summary.after_code_change.label}`,18,'#f3ce83')+text(564,555,'변경 수집·검증·승인·커밋 일치 상태 해제',16,'#a4b6c5');
svg+=text(42,645,'원본: docs/evidence/demo-result.json · 재현: python3 demo.py demo-output',14,'#8fa5b6')+'</g></svg>';
fs.writeFileSync(path.join(root,'docs/images/demo-result.svg'),svg);
// UI preview is explicitly labelled; it is not an IDE screenshot.
complete.card.repo='시연용 임시 Git 저장소 / title-project';
fs.writeFileSync(path.join(root,'docs/demo-preview.html'),render(complete,{preview:true}));
summary.repo='임시 Git 저장소 (실제 경로는 재실행 출력 참조)';
fs.writeFileSync(path.join(root,'docs/evidence/demo-result.json'),JSON.stringify(summary,null,2)+'\n');
console.log('Generated result image, shared UI preview, and demo evidence.');
