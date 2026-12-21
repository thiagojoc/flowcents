// Efeitos do site: rolagem suave, partículas que viram formas na seção
// "story", palavras que acendem na faixa e cursor que segue o mouse.
// Tudo é opcional: se algo não carregar, o site continua funcionando.
(function(){
  var reduz = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var toque = matchMedia('(hover: none), (pointer: coarse)').matches;

  // Rolagem suave (só no computador)
  var lenis = null;
  if(!reduz && !toque && window.Lenis){
    try{
      lenis = new Lenis({ lerp: .09, smoothWheel: true });
      (function raf(t){ lenis.raf(t); requestAnimationFrame(raf); })(0);
      document.querySelectorAll('a[href^="#"]').forEach(function(a){
        a.addEventListener('click', function(e){
          var id = a.getAttribute('href');
          if(id.length > 1 && document.querySelector(id)){ e.preventDefault(); lenis.scrollTo(id, { offset: -70 }); }
        });
      });
    }catch(e){ lenis = null; }
  }

  // Palavras da faixa que acendem uma a uma ao rolar
  var faixa = document.querySelector('.faixa p');
  if(faixa){
    faixa.innerHTML = faixa.innerHTML.split(/(<[^>]+>)/).map(function(t){
      return t.charAt(0) === '<' ? t : t.split(/(\s+)/).map(function(w){ return w.trim() ? '<span class="w">' + w + '</span>' : w; }).join('');
    }).join('');
    var ws = faixa.querySelectorAll('.w');
    if(reduz) ws.forEach(function(w){ w.classList.add('on'); });
  }

  // Cursor
  var cur = null;
  if(!toque && !reduz){
    cur = document.createElement('div'); cur.className = 'cur'; document.body.appendChild(cur);
    var cx = innerWidth/2, cy = innerHeight/2, tx = cx, ty = cy;
    addEventListener('mousemove', function(e){ tx = e.clientX; ty = e.clientY; cur.classList.add('on'); });
    document.addEventListener('mouseleave', function(){ cur.classList.remove('on'); });
    document.addEventListener('mouseover', function(e){ cur.classList.toggle('grande', !!e.target.closest('a,button,summary,video')); });
    (function seg(){ cx += (tx-cx)*.2; cy += (ty-cy)*.2; cur.style.transform = 'translate(' + cx + 'px,' + cy + 'px)'; requestAnimationFrame(seg); })();
  }

  // Partículas
  var story = document.getElementById('story');
  var cv = document.getElementById('gl');
  var caps = story ? story.querySelectorAll('.c') : [];
  var pr = story ? story.querySelectorAll('.prog i') : [];
  var morph = 0, visivel = false, gl = false;
  var N = toque ? 3600 : 7000;
  var R, S, C, P, pos, alvos = [], mouse = { x: 0, y: 0 }, mexeu = false;

  function amostra(desenha, escala){
    var c = document.createElement('canvas'); c.width = c.height = 240;
    var x = c.getContext('2d'); x.fillStyle = '#fff'; x.strokeStyle = '#fff'; desenha(x);
    var d = x.getImageData(0,0,240,240).data, pts = [];
    for(var y=0;y<240;y+=2) for(var X=0;X<240;X+=2) if(d[(y*240+X)*4+3] > 128) pts.push([(X-120)/120*escala, -(y-120)/120*escala]);
    var out = new Float32Array(N*3);
    for(var i=0;i<N;i++){ var p = pts[(i*7919) % pts.length]; out[i*3] = p[0] + (Math.random()-.5)*.02; out[i*3+1] = p[1] + (Math.random()-.5)*.02; out[i*3+2] = (Math.random()-.5)*.08; }
    return out;
  }
  function rrect(x, a, b, w, h, r){ x.beginPath(); x.moveTo(a+r,b); x.arcTo(a+w,b,a+w,b+h,r); x.arcTo(a+w,b+h,a,b+h,r); x.arcTo(a,b+h,a,b,r); x.arcTo(a,b,a+w,b,r); x.closePath(); }

  function iniciaGL(){
    if(gl || !window.THREE || !cv) return;
    try{
      R = new THREE.WebGLRenderer({ canvas: cv, antialias: false, alpha: true });
      R.setPixelRatio(Math.min(devicePixelRatio, 1.6));
      S = new THREE.Scene();
      C = new THREE.PerspectiveCamera(45, 1, .1, 100); C.position.z = 7.2;
      // 1: moeda com R$ (entra)
      alvos.push(amostra(function(x){ x.lineWidth = 9; x.beginPath(); x.arc(120,120,104,0,7); x.stroke(); x.lineWidth = 4; x.beginPath(); x.arc(120,120,88,0,7); x.stroke(); x.font = '700 88px Arial'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('R$',120,126); }, 2.3));
      // 2: celular com a lista de contas (sai)
      alvos.push(amostra(function(x){ x.lineWidth = 7; rrect(x,62,8,116,224,24); x.stroke(); x.fillRect(100,20,40,6); x.fillRect(80,40,80,40); [96,124,152,180].forEach(function(y){ x.beginPath(); x.arc(88,y+6,6,0,7); x.fill(); x.fillRect(100,y+2,60,8); }); }, 2.5));
      // 3: gráfico subindo (sobra)
      alvos.push(amostra(function(x){ [46,76,104,140,186].forEach(function(v,i){ x.fillRect(22+i*42,222-v,28,v); }); x.lineWidth = 8; x.beginPath(); x.moveTo(20,150); x.lineTo(80,112); x.lineTo(130,124); x.lineTo(206,34); x.stroke(); x.beginPath(); x.moveTo(214,24); x.lineTo(184,30); x.lineTo(206,54); x.closePath(); x.fill(); }, 2.4));
      var g = new THREE.BufferGeometry(); pos = new Float32Array(alvos[0]);
      g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
      var sp = document.createElement('canvas'); sp.width = sp.height = 64; var sx = sp.getContext('2d');
      var gr = sx.createRadialGradient(32,32,0,32,32,32); gr.addColorStop(0,'rgba(255,255,255,1)'); gr.addColorStop(.35,'rgba(255,255,255,.8)'); gr.addColorStop(1,'rgba(255,255,255,0)');
      sx.fillStyle = gr; sx.fillRect(0,0,64,64);
      var m = new THREE.PointsMaterial({ size: toque ? .07 : .055, map: new THREE.CanvasTexture(sp), color: 0x2BC598, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: .95 });
      P = new THREE.Points(g, m); S.add(P);
      ajusta(); addEventListener('resize', ajusta);
      if(!toque) story.addEventListener('mousemove', function(e){ var r = cv.getBoundingClientRect(); mouse.x = (e.clientX - r.left)/r.width*2-1; mouse.y = -((e.clientY - r.top)/r.height)*2+1; mexeu = true; });
      gl = true; requestAnimationFrame(laco);
    }catch(e){ gl = false; if(cv) cv.style.display = 'none'; }
  }
  function ajusta(){
    var w = cv.clientWidth, h = cv.clientHeight; if(!w || !h) return;
    R.setSize(w, h, false); C.aspect = w/h;
    // No celular as formas ficam menores e mais para cima, longe do texto
    C.position.z = w < 700 ? 10.5 : 7.2;
    C.updateProjectionMatrix();
    S.position.y = w < 1000 ? 1.1 : 0; S.position.x = w >= 1000 ? 1.9 : 0;
  }
  var v3 = null;
  function laco(t){
    requestAnimationFrame(laco);
    if(!visivel) return;
    var t0 = t*.001, p = morph, a = Math.min(1, Math.floor(p)), f = Math.min(1, p - a), e = f*f*(3-2*f);
    var A = alvos[a], B = alvos[Math.min(2, a+1)];
    if(!v3) v3 = new THREE.Vector3();
    v3.set(mouse.x, mouse.y, .5).unproject(C).sub(C.position).normalize();
    var dist = -C.position.z / v3.z, mx = C.position.x + v3.x*dist - S.position.x, my = C.position.y + v3.y*dist - S.position.y;
    for(var i=0;i<N;i++){
      var k = i*3;
      var tx = A[k] + (B[k]-A[k])*e, ty = A[k+1] + (B[k+1]-A[k+1])*e, tz = A[k+2] + (B[k+2]-A[k+2])*e;
      tx += Math.sin(t0*1.2 + i*.37)*.03; ty += Math.cos(t0 + i*.21)*.03;
      var dx = tx-mx, dy = ty-my, d2 = dx*dx + dy*dy;
      if(mexeu && d2 < .6){ var fz = (.6-d2)*.9; tx += dx*fz; ty += dy*fz; }
      pos[k] += (tx-pos[k])*.08; pos[k+1] += (ty-pos[k+1])*.08; pos[k+2] += (tz-pos[k+2])*.08;
    }
    P.geometry.attributes.position.needsUpdate = true;
    P.rotation.y = Math.sin(t0*.4)*.22 + (toque ? 0 : mouse.x*.12); P.rotation.x = toque ? 0 : -mouse.y*.08;
    R.render(S, C);
  }

  // Liga o WebGL só quando a seção estiver perto da tela
  if(story && 'IntersectionObserver' in window){
    new IntersectionObserver(function(es){ es.forEach(function(en){ visivel = en.isIntersecting; if(visivel) iniciaGL(); }); }, { rootMargin: '300px 0px' }).observe(story);
  }

  var atual = -1;
  function rolou(){
    if(story){
      var r = story.getBoundingClientRect(), total = r.height - innerHeight;
      var prog = Math.max(0, Math.min(1, -r.top / total));
      morph = prog * 2;
      var i = Math.min(2, Math.floor(prog * 3.0001));
      if(i !== atual){ atual = i; caps.forEach(function(c,k){ c.classList.toggle('on', k === i); }); pr.forEach(function(d,k){ d.classList.toggle('on', k <= i); }); }
    }
    if(faixa && !reduz){
      var fr = faixa.getBoundingClientRect(), q = (innerHeight*.85 - fr.top) / (innerHeight*.55);
      var n = Math.round(Math.max(0, Math.min(1, q)) * ws.length);
      ws.forEach(function(w,k){ w.classList.toggle('on', k < n); });
    }
  }
  addEventListener('scroll', rolou, { passive: true }); rolou();
})();
