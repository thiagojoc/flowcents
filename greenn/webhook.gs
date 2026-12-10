/**
 * FlowCents: entrega automática da licença depois da compra na Greenn.
 *
 * Como funciona: a Greenn avisa esta página a cada venda (webhook). O script
 * cria um código de licença no Firebase, anota a venda na planilha e manda o
 * e-mail com o código e o passo a passo. Em reembolso, marca a licença.
 *
 * Roda dentro de uma planilha Google, na conta do suporte. Custo: zero.
 *
 * Em "Configurações do projeto > Propriedades do script" precisam existir:
 *   CHAVE            uma palavra secreta qualquer, a mesma usada na URL do webhook
 *   SERVICE_ACCOUNT  o conteúdo inteiro do arquivo .json da chave do Firebase
 *
 * URL para colar na Greenn, em cada produto:
 *   <URL do app da web>?chave=SUA_CHAVE&plano=individual
 *   <URL do app da web>?chave=SUA_CHAVE&plano=casal
 */

var APP_URL = 'https://thiagojoc.github.io/flowcents/';
var SUPORTE = 'suporteflowfinance@gmail.com';
var INSTAGRAM = '@flowcents.io';
var ABA = 'Vendas';
var COLUNAS = ['Quando', 'Venda', 'Status', 'Plano', 'Nome', 'E-mail', 'Telefone', 'Código', 'E-mail enviado', 'Dados brutos'];

function doPost(e) {
  var trava = LockService.getScriptLock();
  trava.waitLock(25000);
  try {
    var prop = PropertiesService.getScriptProperties();
    var q = (e && e.parameter) || {};
    if (!prop.getProperty('CHAVE') || q.chave !== prop.getProperty('CHAVE')) return resposta('chave invalida');

    var bruto = (e.postData && e.postData.contents) || '{}';
    var dados;
    try { dados = JSON.parse(bruto); } catch (err) { dados = e.parameter || {}; }

    var status = String(achar(dados, ['currentStatus', 'status', 'sale_status']) || '').toLowerCase();
    var email = String(achar(dados, ['email']) || '').trim().toLowerCase();
    var nome = String(achar(dados, ['client_name', 'name', 'nome']) || '').trim();
    var fone = String(achar(dados, ['cellphone', 'phone', 'telefone']) || '').trim();
    var venda = String(achar(dados, ['sale_id', 'saleId', 'transaction', 'id']) || '');
    var plano = q.plano === 'casal' ? 'casal' : 'individual';

    var aba = abaVendas();
    var pago = /paid|approved|aprovad|pago|complete/.test(status);
    var devolvido = /refund|reembols|chargeback|chargedback|estorn/.test(status);

    if (devolvido) {
      var linhaAntiga = linhaDaVenda(aba, venda, email);
      if (linhaAntiga) {
        var codigoAntigo = aba.getRange(linhaAntiga, 8).getValue();
        aba.getRange(linhaAntiga, 3).setValue('reembolsada');
        if (codigoAntigo) gravarLicenca(codigoAntigo, { reembolsada: true, reembolsadaEm: new Date().toISOString() }, true);
      } else {
        aba.appendRow([new Date(), venda, 'reembolso sem venda', plano, nome, email, fone, '', '', bruto.slice(0, 4000)]);
      }
      return resposta('reembolso registrado');
    }

    if (!pago) {
      aba.appendRow([new Date(), venda, status || 'desconhecido', plano, nome, email, fone, '', '', bruto.slice(0, 4000)]);
      return resposta('ignorado: ' + status);
    }
    if (!email) {
      aba.appendRow([new Date(), venda, 'pago SEM E-MAIL', plano, nome, '', fone, '', '', bruto.slice(0, 4000)]);
      MailApp.sendEmail(SUPORTE, 'FlowCents: venda sem e-mail', 'Chegou uma venda paga sem e-mail do comprador. Veja a planilha.');
      return resposta('sem email');
    }
    // A Greenn pode avisar a mesma venda mais de uma vez: não gera dois códigos.
    if (venda && linhaDaVenda(aba, venda, null)) return resposta('ja entregue');

    var codigo = novoCodigo();
    gravarLicenca(codigo, { plano: plano, email: email, nome: nome, venda: venda, origem: 'greenn', criadaEm: new Date().toISOString() }, false);
    var enviado = 'sim';
    try { enviarEmail(email, nome, codigo, plano); } catch (err) { enviado = 'FALHOU: ' + err; }
    aba.appendRow([new Date(), venda, 'paga', plano, nome, email, fone, codigo, enviado, bruto.slice(0, 4000)]);
    return resposta('ok');
  } catch (err) {
    try { MailApp.sendEmail(SUPORTE, 'FlowCents: erro na entrega da licença', String(err && err.stack || err)); } catch (e2) {}
    return resposta('erro');
  } finally {
    trava.releaseLock();
  }
}

