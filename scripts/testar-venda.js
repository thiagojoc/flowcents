const fs=require('fs'),vm=require('vm');const src=fs.readFileSync(process.argv[2],'utf8');
function monta({licencaFalha=false,emailFalha=false,plan=[]}={}){
 const st={mails:[],lic:[],rows:[['h']],lf:licencaFalha,ef:emailFalha};
 const aba={getLastRow:()=>st.rows.length,appendRow:r=>st.rows.push(r),getDataRange:()=>({getValues:()=>st.rows}),getRange:(l,c)=>({getValue:()=>st.rows[l-1][c-1],setValue:v=>{st.rows[l-1][c-1]=v}}),setFrozenRows(){}};
 const props={CHAVE:'k',PRODUTOS:'212547:individual,212548:casal',PROJETO:'p',SERVICE_ACCOUNT:'{}'};
 const c={console:{log(){},warn(){},error(){}},Date,JSON,Math,String,Number,Object,isFinite,parseFloat,
  PropertiesService:{getScriptProperties:()=>({getProperty:k=>props[k]||null,setProperty:(k,v)=>props[k]=v})},
  LockService:{getScriptLock:()=>({waitLock(){},releaseLock(){}})},
  CacheService:{getScriptCache:()=>({get:()=>'tok',put(){}})},Utilities:{formatDate:()=>'2026-12-25'},
  ContentService:{createTextOutput:t=>({t})},SpreadsheetApp:{getActiveSpreadsheet:()=>({getSheetByName:()=>aba})},
  MailApp:{sendEmail:(a,b,d)=>{if(typeof a==='object'){if(st.ef)throw Error('cota');st.mails.push(['cliente',a.to,a.subject,a.htmlBody])}else st.mails.push(['suporte',a,b,d])}},
  UrlFetchApp:{fetch:(u,o)=>{if(/licencas/.test(u)&&st.lf)throw Error('403');st.lic.push([u,o.payload]);return{getContentText:()=>'[]',getResponseCode:()=>200}}}};
 vm.createContext(c);vm.runInContext(src,c);
 st.reenvia=()=>c.reenviarFalhas();
 st.vende=(status,id=1,prod=212547)=>c.doPost({parameter:{chave:'k',plano:'individual'},postData:{contents:JSON.stringify({currentStatus:status,sale:{id},product:{id:prod},client:{name:'Ana',email:'ana@x.com',cellphone:'82'},seller:{email:'vendedor@x.com'}})}}).t;
 return st;}
let ruim=0;const ok=(b,t)=>{console.log(b?'  ok  ':'FALHA ',t);if(!b)ruim++};
let s=monta();s.vende('waiting_payment');ok(s.mails.length==0,'pix gerado não entrega');s.vende('paid');ok(s.mails.length==1&&s.mails[0][1]=='ana@x.com'&&s.rows[2][7]&&s.mails[0][3].includes(s.rows[2][7]),'pix pago entrega o código ao comprador');s.vende('paid');ok(s.mails.length==1,'aviso repetido não gera outro código');
s.vende('refunded');ok(s.rows[2][2]=='reembolsada'&&s.lic.some(l=>/reembolsada/.test(l[1]||'')),'reembolso marca a venda e a licença');
s=monta();s.vende('paid',2,212548);ok(/"casal"/.test(s.lic[0][1]),'produto casal entrega plano casal');
s=monta({emailFalha:true});s.vende('paid');ok(s.mails.some(m=>m[0]=='suporte'&&m[3].includes(s.rows[1][7])&&m[3].includes('ana@x.com')),'e-mail falhou: suporte avisado com código e comprador');
s=monta({licencaFalha:true});s.vende('paid');ok(s.rows.length==2&&/^ERRO/.test(s.rows[1][2])&&s.mails.some(m=>m[0]=='suporte'&&m[3].includes('ana@x.com')),'banco falhou: venda anotada e suporte avisado');s.lf=false;s.vende('paid');ok(s.mails.some(m=>m[0]=='cliente'),'novo aviso da mesma venda entrega depois do erro');
s=monta();s.vende('refunded',9);s.vende('paid',9);s.vende('paid',9);ok(!s.mails.some(m=>m[0]=='cliente')&&!s.lic.length&&s.mails.some(m=>m[0]=='suporte'),'reembolso antes do pagamento não entrega código e avisa o suporte');ok(s.mails.filter(m=>m[0]=='suporte').length==1,'aviso repetido não enche o suporte de e-mail');s.vende('paid',10);ok(s.mails.filter(m=>m[0]=='cliente').length==1,'outra compra da mesma pessoa entrega normal');
s=monta({emailFalha:true});s.vende('paid',1);s.vende('paid',2);s.vende('refunded',2);const cod=s.rows[1][7];s.reenvia();ok(!s.mails.some(m=>m[0]=='cliente'),'e-mail ainda fora: não marca como enviado');s.ef=false;ok(s.reenvia()==1&&s.mails.filter(m=>m[0]=='cliente').length==1&&s.mails.find(m=>m[0]=='cliente')[3].includes(cod),'e-mail voltou: manda o mesmo código, uma vez');ok(s.reenvia()==0,'não repete nem manda para reembolsado');
console.log(ruim?'FALHOU':'VENDA OK');process.exit(ruim)
