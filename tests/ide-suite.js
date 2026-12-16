// Run with VS Code --extensionTestsPath=<absolute path to this file>.
const assert=require('node:assert/strict');
const vscode=require('vscode');
const path=require('node:path');
const fs=require('node:fs');
const {execFileSync}=require('node:child_process');
exports.run=async()=>{
  const root=vscode.workspace.workspaceFolders[0].uri.fsPath;
  const extension=vscode.extensions.getExtension('agenttrace-local.agenttrace-local');
  assert.ok(extension,'Extension registered');
  const api=await extension.activate();
  const cli=path.resolve(__dirname,'../cli.py');
  const call=(...args)=>JSON.parse(execFileSync('python3',[cli,'--repo',root,...args],{encoding:'utf8'}));
  const cards=call('list').cards;
  assert.equal(cards.length,2);
  for(const card of cards){
    await vscode.commands.executeCommand('agenttrace.open',{id:card.id});
    assert.ok(api.openedCardIds().includes(card.id));
    assert.ok(api.panelHTML(card.id).includes(card.id));
    assert.ok(api.panelHTML(card.id).includes('Content-Security-Policy'));
  }
  const complete=cards.find(c=>c.status.complete);
  assert.ok(complete);
  const before=fs.readFileSync(path.join(root,'title.py'),'utf8');
  try{
    fs.writeFileSync(path.join(root,'title.py'),'def valid_title(s):\n    return True\n');
    await vscode.commands.executeCommand('agenttrace.refresh');
    assert.ok(api.panelHTML(complete.id).includes('재검토'));
    assert.ok(api.panelHTML(complete.id).includes('검증 없음·실패·오래됨'));
  }finally{fs.writeFileSync(path.join(root,'title.py'),before);}
  await vscode.commands.executeCommand('agenttrace.refresh');
  assert.ok(api.panelHTML(complete.id).includes('목표부터 커밋까지 연결되었습니다'));
  console.log('PASS: Extension Host activation, two live webviews, stale evidence refresh, restoration.');
};