function doGet() { return resposta('FlowCents no ar'); }

function resposta(t) { return ContentService.createTextOutput(t); }

// Procura a primeira chave com um desses nomes, em qualquer nível do JSON.
function achar(obj, nomes) {
  for (var n = 0; n < nomes.length; n++) {
    var v = acharUm(obj, nomes[n], 0);
    if (v !== undefined && v !== null && v !== '') return v;
  }
  return '';
}
function acharUm(obj, nome, nivel) {
  if (!obj || typeof obj !== 'object' || nivel > 6) return undefined;
  if (Object.prototype.hasOwnProperty.call(obj, nome) && typeof obj[nome] !== 'object') return obj[nome];
  for (var k in obj) {
    var v = acharUm(obj[k], nome, nivel + 1);
    if (v !== undefined && v !== null && v !== '') return v;
  }
  return undefined;
}

function abaVendas() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var aba = ss.getSheetByName(ABA) || ss.insertSheet(ABA);
  if (aba.getLastRow() === 0) { aba.appendRow(COLUNAS); aba.setFrozenRows(1); }
  return aba;
}
function linhaDaVenda(aba, venda, email) {
  var v = aba.getDataRange().getValues();
  for (var i = v.length - 1; i >= 1; i--) {
    if (!v[i][7]) continue;
    if (venda && String(v[i][1]) === String(venda)) return i + 1;
    if (!venda && email && String(v[i][5]) === email) return i + 1;
  }
  return 0;
}

// Sem 0, O, 1 e I para ninguém errar ao digitar.
function novoCodigo() {
  var letras = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789', c = 'FC';
  for (var i = 0; i < 10; i++) c += letras.charAt(Math.floor(Math.random() * letras.length));
  return c;
}

// ── Firebase ─────────────────────────────────────────────────────────────
function tokenFirebase() {
  var cache = CacheService.getScriptCache();
  var salvo = cache.get('tok');
  if (salvo) return salvo;
  var sa = JSON.parse(PropertiesService.getScriptProperties().getProperty('SERVICE_ACCOUNT'));
  var agora = Math.floor(Date.now() / 1000);
  var b64 = function (o) { return Utilities.base64EncodeWebSafe(JSON.stringify(o)).replace(/=+$/, ''); };
  var base = b64({ alg: 'RS256', typ: 'JWT' }) + '.' + b64({
    iss: sa.client_email, scope: 'https://www.googleapis.com/auth/datastore',
    aud: 'https://oauth2.googleapis.com/token', iat: agora, exp: agora + 3600
  });
  var assinatura = Utilities.base64EncodeWebSafe(Utilities.computeRsaSha256Signature(base, sa.private_key)).replace(/=+$/, '');
  var r = UrlFetchApp.fetch('https://oauth2.googleapis.com/token', {
    method: 'post',
    payload: { grant_type: 'urn:ietf:params:oauth:grant-type:jwt-bearer', assertion: base + '.' + assinatura }
  });
  var tok = JSON.parse(r.getContentText()).access_token;
  cache.put('tok', tok, 3000);
  PropertiesService.getScriptProperties().setProperty('PROJETO', sa.project_id);
  return tok;
}
function gravarLicenca(codigo, campos, atualizar) {
  var tok = tokenFirebase();
  var projeto = PropertiesService.getScriptProperties().getProperty('PROJETO');
  var fields = {}, mascara = [];
  for (var k in campos) {
    fields[k] = typeof campos[k] === 'boolean' ? { booleanValue: campos[k] } : { stringValue: String(campos[k]) };
    mascara.push('updateMask.fieldPaths=' + k);
  }
  var url = 'https://firestore.googleapis.com/v1/projects/' + projeto + '/databases/(default)/documents/licencas/' + codigo;
  url += atualizar ? '?' + mascara.join('&') : '?currentDocument.exists=false';
  UrlFetchApp.fetch(url, {
    method: 'patch', contentType: 'application/json',
    headers: { Authorization: 'Bearer ' + tok }, payload: JSON.stringify({ fields: fields })
  });
}

