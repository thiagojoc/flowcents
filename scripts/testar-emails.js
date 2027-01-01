// Cadência de e-mails: ritmo de um por semana, texto sem repetir e caminhos que existem no app.
const fs=require('fs'),vm=require('vm'),src=fs.readFileSync('greenn/webhook.gs','utf8'),app=fs.readFileSync('app/index.html','utf8');
let ruim=0;const ok=(b,t)=>{console.log((b?'  ok   ':'  FALHA ')+t);if(!b)ruim++};
const env=[];let agora=0;class D extends Date{constructor(...x){x.length?super(...x):super(agora)}static now(){return agora}}
const abas={Vendas:[['h']],Sairam:[['h']]},aba=n=>({getLastRow:()=>9,getDataRange:()=>({getValues:()=>abas[n]}),getRange:(l,c)=>({setValue:v=>{abas[n][l-1][c-1]=v}}),appendRow(){},setFrozenRows(){},hideSheet(){}});
const c={console,Date:D,JSON,Math,Logger:{log(){}},PropertiesService:{getScriptProperties:()=>({getProperty:k=>k=='CHAVE'?'k':null,setProperty(){}})},Utilities:{formatDate:()=>'x',computeHmacSha256Signature:()=>[1],base64EncodeWebSafe:()=>'abc'},SpreadsheetApp:{getActiveSpreadsheet:()=>({getSheetByName:n=>aba(n=='Vendas'?n:'Sairam')})},MailApp:{sendEmail(){}}};
vm.createContext(c);vm.runInContext(src,c);c.enviarParaCliente=o=>env.push([o.to,o.subject,Math.floor(agora/864e5),o.htmlBody]);
const C=c.CADENCIA,txt=C.map(p=>[p.assunto,p.selo,p.titulo,p.botao||'',p.corpo()].join(' '));
ok(C.length==28,'28 e-mails, seis meses');ok(C.slice(4).every((p,i)=>p.dia==21+7*i),'depois das boas-vindas, um por semana');
ok(!txt.some(t=>/[\u2013\u2014]/.test(t)),'sem travessão');ok(!txt.some(t=>/\bjuro\b/.test(t)),'juros, nunca juro');ok(!txt.some(t=>/(^|[^<\w])(dinheiro|d[ií]vidas?|investimentos?|cr[eé]dito)\b/.test(t.replace(/<[^>]+>/g,' '))),'Dinheiro, Dívida, Crédito e Investimento com maiúscula');
ok(new Set(C.map(p=>p.assunto)).size==28&&new Set(C.map(p=>p.titulo)).size==28,'nenhum assunto repetido');ok(!/comportando/.test(txt.join()),'sem a pergunta antiga');
const negr=new Set(txt.join(' ').match(/<b>([^<]+)<\/b>/g).map(x=>x.slice(3,-4))),falta=[...negr].filter(n=>!app.toLowerCase().includes(n.toLowerCase()));ok(!falta.length,'todo nome de tela e botão existe no app '+falta);
// um ano de envios: quem comprou hoje, quem já recebeu os 4 há tempos, quem ficou para trás e quem saiu
const linha=(em,dia,feito,st='paga')=>[new D(dia*864e5),1,st,'','Ana B',em,'','COD','','',feito];abas.Vendas.push(linha('novo@x',100,''),linha('antigo@x',0,4),linha('parado@x',0,0),linha('saiu@x',100,''),linha('devolveu@x',100,'','reembolsada'));abas.Sairam.push(['saiu@x']);
for(let d=100;d<400;d++){agora=d*864e5+432e5;c.cadencia();}
const de=e=>env.filter(x=>x[0]==e),gap=l=>l.slice(1).map((x,i)=>x[2]-l[i][2]);
const n=de('novo@x');ok(n.length==28&&n.map(x=>x[2]-100).join()==C.map(p=>p.dia).join(),'comprou hoje: recebe os 28 nos dias certos');
ok(de('antigo@x').length==24&&gap(de('antigo@x')).every(g=>g==7),'já tinha os 4: começa os semanais, de 7 em 7 dias');ok(de('parado@x').length==28&&gap(de('parado@x')).slice(4).every(g=>g==7),'ficou para trás: boas-vindas e depois um por semana');
ok(!de('saiu@x').length&&!de('devolveu@x').length,'quem saiu ou pediu reembolso não recebe');ok(env.every(x=>/Parar de receber/.test(x[3])&&/Oi, Ana, tudo bem\?/.test(x[3])),'todos com o nome e o link de parar');
if(process.argv[2]){const b=C.map(p=>{let h;const g=c.enviarParaCliente;c.enviarParaCliente=o=>h=o.htmlBody;c.enviarCadencia('maria@exemplo.com','Maria',p);c.enviarParaCliente=g;return{dia:p.dia,assunto:p.assunto,html:h.replace(/https:\/\/script\.google[^"]*/g,'#')}});fs.writeFileSync(process.argv[2],JSON.stringify(b));}
console.log(ruim?'FALHOU':'EMAILS OK');process.exit(ruim?1:0);
