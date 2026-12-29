const $ = id => document.getElementById(id)
const drive = location.pathname.startsWith('/drive')
const dialog = document.querySelector('dialog')
const question = $('question'), messages = $('messages')
let topic=null, busy=false
const paths={
  book:'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14',
  drive:'M9 3h6l8 14-3 5H4l-3-5z M9 3l8 14M15 3 4 22M4 12h16',
  folder:'M2 7V5q0-1 2-1h5l3 3h8q2 0 2 2v9q0 2-2 2H4q-2 0-2-2z',
  moon:'M20.8 14A9 9 0 0 1 10 3.2 9 9 0 1 0 20.8 14Z',
  sun:'M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0',
  clip:'M20 11 11 20a6 6 0 0 1-8-9l9-9a4 4 0 0 1 6 6l-9 9a2 2 0 0 1-3-3l8-8',
  sync:'M21 10a9 9 0 0 0-16-4L3 9m0-6v6h6M3 14a9 9 0 0 0 16 4l2-3m0 6v-6h-6',
  pause:'M8 5v14m8-14v14',play:'M7 4v16l13-8Z',arrow:'M12 20V4m-7 7 7-7 7 7',
  close:'M6 6l12 12M6 18 18 6',plus:'M12 4v16M4 12h16'
}
function icon(el,name){
  el.innerHTML='<svg aria-hidden="true" viewBox="0 0 24 24"><path d="'+paths[name]+'"/></svg>'
}
document.querySelectorAll('[data-icon]').forEach(i=>icon(i,i.dataset.icon))
function toggle(id,cls,initial,names,labels){
  let on=initial
  try{on=JSON.parse(localStorage.getItem('lens-'+id))??initial}catch{}
  function render(){
    document.body.classList.toggle(cls,on)
    icon($(id).querySelector('i'),names[+on])
    $(id).title=labels[+on]
    $(id).setAttribute('aria-label',labels[+on])
    if(id==='theme')paint()
  }
  $(id).onclick=()=>{
    on=!on
    render()
    try{localStorage.setItem('lens-'+id,JSON.stringify(on))}catch{}
  }
  render()
}
toggle('motion','paused',matchMedia('(prefers-reduced-motion: reduce)').matches,['pause','play'],['Pause motion','Resume motion'])
toggle('theme','night',false,['moon','sun'],['Switch to night','Switch to daylight'])
$(drive?'drive':'tutor').setAttribute('aria-current','page')
$('summary').textContent='Choose a chapter to begin. You can also drop a PDF anywhere on this page.'
if(drive){
  document.title='StudyLens · Drive Q&A'
  document.querySelector('h1').innerHTML='Ask across <em>your files.</em>'
  $('intro').textContent='Search your documents together or focus on one file.'
  question.placeholder='Ask about your documents…'
  for(const id of ['attach','load']){
    icon($(id).querySelector('i'),'sync')
    $(id).querySelector('span').textContent='Sync documents'
  }
  $('hint').textContent='All files'
  $('summary').textContent='Sync before your first question. Sync again to pick up changes.'
  $('filterLabel').hidden=false
}
$('filter').oninput=()=>{
  const file=$('filter').value.trim()
  $('hint').textContent=file?'1 file':'All files'
  $('attach').querySelector('span').textContent=file?'Sync · '+file:'Sync documents'
}
$('library').onclick=()=>dialog.showModal()
$('close').onclick=()=>dialog.close()
dialog.onclick=e=>{
  const r=dialog.getBoundingClientRect()
  if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dialog.close()
}
function showStatus(text=''){
  $('status').textContent=text
  $('status').hidden=!text
}
function lock(value){
  busy=value
  for(const id of ['attach','load','reset','filter','send'])$(id).disabled=value
  $('chat').setAttribute('aria-busy',String(value))
  $('ideas').querySelectorAll('button').forEach(b=>b.disabled=value)
}
async function request(url,options){
  let response
  try {
    response=await fetch(url,options)
  } catch {
    try {
      const health=await fetch('/health',{cache:'no-store'})
      if(!health.ok) throw Error()
    } catch {
      $('mode').textContent='Server offline'
      throw Error('StudyLens is offline. Open Start-StudyLens.command in the project folder, then reload this page.')
    }
    throw Error('Connection interrupted. Please retry. Your saved documents are still available.')
  }
  if($('mode').textContent==='Server offline') $('mode').textContent='Local workspace'
  const result=await response.json()
  if(!response.ok)throw Error(typeof result.detail==='string'?result.detail:'Check your request and try again.')
  return result
}
request('/health').then(r=>{
  if(r.dry_run)$('mode').textContent='Dry run · No live AI'
}).catch(()=>{$('mode').textContent='Server unavailable'})
function clearChat(){
  messages.replaceChildren()
  messages.hidden=true
  $('reset').hidden=true
  document.body.classList.remove('reading')
  showStatus()
}
$('reset').onclick=()=>{clearChat();question.value='';question.focus()}
async function load(file){
  if(busy)return
  if(!drive&&(!file||!/[.]pdf$/i.test(file.name)||file.size>100*1024*1024)){
    showStatus('Choose a PDF up to 100 MB.')
    return
  }
  dialog.close()
  lock(true)
  showStatus(drive?'Checking for changed documents…':'Reading '+file.name+'…')
  try{
    if(drive){
      const r=await request('/sync-drive',{method:'POST'})
      const source=r.source==='sample'?'Sample ZIP':'Google Drive'
      $('summary').textContent=source+' · '+r.updated+' indexed · '+r.unchanged+' reused · '+r.removed+' removed · '+r.chunks+' chunks'
      $('report').textContent=r.skipped.map(s=>s.file+' — '+s.reason).join('\n')
      clearChat()
      showStatus(source+' · '+(r.updated+r.unchanged)+' files ready'+(r.skipped.length?' · '+r.skipped.length+' skipped. See Sources.':''))
    }else{
      const data=new FormData()
      data.append('file',file)
      const r=await request('/upload',{method:'POST',body:data})
      topic=r.topicId
      clearChat()
      $('attach').querySelector('span').textContent=file.name
      $('hint').textContent=r.pages+' pages'
      $('summary').textContent=file.name+' · '+r.pages+' pages · '+r.chunks+' sections · '+r.images+' diagrams'
      $('load').querySelector('span').textContent='Replace PDF'
      $('intro').textContent='Your chapter is ready. Ask a question below.'
      showStatus('Chapter ready')
    }
    question.focus()
  }catch(e){showStatus(e.message)}
  finally{lock(false)}
}
$('load').onclick=$('attach').onclick=()=>drive?load():$('pdf').click()
$('pdf').onchange=()=>{const file=$('pdf').files[0];$('pdf').value='';if(file)load(file)}
window.addEventListener('dragover',e=>{
  e.preventDefault()
  if(!drive&&!busy)document.body.classList.add('drag')
})
window.addEventListener('dragleave',e=>{if(!e.relatedTarget)document.body.classList.remove('drag')})
window.addEventListener('drop',e=>{
  e.preventDefault()
  document.body.classList.remove('drag')
  if(drive)showStatus('Use Sync documents to refresh your files.')
  else load(e.dataTransfer.files[0])
})
function add(parent,tag,text,cls=''){
  const node=document.createElement(tag)
  node.textContent=text
  node.className=cls
  parent.append(node)
  return node
}
const prompts=drive?[
  ['Refund policy','What is our refund policy?'],
  ['Lost laptop','What should I do if I lose my laptop?'],
  ['Leave rules','How many earned leaves does an intern get?']
]:[
  ['Key concepts','What are the key concepts in this chapter?'],
  ['Simple explanation','Explain the main topic in simple terms.'],
  ['Practice questions','Give me three practice questions based on the chapter.']
]
for(const [label,text] of prompts){
  const button=add($('ideas'),'button',label)
  button.onclick=()=>{question.value=text;question.focus();if(drive)$('chat').requestSubmit()}
}
question.onkeydown=e=>{
  if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();$('chat').requestSubmit()}
}
$('chat').onsubmit=async e=>{
  e.preventDefault()
  const q=question.value.trim()
  if(busy)return
  if(q.length<2)return showStatus('Enter a longer question.')
  if(!drive&&!topic){showStatus('Choose a PDF to ask this question.');$('pdf').click();return}
  lock(true)
  showStatus()
  question.value=''
  messages.hidden=false
  $('reset').hidden=false
  document.body.classList.add('reading')
  add(messages,'article',q,'user')
  const reply=add(messages,'article','')
  add(reply,'strong','StudyLens')
  const content=add(reply,'div',drive?'Searching your files…':'Searching your chapter…')
  messages.scrollTop=messages.scrollHeight
  try{
    const body=drive?{query:q,file_name:$('filter').value.trim()||null}:{topicId:topic,question:q}
    const r=await request(drive?'/ask':'/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
    content.textContent=r.answer
    if(r.image){
      const img=add(reply,'img','')
      img.src=r.image.url
      img.alt=r.image.title
      add(reply,'small',r.image.title)
    }
    if(r.sources.length){
      const citations=drive?r.sources.join(' · '):'Pages '+[...new Set(r.sources.flatMap(s=>s.pages))].sort((a,b)=>a-b).join(', ')+' · Similarity '+r.debug.top_score
      add(reply,'div',citations,'source')
    }
    const copy=add(reply,'button','Copy answer')
    copy.onclick=async()=>{
      try{await navigator.clipboard.writeText(r.answer);copy.textContent='Copied'}
      catch{copy.textContent='Select the text to copy'}
      setTimeout(()=>copy.textContent='Copy answer',2000)
    }
  }catch(error){
    content.textContent=error.message
    if(!question.value)question.value=q
  }finally{
    lock(false)
    question.focus({preventScroll:true})
    messages.scrollTop=Math.min(messages.scrollHeight-messages.clientHeight,reply.offsetTop-20)
  }
}