// ── E-mail ───────────────────────────────────────────────────────────────
function enviarEmail(email, nome, codigo, plano) {
  var primeiro = (nome || '').split(' ')[0];
  var oi = primeiro ? 'Oi, ' + primeiro + '!' : 'Oi!';
  var casal = plano === 'casal';
  var passos = [
    'Abra <a href="' + APP_URL + '">' + APP_URL + '</a> no celular.',
    'Toque em criar conta e cadastre seu e-mail e uma senha.',
    'Quando pedir o código, digite: <b>' + codigo + '</b>',
    'Para deixar na tela do celular: no iPhone, toque em Compartilhar e depois em "Adicionar à Tela de Início". No Android, toque nos três pontinhos e em "Instalar app".'
  ];
  if (casal) passos.push('Para a outra pessoa entrar: dentro do app, em Config, copie o código de convite da casa e envie para ela.');
  var html = '<div style="font-family:Arial,sans-serif;max-width:520px;margin:auto;color:#0b1220;line-height:1.55">' +
    '<h2 style="margin:0 0 12px">Seu FlowCents está liberado</h2>' +
    '<p>' + oi + ' Obrigado pela compra. Este é o seu código de acesso' + (casal ? ' (plano casal)' : '') + ':</p>' +
    '<p style="font-size:26px;font-weight:bold;letter-spacing:3px;background:#f1f1ec;padding:14px;border-radius:10px;text-align:center">' + codigo + '</p>' +
    '<ol style="padding-left:20px">' + passos.map(function (p) { return '<li style="margin-bottom:8px">' + p + '</li>'; }).join('') + '</ol>' +
    '<p>O acesso é seu para sempre, sem mensalidade. Guarde este e-mail.</p>' +
    '<p>Qualquer dúvida, responda este e-mail ou fale com a gente no Instagram ' + INSTAGRAM + '.</p></div>';
  MailApp.sendEmail({ to: email, subject: 'Seu acesso ao FlowCents chegou', htmlBody: html, name: 'FlowCents', replyTo: SUPORTE });
}

// Rode esta função uma vez pelo editor para testar tudo sem a Greenn.
// Troque o e-mail abaixo pelo seu antes de rodar.
function testar() {
  var prop = PropertiesService.getScriptProperties();
  var r = doPost({
    parameter: { chave: prop.getProperty('CHAVE'), plano: 'casal' },
    postData: { contents: JSON.stringify({ currentStatus: 'paid', sale: { id: 'TESTE-' + Date.now() }, client: { name: 'Teste da Silva', email: 'COLOQUE-SEU-EMAIL@gmail.com' } }) }
  });
  Logger.log(r.getContent());
}

// ── Parabéns por e-mail ──────────────────────────────────────────────────
// Rode instalarAniversarios() uma vez pelo editor. Depois disso, todo dia de
// manhã o script procura quem faz aniversário e manda o e-mail.
function instalarAniversarios() {
  ScriptApp.getProjectTriggers().forEach(function (t) { if (t.getHandlerFunction() === 'aniversarios') ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger('aniversarios').timeBased().everyDays(1).atHour(8).inTimezone('America/Sao_Paulo').create();
}
function aniversarios() {
  var tok = tokenFirebase();
  var projeto = PropertiesService.getScriptProperties().getProperty('PROJETO');
  var hoje = Utilities.formatDate(new Date(), 'America/Sao_Paulo', 'MM-dd');
  var base = 'https://firestore.googleapis.com/v1/projects/' + projeto + '/databases/(default)/documents/users?pageSize=300&mask.fieldPaths=nome&mask.fieldPaths=email&mask.fieldPaths=nascimento';
  var pagina = '', enviados = 0;
  do {
    var r = JSON.parse(UrlFetchApp.fetch(base + (pagina ? '&pageToken=' + pagina : ''), { headers: { Authorization: 'Bearer ' + tok } }).getContentText());
    (r.documents || []).forEach(function (d) {
      var f = d.fields || {};
      var nasc = f.nascimento && f.nascimento.stringValue, email = f.email && f.email.stringValue;
      if (!nasc || !email || nasc.slice(5) !== hoje) return;
      var nome = ((f.nome && f.nome.stringValue) || '').split(' ')[0];
      MailApp.sendEmail({
        to: email, name: 'FlowCents', replyTo: SUPORTE,
        subject: 'Feliz aniversário' + (nome ? ', ' + nome : '') + '!',
        htmlBody: '<div style="font-family:Arial,sans-serif;max-width:520px;margin:auto;color:#0b1220;line-height:1.6">' +
          '<h2 style="margin:0 0 12px">Feliz aniversário' + (nome ? ', ' + nome : '') + '! 🎂</h2>' +
          '<p>Hoje o dia é seu. Que o novo ano venha com saúde, tranquilidade e as contas sempre em dia.</p>' +
          '<p>Obrigado por organizar a sua vida financeira com a gente.</p><p>Um abraço,<br>Equipe FlowCents</p></div>'
      });
      enviados++;
    });
    pagina = r.nextPageToken || '';
  } while (pagina);
  Logger.log('Parabéns enviados: ' + enviados);
}
