// Conta da calculadora de dívidas. Tudo em centavos inteiros.
function lerDinheiro(t){t=String(t).replace(/[R$\s]/gi,'');if(!t||!/^\d[\d.,]*$/.test(t))return NaN;
  if(t.includes(','))t=t.replace(/\./g,'').replace(',','.');
  else if(/^\d{1,3}(\.\d{3})+$/.test(t))t=t.replace(/\./g,'');
  const n=Number(t);return isFinite(n)?Math.round(n*100):NaN}
function lerTaxa(t){t=String(t).replace(/%|\s|a\.?m\.?/gi,'').replace(',','.');return /^\d+(\.\d+)?$/.test(t)?Number(t):NaN}
// Todo mês: juros em cada dívida, parcela de cada uma, e a sobra (com as parcelas já liberadas) na primeira da ordem.
function simular(lista,sobra,modo){
  const o=lista.map(d=>({...d})).sort((a,b)=>modo==='juros'?b.taxa-a.taxa||a.saldo-b.saldo:b.saldo-a.saldo||b.taxa-a.taxa);
  const v=o.map(d=>d.saldo),total=o.reduce((s,d)=>s+d.parc,0)+sobra;let juros=0,m=0;
  while(v.some(x=>x>0)&&m<600){m++;let cx=total;
    o.forEach((d,i)=>{if(v[i]>0){const j=Math.round(v[i]*d.taxa/100);v[i]+=j;juros+=j}});
    o.forEach((d,i)=>{if(v[i]>0){const p=Math.min(v[i],d.parc);v[i]-=p;cx-=p}});
    o.forEach((d,i)=>{if(v[i]>0&&cx>0){const p=Math.min(v[i],cx);v[i]-=p;cx-=p}});
    o.forEach((d,i)=>{if(v[i]<=0&&!d.fim)d.fim=m});
    if(v.some(x=>x>1e13))break}
  return{ordem:o,meses:m,juros,ok:v.every(x=>x<=0)}}
if(typeof module!=='undefined')module.exports={lerDinheiro,lerTaxa,simular};
