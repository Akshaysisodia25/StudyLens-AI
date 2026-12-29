// Layered Alpine lake, drawn once per size or palette change.
const canvas = document.querySelector('#landscape')
const ctx = canvas.getContext('2d')
const palettes = {
  dawn: ['#afcddd','#f6e8d6','#ffc792','#fffbd9','#d2a699','#a98f94','#747d90','#455e70','#203f50','#0d2835','#eead80'],
  night: ['#09152d','#28365d','#ac7895','#fff4dc','#726588','#494e76','#343e65','#1b2d51','#11203b','#071428','#ba91a0']
}
function paint() {
  const night = document.body.classList.contains('night')
  const p = night ? palettes.night : palettes.dawn
  const w = canvas.clientWidth, h = canvas.clientHeight
  const scale = Math.min(devicePixelRatio, 2)
  canvas.width = w * scale
  canvas.height = h * scale
  ctx.scale(scale,scale)
  let seed = 2891
  function rand() {
    seed = (seed * 16807) % 2147483647
    return seed / 2147483647
  }
  function wash(y, end, colors) {
    const gradient = ctx.createLinearGradient(0,y,0,end)
    colors.forEach((color,i) => gradient.addColorStop(i/(colors.length-1),color))
    ctx.fillStyle = gradient
    ctx.fillRect(0,y,w,end-y)
  }
  function disc(x,y,r,color) {
    ctx.fillStyle = color
    ctx.beginPath()
    ctx.arc(x,y,r,0,Math.PI*2)
    ctx.fill()
  }
  const lake = h*.76, xSun = w*.813, ySun = h*(w<h?.245:.39)
  wash(0,lake,[p[0],p[1],p[2]])
  if(night) for(let i=0;i<200;i++) disc(rand()*w,rand()*h*.51,rand()*1.1,'#fff9')
  const radius = Math.min(w*.055,h*.083)
  const light = ctx.createRadialGradient(xSun,ySun,radius,xSun,ySun,radius*4)
  light.addColorStop(0,night?'#fafaff30':'#fff3bfa8')
  light.addColorStop(1,'#ffffff00')
  disc(xSun,ySun,radius*4,light)
  disc(xSun,ySun,radius,p[3])
  for(let i=0;i<65;i++) {
    const x=rand()*w, y=(.15+rand()*.44)*h
    ctx.fillStyle=night?'#fff1':'#ffffff28'
    ctx.beginPath()
    ctx.ellipse(x,y,rand()*w*.13,rand()*2.7,-.025,0,Math.PI*2)
    ctx.fill()
  }
  function pine(x,y,size) {
    ctx.fillRect(x-size*.012,y-size,size*.024,size)
    ctx.beginPath()
    for(let j=1;j<11;j++) {
      const a=y-size+j*size*.084, b=size*(j*.013+rand()*.035)
      ctx.moveTo(x,a-size*.15)
      ctx.lineTo(x-b,a+rand()*size*.05)
      ctx.lineTo(x,a-size*.02)
      ctx.lineTo(x+b,a+rand()*size*.05)
    }
    ctx.fill()
  }
  function ridge(heights, color, trees=0) {
    const points=[]
    function segment(x,y,X,Y,rough) {
      if(X-x<2) {points.push([x,y]);return}
      const mid=(x+X)/2, v=(y+Y)/2+(rand()-.5)*rough
      segment(x,y,mid,v,rough*.59)
      segment(mid,v,X,Y,rough*.59)
    }
    const span=w/(heights.length-1)
    heights.slice(1).forEach((v,i)=>segment(i*span,heights[i]*h,(i+1)*span,v*h,h*.049))
    ctx.fillStyle=color
    ctx.beginPath()
    ctx.moveTo(0,h)
    for(const [x,y] of points) ctx.lineTo(x,y)
    ctx.lineTo(w,heights.at(-1)*h)
    ctx.lineTo(w,h)
    ctx.fill()
    if(trees) for(const [x,y] of points) {
      if(y<h && rand()<.34) pine(x,y+3,trees*h*(.1+rand()**3))
    }
  }
  ridge([.44,.36,.5,.45,.56,.61,.55,.49,.56,.48,.41,.49,.37],p[4])
  ridge([.37,.47,.53,.48,.61,.67,.62,.59,.53,.6,.51,.47,.39],p[5])
  ridge([.47,.54,.58,.66,.63,.71,.68,.61,.65,.58,.54],p[6],.012)
  ridge([.55,.61,.69,.72,.78,.74,.71,.68,.58,.51],p[7],.026)
  wash(lake,h,[p[2],p[6],p[8]])
  for(let i=0;i<1250;i++) {
    const x=rand()*w, y=rand()*(h-lake)
    ctx.fillStyle=Math.abs(x-xSun)<rand()*w*.14?p[3]+'ad':rand()<.5?'#ffffff30':'#15244b18'
    ctx.fillRect(x,lake+y,rand()*w*.042,rand()*1.6)
  }
  ridge([.64,.73,.78,.8,.84,1.05,1.1,.96,.83,.79,.72,.66],p[8],.065)
  ridge([.76,.84,.89,.93,1.02,1.09,1.03,.94,.88,.83,.75],p[9],.16)
  // Film grain on the still landscape.
  const pixels=ctx.getImageData(0,0,canvas.width,canvas.height)
  for(let i=0;i<pixels.data.length;i+=4) {
    const grain=(rand()-.5)*10
    for(let c=0;c<3;c++) pixels.data[i+c]+=grain
  }
  ctx.putImageData(pixels,0,0)
}
let resizeTimer
window.addEventListener('resize',()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(paint,140)})
