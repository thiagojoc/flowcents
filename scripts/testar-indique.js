// Indique e ganhe no servidor: venda pelo link, código digitado, reembolso, fraude simples, Pix e aviso.
const fs=require('fs'),vm=require('vm');const src=fs.readFileSync(process.argv[2],'utf8');
let ruim=0;const ok=(b,t)=>{console.log(b?'  ok  ':'FALHA ',t);if(!b)ruim++};
function monta(){
 const abas={},st={mails:[],agora:Date.parse('2026-12-27T12:00:00Z'),docs:{},contas:{},abas};
 const nova=()=>{const R=[];return{R,getLastRow:()=>R.length,appendRow:r=>R.push(r),setFrozenRows(){},getDataRange:()=>({getValues:()=>R.map(x=>x.slice())}),getRange:(l,c)=>({getValue:()=>R[l-1][c-1],setValue:v=>{R[l-1][c-1]=v}})}};
 class D extends Date{constructor(...a){a.length?super(...a):super(st.agora)}static now(){return st.agora}}
 const props={CHAVE:'k',PRODUTOS:'212547:individual,212548:casal',PROJETO:'p',SERVICE_ACCOUNT:'{}'},cache={};
 const fv=o=>({fields:Object.fromEntries(Object.entries(o).map(([k,v])=>[k,{stringValue:String(v)}]))});
 const c={console:{log(){},warn(){},error(){}},Date:D,JSON,Math,String,Number,Object,isFinite,parseFloat,Logger:{log(){}},
  PropertiesService:{getScriptProperties:()=>({getProperty:k=>props[k]||null,setProperty:(k,v)=>props[k]=v})},LockService:{getScriptLock:()=>({waitLock(){},releaseLock(){}})},
  CacheService:{getScriptCache:()=>({get:k=>/tok/.test(k)?'tok':cache[k],put:(k,v)=>cache[k]=v})},Utilities:{formatDate:()=>'2026-12-27'},ContentService:{createTextOutput:t=>t},
  SpreadsheetApp:{getActiveSpreadsheet:()=>({getSheetByName:n=>abas[n]||null,insertSheet:n=>abas[n]=nova()})},MailApp:{sendEmail:(a,b,d)=>{typeof a==='object'?st.mails.push(['cliente',a.to]):st.mails.push(['suporte',b,d])}},
  UrlFetchApp:{fetch:(u,o)=>{const re=(x,cod=200)=>({getContentText:()=>JSON.stringify(x),getResponseCode:()=>cod});
   if(/accounts:lookup/.test(u)){const t=JSON.parse(o.payload).idToken;return st.contas[t]?re({users:[st.contas[t]]}):re({},400)}
   const m=u.match(/documents\/([^?]+)/);if(m&&o&&/patch/i.test(o.method||'')){const f=JSON.parse(o.payload).fields;st.docs[m[1]]={...(st.docs[m[1]]||{}),...Object.fromEntries(Object.entries(f).map(([k,v])=>[k,v.stringValue??v.booleanValue]))};return re({})}
   if(m)return st.docs[m[1]]?re(fv(st.docs[m[1]])):re({},404);return re([])}}};
 vm.createContext(c);vm.runInContext(src,c);
 vm.runInContext("tokenFirebase=function(){return 'tok'};bloquearCasasDaLicenca=function(){}",c);
 st.pessoa=(id,nome)=>{st.contas['t-'+id]={localId:id,email:id+'@x.com',displayName:nome};st.docs['users/'+id]={nome,casaId:'casa-'+id};st.docs['casas/casa-'+id+'/membros/'+id]={desde:'x'};st.docs['casas/casa-'+id]=st.docs['casas/casa-'+id]||{}};
 st.pede=(id,x={})=>{const r=c.doPost({parameter:{acao:'indique'},postData:{contents:JSON.stringify({idToken:'t-'+id,...x})}});try{return JSON.parse(r)}catch(e){return r}};
 st.vende=(status,id,cod,o={})=>c.doPost({parameter:{chave:'k',plano:'individual'},postData:{contents:JSON.stringify({currentStatus:status,sale:{id,amount:o.valor===undefined?47:o.valor},product:{id:212547},client:{name:o.nome||'Bia Souza',email:o.email||'bia@x.com'},...(cod?{saleMetas:[{meta_key:'utm_content',meta_value:'ind-'+cod}]}:{})})}});
 st.passa=d=>st.agora+=d*864e5; st.avisa=()=>vm.runInContext('avisarIndicacoes()',c); st.usa=(id,venda)=>{const l=abas.Vendas.R.find(x=>String(x[1])===String(venda));st.docs['licencas/'+l[7]].usadaPor=id;st.docs['casas/casa-'+id].licenca=l[7]};
 return st;}
