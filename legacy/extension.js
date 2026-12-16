const v=require('vscode');
const t=require('./trace');
function activate(ctx) {
  const root=()=>{const p=v.workspace.workspaceFolders?.[0]?.uri.fsPath;if(!p)throw Error('Git 저장소를 열어주세요.');return p;};
  const changed=new v.EventEmitter();
  const provider={onDidChangeTreeData:changed.event,getTreeItem:item=>item,getChildren:()=>{
    try {return t.ids(root()).map(id=>{
      const item=new v.TreeItem(t.read(root(),id).find(e=>e.kind==='요청').goal);
      item.id=id; item.contextValue='traceCard';item.tooltip=id;
      item.command={command:'agenttrace.open',title:'기록 열기',arguments:[item]};return item;
    });}catch{return [];}
  }};
  ctx.subscriptions.push(changed,v.window.registerTreeDataProvider('agenttrace.cards',provider));
  const on=(name,fn)=>ctx.subscriptions.push(v.commands.registerCommand('agenttrace.'+name,async item=>{
    try{await fn(item); changed.fire();}catch(e){v.window.showErrorMessage(e.message);}
  }));
  on('new',async()=>{const goal=await v.window.showInputBox({prompt:'이번 변경의 목표와 이유',ignoreFocusOut:true});if(goal===undefined)return;
    const id=t.create(root(),goal); await v.window.showInformationMessage('카드를 생성했습니다. 기록 화면에서 카드 ID를 복사할 수 있습니다.');});
  on('confirm',item=>t.confirm(root(),item.id));
  on('open',async item=>{
    const doc=await v.workspace.openTextDocument({language:'plaintext',content:'카드 ID  '+item.id+'\n\n'+t.render(t.read(root(),item.id))});
    await v.window.showTextDocument(doc,{preview:true});
  });
  on('link',item=>t.link(root(),item.id));
  on('delete',async item=>{if(await v.window.showWarningMessage('로컬 카드와 수집 기록을 삭제할까요?',{modal:true},'삭제')==='삭제')t.remove(root(),item.id);});
}
exports.activate=activate;
