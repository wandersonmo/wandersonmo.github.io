const fs=require('node:fs'),assert=require('node:assert/strict')
// Regression tests for the trusted blog code only. Never execute a submission here.
const root=require('node:path').resolve(__dirname,'../..')
const post=root+'/draw-the-rest/'
const input=fs.readFileSync(post+'index.html','utf8').split('<script>')[1].split('</script>')[0].replace(/\r/g,'')
const guide=fs.readFileSync(root+'/draw-the-rest/for-agents.html','utf8')
const library=JSON.parse(guide.match(/<script type="application\/json" id="templates">(.+?)<\/script>/)[1])
// The article retains its original kit and verdicts.
assert.match(library.Animation,/^V7 — Show the hidden mechanism\./m)
library.Animation=library.Animation.replace(/^V7 — Show the hidden mechanism\.[^\n]+\n\n/m,'')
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
 for(mode of [1,0]){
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
    assert((J?.[topic]??0)<(mode===0?films[topic].length:1))
    notes++
   }
   await $('copy').onclick()
   assert.equal(copied.at(-1),source)
   assert.equal($('copy').textContent,'Copied')
  }
 }
 clearTimeout(reset)
 assert.equal(new Set(copied).size,2)
 for(mode of [1,0]){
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
 console.log('PASS 16 copy-handler runs, 2 distinct exact templates, '+notes+' highlighted notes. Scan totals and 1x/1.5x/2x and end of playback checked.')
}