let s=monta();s.pessoa('ana','Ana Lima');let a=s.pede('ana');ok(/^ANA[A-Z2-9]{3}$/.test(a.codigo)&&a.itens.length===0&&a.valor===10,'cria um código com o nome: '+a.codigo);ok(s.pede('ana').codigo===a.codigo,'o código é sempre o mesmo');
ok(s.vende('paid',1,a.codigo)==='ok'&&s.mails.some(m=>m[1]==='bia@x.com'),'venda pelo link entrega normal');let i=s.pede('ana').itens;ok(i.length===1&&i[0].nome==='Bia'&&i[0].situacao==='aguardando'&&i[0].faltam===7,'aparece aguardando 7 dias, só com o primeiro nome');
s.vende('paid',1,a.codigo);ok(s.pede('ana').itens.length===1,'aviso repetido da Greenn não dobra');ok(s.avisa()===0,'antes dos 7 dias ninguém manda pagar');
s.passa(7.01);ok(s.pede('ana').itens[0].situacao==='confirmada','confirma depois de 7 dias');s.pede('ana',{pix:'+55 82 99999-0000'});ok(s.pede('ana').pix==='+55 82 99999-0000'&&String(s.abas.Indique.R[1][4]).startsWith("'"),'chave Pix com + fica como texto');
ok(s.avisa()===1&&/R\$ 10,00 para Ana Lima[\s\S]*99999-0000[\s\S]*venda 1/.test(s.mails.at(-1)[2])&&s.avisa()===0,'suporte avisado uma vez, com valor e chave');s.abas['Indicações'].R[1][6]='28/12';ok(s.pede('ana').itens[0].situacao==='paga','data em Pago em mostra pago');
s=monta();s.pessoa('ana','Ana Lima');a=s.pede('ana').codigo;s.vende('paid',2,a);s.vende('refunded',2,a);s.passa(9);ok(s.pede('ana').itens[0].situacao==='cancelada'&&s.avisa()===0,'reembolso cancela e não paga');
s.vende('paid',3,a,{email:'ana@x.com',nome:'Ana'});ok(s.pede('ana').itens.length===1,'comprar com o próprio código não vale');s.vende('paid',4,a,{valor:0});ok(s.pede('ana').itens.length===1,'compra de R$ 0,00 não gera Pix');s.vende('paid',5,'ZZZZZZ');s.vende('paid',6,null);ok(s.pede('ana').itens.length===1,'código que não existe e venda sem indicação passam direto');
s=monta();s.pessoa('ana','Ana');s.pessoa('bia','Bia');a=s.pede('ana').codigo;s.vende('paid',7,null);ok(s.pede('bia',{quem:a,so:1}).quem==='sem-venda','digitar sem ter comprado não vale');s.usa('bia',7);ok(s.pede('bia',{quem:a.toLowerCase(),so:1}).quem==='ok'&&s.pede('ana').itens.length===1,'digitado no cadastro vale');ok(s.pede('bia',{quem:a,so:1}).quem==='ja','só uma vez por compra');
s.vende('paid',8,null);s.pessoa('caio','Caio');s.usa('caio',8);ok(s.pede('caio',{quem:s.pede('caio').codigo,so:1}).quem==='proprio'&&s.pede('caio',{quem:'QQQQQQ',so:1}).quem==='codigo','próprio código e código errado são recusados');s.passa(31);ok(s.pede('caio',{quem:a,so:1}).quem==='antiga','compra de mais de 30 dias não vale');
ok(s.pede('ninguem')==='login','sem login não responde');s.contas['t-zeca']={localId:'zeca',email:'z@x.com'};ok(s.pede('zeca')==='nao-membro','sem o app ativado não indica');ok(s.pede('ana',{pix:'<script>'})==='pix','chave inválida recusada');
{const x=new Set();const m=monta();for(let k=0;k<300;k++){m.pessoa('u'+k,'Ío Ão');x.add(m.pede('u'+k).codigo)}ok(x.size===300&&[...x].every(v=>/^[A-Z2-9]{6}$/.test(v)),'300 pessoas, 300 códigos diferentes')}
s=monta();s.pessoa('ana','Ana');for(let k=0;k<60;k++)s.pede('ana');ok(s.pede('ana')==='limite','limite por hora');
console.log(ruim?'FALHOU':'INDIQUE OK');process.exit(ruim)
