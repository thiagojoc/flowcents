// Parabéns do mês quitado, lado do servidor: espera, confere de novo, avisa uma vez.
const fs=require('fs'),vm=require('vm');const src=fs.readFileSync(process.argv[2],'utf8'),app=fs.readFileSync(process.argv[3],'utf8');
let ruim=0;const ok=(b,t)=>{console.log(b?'  ok  ':'FALHA ',t);if(!b)ruim++};
const lista=s=>s.match(/const FRASES_QUITADO = \[[\s\S]*?\n\];/)[0];
ok(lista(src)===lista(app),'mesmas frases no app e no servidor');
const cod=src.slice(src.indexOf('const FRASES_QUITADO'),src.indexOf('async function main(){')).replace(/export function/g,'function');
let agora,docs,env,logs;class D extends Date{constructor(...a){a.length?super(...a):super(agora)}static now(){return agora}}
const get=(o,k)=>k.split('.').reduce((x,y)=>x&&x[y],o);
const snap=p=>({id:p.split('/').pop(),exists:!!docs[p],data:()=>JSON.parse(JSON.stringify(docs[p])),ref:{p}});
const db={collection:c=>({where:(k,_,v)=>({get:async()=>{const d=Object.keys(docs).filter(p=>p.startsWith(c+'/')&&get(docs[p],k)===v).map(snap);return{docs:d,size:d.length}}})}),
 runTransaction:async f=>f({get:async r=>snap(r.p),update:(r,o)=>{for(const[k,v]of Object.entries(o)){const s=k.split('.'),u=s.pop();s.reduce((x,y)=>x[y],docs[r.p])[u]=v}}})};
const cx={Date:D,Intl,JSON,db,console:{log:x=>logs.push(x),error:(...x)=>logs.push('ERRO '+x.join(' '))},ehMembro:async(c,u)=>u!=='intruso',sendPush:async(t,d)=>{env.push({t,...d});return new Set()},removeInvalidTokens:async()=>{}};
vm.createContext(cx);vm.runInContext(cod+';this.roda=avisarQuitados;this.frase=fraseQuitado',cx);
const H=h=>Date.parse(`2026-12-28T${h}:00-03:00`);
const c=(id,k={})=>({id,active:true,...k});
const monta=(casa={},em='14:00')=>{env=[];logs=[];docs={'casas/a':{fixedExpenses:[c('1'),c('2'),c('3',{active:false}),c('4',{desde:'2027-01'}),c('5',{ate:'2026-11'}),c('6',{pular:['2026-12']})],paidFixed:{'2026-12':['1','2']},quitadoAviso:{mes:'2026-12',em:new Date(H(em)).toISOString(),esperando:true},...casa},
 'users/u1':{casaId:'a',apelido:'Thiagão',nome:'Thiago',fcmTokens:['t1']},'users/u2':{casaId:'a',nome:'Ana Laise',fcmTokens:['t2']},'users/u3':{casaId:'a',nome:'Sem Aviso',fcmTokens:['t3'],avisosOff:['quitado']},'users/intruso':{casaId:'a',nome:'X',fcmTokens:['t4']},'users/u5':{casaId:'b',nome:'Y',fcmTokens:['t5']}}};
const roda=async h=>{agora=H(h);await cx.roda()};
(async()=>{
 monta();await roda('14:15');ok(!env.length&&docs['casas/a'].quitadoAviso.esperando,'antes de 25 minutos: espera');
 await roda('14:30');ok(env.map(e=>e.t[0]+e.titulo).join()==='t1Parabéns, Thiagão!,t2Parabéns, Ana!','avisa os dois da casa, cada um pelo nome; quem desligou e quem não é membro ficam fora');
 ok(env[0].corpo.startsWith('Todas as contas do mês foram pagas. Isso mostra o teu comprometimento'),'dezembro sai com a frase do Thiago');
 await roda('14:45');docs['casas/a'].quitadoAviso={mes:'2026-12',em:new Date(H('15:00')).toISOString(),esperando:true};await roda('15:40');ok(env.length===2,'uma vez por mês, mesmo que outro aparelho peça de novo');
 monta({paidFixed:{'2026-12':['1']}});await roda('14:40');ok(!env.length&&!docs['casas/a'].quitadoAviso.esperando&&!docs['casas/a'].quitadosAvisados,'desmarcou uma conta: não avisa');
 docs['casas/a'].paidFixed['2026-12']=['1','2'];docs['casas/a'].quitadoAviso={mes:'2026-12',em:new Date(H('15:00')).toISOString(),esperando:true};await roda('15:40');ok(env.length===2,'pagou de verdade depois: avisa');
 monta({},'22:50');agora=H('23:20');await cx.roda();ok(!env.length&&docs['casas/a'].quitadoAviso.esperando,'depois das 23h não toca o celular');agora=H('07:05')+864e5;await cx.roda();ok(env.length===2,'e sai às 7h');
 monta();agora=H('14:00')+4*864e5;await cx.roda();ok(!env.length,'aviso velho de mais de 3 dias é descartado');
 monta({fixedExpenses:[c('1')]});await roda('14:40');ok(!env.length,'uma conta só não é mês quitado');
 monta({bloqueada:true});await roda('14:40');ok(!env.length,'casa reembolsada não recebe');
 monta({quitadoAviso:{mes:'lixo',em:'x',esperando:true}});await roda('14:40');ok(!env.length&&!docs['casas/a'].quitadoAviso.esperando,'dado torto não quebra nem repete');
 const f=[];for(let i=0;i<24;i++){const m=new Date(Date.UTC(2026,11+i,1)).toISOString().slice(0,7);f.push(cx.frase(m))}
 ok(new Set(f.slice(0,12)).size===12&&f[0]!==f[12]&&f.every(x=>x&&!/[—–]/.test(x)),'12 meses sem repetir, dezembro seguinte é outra, nenhum travessão');
 ok(!logs.some(l=>/ERRO|Thiag|Ana/.test(l)),'registro público sem nome');
 console.log(ruim?'FALHOU':'QUITADO SERVIDOR OK');process.exit(ruim?1:0)})();
