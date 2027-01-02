const $=s=>document.querySelector(s),el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const R=c=>(c/100).toLocaleString('pt-BR',{style:'currency',currency:'BRL',minimumFractionDigits:c%100?2:0});
const METAS=[
 ['moto','Moto','12.000','Faz o teste da parcela','Antes de comprar, guarda por um mês o valor que você pagaria de parcela. Se não fez falta, cabe no seu bolso. Se fez, você descobriu com o Dinheiro na mão. Separa também o documento, o capacete e o seguro.'],
 ['apto','Entrada do apartamento','40.000','A entrada não é tudo','Os bancos costumam pedir a partir de 20% do valor. Separa mais uns 5% para imposto e cartório. O FGTS pode entrar na entrada, se você e o imóvel cumprirem as regras: confere o saldo no aplicativo e as condições com o banco.'],
 ['cinco','Juntar R$ 5.000','5.000','Dois números por semana','Cada linha do quadro soma R$ 500. Risca por semana dois que somem R$ 100: 10 com 90, 20 com 80, 50 com 50. Apertou? Risca só o 10 e segue.'],
 ['dez','Juntar R$ 10 mil','10.000','Uma linha por semana','São 50 linhas iguais, e cada uma soma R$ 200. Semana apertada, pinta os pequenos. Semana boa, pinta a nota de R$ 100. Não precisa seguir a ordem. Pesou? Troca o valor para R$ 5.000 e faz metade do quadro.'],
 ['viagem','Viagem','6.000','São três potes, não um','Passagem, hospedagem e o que você gasta lá. O terceiro é o que quase todo mundo esquece, e ele volta na fatura.'],
 ['carro','Carro','12.000','O carro custa mais que a parcela','Soma a parcela, o seguro, o combustível, o IPVA e a oficina. É esse total que precisa caber no mês.'],
 ['reserva','Reserva de emergência','3.000','Começa por um mês','O primeiro alvo é um mês do custo da sua casa. Depois sobe para três e, se der, seis. Deixa num lugar seguro e fácil de sacar.'],
 ['janeiro','Janeiro sem susto','3.600','Soma o que chegou agora','IPVA, IPTU e material escolar. Divide por doze e guarda todo mês. No próximo janeiro, o Dinheiro já está lá, e ainda dá para pedir desconto à vista.'],
 ['outra','Outra meta','','Dá nome e data','Meta sem data vira vontade. Escolhe o mês e risca um quadrinho de cada vez.']];
