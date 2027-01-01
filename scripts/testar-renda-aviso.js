// Renda mensal, lado do servidor: a data é a mesma do app, avisa quem deve, não repete e não conta nada no registro.
const fs=require('fs'),vm=require('vm');const src=fs.readFileSync(process.argv[2],'utf8'),app=fs.readFileSync(process.argv[3],'utf8');
let ruim=0;const ok=(b,t)=>{console.log(b?'  ok  ':'FALHA ',t);if(!b)ruim++};
const fn=src.match(/function domingoDePascoa\(a\)\{[\s\S]*?\n\}/)[0], cod=fn+src.slice(src.indexOf('export function feriadoNacional'),src.indexOf('async function avisarQuitados(){')).replace(/export function/g,'function');
let env,docs,logs=[];const cx={Date,JSON,console:{log:x=>logs.push(x)},db:{doc:p=>({get:async()=>({exists:!!docs[p],data:()=>docs[p]})})},sendPush:async(t,d)=>{env.push(d);return new Set()}};
vm.createContext(cx);vm.runInContext(cod+';this.T={dataDaRenda,rendasDoDia,avisarRendas}',cx);
const a=app.slice(app.indexOf('function feriadoNacional('),app.indexOf('// Caiu no sábado: muita empresa')),dc=app.match(/function diaDaCobranca\([^\n]*/)[0];const ap={Date};vm.createContext(ap);vm.runInContext(dc+'\n'+a+';this.f=dataDaRenda',ap);
let dif=[];for(let y=2026;y<2047;y++)for(let m=1;m<=12;m++)for(const dia of ['5u',1,15,31]){const k=y+'-'+String(m).padStart(2,'0');if(ap.f({dia},k)!==cx.T.dataDaRenda({dia},k))dif.push([k,dia])}
ok(!dif.length,'1.008 datas iguais no app e no servidor '+dif.slice(0,3));
const R=(k={})=>({id:'r1',nome:'Salário',valor:3000,dia:'5u',pessoa:'eu',desde:'2027-01',...k});
const roda=async(hoje,casa={},itens={},pessoa='patrão')=>{env=[];docs={['casas/c/meses/'+hoje.slice(0,7)]:{itens}};await cx.T.avisarRendas('c',{plano:'casal',rendas:[R()],...casa},{pessoa},['t'],'x',hoje);return env.length};
(async()=>{
 ok(await roda('2027-01-06')===0&&await roda('2027-01-07')===1,'janeiro de 2027: avisa dia 7 e não dia 6');ok(env[0].titulo==='💰 Salário: já caiu?'&&!/3\.?000/.test(JSON.stringify(env)),'texto certo, sem o valor na tela bloqueada');
 ok(await roda('2027-01-08')===0&&await roda('2027-01-09')===1&&await roda('2027-01-10')===0,'mais uma vez dois dias depois, e só');
 ok(await roda('2027-06-04')===1&&await roda('2027-06-05')===0,'5º dia útil no sábado: avisa na sexta');
 ok(await roda('2027-01-07',{},{a:{type:'income',value:3000,renda:'r1',rendaMes:'2027-01',date:'2027-01-06'}})===0,'já confirmou: não avisa');
 ok(await roda('2027-01-07',{},{a:{type:'income',value:2900,person:'eu',description:'salario',date:'2027-01-06'}})===0,'lançou por voz: não avisa');ok(await roda('2027-01-07',{},{a:{type:'income',value:3000,person:'eu',description:'Saldo inicial',date:'2027-01-01'}})===1,'saldo inicial não conta como salário');
 ok(await roda('2027-01-07',{},{},'patroa')===0&&await roda('2027-01-07',{plano:'individual'},{},'patroa')===1,'casal: só o celular do dono da renda; individual: sempre');
 ok(await roda('2027-01-07',{rendas:[R({pulados:['2027-01']})]})===0&&await roda('2027-01-07',{rendas:[R({ate:'2026-12'})]})===0&&await roda('2027-01-07',{bloqueada:true})===0,'já estava no saldo, não recebe mais, casa bloqueada: não avisa');
 ok(await roda('2027-02-28',{rendas:[R({dia:31})]})===1&&await roda('2027-03-02',{rendas:[R({dia:31})]})===1,'dia 31 vira 28 em fevereiro, e o segundo aviso passa para março');
 ok(await roda('2027-01-07',{rendas:[null,{},'x']})===0,'dado torto não quebra');ok(!logs.length,'nada no registro público');
 console.log(ruim?'FALHOU':'RENDA SERVIDOR OK');process.exit(ruim?1:0)})();
