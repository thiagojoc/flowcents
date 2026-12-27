// Painel de vendas no servidor: só o dono entra, números certos, baixa do Pix.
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
  CacheService:{getScriptCache:()=>({get:k=>/tok/.test(k)?'tok':cache[k],put:(k,v)=>cache[k]=v})},Utilities:{formatDate:()=>'2026-12-27',DigestAlgorithm:{SHA_256:1},Charset:{UTF_8:1},computeDigest:(a,x)=>[...require('crypto').createHash('sha256').update(x).digest()].map(b=>b>127?b-256:b)},ContentService:{createTextOutput:t=>t},
  SpreadsheetApp:{getActiveSpreadsheet:()=>({getSheetByName:n=>abas[n]||null,insertSheet:n=>abas[n]=nova()})},MailApp:{sendEmail:(a,b,d)=>{typeof a==='object'?st.mails.push(['cliente',a.to]):st.mails.push(['suporte',b,d])}},
  UrlFetchApp:{fetch:(u,o)=>{const re=(x,cod=200)=>({getContentText:()=>JSON.stringify(x),getResponseCode:()=>cod});
   if(/accounts:lookup/.test(u)){const t=JSON.parse(o.payload).idToken;return st.contas[t]?re({users:[st.contas[t]]}):re({},400)}
   if(/:batchGet$/.test(u)){if(st.semBanco)return re({},500);st.lotes=(st.lotes||0)+1;return re(JSON.parse(o.payload).documents.map(n=>{const k=n.split('/documents/')[1];return st.docs[k]?{found:{name:n,...fv(st.docs[k].usadaPor?{usadaPor:st.docs[k].usadaPor}:{})}}:{missing:n}}))}
   const m=u.match(/documents\/([^?]+)/);if(m&&o&&/patch/i.test(o.method||'')){const f=JSON.parse(o.payload).fields;st.docs[m[1]]={...(st.docs[m[1]]||{}),...Object.fromEntries(Object.entries(f).map(([k,v])=>[k,v.stringValue??v.booleanValue]))};return re({})}
   if(m)return st.docs[m[1]]?re(fv(st.docs[m[1]])):re({},404);return re([])}}};
 vm.createContext(c);vm.runInContext(src,c);
 vm.runInContext("tokenFirebase=function(){return 'tok'};bloquearCasasDaLicenca=function(){}",c);
 st.pessoa=(id,nome)=>{st.contas['t-'+id]={localId:id,email:id+'@x.com',displayName:nome};st.docs['users/'+id]={nome,casaId:'casa-'+id};st.docs['casas/casa-'+id+'/membros/'+id]={desde:'x'};st.docs['casas/casa-'+id]=st.docs['casas/casa-'+id]||{}};
 st.pede=(id,x={})=>{const r=c.doPost({parameter:{acao:'indique'},postData:{contents:JSON.stringify({idToken:'t-'+id,...x})}});try{return JSON.parse(r)}catch(e){return r}};
 st.vende=(status,id,cod,o={})=>c.doPost({parameter:{chave:'k',plano:'individual'},postData:{contents:JSON.stringify({currentStatus:status,sale:{id,amount:o.valor===undefined?47:o.valor},product:{id:212547},client:{name:o.nome||'Bia Souza',email:o.email||'bia@x.com'},...(cod?{saleMetas:[{meta_key:'utm_content',meta_value:'ind-'+cod}]}:{})})}});
 st.props=props;st.painel=(id,x={})=>{const r=c.doPost({parameter:{acao:'painel'},postData:{contents:JSON.stringify({idToken:'t-'+id,...x})}});try{return JSON.parse(r)}catch(e){return r}};
 st.roda=cod=>vm.runInContext(cod+";tokenFirebase=function(){return 'tok'}",c);
 st.passa=d=>st.agora+=d*864e5; st.avisa=()=>vm.runInContext('avisarIndicacoes()',c); st.usa=(id,venda)=>{const l=abas.Vendas.R.find(x=>String(x[1])===String(venda));st.docs['licencas/'+l[7]].usadaPor=id;st.docs['casas/casa-'+id].licenca=l[7]};
 return st;}
