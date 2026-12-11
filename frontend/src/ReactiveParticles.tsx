import {useEffect,useRef} from 'react'
export default function ReactiveParticles({phase,enabled}:{phase:'enter'|'success'|'idle';enabled:boolean}){
 const ref=useRef<HTMLCanvasElement>(null)
 useEffect(()=>{const c=ref.current;if(!c||!enabled||phase==='idle')return;const ctx=c.getContext('2d');if(!ctx)return;const w=c.width=Math.min(innerWidth,1600),h=c.height=Math.round(w*innerHeight/innerWidth);const panel=c.parentElement?.querySelector('.v5-form')?.getBoundingClientRect();const sx=w/innerWidth,sy=h/innerHeight;const pw=(panel?.width||340)*sx,ph=(panel?.height||400)*sy;const particles=Array.from({length:320},(_,i)=>{const x=(Math.random()-.5)*pw,y=(Math.random()-.5)*ph;return {x,y,dx:(Math.random()-.5)*w*.65,dy:(Math.random()-.5)*h*.65,r:.5+Math.random()*1.6,color:['#67e8f9','#c4b5fd','#ffffff','#6ee7b7','#f9a8d4'][i%5]}});let frame=0;const start=performance.now(),duration=phase==='enter'?1800:1500;
 function draw(now:number){const t=Math.min(1,(now-start)/duration),q=phase==='enter'?Math.pow(1-t,3):t*t;ctx!.clearRect(0,0,w,h);for(const p of particles){ctx!.globalAlpha=Math.sin(Math.PI*t)*.85;ctx!.fillStyle=p.color;ctx!.beginPath();ctx!.arc(w/2+p.x+p.dx*q,h/2+p.y+p.dy*q,p.r,0,Math.PI*2);ctx!.fill()}if(t<1)frame=requestAnimationFrame(draw)}
 frame=requestAnimationFrame(draw);return()=>{cancelAnimationFrame(frame);ctx.clearRect(0,0,w,h)}
 },[phase,enabled])
 return <canvas className="reactive-particles" ref={ref} aria-hidden="true"/>
}
