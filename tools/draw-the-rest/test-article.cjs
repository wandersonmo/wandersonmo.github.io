const fs=require('node:fs'),assert=require('node:assert/strict')
// Regression tests for the trusted blog code only. Never execute a submission here.
const root=require('node:path').resolve(__dirname,'../..')
const post=root+'/draw-the-rest/'
const input=fs.readFileSync(post+'index.html','utf8').split('<script>')[1].split('</script>')[0].replace(/\r/g,'')
const guide=fs.readFileSync(root+'/draw-the-rest/for-agents.html','utf8')
const library=JSON.parse(guide.match(/<script type="application\/json" id="templates">(.+?)<\/script>/)[1])
// The article retains its original kit and verdicts.
assert.match(library.Animation,/^V9 — Show the hidden mechanism\./m)
library.Animation=library.Animation.replace(/^V9 — Show the hidden mechanism\.[^\n]+\n\n/m,'')
 .replace('https://wandersonmo.github.io/draw-the-rest/for-agents/agent-kit.zip.', 'https://wandersonmo.github.io/draw-the-rest/.')
const existing=new Map, copied=[]
function element(){return {
 focus(){},children:[],innerHTML:'',setAttribute(){},querySelectorAll(){return this.children},append(x){this.children.push(x)},replaceChildren(){this.children.length=0;this.t=''},
 get textContent(){return this.children.length?this.children.map(c=>typeof c==='string'?c:c.textContent).join(''):this.t||''},set textContent(t){this.t=t;this.children=[]}
}}
const document={querySelectorAll:()=>[],createElement:element, getElementById:k=>{if(!existing.has(k))existing.set(k,element());return existing.get(k)}}
const window={addEventListener(){}},matchMedia=()=>({matches:false,addEventListener(){}}),navigator={clipboard:{writeText:async s=>copied.push(s)}}
const cancelAnimationFrame=()=>{}
eval(input.slice(0,input.indexOf("radios.forEach((r,i)=>r.onchange")).replace("return {draw}\n})()","return {draw,ledgerStats}\n})()")+input.slice(input.indexOf("let reset\n$('copy').onclick"),input.lastIndexOf("document.fonts?.ready.then"))+'\n('+check.toString()+')()')
async function check(){
 let notes=0
 for(mode of [1,0,3]){
  const name=formatNames[mode]
  const source=library[name]
  assert.deepEqual(source.match(/\[.+?\]/g),['[TOPIC]','[QUESTION]'])
  for(topic=0;topic<3;topic++){
   updatePrompt()
   const highlights=$('prompt').children.filter(c=>typeof c!=='string')
   assert.equal(highlights.length,annotations[name].length)
   assert.equal($('artRef').href, 'references/'+name+'.jpg')
   assert.equal($('prompt').textContent,promptBody())
   for(const [str,kind,why,J] of annotations[name]){
    assert(source.includes(str)&&why[topic].length>10)
    assert((J?.[topic]??0)<(mode===0?films[topic].length:mode===3?[2,3,2][topic]:1))
    notes++
   }
   await $('copy').onclick()
   assert.equal(copied.at(-1),source)
   assert.equal($('copy').textContent,'Copied')
  }
 }
 clearTimeout(reset)
 assert.equal(new Set(copied).size,3)
 for(mode of [1,0,3]){
  const original=templates[formatNames[mode]]
  for(const [t,q,header] of [
    [' Tides ','','Topic = Tides'],
    ['',' Why tides? ','Question = Why tides?'],
    ['Why tides?','','Question = Why tides?'],
    ['Cost $& growth','What changed?','Topic = Cost $& growth\nQuestion = What changed?'],
    ['   ','  ','']
  ]){
   $('yourTopic').value=t;$('yourQuestion').value=q;syncInputs()
   assert.equal($('copy').textContent,header?'Copy prompt':'Copy template')
   await $('copy').onclick()
   assert.equal(copied.at(-1),header?header+'\n\n'+original.split('\n\n').slice(1).join('\n\n'):original)
   $('resetInputs').onclick()
   assert.equal(completePrompt(),original)
  }
 }
 clearTimeout(reset)
 assert.deepEqual([layout.small,layout.compact,layout.clustered].map(Cinema.ledgerStats),[[53,212,16],[4,256,16],[1,64,16]])
 topic=1;mode=0;time=0;playing=true;previous=100
 for(let rate of [1,1.5,2]){playbackRate=rate;let old=time;advanceFilm(previous+1000);assert.equal(time-old,rate)}
 time=duration()-.2;advanceFilm(previous+1000);assert.equal(time,duration());assert.equal(playing,false)
  function perms(arr,n){return n===0?[[]]:arr.flatMap(a=>perms(arr.filter(x=>x!==a),n-1).map(q=>[a,...q]))}
 let count=0
 function checkLevel(t,l,first,sets,n){
  let wins=0
  for(const p of sets){
   let g={...newRun(l),first}
   for(const a of p)g=move(g,t,a)
   g=move(g,t,'check');wins+=+g.done;count++
   art='';[drawBlock,drawFiles,drawReef][t](g)
   assert(!/NaN|undefined|Infinity/.test(art));assert(g.done||g.msg)
   if(!g.done){move(g,t,'undo');assert.equal(g.picks.length,p.length-1)}
   assert.deepEqual(move(g,t,'restart'),newRun())
  }
  assert.equal(wins,n)
 }
 const tiles=[0,1,2,3]
 for(let level=0;level<2;level++){
  checkLevel(0,level,0,perms(tiles,3),3)
 }
 for(let l=0;l<2;l++){
  let won=0
  for(let n=0;n<81;n++){
   let g=newRun(l),samples=[1,1,1]
   for(let i=0;i<4;i++){
    const a=Math.floor(n/3**i)%3
    samples=samples.map((x,k)=>x*[[3,2,1],[1,3,2],[1,2,3]][a][k])
    g=move(g,2,a)
    assert.deepEqual(population(g.picks).counts,samples)
    for(const progress of [0,.33,1]){
      art='';drawReef(g,progress);assert(!/undefined|Infinity|NaN/.test(art))
    }
   }
   const total=samples.reduce((a,b)=>a+b)
   assert.equal(g.done,l?5*Math.min(...samples)>=total:100*samples[2]>=55*total)
   assert(g.done||g.msg)
   won+=+g.done
   const last=g.picks.at(-1),result=JSON.stringify(g)
   g=move(g,2,'undo');assert.equal(g.picks.length,3)
   assert(!g.msg&&!g.done)
   assert.equal(JSON.stringify(move(g,2,last)),result)
   assert.deepEqual(move(g,2,'restart'),newRun())
   count++
  }
  console.log('Evolution round',l+1,won,'winning paths of 81')
  assert(won>1&&won<81)
 }
 for(let i=0;i<3;i++)checkLevel(1,i,0,Array.from({length:15},(_,j)=>tiles.filter(x=>(j+1)&1<<x)),1)
 assert.deepEqual([0,1,2].map(l=>needed(newRun(l)).map((x,i)=>x?letters[i]:'').join('')),['ABCD','C','AC'])
 assert.equal(count,255)
 console.log('PASS 255 game paths')
 console.log('PASS 24 copy-handler runs, 3 distinct exact templates, '+notes+' highlighted notes. Scan totals and 1x/1.5x/2x and end of playback checked.')
}
