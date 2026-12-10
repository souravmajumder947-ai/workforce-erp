import {useEffect,useRef} from 'react'
export default function AuroraLandscape({energized,success}:{energized:boolean;success:boolean}){
 const ref=useRef<HTMLCanvasElement>(null)
 const state=useRef({energized,success})
 useEffect(()=>{state.current={energized,success}},[energized,success])
 useEffect(()=>{
 const canvas=ref.current;if(!canvas)return;const ctx=canvas.getContext('2d');if(!ctx)return
 const sky=document.createElement('canvas'),sc=sky.getContext('2d');if(!sc)return
 let w=0,h=0,frame=0,last=0,energy=0
 const media=matchMedia('(prefers-reduced-motion: reduce)')
 const still=()=>media.matches||document.documentElement.dataset.auroraMotion==='off'
 const rand=(n:number)=>{const x=Math.sin(n*127.1+311.7)*43758.5453;return x-Math.floor(x)}
 function resize(){const limit=Number(getComputedStyle(canvas!).getPropertyValue('--cinema-scale'))||0;w=Math.min(limit?Math.round(limit*canvas!.clientWidth/Math.max(1,canvas!.clientHeight)):1600,Math.max(320,canvas!.clientWidth));h=Math.max(200,Math.round(w*canvas!.clientHeight/Math.max(1,canvas!.clientWidth)));canvas!.width=sky.width=w;canvas!.height=sky.height=h}
 function ridge(layer:number){const points=[];for(let i=0;i<=180;i++){const x=i/180;const y=.64-layer*.035-(.06+layer*.018)*(Math.abs(Math.sin(x*11+layer))+Math.abs(Math.sin(x*23+layer*2))*.45)-rand(i+layer*200)*.012;points.push([x*w,y*h])}return points}
 function draw(t:number){
 if(!w||!h)return
 const phase=still()?0:t*.00023;energy+=(Number(state.current.success)*.8+Number(state.current.energized)*.35-energy)*.08
 const bg=sc!.createLinearGradient(0,0,0,h);bg.addColorStop(0,'#030918');bg.addColorStop(.55,'#123748');bg.addColorStop(1,'#071321');sc!.fillStyle=bg;sc!.fillRect(0,0,w,h)
 for(let i=0;i<260;i++){sc!.fillStyle='rgba(220,240,255,'+(.18+rand(i+500)*.65)+')';sc!.beginPath();sc!.arc(rand(i+1)*w,rand(i+300)*h*.53,.35+rand(i+900)*.85,0,Math.PI*2);sc!.fill()}
 sc!.globalCompositeOperation='screen'
 const colors=getComputedStyle(canvas!);const a=colors.getPropertyValue('--aurora-a').trim()||'#38f5c2',b=colors.getPropertyValue('--aurora-b').trim()||'#7168ff'
 for(let k=0;k<3;k++){for(let i=0;i<160;i++){const x=i/159;const xx=x*w;const y=h*(.24+k*.045+.085*Math.sin(x*7+phase+k)+.045*Math.sin(x*15-phase*.8));const length=h*(.11+.14*rand(i+k*170));const g=sc!.createLinearGradient(xx,y-length,xx,y+length*.3);g.addColorStop(0,b+'00');g.addColorStop(.48,b+'20');g.addColorStop(.8,a+'60');g.addColorStop(1,a+'00');sc!.globalAlpha=(.36+energy*.35)*(.5+rand(i+90)*.5);sc!.fillStyle=g;sc!.fillRect(xx-w/160,y-length,w/65,length*1.3)}}
 sc!.globalAlpha=1;sc!.globalCompositeOperation='source-over'
 for(let k=2;k>=0;k--){const p=ridge(k);sc!.beginPath();p.forEach(([x,y],i)=>i?sc!.lineTo(x,y):sc!.moveTo(x,y));sc!.lineTo(w,h*.66);sc!.lineTo(0,h*.66);sc!.closePath();sc!.fillStyle=['#071420','#142b3b','#294657'][k];sc!.fill();if(k>0){sc!.strokeStyle='#a4c3d326';sc!.lineWidth=1;sc!.beginPath();p.forEach(([x,y],i)=>i?sc!.lineTo(x,y):sc!.moveTo(x,y));sc!.stroke()}}
 ctx!.drawImage(sky,0,0);const horizon=Math.floor(h*.66);ctx!.fillStyle='#071827';ctx!.fillRect(0,horizon,w,h-horizon)
 for(let y=horizon;y<h;y+=3){const offset=y-horizon;const source=Math.max(0,horizon-offset);const shift=Math.sin(offset*.13+phase*3)*Math.min(8,offset*.045);ctx!.globalAlpha=.58-offset/(h-horizon)*.3;ctx!.drawImage(sky,0,source,w,3,shift,y,w,3)}
 ctx!.globalAlpha=1;const shade=ctx!.createLinearGradient(0,horizon,0,h);shade.addColorStop(0,'#03111a00');shade.addColorStop(1,'#020914bb');ctx!.fillStyle=shade;ctx!.fillRect(0,horizon,w,h-horizon)
 }
 function loop(t:number){if(!document.hidden&&t-last>1000/(Number(getComputedStyle(canvas!).getPropertyValue('--cinema-fps'))||12)){draw(t);last=t}frame=requestAnimationFrame(loop)}
 resize();draw(0);frame=requestAnimationFrame(loop);const observer=new ResizeObserver(resize);observer.observe(canvas)
 return()=>{cancelAnimationFrame(frame);observer.disconnect()}
 },[])
 return <canvas ref={ref} className="ultra-landscape" aria-hidden="true"/>
}
