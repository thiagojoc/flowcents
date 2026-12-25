/* Festas do FlowCents: efeito ao abrir o app em data especial. Só é baixado no
   dia (quem decide é o trecho "festa" do index.html). Cada cena é função só do
   tempo, então dá para testar qualquer quadro. */
(function(){
const TAU=Math.PI*2, DUR=8.2;
const lim=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)), mix=(a,b,t)=>a+(b-a)*t;
const sai=t=>1-Math.pow(1-lim(t),3), vai=t=>{t=lim(t);return t*t*(3-2*t)}, mola=t=>{t=lim(t);return t===1?1:1-Math.pow(2,-10*t)*Math.cos(t*9)};
function sorte(s){return()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const lista=(n,s,f)=>{const r=sorte(s);return Array.from({length:n},(_,i)=>f(r,i))};
const _b={};
function brilho(cor){ if(_b[cor])return _b[cor]; const c=document.createElement('canvas');c.width=c.height=64;const x=c.getContext('2d'),g=x.createRadialGradient(32,32,0,32,32,32);
  g.addColorStop(0,'rgba('+cor+',1)');g.addColorStop(.25,'rgba('+cor+',.45)');g.addColorStop(1,'rgba('+cor+',0)');x.fillStyle=g;x.fillRect(0,0,64,64);return _b[cor]=c; }
function luz(c,x,y,r,cor,a){ if(a<=0||r<=0)return; c.globalAlpha=lim(a);c.drawImage(brilho(cor),x-r,y-r,r*2,r*2);c.globalAlpha=1; }
const curva=(x,W,y,q)=>y+q*(1-Math.pow(2*x/W-1,2));
function coracao(c,x,y,s,g,cor,a){ c.save();c.translate(x,y);c.rotate(g);c.scale(s,s);c.globalAlpha=lim(a);c.beginPath();c.moveTo(0,.95);c.bezierCurveTo(-1.5,-.05,-1,-1.05,-.42,-.95);c.bezierCurveTo(-.15,-.9,0,-.7,0,-.5);c.bezierCurveTo(0,-.7,.15,-.9,.42,-.95);c.bezierCurveTo(1,-1.05,1.5,-.05,0,.95);
  const d=c.createLinearGradient(-1,-1,1,1);d.addColorStop(0,cor[0]);d.addColorStop(1,cor[1]);c.fillStyle=d;c.fill();c.globalAlpha=lim(a)*.4;c.fillStyle='#fff';c.beginPath();c.ellipse(-.5,-.55,.17,.1,-.7,0,TAU);c.fill();c.restore(); }
function papel(c,p,x,y,t,a){ c.save();c.translate(x,y);c.rotate(p.g+t*p.w);c.scale(1,Math.cos(t*p.v+p.g));c.globalAlpha=lim(a);c.fillStyle=p.cor;c.fillRect(-p.s/2,-p.s*.3,p.s,p.s*.6);c.restore(); }

/* ---------- Natal: a manjedoura. A luz nasce do Menino Jesus. */
const nascimento=(()=>{
const _bj={};function bola(cor){if(_bj[cor])return _bj[cor];const c=document.createElement('canvas');c.width=c.height=128;const x=c.getContext('2d'),g=x.createRadialGradient(64,64,0,64,64,64);g.addColorStop(0,'rgba('+cor+',1)');g.addColorStop(.18,'rgba('+cor+',.55)');g.addColorStop(.45,'rgba('+cor+',.16)');g.addColorStop(1,'rgba('+cor+',0)');x.fillStyle=g;x.fillRect(0,0,128,128);return _bj[cor]=c;}
function luz(c,x,y,r,cor,a,ry){if(a<=0)return;c.globalAlpha=lim(a);c.drawImage(bola(cor),x-r,y-(ry||r),r*2,(ry||r)*2);c.globalAlpha=1;}
const P=s=>new Path2D(s);
const est=lista(170,3,r=>({x:r(),y:Math.pow(r(),1.25),s:.5+Math.pow(r(),4)*1.7,f:r()*TAU,w:1+r()*2.5}));
function ceu(c,W,H,t,cores){const g=c.createLinearGradient(0,0,0,H);cores.forEach(([p,k])=>g.addColorStop(p,k));c.fillStyle=g;c.fillRect(0,0,W,H);
  c.fillStyle='#fff';for(const e of est){c.globalAlpha=(.35+.45*Math.sin(t*e.w+e.f)**2)*(1-e.y*.8);c.beginPath();c.arc(e.x*W,e.y*H*.72,e.s,0,TAU);c.fill();}c.globalAlpha=1;}
function estrela(c,x,y,s,t,a){c.globalCompositeOperation='lighter';const p=1+.07*Math.sin(t*2.3)+.03*Math.sin(t*6.1);luz(c,x,y,s*5.5*p,'255,214,140',.5*a);luz(c,x,y,s*2,'255,244,214',.95*a);
  const raio=(L,w,g,k)=>{c.save();c.translate(x,y);c.rotate(g);const G=c.createLinearGradient(0,-L,0,L);G.addColorStop(0,'rgba(255,236,190,0)');G.addColorStop(.5,'rgba(255,250,232,'+k*a+')');G.addColorStop(1,'rgba(255,236,190,0)');c.fillStyle=G;c.beginPath();c.moveTo(0,-L);c.quadraticCurveTo(w*.12,-w*.12,w,0);c.quadraticCurveTo(w*.12,w*.12,0,L);c.quadraticCurveTo(-w*.12,w*.12,-w,0);c.quadraticCurveTo(-w*.12,-w*.12,0,-L);c.fill();c.restore();};
  raio(s*4.3*p,s*.62,0,1);raio(s*2.6*p,s*.5,Math.PI/2,1);raio(s*1.3*p,s*.34,Math.PI/4,.75);raio(s*1.3*p,s*.34,-Math.PI/4,.75);c.globalCompositeOperation='source-over';}
const poeira=lista(60,12,r=>({x:r()-.5,at:r(),v:.6+r()*.7,s:1.2+r()*2.6,f:r()*TAU}));
function brasas(c,x,y,L,A,t,a){c.globalCompositeOperation='lighter';for(const p of poeira){const k=(p.at+t*.11*p.v)%1;luz(c,x+p.x*L*(1+k*.5)+Math.sin(t+p.f)*8,y-k*A,p.s*2.2,'255,220,150',Math.sin(k*Math.PI)*.85*a);}c.globalCompositeOperation='source-over';}
const F={
 jose:P('M-10-97C-10-108 9-109 10-97C11-90 10-85 13-79C17-68 19-40 22 0L-24 0C-22-34-21-62-14-78C-11-84-11-90-10-97Z'), joseBraco:P('M5-72C16-68 24-62 33-63L34-56C24-51 12-53 2-58Z'),
 maria:P('M-7-66C-6-76 10-77 13-64C17-47 27-26 33 0L-24 0C-28-7-21-16-14-21C-17-34-13-45-7-52C-9-57-9-61-7-66Z'), mariaMaos:P('M-10-42L-25-50C-28-51-28-47-26-45L-12-31Z'),
};
function fig(c,x,y,s,vira,desenha){c.save();c.translate(x,y);c.scale(vira?-s:s,s);desenha();c.restore();}
function corpo(c,path,escuro,lado){c.fillStyle=escuro;c.fill(path);if(lado){c.save();c.clip(path);const g=c.createLinearGradient(lado[0],0,lado[1],0);g.addColorStop(0,'rgba('+lado[2]+','+lado[3]+')');g.addColorStop(1,'rgba('+lado[2]+',0)');c.fillStyle=g;c.fillRect(-60,-130,140,140);c.restore();}}
function ovelha(c,x,y,s,vira,cor,topo,deit){fig(c,x,y,s,vira,()=>{c.fillStyle=cor;if(!deit)[-11,-6,6,11].forEach(a=>c.fillRect(a-1.4,-12,2.8,12));const y0=deit?-9:-18;c.beginPath();[[-12,0,7],[-6,-5,8],[2,-6,8],[9,-3,8],[13,2,6],[4,3,9],[-6,3,9]].forEach(([a,b,r])=>{c.moveTo(a+r,y0+b);c.arc(a,y0+b,r,0,TAU);});c.fill();c.fillStyle=topo;c.beginPath();[[-6,-7,6],[2,-8,6],[9,-5,6]].forEach(([a,b,r])=>{c.moveTo(a+r,y0+b);c.arc(a,y0+b,r,0,TAU);});c.fill();c.fillStyle=cor;c.beginPath();c.ellipse(20,y0-5,6.5,4.6,.45,0,TAU);c.fill();c.beginPath();c.ellipse(15.5,y0-8,3.4,1.7,-.5,0,TAU);c.fill();});}
function manjedoura(c,W,H,t){
  ceu(c,W,H,t,[[0,'#070a1c'],[.5,'#14183a'],[1,'#2a1c33']]);estrela(c,W*.5,H*.1,13,t,lim((t-.4)/1));
  const s=Math.min(W/390,H/700),X=W/2,Y=H*.885,l=vai((t-.7)/2.2),pul=1+.035*Math.sin(t*1.7);
  const g=c.createLinearGradient(0,H*.86,0,H);g.addColorStop(0,'#3a2620');g.addColorStop(1,'#140d12');c.fillStyle=g;c.fillRect(0,H*.875,W,H);
  c.fillStyle='rgba(38,24,28,.96)';c.fillRect(X-158*s,H*.6,316*s,H*.28);for(let i=0;i<11;i++){c.fillStyle=i%2?'rgba(70,44,38,.5)':'rgba(52,33,32,.5)';c.fillRect(X-158*s+i*29*s,H*.6,28*s,H*.28);}
  c.globalCompositeOperation='lighter';luz(c,X,Y-34*s,235*s*pul,'255,190,96',.85*l);c.save();c.translate(X,Y-36*s);for(let i=0;i<18;i++){const a=i*TAU/18+t*.05,L=(190+50*Math.sin(i*2.4+t))*s*l;c.save();c.rotate(a);const G=c.createLinearGradient(0,0,L,0);G.addColorStop(0,'rgba(255,226,160,.26)');G.addColorStop(1,'rgba(255,210,130,0)');c.fillStyle=G;c.beginPath();c.moveTo(0,0);c.lineTo(L,-L*.07);c.lineTo(L,L*.07);c.fill();c.restore();}c.restore();c.globalCompositeOperation='source-over';
  c.fillStyle='#21141a';[-150,140].forEach(a=>c.fillRect(X+a*s,H*.6,11*s,H*.29));
  const teto=(dy,cor)=>{c.fillStyle=cor;c.beginPath();c.moveTo(X-186*s,H*.625+dy);c.lineTo(X,H*.535+dy);c.lineTo(X+186*s,H*.625+dy);c.lineTo(X+176*s,H*.645+dy);c.lineTo(X,H*.562+dy);c.lineTo(X-176*s,H*.645+dy);c.fill();};teto(0,'#4a3026');teto(9,'#2b1a1c');
  c.strokeStyle='rgba(214,160,92,.55)';c.lineWidth=1.3;const r=sorte(8);for(let i=0;i<80;i++){const k=r()*2-1,x=X+k*180*s,y=H*(.54+.088*Math.abs(k))+r()*9;c.beginPath();c.moveTo(x,y);c.lineTo(x+(r()-.5)*10,y+8+r()*9);c.stroke();}
  const q=.55*l+.1;
  fig(c,X-92*s,Y+4,1.42*s,0,()=>{corpo(c,F.jose,'#2a1b22',[24,-22,'255,196,110',q]);c.fillStyle='#d9a27c';c.beginPath();c.ellipse(3,-91,6.4,8,0,0,TAU);c.fill();c.fillStyle='#3a231d';c.beginPath();c.ellipse(4,-86,6,5.6,0,0,Math.PI);c.fill();corpo(c,F.joseBraco,'#3b2529',[34,0,'255,196,110',q]);c.strokeStyle='#5a3a28';c.lineWidth=2.6;c.lineCap='round';c.beginPath();c.moveTo(31,2);c.lineTo(34,-98);c.arc(28,-98,6,0,-Math.PI*.95,true);c.stroke();});
  fig(c,X+88*s,Y+4,1.55*s,0,()=>{corpo(c,F.maria,'#24345f',[-28,26,'255,206,130',q]);c.fillStyle='#e6b592';c.beginPath();c.ellipse(-1,-61,5.4,7,.18,0,TAU);c.fill();c.fillStyle='#e6b592';c.fill(F.mariaMaos);});
  ovelha(c,X-32*s,Y+34*s,1.15*s,0,'#cbb9a6','#f2dfc4',1);ovelha(c,X+52*s,Y+42*s,1.35*s,1,'#cbb9a6','#f2dfc4',1);
  c.save();c.translate(X,Y+4);c.scale(s*1.25,s*1.25);c.strokeStyle='#4b2f22';c.lineWidth=5;c.lineCap='round';[[-20,0,14,-22],[20,0,-14,-22]].forEach(([a,b,d,e])=>{c.beginPath();c.moveTo(a,b);c.lineTo(d,e);c.stroke();});c.fillStyle='#6b4430';c.beginPath();c.moveTo(-31,-30);c.lineTo(31,-30);c.lineTo(23,-11);c.lineTo(-23,-11);c.fill();c.fillStyle='rgba(0,0,0,.18)';c.fillRect(-28,-22,56,2);
  c.strokeStyle='#e8bd68';c.lineWidth=1.5;const h=sorte(4);for(let i=0;i<46;i++){const x=(h()*2-1)*30;c.beginPath();c.moveTo(x,-28);c.lineTo(x+(h()-.5)*13,-34-h()*6);c.stroke();}
  c.fillStyle='#fff4de';c.beginPath();c.ellipse(4,-37,18,7.5,-.06,0,TAU);c.fill();c.strokeStyle='rgba(205,165,120,.6)';c.lineWidth=1;[-4,3,10].forEach(a=>{c.beginPath();c.moveTo(a,-43.5);c.quadraticCurveTo(a+5,-37,a+1,-31);c.stroke();});c.fillStyle='#f0c4a0';c.beginPath();c.arc(-14,-40,6.6,0,TAU);c.fill();c.fillStyle='#fff4de';c.beginPath();c.arc(-15.5,-41,7.4,Math.PI*.55,Math.PI*1.75);c.fill();c.strokeStyle='rgba(120,70,50,.8)';c.lineWidth=.9;c.beginPath();c.arc(-11.4,-40.6,1.4,.2,Math.PI-.2);c.stroke();c.restore();
  c.globalCompositeOperation='lighter';luz(c,X-18*s,Y-46*s,50*s*pul,'255,214,140',.3*l);c.globalCompositeOperation='source-over';brasas(c,X,Y-30*s,150*s,H*.3,t,l);
}
return manjedoura;})();
/* ---------- Ano Novo: fogos */
const fogos=[[.8,.28,.27,'255,205,105',1.15],[1.35,.74,.2,'92,226,160',1],[1.95,.5,.15,'255,255,255',1.3],[2.6,.18,.2,'255,120,150',.95],[3.0,.84,.28,'120,180,255',1.05],[3.7,.36,.14,'92,226,160',1.1],[4.1,.66,.24,'255,205,105',1.3],[4.8,.22,.26,'190,140,255',1],[5.15,.8,.15,'255,150,90',1.1],[5.6,.5,.2,'255,205,105',1.45]].map((f,i)=>({t:f[0],x:f[1],y:f[2],cor:f[3],e:f[4],p:lista(120,100+i,(r,k)=>({a:r()*TAU,v:k%3?.8+.2*r():.2+.6*r(),d:r()*.5,b:r()*TAU}))}));
function anonovo(c,W,H,t){
  c.globalCompositeOperation='lighter';
  for(const f of fogos){ const X=f.x*W,Y=f.y*H,s=t-f.t+.75;
    if(s>0&&s<.75){ const k=sai(s/.75); for(let i=0;i<12;i++){const q=sai((s-i*.018)/.75);luz(c,X+Math.sin(q*9)*2,mix(H+10,Y,q),5-i*.35,'255,220,160',(1-i/12)*.8);} }
    const u=t-f.t; if(u<0||u>2.3)continue;
    luz(c,X,Y,170*f.e,f.cor,.5*Math.max(0,1-u/.35));
    for(const p of f.p){ const vida=1.6+p.d; if(u>vida)continue; const R=u=>118*f.e*p.v*(1-Math.exp(-u*2.6)),px=u=>X+Math.cos(p.a)*R(u),py=u=>Y+Math.sin(p.a)*R(u)+22*u*u;
      const a=Math.pow(1-u/vida,1.2),pis=u>.9?.5+.5*Math.sin(u*34+p.b):1,o=Math.max(0,u-.13);
      c.strokeStyle='rgba('+f.cor+','+a*.85*pis+')';c.lineWidth=1.7;c.lineCap='round';c.beginPath();c.moveTo(px(o),py(o));c.lineTo(px(u),py(u));c.stroke();
      luz(c,px(u),py(u),4.6,f.cor,a*pis); } }
  c.globalCompositeOperation='source-over';
}
/* ---------- Páscoa: ovos pintados quicam e um abre em flores */
const ovos=[[.13,37,'#f7a8c4','#fff3f8',0,.2],[.35,45,'#8fdcc2','#0f7a5c',1,.45],[.63,52,'#ffd98a','#e0703a',2,.05],[.88,39,'#a9c4ff','#4257b8',0,.6]];
const flores=lista(46,31,r=>({a:-Math.PI/2+(r()-.5)*2.5,v:.45+r()*.75,s:5+r()*7,cor:['#f7a8c4','#ffd98a','#a9c4ff','#ffffff','#8fdcc2'][r()*5|0],g:r()*TAU,w:(r()-.5)*3,at:r()*.5}));
function ovo(c,s,cor,tra,tipo,corte){ // corte: 0 inteiro, 1 metade de cima, 2 metade de baixo
  const forma=()=>{c.beginPath();c.moveTo(0,-s*1.28);c.bezierCurveTo(s*.72,-s*1.28,s,-s*.2,s,s*.12);c.bezierCurveTo(s,s*.72,s*.55,s,0,s);c.bezierCurveTo(-s*.55,s,-s,s*.72,-s,s*.12);c.bezierCurveTo(-s,-s*.2,-s*.72,-s*1.28,0,-s*1.28);};
  c.save(); if(corte){ c.beginPath();const L=corte===1?-s*2:s*2;c.moveTo(-s*1.2,L);c.lineTo(-s*1.2,0);for(let i=0;i<=8;i++)c.lineTo(-s*1.2+i*s*.3,(i%2?-.16:.1)*s);c.lineTo(s*1.2,L);c.closePath();c.clip(); }
  forma();c.save();c.clip();const g=c.createRadialGradient(-s*.35,-s*.6,s*.1,0,0,s*1.5);g.addColorStop(0,'#fff');g.addColorStop(.25,cor);g.addColorStop(1,cor);c.fillStyle=g;c.fillRect(-s*1.2,-s*1.5,s*2.4,s*2.7);
  c.fillStyle=c.strokeStyle=tra;c.lineWidth=s*.11;c.lineJoin='round';
  if(tipo===0){for(let k=-1;k<=1;k++)for(let i=-3;i<=3;i++){c.beginPath();c.arc((i+(k&1?.5:0))*s*.42,k*s*.5,s*.09,0,TAU);c.fill();}}
  if(tipo===1){[-.45,.42].forEach(y=>{c.beginPath();for(let i=-6;i<=6;i++)c.lineTo(i*s*.2,s*(y+(i%2?.1:-.1)));c.stroke();});c.fillRect(-s*1.2,-s*.09,s*2.4,s*.1);}
  if(tipo===2){[-.6,.55].forEach(y=>c.fillRect(-s*1.2,s*y,s*2.4,s*.1));for(let i=-2;i<=2;i++){for(let j=0;j<5;j++){c.beginPath();c.arc(i*s*.5+Math.cos(j*TAU/5)*s*.1,Math.sin(j*TAU/5)*s*.1,s*.07,0,TAU);c.fill();}}}
  const o=c.createLinearGradient(-s,0,s,0);o.addColorStop(.45,'rgba(0,0,0,0)');o.addColorStop(1,'rgba(10,10,40,.28)');c.fillStyle=o;c.fillRect(-s*1.2,-s*1.5,s*2.4,s*2.7);c.restore();c.restore(); }
function flor(c,x,y,s,g,cor,a){c.save();c.translate(x,y);c.rotate(g);c.globalAlpha=lim(a);c.fillStyle=cor;for(let i=0;i<5;i++){c.beginPath();c.ellipse(Math.cos(i*TAU/5)*s*.55,Math.sin(i*TAU/5)*s*.55,s*.5,s*.36,i*TAU/5,0,TAU);c.fill();}c.fillStyle='#f5b932';c.beginPath();c.arc(0,0,s*.26,0,TAU);c.fill();c.restore();}
function pascoa(c,W,H,t,o){
  if(o.video){for(const p of flores){const k=((p.at*2+p.v*.7+t*(.07+p.v*.05))%1.15)-.08;flor(c,(p.g/TAU)*W+Math.sin(t*1.3+p.g)*22,k*H,p.s*1.15,p.g+t*p.w,p.cor,lim(t));}return;}
  const chao=H-104, abre=2.1;
  ovos.forEach(([x,s,cor,tra,tipo,at],i)=>{ const u=t-at-.2; if(u<0)return; const X=x*W; let y,am=0;
    if(u<.62)y=mix(-90,chao-s,Math.pow(u/.62,2)); else { const v=u-.62,q=[[0,.52,86],[.52,.36,34],[.88,.22,10]].find(q=>v>=q[0]&&v<q[0]+q[1]); if(q){const k=(v-q[0])/q[1];y=chao-s-q[2]*4*k*(1-k);} else y=chao-s; am=Math.exp(-v*4)*Math.cos(v*22)*.16; }
    const gi=Math.sin(u*2.1+i)*.09*lim((u-1.6)*2), h=lim((y+s)/chao);
    c.fillStyle='rgba(0,0,0,'+.4*h*h+')';c.beginPath();c.ellipse(X,chao+3,s*.95*h,6*h,0,0,TAU);c.fill();
    c.save();c.translate(X,y+s);c.scale(1+am,1-am);
    if(i===2&&t>abre-.7){ const tre=t<abre?Math.sin(t*60)*.05:0,k=mola((t-abre)/.9);
      c.rotate(tre);c.translate(0,-s);
      if(t>=abre){luz(c,0,-s*.1,s*2.6,'255,217,138',.75*lim(1.6-(t-abre)*.35));}
      ovo(c,s,cor,tra,tipo,2); c.save();if(t>=abre){c.translate(s*.55*k,-s*.72*k);c.rotate(.62*k);}ovo(c,s,cor,tra,tipo,1);c.restore();
    } else { c.rotate(gi);c.translate(0,-s);ovo(c,s,cor,tra,tipo,0); }
    c.restore(); });
  for(const p of flores){ const u=t-abre-p.at; if(u<0)continue; const X=.63*W+Math.cos(p.a)*p.v*235*(1-Math.exp(-u*1.5)),Y=chao-52+Math.sin(p.a)*p.v*640*(1-Math.exp(-u*1.5))+34*u*u*.8+Math.sin(u*2+p.g)*5; flor(c,X+Math.sin(u*1.6+p.g)*12,Y,p.s*sai(u*3),p.g+u*p.w,p.cor,lim(5.4-u)); }
}
/* ---------- Namorados: duas luzes se encontram e desenham um coração */
const cor=lista(34,5,r=>({x:r(),s:5+Math.pow(r(),2)*17,v:70+r()*80,at:r()*4.4,f:r()*TAU,k:r()*3|0}));
const pontoC=a=>[16*Math.pow(Math.sin(a),3),-(13*Math.cos(a)-5*Math.cos(2*a)-2*Math.cos(3*a)-Math.cos(4*a))];
function namorados(c,W,H,t){
  const cs=[['#ff8fab','#e5305f'],['#ffb3c6','#ff5d8f'],['#ff6b6b','#c9184a']];
  for(const p of cor){const u=t-1.6-p.at*.8;if(u<0)continue;const y=H+30-u*p.v*1.5;coracao(c,p.x*W+Math.sin(u*1.6+p.f)*20,y,p.s,Math.sin(u*1.3+p.f)*.3,cs[p.k],lim(y/(H*.3))*.92);}
  const X=W/2,Y=H*.24,pul=t>2.3?1+.05*Math.max(0,Math.sin((t-2.3)*5.2))*Math.exp(-((t-2.3)%1.2)):1,E=6.6*pul,q=vai((t-.35)/1.75),N=90;
  c.globalCompositeOperation='lighter';c.lineCap=c.lineJoin='round';
  [1,-1].forEach((l,k)=>{const rgb=k?'255,190,120':'255,110,150'; const P=i=>{const [x,y]=pontoC(Math.PI*(1-i/N));return[X+l*x*E,Y+y*E]};
    const m=Math.floor(q*N); if(m<1)return;
    [[13,.13],[6,.3],[2.6,1]].forEach(([w,a])=>{c.strokeStyle='rgba('+rgb+','+a+')';c.lineWidth=w;c.beginPath();for(let i=0;i<=m;i++)c.lineTo(...P(i));c.stroke();});
    if(q<1){const [x,y]=P(q*N);luz(c,x,y,26,rgb,1);luz(c,x,y,9,'255,255,255',1);} });
  const u=t-2.1;if(u>0){luz(c,X,Y-20,230,'255,110,150',.55*Math.exp(-u*2)+.16);for(let i=0;i<26;i++){const a=i*TAU/26,R=150*(1-Math.exp(-u*3));luz(c,X+Math.cos(a)*R,Y+Math.sin(a)*R+18*u*u,5,'255,214,170',1-u/1.3);}}
  c.globalCompositeOperation='source-over';
}
/* ---------- São João: bandeirinhas ao vento e fagulhas da fogueira */
const fag=lista(95,11,r=>({x:(r()+r()+r())/3,v:150+r()*230,at:r()*2.6,f:r()*TAU,s:2+r()*4,vd:1.5+r()*1.7}));
function saojoao(c,W,H,t,o){
  const cs=['#ff5a5a','#ffc93c','#2ec4a0','#4d9bff','#ff8a3c','#f06bb0'];
  [[34,40,0,34],[4,74,.2,30],[-8,30,.4,26]].reverse().forEach(([y,q,at,tam],k)=>{const e=mola((t-at)/1.3),yy=mix(-140,y,e),b=Math.sin(t*1.5+k)*4,n=Math.round(W/(tam*1.12));
    c.strokeStyle='rgba(235,225,205,.75)';c.lineWidth=1.3;c.beginPath();for(let x=-8;x<=W+8;x+=8)c.lineTo(x,curva(x,W,yy,q+b));c.stroke();
    for(let i=0;i<n;i++){const x=(i+.5)*W/n,Y=curva(x,W,yy,q+b),w=tam*.8,h=tam*1.15,g=Math.sin(t*3+i*.7+k)*.16;c.save();c.translate(x,Y);c.rotate(g);c.transform(1,0,Math.sin(t*4+i)*.07,1,0,0);
      c.fillStyle=cs[(i*2+k)%6];c.beginPath();c.moveTo(-w/2,0);c.lineTo(w/2,0);c.lineTo(w/2,h);c.lineTo(0,h*.7);c.lineTo(-w/2,h);c.closePath();c.fill();
      c.fillStyle='rgba(255,255,255,'+(.1+.1*Math.sin(t*3+i))+')';c.fillRect(-w/2,0,w/2,h*.72);c.fillStyle='rgba(0,0,0,.16)';c.fillRect(-w/2,0,w,3);c.restore();} });
  const X=W/2,Y=H-92,a=lim((t-.5)/1.1),tr=1+.07*Math.sin(t*17)+.05*Math.sin(t*29);
  if(!o.video){luz(c,X,Y,330*tr,'255,120,40',.5*a);
  c.save();c.translate(X,Y);c.globalAlpha=a;[[-.38,1],[.38,1],[0,.86]].forEach(([g,k])=>{c.save();c.translate(0,6);c.rotate(Math.PI/2*(g>0?1:-1)+g*(g>0?-1:1)*1+(g?0:0));c.restore();});
  c.lineCap='round';[[-62,20,58,2],[62,20,-58,2],[-50,8,54,16]].forEach(([x1,y1,x2,y2],i)=>{c.strokeStyle=['#6b3d22','#7d4a2a','#583019'][i];c.lineWidth=15;c.beginPath();c.moveTo(x1,y1);c.lineTo(x2,y2);c.stroke();c.fillStyle='#c98d58';c.beginPath();c.ellipse(x1,y1,4.4,6.4,0,0,TAU);c.fill();});
  [[44,132,'#ff5a1f',0],[33,100,'#ff9a26',1.3],[20,66,'#ffd755',2.6],[9,34,'#fff6d2',4]].forEach(([w,h,cr,f])=>{const al=h*(.88+.12*Math.sin(t*9+f)+.06*Math.sin(t*17+f))*a,o=Math.sin(t*7+f)*w*.22;c.fillStyle=cr;c.beginPath();c.moveTo(-w,2);c.bezierCurveTo(-w*1.25,-al*.38,-w*.35+o,-al*.5,o*1.3,-al);c.bezierCurveTo(w*.4+o*.6,-al*.6,w*1.25,-al*.36,w,2);c.quadraticCurveTo(0,14,-w,2);c.fill();});
  c.restore();
  }
  c.globalCompositeOperation='lighter';for(const p of fag){const u=(t-.8-p.at);if(u<0)continue;const v=u%p.vd,k=v/p.vd;luz(c,X+(p.x-.5)*130*(1+k*2)+Math.sin(v*4+p.f)*13,Y-34-p.v*v,p.s*(1-k*.6)*1.7,k<.4?'255,214,120':'255,130,50',(1-k)*a);}c.globalCompositeOperation='source-over';
}
/* ---------- Black Friday: apaga tudo e acende o que ainda sobra */
function blackfriday(c,W,H,t,o){
  const r=o.alvo||[22,545,346,100],k=sai((t-.5)/1.1),m=mix(120,7,k),x=r[0]-m,y=r[1]-m,w=r[2]+m*2,h=r[3]+m*2,R=mix(120,25,k);
  if(o.video){const g=c.createLinearGradient(0,0,0,H),q=lim(t/.7),f=lim((r[1]-60)/H,.05,.95);g.addColorStop(0,'rgba(3,4,8,'+.3*q+')');g.addColorStop(f*.55,'rgba(3,4,8,'+.45*q+')');g.addColorStop(f,'rgba(3,4,8,'+.92*q+')');g.addColorStop(1,'rgba(3,4,8,'+.92*q+')');c.fillStyle=g;}else c.fillStyle='rgba(3,4,8,'+.9*lim(t/.7)+')';c.beginPath();c.rect(0,0,W,H);c.roundRect(x,y,w,h,R);c.fill('evenodd');
  const p=.5+.5*Math.sin(t*3.4),a=lim((t-1.2)/.5);c.save();c.globalAlpha=a;c.strokeStyle='#2ec990';c.lineWidth=2;c.shadowColor='#2ec990';c.shadowBlur=14+18*p;c.beginPath();c.roundRect(x,y,w,h,R);c.stroke();c.restore();
  if(t>1.2){const per=2*(w+h),d=((t-1.2)*300)%per,P=d<w?[x+d,y]:d<w+h?[x+w,y+d-w]:d<2*w+h?[x+w-(d-w-h),y+h]:[x,y+h-(d-2*w-h)];luz(c,P[0],P[1],20,'190,255,225',a);}
}
/* ---------- Aniversário: balões e confete */
const cc=['#2ec990','#ffc93c','#ff6b8b','#5aa9ff','#b78bff','#ffffff'];
const conf=lista(170,21,(r,i)=>({l:i%2,a:r(),v:.45+r()*.75,g:r()*TAU,w:(r()-.5)*8,v2:0,s:6+r()*6,cor:cc[r()*6|0],at:(i%4<2?.35:2.5)+r()*.18,q:r()*TAU})).map(p=>({...p,v:p.v,V:0,vv:0,v_:5+p.a*6})).map(p=>({...p,k:p.v,v:p.v_}));
const bal=[[.1,.5,34,0],[.29,.15,40,1],[.5,.75,36,2],[.73,.3,42,3],[.92,.62,33,4],[.2,2.1,30,2],[.62,2.4,34,0],[.86,2.0,31,1]];
function balao(c,x,y,s,cr,g){c.save();c.translate(x,y);c.rotate(g);c.strokeStyle='rgba(255,255,255,.4)';c.lineWidth=1.2;c.beginPath();c.moveTo(0,s*1.25);c.bezierCurveTo(-9,s*1.9,9,s*2.4,0,s*3.1);c.stroke();
  c.beginPath();c.moveTo(0,-s*1.15);c.bezierCurveTo(s*.72,-s*1.15,s,-s*.6,s,-s*.12);c.bezierCurveTo(s,s*.55,s*.35,s,0,s*1.15);c.bezierCurveTo(-s*.35,s,-s,s*.55,-s,-s*.12);c.bezierCurveTo(-s,-s*.6,-s*.72,-s*1.15,0,-s*1.15);c.fillStyle=cr;c.fill();
  const d=c.createRadialGradient(-s*.38,-s*.5,0,0,0,s*1.35);d.addColorStop(0,'rgba(255,255,255,.75)');d.addColorStop(.28,'rgba(255,255,255,.12)');d.addColorStop(.6,'rgba(0,0,0,0)');d.addColorStop(1,'rgba(0,0,30,.38)');c.fillStyle=d;c.fill();
  c.fillStyle=cr;c.beginPath();c.moveTo(0,s*1.1);c.lineTo(-s*.15,s*1.3);c.lineTo(s*.15,s*1.3);c.fill();c.restore();}
function aniversario(c,W,H,t){
  bal.forEach(([x,at,s,k],i)=>{const u=t-at;if(u<0)return;balao(c,x*W+Math.sin(u*1.2+i)*12,H+s*1.4-u*(152+i%3*18),s,cc[k],Math.sin(u*1.2+i+.6)*.1);});
  for(const p of conf){const u=t-p.at;if(u<0||u>5.6)continue;const an=mix(-1.22,-.98,p.a)+(p.g/TAU-.5)*.62,D=780*p.k*(1-Math.exp(-u*1.75)),x=p.l?W+8-Math.cos(an)*D*.62:-8+Math.cos(an)*D*.62,y=H*.86+Math.sin(an)*D+58*u*Math.min(u,1.9);papel(c,p,x+Math.sin(u*2.2+p.q)*14*lim(u),y,u,lim((5.6-u)*1.4));}
}
const CENAS={natal:nascimento,anonovo,pascoa,namorados,saojoao,blackfriday,aniversario};
const chuva=lista(90,77,r=>({x:r(),y:r(),v:.05+r()*.11,s:2+r()*4.5,f:r()*TAU}));
function faiscas(c,W,H,t){c.globalCompositeOperation='lighter';for(const p of chuva){const y=((p.y+t*p.v)%1.08-.04)*H;luz(c,p.x*W+Math.sin(t*1.1+p.f)*14,y,p.s*1.9,'255,206,120',(.35+.6*Math.abs(Math.sin(t*2.6+p.f)))*lim(t/1.2));}c.globalCompositeOperation='source-over';}
function quadro(c,tipo,W,H,t,o){ const dpr=o.dpr||1; c.setTransform(dpr,0,0,dpr,0,0);c.clearRect(0,0,W,H);
  const e=lim(t/.45)*lim((DUR-t)/.9); if(o.video&&tipo==='anonovo')faiscas(c,W,H,t);else CENAS[tipo](c,W,H,t,o); c.canvas.style.opacity=e; }
function tocar(raiz,tipo,o){ o=o||{}; const antes=raiz.querySelector('.festa'); if(antes)antes._fim(true);
  const d=document.createElement('div');d.className='festa';d.innerHTML='<i class="festa-veu"></i><canvas></canvas><div class="festa-txt"><b></b><p></p></div>';d.querySelector('b').textContent=o.titulo||'';d.querySelector('p').textContent=o.texto||'';d.dataset.tipo=tipo;raiz.appendChild(d);
  const cv=d.children[1],veu=d.firstChild,c=cv.getContext('2d'),tx=d.lastChild,W=d.clientWidth,H=d.clientHeight;o.dpr=Math.min(2,window.devicePixelRatio||1);cv.width=W*o.dpr;cv.height=H*o.dpr;
  if(o.alvo){const h=tx.offsetHeight,y=o.alvo[1]-34-h;tx.style.top=(y>24?y:o.alvo[1]+o.alvo[3]+34)+'px';}
  let vd=null; const MODO={pascoa:['cheio',1],anonovo:['cima',.557],namorados:['baixo',.498],saojoao:['baixo',.52],aniversario:['baixo',.462],blackfriday:['cima',.592]}[tipo];
  // Vídeo recusado pelo aparelho (economia de bateria, por exemplo): segue só o desenho.
  if(o.video){vd=document.createElement('video');vd.muted=true;vd.playsInline=true;vd.setAttribute('playsinline','');vd.setAttribute('muted','');vd.className='festa-video '+MODO[0];vd.style.height=(o.alvo?Math.max(220,o.alvo[1]-50):H*MODO[1])+'px';
    const semVideo=()=>{o.video=null;if(vd){vd.remove();vd=null;}};vd.onerror=semVideo;vd.src=o.video;d.insertBefore(vd,cv);const pr=vd.play();if(pr)pr.catch(semVideo);}
  let t0=null,raf=0,corte=0; const em=t=>{quadro(c,tipo,W,H,t,o);veu.style.opacity=cv.style.opacity;if(vd)vd.style.opacity=cv.style.opacity;const s=o.tTexto||(tipo==='natal'?1.7:tipo==='anonovo'?.9:tipo==='pascoa'||tipo==='namorados'?1.5:.8),k=sai((t-s)/.8),f=lim((DUR-.2-t)/.6);tx.style.opacity=k*f;tx.style.transform='translateY('+mix(22,0,k)+'px)';};
  d._fim=agora=>{cancelAnimationFrame(raf);if(vd){vd.onerror=null;vd.pause();}d.remove();if(o.fim&&!agora)o.fim();}; d._em=em;
  d.onclick=()=>{if(!corte)corte=1;};
  if(o.semMovimento){em(4.4);d.onclick=()=>d._fim();setTimeout(()=>{if(d.isConnected)d._fim();},DUR*1000);return d;}
  if(o.parado){em(o.parado);return d;}
  const passo=ts=>{if(t0===null)t0=ts;let t=(ts-t0)/1000;if(corte===1){if(t<DUR-.9)t0-=(DUR-.9-t)*1000;t=Math.max(t,DUR-.9);corte=2;}if(t>=DUR)return d._fim();em(t);raf=requestAnimationFrame(passo);};raf=requestAnimationFrame(passo);return d; }
const est=document.createElement('style');est.textContent=`.festa{position:fixed;inset:0;z-index:99000;touch-action:none;overflow:hidden;cursor:pointer}
.festa canvas{position:absolute;inset:0;width:100%;height:100%}
.festa-txt{position:absolute;left:30px;right:30px;top:41%;text-align:center;color:#fff;font-family:Sora,sans-serif;opacity:0;pointer-events:none;isolation:isolate}
.festa-txt{max-width:440px;margin:0 auto}
body:has(>.festa) #nicoBotao{visibility:hidden}
.festa-txt b{display:block;font-size:31px;line-height:1.15;font-weight:800;letter-spacing:-.02em;text-wrap:balance;text-shadow:0 2px 22px rgba(0,0,0,.7)}
.festa-txt p{margin:14px 0 0;font-size:16px;line-height:1.5;font-weight:500;color:#e6eaf2;text-wrap:pretty;text-shadow:0 1px 14px rgba(0,0,0,.9)}
.festa[data-tipo=blackfriday] .festa-txt{top:33%}
.festa-video{position:absolute;left:0;width:100%;object-fit:cover;opacity:0;filter:brightness(.85);pointer-events:none}
.festa-video.cheio{top:0;height:100%;filter:brightness(.6)}
.festa-video.cima{top:0;-webkit-mask-image:linear-gradient(#000 60%,transparent);mask-image:linear-gradient(#000 60%,transparent)}
.festa-video.baixo{bottom:0;-webkit-mask-image:linear-gradient(transparent,#000 24%);mask-image:linear-gradient(transparent,#000 24%)}
.festa-veu{position:absolute;inset:0;opacity:0;background:rgba(5,7,12,.9);-webkit-backdrop-filter:blur(9px);backdrop-filter:blur(9px)}
.festa[data-tipo=blackfriday] .festa-veu{display:none}
.festa[data-tipo=natal] .festa-txt{top:19%}
.festa[data-tipo=natal] .festa-txt::before{display:none}
.festa[data-tipo=natal] .festa-txt b,.festa[data-tipo=natal] .festa-txt p{text-shadow:0 2px 16px rgba(0,0,20,.95)}
.festa-txt::before{content:'';position:absolute;inset:-56px -60px;z-index:-1;background:radial-gradient(closest-side,rgba(5,7,12,.82),rgba(5,7,12,.6) 55%,rgba(5,7,12,0))}
`;document.head.appendChild(est);
window.FESTA={tocar,DUR,tipos:Object.keys(CENAS)};
})();
