const vscode=require('vscode');
const path=require('node:path');
const {execFile}=require('node:child_process');
const {render}=require('./ui');
function activate(context){
  const changed=new vscode.EventEmitter(),panels=new Map();
  let query='',onlyMissing=false;
  const root=()=>{if(!vscode.workspace.isTrusted)throw Error('신뢰한 작업 공간에서 사용하세요.');const f=vscode.workspace.workspaceFolders;if(!f||f.length!==1)throw Error('Git 저장소 최상위 폴더 한 개를 열어주세요.');return f[0].uri.fsPath;};
  const run=args=>new Promise((resolve,reject)=>{
    let repo;try{repo=root();}catch(e){reject(e);return;}
    const python=vscode.workspace.getConfiguration('agenttrace').get('pythonPath','python3');
    execFile(python,[path.join(context.extensionPath,'cli.py'),'--repo',repo,...args],{cwd:context.extensionPath,encoding:'utf8',maxBuffer:8*1024*1024,timeout:620000},(err,stdout,stderr)=>{
      let r;try{r=JSON.parse(stdout);}catch{reject(Error(`Python 응답 오류. agenttrace.pythonPath에 Python 3.11+ 경로를 지정하세요. ${stderr||err?.message||''}`));return;}
      if(r.error)reject(Error(r.error));else if(err&&!r.result)reject(err);else resolve(r);
    });
  });
  const input=(prompt,value='')=>vscode.window.showInputBox({prompt,value,ignoreFocusOut:true});
  async function refresh(){changed.fire();for(const [id,p]of panels){try{p.webview.html=render(await run(['show',id]));}catch{p.dispose();}}}
  const provider={onDidChangeTreeData:changed.event,getTreeItem:x=>x,async getChildren(){
    try{const data=await run(['list','--query',query,...(onlyMissing?['--missing']:[])]);
      if(!data.cards.length){const i=new vscode.TreeItem('작업 없음 — + 버튼으로 시작하세요');i.command={command:'agenttrace.new',title:'작업 추가'};return[i];}
      return data.cards.map(c=>{const i=new vscode.TreeItem(c.goal);i.id=c.id;i.contextValue='traceCard';i.description=`${c.status.label} · 누락 ${c.status.missing.length}`;i.tooltip=[data.branch,c.requirement,c.id,...c.status.missing].filter(Boolean).join('\n');i.iconPath=new vscode.ThemeIcon(c.status.complete?'pass':'circle-outline');i.command={command:'agenttrace.open',title:'작업 열기',arguments:[{id:c.id}]};return i;});
    }catch(e){const i=new vscode.TreeItem('AgentTrace를 시작할 수 없습니다');i.description=e.message;i.tooltip=e.message;i.command={command:'agenttrace.diagnose',title:'오류 확인'};return[i];}
  }};
  context.subscriptions.push(changed,vscode.window.registerTreeDataProvider('agenttrace.cards',provider));
  async function action(name,id){
    const call=(...args)=>run([name,id,...args]);
    if(['confirm-why','confirm-decision','capture'].includes(name)){
      if(name.startsWith('confirm-')&&await vscode.window.showInformationMessage('내용을 직접 검토하고 확인했나요?',{modal:true},'확인')!=='확인')return;await call();
    }else if(name==='edit'){
      const{card}=await run(['show',id]);const goal=await input('목표 수정 — 기존 확인 상태는 해제됩니다',card.goal);if(goal===undefined)return;
      const constraints=await input('제약 조건',card.constraints);if(constraints===undefined)return;const requirement=await input('요구사항 번호',card.requirement);if(requirement===undefined)return;
      await call('--goal',goal,'--constraints',constraints,'--requirement',requirement);
    }else if(name==='decision'){
      const choice=await input('선택한 구현 방법');if(choice===undefined)return;const reason=await input('선택 이유 — 공개 가능한 간결한 근거');if(reason===undefined)return;const alternatives=await input('검토한 대안과 선택하지 않은 이유');if(alternatives===undefined)return;
      await call('--choice',choice,'--reason',reason,'--alternatives',alternatives,'--source','human');
    }else if(name==='verify'){
      const raw=await input('실행할 명령을 JSON 인자 배열로 입력하세요. 셸 문법은 실행하지 않습니다.','["python3", "-m", "unittest", "discover"]');if(raw===undefined)return;
      let argv;try{argv=JSON.parse(raw);}catch{throw Error('JSON 배열 형식으로 입력하세요.');}
      if(!Array.isArray(argv)||!argv.length||argv.some(x=>typeof x!=='string'))throw Error('문자열 인자 배열이 필요합니다.');
      if(await vscode.window.showWarningMessage(`대상: ${root()}\n명령: ${JSON.stringify(argv)}\n명령은 해당 저장소의 권한으로 실행됩니다.`,{modal:true},'실행')!=='실행')return;
      const r=await vscode.window.withProgress({location:vscode.ProgressLocation.Notification,title:'AgentTrace 테스트 실행 중'},()=>call('--',...argv));vscode.window.showInformationMessage(`검증: ${r.result}${r.stable?'':' · 실행 중 파일 변경됨'}`);
    }else if(name==='review'||name==='request-changes'){
      const note=await input(name==='review'?'목표·이유·변경·테스트를 직접 확인한 검토 의견':'수정이 필요한 이유');if(note===undefined)return;
      if(name==='review'&&await vscode.window.showInformationMessage('현재 근거와 변경 내용을 승인할까요?',{modal:true},'승인')!=='승인')return;
      await run(['review',id,'--note',note,...(name==='review'?['--approved']:[])]);
    }else if(name==='link'){
      const revision=await input('연결할 기존 커밋 — Git 커밋은 직접 생성하세요','HEAD');if(revision===undefined)return;await call('--revision',revision);
    }else if(name==='export'){
      const uri=await vscode.window.showSaveDialog({defaultUri:vscode.Uri.file(path.join(root(),`trace-${id}.json`)),filters:{JSON:['json']}});if(uri){await call('--output',uri.fsPath);vscode.window.showInformationMessage('JSON을 내보냈습니다. 기존 파일은 덮어쓰지 않습니다.');}
    }else if(name==='delete-event'){
      const{card}=await run(['show',id]);const pick=await vscode.window.showQuickPick(card.events.map(e=>({label:`${e.kind} · ${e.time}`,description:e.id,id:e.id})),{placeHolder:'삭제할 이벤트 — 검토 승인이 해제됩니다'});if(pick&&await vscode.window.showWarningMessage('이 이벤트를 영구 삭제할까요?',{modal:true},'삭제')==='삭제')await call('--event-id',pick.id);
    }else if(name==='delete'){
      if(await vscode.window.showWarningMessage('이 카드와 근거를 영구 삭제할까요?',{modal:true},'삭제')!=='삭제')return;await call();panels.get(id)?.dispose();
    }else if(name!=='refresh')throw Error('지원하지 않는 동작입니다.');
  }
  async function open(item){
    if(!item?.id)throw Error('목록에서 작업을 선택하세요.');const id=item.id;if(panels.has(id)){panels.get(id).reveal();await refresh();return;}
    const data=await run(['show',id]);const panel=vscode.window.createWebviewPanel('agenttrace.detail','AgentTrace: '+data.card.goal,vscode.ViewColumn.One,{enableScripts:true,localResourceRoots:[]});panels.set(id,panel);panel.webview.html=render(data);
    panel.onDidDispose(()=>panels.delete(id),null,context.subscriptions);
    let busy=false;const allowed=new Set(['edit','confirm-why','decision','confirm-decision','capture','verify','review','request-changes','link','refresh','export','delete-event','delete']);
    panel.webview.onDidReceiveMessage(async msg=>{if(busy||!msg||!allowed.has(msg.action))return;busy=true;try{await action(msg.action,id);}catch(e){vscode.window.showErrorMessage(e.message);}finally{busy=false;await refresh();}},null,context.subscriptions);
  }
  const on=(name,fn)=>context.subscriptions.push(vscode.commands.registerCommand('agenttrace.'+name,async item=>{try{await fn(item);await refresh();}catch(e){vscode.window.showErrorMessage(e.message);}}));
  on('new',async()=>{const goal=await input('이번 변경의 목표');if(goal===undefined)return;const constraints=await input('제약 조건');if(constraints===undefined)return;const requirement=await input('요구사항 번호 (예: R01)');if(requirement===undefined)return;const card=await run(['new','--goal',goal,'--constraints',constraints,'--requirement',requirement]);await open(card);});
  on('open',open);on('refresh',async()=>{});on('search',async()=>{const q=await input('목표·요구사항·커밋 검색 — 빈 값은 전체',query);if(q!==undefined)query=q;});on('filter',async()=>{onlyMissing=!onlyMissing;vscode.window.showInformationMessage(onlyMissing?'누락 있는 작업만 표시':'전체 작업 표시');});on('diagnose',async()=>{await run(['list']);vscode.window.showInformationMessage('Python·Git·저장소 연결 정상');});
  let timer;context.subscriptions.push(vscode.workspace.onDidSaveTextDocument(()=>{clearTimeout(timer);timer=setTimeout(()=>refresh(),500);}),{dispose(){clearTimeout(timer);for(const p of panels.values())p.dispose();}});
  // Read-only diagnostics for Extension Host integration tests.
  return {openedCardIds:()=>[...panels.keys()],panelHTML:id=>panels.get(id)?.webview.html};
}
module.exports={activate};
