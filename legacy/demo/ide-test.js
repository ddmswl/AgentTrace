const vscode=require('vscode');
const assert=require('node:assert/strict');
const trace=require('../trace');
exports.run=async function(){
  const root=vscode.workspace.workspaceFolders[0].uri.fsPath;
  await vscode.extensions.getExtension('agenttrace-local.agenttrace-local').activate();
  for(const id of trace.ids(root)){
    await vscode.commands.executeCommand('agenttrace.open',{id});
    const body=vscode.window.activeTextEditor.document.getText();
    assert.ok(body.includes(id) && body.includes('커밋  연결됨'));
  }
  console.log('AgentTrace IDE card snapshots verified');
};