const MES=['janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro'];
let meta='moto';const hoje=new Date();
const guarda=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}},pega=k=>{try{return JSON.parse(localStorage.getItem(k))}catch(e){return null}};
METAS.forEach(m=>{const b=el('button','',m[1]);b.type='button';b.dataset.k=m[0];b.onclick=()=>{escolher(m[0],true)};$('#met').append(b)});
function escolher(k,troca){meta=k;document.querySelectorAll('#met button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.k===k));const m=METAS.find(x=>x[0]===k);if(troca){$('#valor').value=m[2]?'R$ '+m[2]:'';$('#valor').classList.remove('ruim');$('#res').hidden=true}}
for(let i=0;i<36;i++){const d=new Date(hoje.getFullYear(),hoje.getMonth()+i,1),o=el('option','',MES[d.getMonth()]+' de '+d.getFullYear());o.value=i+1;$('#ate').append(o)}
$('#ate').value=String(Math.max(1,(2027-hoje.getFullYear())*12+12-hoje.getMonth()>0?(2027-hoje.getFullYear())*12+12-hoje.getMonth():12));
// quanto por mês: sempre valor cheio, arredondado para cima
function porMes(falta,n){const p=falta>=600000?5000:1000;return Math.ceil(falta/n/p)*p}
function quadro(total){ // quadrinhos iguais, valor cheio, no máximo 120
 const u=[1000,2000,5000,10000,20000,50000,100000,200000,500000,1000000].find(x=>total/x<=120)||Math.ceil(total/120/100000)*100000,n=Math.floor(total/u),r=total-n*u,l=Array(n).fill(u);if(r)l.push(r);return l}
const CINCO=[10,20,30,40,50,50,60,70,80,90],DEZ=[1,2,2,5,10,10,20,50,100];
function mostrar(total,tem,n){const r=$('#res');r.replaceChildren();const falta=total-tem,m=METAS.find(x=>x[0]===meta);
 if(falta<=0){const a=el('div','av');a.append(el('b','','Você já chegou'),document.createTextNode('O que você tem cobre essa meta. Parabéns!'));r.append(a);r.hidden=false;return r.scrollIntoView({block:'start'})}
 const pm=porMes(falta,n),mesesReais=Math.ceil(falta/pm),g=el('div','gr');g.append(el('span','','Guarda por mês'),el('b','',R(pm)),el('span','',(mesesReais===1?'Em 1 mês':'Em '+mesesReais+' meses')+' você junta '+R(falta)+'.'));r.append(g);
 const d=el('div','dica');d.append(el('b','',m[3]),document.createTextNode(m[4]));r.append(d);
 const linha=meta==='cinco'&&falta===500000?CINCO:meta==='dez'&&(falta===1000000||falta===500000)?DEZ:null,soma=linha?linha.reduce((a,b)=>a+b,0)*100:0,L=linha?Array(falta/soma).fill(linha).flat().map(x=>x*100):quadro(falta),k='fc_plano_'+meta+'_'+falta;let f=new Set((pega(k)||[]).filter(i=>i<L.length));
 r.append(el('h2','h3','O seu quadro: '+R(falta)));const p=el('div','pg'),pi=el('i');p.append(pi);const pt=el('p');pt.id='pt';const q=el('div','qd'+(linha?' d'+linha.length:''));
 const pinta=()=>{const s=[...f].reduce((a,i)=>a+L[i],0);pi.style.width=s/falta*100+'%';pt.textContent=s?R(s)+' de '+R(falta)+' guardados':'Guardou? Toca no quadrinho para riscar.'};
 L.forEach((v,i)=>{const b=el('button','',(v/100).toLocaleString('pt-BR'));b.type='button';b.setAttribute('aria-pressed',f.has(i));b.setAttribute('aria-label',R(v));b.onclick=()=>{f.has(i)?f.delete(i):f.add(i);b.setAttribute('aria-pressed',f.has(i));guarda(k,[...f]);pinta()};q.append(b)});pinta();r.append(p,pt,q);
 const ac=el('div','ac'),bi=el('button','','Imprimir o quadro');bi.type='button';bi.onclick=()=>print();ac.append(bi);if(navigator.share){const c=el('button','','Mandar para alguém');c.type='button';c.onclick=()=>navigator.share({text:'Monta o plano da sua meta aqui:',url:'https://flowcents.com.br/plano/'}).catch(()=>{});ac.append(c)}r.append(ac);
 r.hidden=false;r.scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'})}
$('#f').addEventListener('input',e=>e.target.classList.remove('ruim'));
$('#f').onsubmit=e=>{e.preventDefault();const V=$('#valor'),T=$('#tem'),v=lerDinheiro(V.value),t=T.value.trim()?lerDinheiro(T.value):0,ruim=!(v>0&&v<=1e10)?V:!(t>=0)?T:null;$('#erro').textContent='';if(ruim){ruim.classList.add('ruim');$('#erro').textContent=ruim===V?'Coloca quanto custa a sua meta.':'Confere quanto você já tem.';$('#res').hidden=true;ruim.focus();return}
 guarda('fc_plano',{meta,v:V.value,t:T.value,n:$('#ate').value});mostrar(Math.round(v),Math.round(t),+$('#ate').value)};
$('#fh').onsubmit=e=>{e.preventDefault();const s=lerDinheiro($('#sal').value),r=$('#rh');r.replaceChildren();$('#erroh').textContent='';if(!(s>0&&s<=1e9)){$('#sal').classList.add('ruim');$('#erroh').textContent='Coloca o salário do mês.';return}$('#sal').classList.remove('ruim');
 const a=Math.round(s/220),b=Math.round(s/210),x=Math.round(s/210*1.5),n=el('div','nu');[[R(a),'por hora até 15/12/2026'],[R(b),'por hora desde 16/12/2026'],[R(x),'hora extra, com 50%'],['210','é o divisor que deve estar no holerite']].forEach(([p,q])=>{const d=el('div');d.append(el('b','',p),el('span','',q));n.append(d)});r.append(n)};
const ini=pega('fc_plano'),pedido=new URLSearchParams(location.search).get('m')||'';
if(METAS.some(m=>m[0]===pedido))escolher(pedido,true);else if(ini&&METAS.some(m=>m[0]===ini.meta)){escolher(ini.meta);$('#valor').value=ini.v||'';$('#tem').value=ini.t||'';if([...$('#ate').options].some(o=>o.value===ini.n))$('#ate').value=ini.n}else escolher('moto',true);
