// Efeitos do site, sem biblioteca nenhuma. O dinheiro começa solto, como um mar
// de pontos, e vai se organizando conforme a pessoa rola: moeda, comprovante e
// gráfico subindo. A conta das partículas roda na placa de vídeo. Nada roda fora
// da tela; se o aparelho não acompanha, o efeito diminui; se algo falha, o site
// continua inteiro.
(function(){
  var D = document, H = D.documentElement, reduz = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var toque = matchMedia('(hover: none), (pointer: coarse)').matches, curta = H.classList.contains('curta');
  var $ = function(s, r){ return (r || D).querySelector(s); }, $$ = function(s, r){ return [].slice.call((r || D).querySelectorAll(s)); };
  var lim = function(v){ return v < 0 ? 0 : v > 1 ? 1 : v; }, suave = function(v){ v = lim(v); return v*v*(3-2*v); };
  var alt = function(){ return innerHeight; };

  // Quebra um título em palavras, sem estragar o que está em <em>
  function palavras(el, cls){
    var i = 0;
    (function anda(no){
      [].slice.call(no.childNodes).forEach(function(n){
        if(n.nodeType === 1){ anda(n); return; }
        if(n.nodeType !== 3 || !n.nodeValue.trim()) return;
        var f = D.createDocumentFragment();
        n.nodeValue.split(/(\s+)/).forEach(function(p){
          if(!p.trim()){ if(p) f.appendChild(D.createTextNode(' ')); return; }
          var s = D.createElement('span'), d = D.createElement('span'); s.className = cls; d.textContent = p; d.style.setProperty('--i', i++); s.appendChild(d); f.appendChild(s);
        });
        no.replaceChild(f, n);
      });
    })(el);
    return i;
  }

  // Faixa: as palavras acendem com a rolagem
  var faixa = $('.faixa p'), ws = [];
  if(faixa){ palavras(faixa, 'w'); ws = $$('.w', faixa); if(reduz) ws.forEach(function(w){ w.classList.add('on'); }); }
  if(reduz){ return; }
  H.classList.add('fx');

  // Títulos sobem palavra por palavra
  var titulos = $$('.cab h2, .reel-sec h2, .faq h2, .fecho h2, .pro-sec h2, .duo h2');
  titulos.forEach(function(t){ palavras(t, 'pal'); });
  if('IntersectionObserver' in window){
    var io = new IntersectionObserver(function(es){ es.forEach(function(e){ if(e.isIntersecting){ e.target.classList.add('foi'); io.unobserve(e.target); } }); }, { threshold: .15, rootMargin: '0px 0px -8% 0px' });
    titulos.concat($$('.plano, .passo, .tile .quadro, .tile .rot, .rodape-nome, .rec > div, .vs')).forEach(function(t){ io.observe(t); });
  } else titulos.forEach(function(t){ t.classList.add('foi'); });
  $$('.planos, .rec').forEach(function(g){ [].forEach.call(g.children, function(c, i){ c.style.setProperty('--n', i % 3); }); });

  // Preço conta até o valor
  $$('.preco').forEach(function(p){
    var n = p.lastChild; if(!n || n.nodeType !== 3) return; var fim = parseInt(n.nodeValue, 10), ja = false; if(!(fim > 0) || !('IntersectionObserver' in window)) return;
    var o = new IntersectionObserver(function(es){ if(!es[0].isIntersecting || ja) return; ja = true; o.disconnect(); var t0 = 0;
      requestAnimationFrame(function q(t){ t0 = t0 || t; var k = lim((t-t0)/900); n.nodeValue = Math.round(fim * (1 - Math.pow(1-k, 3))); if(k < 1) requestAnimationFrame(q); else n.nodeValue = fim; }); }, { threshold: .6 });
    o.observe(p);
  });

  // Mouse: anel que segue, botão que puxa e cartão que inclina
  if(!toque){
    var cur = D.createElement('div'); cur.className = 'cur'; D.body.appendChild(cur);
    var cx = 0, cy = 0, tx = 0, ty = 0, anda = false;
    var passo = function(){ cx += (tx-cx)*.22; cy += (ty-cy)*.22; cur.style.transform = 'translate3d(' + cx + 'px,' + cy + 'px,0)'; if(Math.abs(tx-cx) + Math.abs(ty-cy) > .4) requestAnimationFrame(passo); else anda = false; };
    addEventListener('mousemove', function(e){ tx = e.clientX; ty = e.clientY; if(!cur.classList.contains('on')){ cx = tx; cy = ty; cur.classList.add('on'); } if(!anda){ anda = true; requestAnimationFrame(passo); } }, { passive: true });
    D.addEventListener('mouseleave', function(){ cur.classList.remove('on'); });
    D.addEventListener('mouseover', function(e){ cur.classList.toggle('grande', !!(e.target.closest && e.target.closest('a,button,summary,video'))); }, { passive: true });
    $$('.pill').forEach(function(b){
      b.addEventListener('mousemove', function(e){ var r = b.getBoundingClientRect(); b.style.translate = ((e.clientX-r.left-r.width/2)*.22).toFixed(1) + 'px ' + ((e.clientY-r.top-r.height/2)*.3).toFixed(1) + 'px'; });
      b.addEventListener('mouseleave', function(){ b.style.translate = ''; });
    });
    $$('.plano, .cartao').forEach(function(c){
      c.addEventListener('mousemove', function(e){ var r = c.getBoundingClientRect(), x = (e.clientX-r.left)/r.width, y = (e.clientY-r.top)/r.height; c.style.setProperty('--rx', ((.5-y)*7).toFixed(2) + 'deg'); c.style.setProperty('--ry', ((x-.5)*7).toFixed(2) + 'deg'); c.style.setProperty('--mx', (x*100).toFixed(1) + '%'); c.style.setProperty('--my', (y*100).toFixed(1) + '%'); });
      c.addEventListener('mouseleave', function(){ c.style.setProperty('--rx', '0deg'); c.style.setProperty('--ry', '0deg'); });
    });
  }

  // ── Partículas ──────────────────────────────────────────────
  var hero = $('.hero'), story = curta ? null : $('#story'), ceu = $('#ceu'), cv = $('#gl'), G = null, U = {}, N = toque ? 2600 : 5600, W = 0, A = 0, dpr = 1;
  var forma = 0, formaV = 0, some = 0, mx = 9, my = 9, mz = 0, mzV = 0, nasce = 0, lentos = 0, medidos = 0;

  function amostra(desenha, esc){
    var c = D.createElement('canvas'); c.width = c.height = 200; var x = c.getContext('2d', { willReadFrequently: true }); x.fillStyle = x.strokeStyle = '#fff'; desenha(x);
    var d = x.getImageData(0, 0, 200, 200).data, p = [], o = new Float32Array(N*3), i, X, y;
    for(y = 0; y < 200; y += 2) for(X = 0; X < 200; X += 2) if(d[(y*200+X)*4+3] > 128) p.push(X, y);
    for(i = 0; i < N; i++){ var k = ((i*7919) % (p.length/2))*2; o[i*3] = (p[k]-100)/100*esc + (Math.random()-.5)*.03; o[i*3+1] = -(p[k+1]-100)/100*esc + (Math.random()-.5)*.03; o[i*3+2] = (Math.random()-.5)*.22; }
    return o;
  }
  function rr(x, a, b, w, h, r){ x.beginPath(); x.moveTo(a+r, b); x.arcTo(a+w, b, a+w, b+h, r); x.arcTo(a+w, b+h, a, b+h, r); x.arcTo(a, b+h, a, b, r); x.arcTo(a, b, a+w, b, r); x.closePath(); }

  var VS = 'attribute vec3 a,b,c;attribute vec4 s;uniform float f,t,n,q,e,z;uniform vec2 v,d;uniform vec3 m;varying float k,g;' +
    'float S(float x){x=clamp(x,0.,1.);return x*x*(3.-2.*x);}' +
    'void main(){' +
    // mar: uma grade que ondula em perspectiva
    'vec3 o=vec3((s.x-.5)*15.,0.,(s.y-.5)*11.);' +
    'o.y=-1.15+sin(o.x*.75+t*.9)*.34+sin(o.z*1.1-t*.7+o.x*.3)*.26+(1.-n)*(s.z*7.-2.);' +
    'float at=s.w*.45;' +                                                        // cada ponto sai na sua hora
    'float x1=S((f-at)/.55),x2=S((f-1.-at)/.55),x3=S((f-2.-at)/.55);' +
    'vec3 r1=b*0.;float an=sin(t*.5)*.45*(1.-S((f-1.)*3.));mat2 R=mat2(cos(an),-sin(an),sin(an),cos(an));' +
    'vec3 A=a;A.xz=R*A.xz;' +
    'vec3 p=mix(o,A,x1);p=mix(p,b,x2);p=mix(p,c,x3);' +
    'float mv=x1*(1.-x1)+x2*(1.-x2)+x3*(1.-x3);' +                               // no caminho, abre em redemoinho
    'p+=vec3(sin(s.z*40.+t),cos(s.x*37.+t*1.1),sin(s.y*31.))*mv*2.6;' +
    'p.xy+=vec2(sin(t*1.2+s.z*40.),cos(t+s.w*50.))*.028;' +
    'p+=normalize(vec3(s.x-.5,s.y-.35,s.z-.2))*e*(3.+s.w*9.);' +                 // fim: espalha
    'float ig=min(1.,x1);p.xy+=d*ig;' +
    'vec2 dm=p.xy-m.xy;float d2=dot(dm,dm);p.xy+=dm*max(0.,.8-d2)*.8*m.z;p.z+=max(0.,.8-d2)*.7*m.z;' +
    'float w=q-p.z;gl_Position=vec4(p.x*v.x,(p.y)*v.y,w*.5,w);' +
    'gl_PointSize=z*(.65+s.w*.8)*7./max(w,.6);' +
    'g=step(.86,s.z);k=(mix(.32+.6*smoothstep(12.,3.,w),1.,x1))*(1.-e)*smoothstep(.4,1.6,w)*min(1.,n*1.4);}';
  var FS = 'precision mediump float;varying float k,g;void main(){float r=length(gl_PointCoord-.5);gl_FragColor=vec4(mix(vec3(.17,.77,.6),vec3(.86,1.,.95),g),1.)*smoothstep(.5,.12,r)*k*1.25;}';

  function liga(){
    if(G || !cv || !ceu) return;
    try{
      G = cv.getContext('webgl', { alpha: true, antialias: false, depth: false, premultipliedAlpha: true, powerPreference: 'low-power' }); if(!G) throw 0;
      var pr = G.createProgram(); [[G.VERTEX_SHADER, VS], [G.FRAGMENT_SHADER, FS]].forEach(function(x){ var s = G.createShader(x[0]); G.shaderSource(s, x[1]); G.compileShader(s); if(!G.getShaderParameter(s, G.COMPILE_STATUS)) throw Error(G.getShaderInfoLog(s)); G.attachShader(pr, s); });
      G.linkProgram(pr); if(!G.getProgramParameter(pr, G.LINK_STATUS)) throw 0; G.useProgram(pr);
      var moeda = amostra(function(x){ x.lineWidth = 9; x.beginPath(); x.arc(100, 100, 88, 0, 7); x.stroke(); x.lineWidth = 3; x.beginPath(); x.arc(100, 100, 73, 0, 7); x.stroke(); x.font = '800 70px Sora,Arial'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('R$', 100, 105); }, 2.05);
      var nota = amostra(function(x){ x.lineWidth = 6; x.beginPath(); x.moveTo(48, 10); x.lineTo(152, 10); x.lineTo(152, 182); for(var i = 0; i < 8; i++) x.lineTo(152 - (i+1)*13, i % 2 ? 182 : 194); x.lineTo(48, 10); x.stroke(); x.fillRect(66, 30, 46, 8); [58, 80, 102, 124].forEach(function(y){ x.fillRect(66, y, 38, 6); x.fillRect(118, y, 18, 6); }); x.fillRect(66, 146, 70, 3); x.fillRect(66, 158, 26, 10); x.fillRect(102, 158, 34, 10); }, 2.35);
      var graf = amostra(function(x){ [40, 62, 84, 114, 150].forEach(function(v, i){ rr(x, 16+i*35, 188-v, 24, v, 6); x.fill(); }); x.lineWidth = 7; x.lineJoin = 'round'; x.beginPath(); x.moveTo(14, 120); x.lineTo(62, 92); x.lineTo(104, 98); x.lineTo(170, 24); x.stroke(); x.beginPath(); x.moveTo(180, 12); x.lineTo(150, 20); x.lineTo(174, 44); x.closePath(); x.fill(); }, 2.15);
      var sem = new Float32Array(N*4), ld = Math.ceil(Math.sqrt(N)); for(var i = 0; i < N; i++){ sem[i*4] = ((i % ld) + Math.random()*.5) / ld; sem[i*4+1] = (Math.floor(i/ld) + Math.random()*.5) / ld; sem[i*4+2] = Math.random(); sem[i*4+3] = Math.random(); }
      [['a', moeda, 3], ['b', nota, 3], ['c', graf, 3], ['s', sem, 4]].forEach(function(x){ var l = G.getAttribLocation(pr, x[0]); G.bindBuffer(G.ARRAY_BUFFER, G.createBuffer()); G.bufferData(G.ARRAY_BUFFER, x[1], G.STATIC_DRAW); if(l >= 0){ G.enableVertexAttribArray(l); G.vertexAttribPointer(l, x[2], G.FLOAT, false, 0, 0); } });
      'ftnqezvdm'.split('').forEach(function(u){ U[u] = G.getUniformLocation(pr, u); });
      G.enable(G.BLEND); G.blendFunc(G.ONE, G.ONE);
      cv.addEventListener('webglcontextlost', function(e){ e.preventDefault(); G = null; ceu.style.display = 'none'; });
      mede();
    }catch(e){ G = null; ceu.classList.add('sem'); }
  }
  function mede(){ if(!G) return; W = ceu.clientWidth; A = ceu.clientHeight; dpr = Math.min(devicePixelRatio || 1, lentos ? 1 : toque ? 1.5 : 1.5); cv.width = Math.round(W*dpr); cv.height = Math.round(A*dpr); G.viewport(0, 0, cv.width, cv.height); }
  var larg = innerWidth; addEventListener('resize', function(){ if(innerWidth !== larg || !toque){ larg = innerWidth; mede(); } pede(); }, { passive: true });
  if(!toque) addEventListener('mousemove', function(e){ var q = W < 700 ? 10.4 : 7.4, f = 2.41; mx = (e.clientX/innerWidth*2-1) * q * (innerWidth/innerHeight) / f; my = -(e.clientY/innerHeight*2-1) * q / f; mz = 1; }, { passive: true });

  // ── Rolagem: uma leitura por quadro, só do que está perto da tela ──
  var fone = $('.hero .iphone'), lados = $$('.hero .lado-fone'), caps = story ? $$('.c', story) : [], pr = story ? $$('.prog i', story) : [], nums = curta ? null : $('#nums'), nd = nums ? $$('.ng b', nums) : [], nt = nums ? $$('.nt p', nums) : [], nb = nums ? $$('.nbar i', nums) : [];
  var video = $('.reel-sec .video'), passos = $$('.passos .passo'), mq = $$('.faixa-mq'), barra = $('#lido'), atual = -1, natual = -1, yAnt = scrollY, vel = 0, mqx = [0, 0], mqVe = false, viva = false, raf = 0, tAnt = 0;
  function perto(r){ return r.bottom > -60 && r.top < alt() + 60; }
  function le(){
    var h = alt(), y = scrollY, r;
    if(barra) barra.style.transform = 'scaleX(' + lim(y / (H.scrollHeight - h)).toFixed(4) + ')';
    // celular da abertura: deitado, levanta conforme chega
    if(fone){ r = fone.parentNode.getBoundingClientRect(); if(perto(r)){ var g = 1 - suave((h*1.02 - r.top) / (h*.72)); fone.style.setProperty('--g', g.toFixed(3)); lados.forEach(function(l){ l.style.setProperty('--g', g.toFixed(3)); }); } }
    // céu
    var rh = hero.getBoundingClientRect(), rs = story && story.offsetParent !== null ? story.getBoundingClientRect() : null, pS = 0;
    viva = rh.bottom > 0 || (rs && rs.top < h && rs.bottom > 0);
    if(rs){
      var ent = lim((h - rs.top) / h), tot = rs.height - h; pS = lim(-rs.top / tot);
      forma = ent < 1 ? ent : 1 + (pS < .34 ? 0 : pS < .5 ? (pS-.34)/.16 : pS < .7 ? 1 : pS < .86 ? 1 + (pS-.7)/.16 : 2);
      some = lim((h*.92 - rs.bottom) / (h*.8));
      var i = pS < .42 ? 0 : pS < .78 ? 1 : 2; if(rs.top > h*.45) i = -1;
      if(i !== atual){ atual = i; caps.forEach(function(c, k){ c.classList.toggle('on', k === i); c.classList.toggle('ido', k < i); }); pr.forEach(function(d, k){ d.classList.toggle('on', k <= i); }); }
    } else { forma = 0; some = lim(-rh.top / rh.height * 1.15); }
    var meio = rs ? (rs.top < h ? 1 : lim(1.15 - (h*.35 - rh.top) / (h*2.2))) : 1;   // no trecho do celular o mar abaixa
    ceu.style.opacity = viva ? Math.max(.25, meio).toFixed(2) : 0; ceu.style.visibility = viva ? '' : 'hidden';
    // números gigantes
    if(nums && nums.offsetParent !== null){ r = nums.getBoundingClientRect(); if(perto(r)){ var pn = lim(-r.top / (r.height - h)), q = pn * nd.length, nI = Math.min(nd.length-1, Math.floor(q)); nb.forEach(function(b, k){ b.style.transform = 'scaleX(' + lim(q-k).toFixed(3) + ')'; }); if(r.top > h*.5) nI = -1; if(nI !== natual){ natual = nI; nd.forEach(function(b, k){ b.className = k === nI ? 'on' : k < nI ? 'ido' : ''; }); nt.forEach(function(b, k){ b.className = k === nI ? 'on' : k < nI ? 'ido' : ''; }); } } }
    if(video){ r = video.getBoundingClientRect(); if(perto(r)) video.style.setProperty('--g', (1 - suave((h - r.top) / (h*.75))).toFixed(3)); }
    // passos empilham: o de baixo encolhe quando o próximo cobre
    if(innerWidth <= 820) passos.forEach(function(p, k){ var x = passos[k+1]; if(!x) return; var a = p.getBoundingClientRect(), b = x.getBoundingClientRect(); if(!perto(a)) return; p.style.setProperty('--c', lim(1 - (b.top - a.top) / a.height).toFixed(3)); });
    if(ws.length){ r = faixa.getBoundingClientRect(); if(perto(r)){ var on = Math.round(lim((h*.88 - r.top) / (h*.5)) * ws.length); ws.forEach(function(w, k){ w.classList.toggle('on', k < on); }); } }
    mqVe = false; mq.forEach(function(m){ if(perto(m.getBoundingClientRect())) mqVe = true; });
  }
  function quadro(t){
    raf = 0; var dt = Math.min(50, t - (tAnt || t)); tAnt = t; var k = dt / 16.7, y = scrollY;
    if(y !== yAnt || suja){ suja = false; le(); }
    vel += (((y - yAnt) / (k || 1)) - vel) * .15; yAnt = y;
    if(mqVe) mq.forEach(function(m, i){ var d = m.firstElementChild, w = d.scrollWidth / 2, s = (1.1 + Math.min(16, Math.abs(vel)*.5)) * k; mqx[i] = (mqx[i] + s) % w; d.style.transform = 'translate3d(' + (i % 2 ? mqx[i] - w : -mqx[i]).toFixed(1) + 'px,0,0) skewX(' + Math.max(-14, Math.min(14, (i % 2 ? vel : -vel)*.35)).toFixed(2) + 'deg)'; });
    if(viva && G){
      nasce = Math.min(1, nasce + dt/1700); formaV += (forma - formaV) * Math.min(1, .11*k); mzV += (mz - mzV) * .08;
      var cel = W < 700, foco = 2.41, q = cel ? 10.4 : 7.4, as = W / A, dx = W >= 1000 ? 1.9 : 0, dy = cel ? 1.35 : 0;
      G.clearColor(0, 0, 0, 0); G.clear(G.COLOR_BUFFER_BIT);
      G.uniform1f(U.f, formaV); G.uniform1f(U.t, t*.001); G.uniform1f(U.n, 1 - Math.pow(1-nasce, 3)); G.uniform1f(U.q, q); G.uniform1f(U.e, some*some); G.uniform1f(U.z, (cel ? 3.9 : 3.) * dpr * (A/800)); G.uniform2f(U.v, foco/as, foco); G.uniform2f(U.d, dx, dy); G.uniform3f(U.m, mx, my, toque ? 0 : mzV);
      G.drawArrays(G.POINTS, 0, lentos > 1 ? N >> 1 : N);
      // Aparelho que não acompanha recebe um efeito menor, em vez de travar
      if(nasce === 1 && t > 3000 && dt < 50){ medidos++; soma += dt; if(medidos === 60){ if(soma/60 > 27 && lentos < 2){ lentos++; mede(); } medidos = 0; soma = 0; } }
    }
    if((viva && G) || mqVe || Math.abs(vel) > .05) pede(); else tAnt = 0;
  }
  var soma = 0, suja = true;
  function pede(){ if(!raf && !D.hidden) raf = requestAnimationFrame(quadro); }
  addEventListener('scroll', pede, { passive: true });
  D.addEventListener('visibilitychange', function(){ tAnt = 0; pede(); });
  $$('.modos button').forEach(function(b){ b.addEventListener('click', function(){ suja = true; setTimeout(function(){ suja = true; pede(); }, 60); }); });
  le(); pede();
  // As partículas entram depois do texto: a primeira coisa a aparecer é o que a pessoa lê
  var ini = function(){ liga(); suja = true; pede(); };
  (window.requestIdleCallback || function(f){ setTimeout(f, 120); })(ini, { timeout: 500 });
})();
