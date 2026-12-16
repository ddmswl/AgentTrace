const t=require('./trace');
const [action,id,...args]=process.argv.slice(2);
const root=process.cwd();
try {
  if(action==='capture') t.capture(root,id,args.join(' '));
  else if(action==='test') process.exitCode=t.test(root,id,args);
  else if(action==='show') console.log(t.render(t.read(root,id)));
  else throw Error('사용법: node cli.js capture|test|show 카드ID [인자]');
} catch(e) {console.error(e.message); process.exitCode=1;}
