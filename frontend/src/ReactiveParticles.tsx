import {useEffect,useRef} from 'react'
export default function ReactiveParticles({phase,enabled}:{phase:'enter'|'success'|'idle';enabled:boolean}){
 const ref=useRef<HTMLCanvasElement>(null)
 useEffect(()=>{
 const c=ref.current;if(!c||!enabled||phase==='idle')return;const ctx=c.getContext('2d');const panel=c.parentElement?.querySelector<HTMLElement>('.v5-form');if(!ctx||!panel)return
 const bounds=panel.getBoundingClientRect(),w=c.width=Math.min(innerWidth,1600),h=c.height=Math.round(w*innerHeight/innerWidth),sx=w/innerWidth,sy=h/innerHeight
 const cols=24,rows=32,duration=phase==='enter'?1800:2200,enter=phase==='enter'
 const cells=Array.from({length:cols*rows},(_,i)=>{const x=i%cols,y=Math.floor(i/cols),delay=(x/cols*.65+y/rows*.15+Math.random()*.2)*.72;return {x,y,delay,dx:18+Math.random()*85,dy:-15-Math.random()*65,r:.5+Math.random()*1.2}})
 const mask=document.createElement('canvas');mask.width=cols;mask.height=rows;const mc=mask.getContext('2d');if(!mc)return
 let frame=0;const start=performance.now()
 function draw(now:number){const t=Math.min(1,(now-start)/duration),progress=enter?1-t:t;ctx!.clearRect(0,0,w,h);mc!.clearRect(0,0,cols,rows);mc!.fillStyle='#fff'
 for(const p of cells){const age=(progress-p.delay)/.28;if(age<=0){mc!.fillRect(p.x,p.y,1,1);continue}if(age>=1)continue;mc!.globalAlpha=1-age;mc!.fillRect(p.x,p.y,1,1);mc!.globalAlpha=1
 const x=(bounds.left+(p.x+.5)*bounds.width/cols)*sx+p.dx*age*age,y=(bounds.top+(p.y+.5)*bounds.height/rows)*sy+p.dy*age
 ctx!.globalAlpha=Math.sin(Math.PI*age)*.45;ctx!.fillStyle='#c4dce5';ctx!.fillRect(x,y,p.r*2,p.r)
 if((p.x+p.y)%11===0){const g=ctx!.createRadialGradient(x,y,0,x,y,14+age*18);g.addColorStop(0,'rgba(190,215,225,.12)');g.addColorStop(1,'rgba(190,215,225,0)');ctx!.fillStyle=g;ctx!.fillRect(x-32,y-32,64,64)}
 }
 ctx!.globalAlpha=1;panel!.style.maskImage='url('+mask.toDataURL()+')';panel!.style.maskSize='100% 100%';panel!.style.maskRepeat='no-repeat'
 if(t<1)frame=requestAnimationFrame(draw);else if(enter)panel!.style.removeProperty('mask-image')
 }
 frame=requestAnimationFrame(draw);return()=>{cancelAnimationFrame(frame);ctx.clearRect(0,0,w,h);panel.style.removeProperty('mask-image');panel.style.removeProperty('mask-size');panel.style.removeProperty('mask-repeat')}
 },[phase,enabled])
 return <canvas className="reactive-particles" ref={ref} aria-hidden="true"/>
}
