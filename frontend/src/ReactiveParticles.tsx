import {useEffect,useRef} from 'react'
export default function ReactiveParticles({phase,enabled}:{phase:'enter'|'success'|'idle';enabled:boolean}){
 const ref=useRef<HTMLCanvasElement>(null)
 useEffect(()=>{
 const c=ref.current;if(!c||!enabled||phase==='idle')return
 const ctx=c.getContext('2d'),panel=c.parentElement?.querySelector<HTMLElement>('.v5-form');if(!ctx||!panel)return
 const b=panel.getBoundingClientRect(),w=c.width=Math.min(innerWidth,1280),h=c.height=Math.round(w*innerHeight/innerWidth),sx=w/innerWidth,sy=h/innerHeight
 const enter=phase==='enter',duration=enter?1800:2200
 const smooth=(x:number)=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x)}
 const particles=Array.from({length:650},()=>({x:(b.left+Math.random()*b.width)*sx,y:(b.top+Math.random()*b.height)*sy,dx:(Math.random()-.35)*240*sx,dy:-(45+Math.random()*160)*sy,delay:Math.random()*.35,r:.35+Math.random()*.9,seed:Math.random()*6.28}))
 const mist=document.createElement('canvas');mist.width=mist.height=96;const m=mist.getContext('2d');if(!m)return
 const g=m.createRadialGradient(48,48,0,48,48,48);g.addColorStop(0,'rgba(193,218,228,.20)');g.addColorStop(.4,'rgba(193,218,228,.10)');g.addColorStop(1,'rgba(193,218,228,0)');m.fillStyle=g;m.fillRect(0,0,96,96)
 let frame=0;const start=performance.now()
 panel.style.opacity=enter?'0':'1'
 function draw(now:number){const t=Math.min(1,(now-start)/duration),q=enter?1-t:t;ctx!.clearRect(0,0,w,h)
 const visible=1-smooth((q-.12)/.68);panel!.style.opacity=String(visible);panel!.style.filter='blur('+((1-visible)*7)+'px)'
 for(let i=0;i<particles.length;i++){const p=particles[i],age=smooth((q-p.delay)/.65),spread=age;const x=p.x+p.dx*spread+Math.sin(p.seed+age*5)*18*spread,y=p.y+p.dy*spread+Math.cos(p.seed+age*4)*9*spread
 const alpha=smooth(q/.18)*(1-smooth((q-.78)/.22))
 if(i%9===0){const size=38+spread*75;ctx!.globalAlpha=alpha*.65;ctx!.drawImage(mist,x-size/2,y-size/2,size,size*.7)}
 ctx!.globalAlpha=alpha*(.25+.4*Math.sin(Math.PI*age));ctx!.fillStyle='#d8e8ed';ctx!.beginPath();ctx!.arc(x,y,p.r,0,Math.PI*2);ctx!.fill()
 }
 ctx!.globalAlpha=1;if(t<1)frame=requestAnimationFrame(draw);else if(enter){panel!.style.removeProperty('opacity');panel!.style.removeProperty('filter')}
 }
 frame=requestAnimationFrame(draw);return()=>{cancelAnimationFrame(frame);ctx.clearRect(0,0,w,h);panel.style.removeProperty('opacity');panel.style.removeProperty('filter')}
 },[phase,enabled])
 return <canvas className="reactive-particles" ref={ref} aria-hidden="true"/>
}
