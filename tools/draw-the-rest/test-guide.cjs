// Exercise the same prompt assembly used by the page, including automatic mode.
const fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path');
const root=path.resolve(__dirname,'../..');
const source=fs.readFileSync(path.join(root,'draw-the-rest/for-agents.html'),'utf8').replaceAll('\r','');
const library=JSON.parse(source.match(/id="templates">(.+?)<\/script>/)[1]);
const raw=fs.readFileSync(path.join(root,'draw-the-rest/for-agents','llms.txt'),'utf8').replaceAll('\r','').replace(/^\ufeff/,'');
const script=source.split('<script>')[1].split('</script>')[0];
const start=script.indexOf('function promptText()'),end=script.indexOf('function showSelection()');
assert(start>0 && end>start);
const copy=new Function('templates','mode','q',script.slice(start,end)+'\nreturn promptText();');
assert.equal(library[''],raw);
const cases=JSON.parse(fs.readFileSync(path.join(__dirname,'cases.json'),'utf8'));
for(const [name,mode,question] of cases){
 const original=library[mode];
 const body=original.slice(original.indexOf('\n\n')+2);
 assert.equal(copy(library,{value:mode},{value:'   '}),original);
 assert.equal(copy(library,{value:mode},{value:' '+question+'  '}),'Question = '+question+'\n\n'+body,name);
 assert.equal(copy(library,{value:mode},{value:' <test> $& '}),'Topic = <test> $&\n\n'+body);
 assert.equal(copy(library,{value:''},{value:question}),'Question = '+question+'\n\n'+raw);
}
assert.equal(copy(library,{value:''},{value:''}),raw);
console.log('PASS automatic routing and all four prepared questions');
const zipFn=script.slice(script.indexOf('function taskZip('),script.indexOf('const bundle='));
const {taskZip,referenceNames}=new Function(zipFn+';return {taskZip,referenceNames};')();
if(process.argv[2]){
 (async()=>{
  for(const [id,mode,q] of [...cases,['auto','','São Paulo — 冬？']]){
   const prompt=copy(library,{value:mode},{value:q});
   const refs=referenceNames(mode).map(kind=>{
    const file='references/'+kind+'.jpg';
    return [file,fs.readFileSync(path.join(root,kind==='Lockstitch'?'draw-the-rest/for-agents':'draw-the-rest',file))];
   });
   const data=await taskZip(prompt,refs).arrayBuffer();
   fs.writeFileSync(path.join(process.argv[2],id+'.zip'),Buffer.from(data));
  }
 })().catch(err=>{console.error(err);process.exitCode=1});
}