const dono=s=>{s.pessoa('thi','Thiago');s.contas['t-thi'].email='dono@x.com';return s};
const SRC0=src;{const h=require('crypto').createHash('sha256').update('dono@x.com').digest('hex');if(!/DONO_DIGITAL = '[0-9a-f]{64}'/.test(SRC0))throw Error('sem dono');}
let s=dono(monta());ok(s.painel('thi')==='nao','conta com outro e-mail não entra');ok(s.painel('ninguem')==='login','sem login não responde');
s.contas['t-thi'].email=null;ok(s.painel('thi')==='nao'&&!s.props.DONO_UID,'conta sem e-mail não vira dona');
s.props.DONO_UID='thi';s.pessoa('ise','Ise');s.docs['users/ise'].casaId='casa-thi';s.docs['casas/casa-thi/membros/ise']={desde:'x'};ok(s.painel('ise')==='nao'&&s.painel('ise',{pagar:'X',vendas:['1']})==='nao','a Ise, na mesma casa, não vê nem dá baixa');
let p=s.painel('thi');ok(p.vendas.length===0&&p.indicacoes.length===0,'começa vazio sem quebrar');
s.pessoa('ana','Ana Lima');const a=s.pede('ana',{pix:'ana@pix'}).codigo;
s.vende('waiting_payment',9,null);s.vende('paid',1,a,{nome:'Bia Souza'});s.vende('paid',2,a,{nome:'Caio Reis',email:'c@x.com'});s.vende('paid',3,null,{valor:0});s.vende('paid',4,null,{valor:'4700'});s.vende('refunded',4,null);s.vende('paid','TESTE-1',null);s.pessoa('bia','Bia');s.usa('bia',1);
p=s.painel('thi');const por=v=>p.vendas.map(x=>x.situacao).filter(x=>x===v).length;
ok(p.vendas.length===4&&por('ativada')===1&&por('parada')===2&&por('reembolsada')===1,'pix não pago e teste ficam fora; ativada, parada e reembolsada certas');
ok(p.vendas.find(x=>x.nome==='Bia').liquido===43.65&&p.vendas.some(x=>x.valor===0&&x.liquido===0)&&p.vendas.every(x=>x.valor<=57),'líquido de R$ 47 é R$ 43,65; cupom de 100% vale zero');
ok(!/@x\.com|souza|reis|"codigo":"FC|99999/i.test(JSON.stringify(p.vendas)),'vendas sem e-mail, sobrenome, telefone nem código');ok(s.lotes<=2,'confere os códigos numa leitura só');
ok(p.indicacoes.length===1&&p.indicacoes[0].pix==='ana@pix'&&p.indicacoes[0].itens.every(x=>x.situacao==='aguardando'),'indicações com a chave Pix');ok(s.painel('thi',{pagar:a,vendas:['1','2']}).baixas===0,'não dá baixa antes dos 7 dias');
s.passa(8);ok(s.painel('thi',{pagar:a,vendas:['1']}).baixas===1,'baixa só no que estava na tela');p=s.painel('thi');ok(p.indicacoes[0].itens.map(x=>x.situacao).join()==='paga,confirmada'&&s.pede('ana').itens.filter(x=>x.situacao==='paga').length===1,'quem indicou vê Pago');ok(s.painel('thi',{pagar:a,vendas:['1']}).baixas===0,'tocar duas vezes não repete');
s.semBanco=true;p=s.painel('thi');ok(p.vendas.every(x=>x.situacao!=='parada'&&x.situacao!=='ativada')&&p.vendas.length===4,'banco fora do ar: não chuta quem ativou');s.semBanco=false;
s.abas.Vendas.R.push([new Date(s.agora),'50','ERRO: paid','individual','Lia','l@x.com','','','','{}']);ok(s.painel('thi').vendas[0].situacao==='problema','venda que falhou aparece como problema');s.vende('paid',50,null,{nome:'Lia'});ok(s.painel('thi').vendas.filter(x=>x.nome==='Lia').length===1,'e some quando a entrega sai');
{const v=vm;const m=monta();m.pessoa('d','D');m.contas['t-d'].email='dono@x.com';const cod=src.replace(/DONO_DIGITAL = '[0-9a-f]{64}'/,"DONO_DIGITAL = '"+require('crypto').createHash('sha256').update('dono@x.com').digest('hex')+"'");m.roda(cod);ok(m.painel('d').vendas&&m.props.DONO_UID==='d','primeira vez: o e-mail certo prende o painel ao login');m.pessoa('z','Z');m.contas['t-z'].email='dono@x.com';ok(m.painel('z')==='nao','outra conta que pegue o e-mail depois não entra')}
console.log(ruim?'FALHOU':'PAINEL OK');process.exit(ruim)
