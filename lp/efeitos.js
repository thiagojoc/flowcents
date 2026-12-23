// Efeitos do site, feitos para pesar pouco:
// partículas que viram formas na seção "story" (a conta toda roda na placa
// de vídeo), palavras que acendem na faixa e cursor que segue o mouse.
// Nada roda com a seção fora da tela. Se algo falhar, o site continua.
(function(){
  var reduz = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var toque = matchMedia('(hover: none), (pointer: coarse)').matches;

  // Palavras da faixa que acendem ao rolar
  var faixa = document.querySelector('.faixa p'), ws = [];
  if(faixa){
    faixa.innerHTML = faixa.innerHTML.split(/(<[^>]+>)/).map(function(t){
      return t.charAt(0) === '<' ? t : t.split(/(\s+)/).map(function(w){ return w.trim() ? '<span class="w">' + w + '</span>' : w; }).join('');
    }).join('');
    ws = faixa.querySelectorAll('.w');
    if(reduz) ws.forEach(function(w){ w.classList.add('on'); });
  }

  // Cursor: só anda quando o mouse anda
  if(!toque && !reduz){
    var cur = document.createElement('div'); cur.className = 'cur'; document.body.appendChild(cur);
    var cx = 0, cy = 0, tx = 0, ty = 0, rodando = false;
    var passo = function(){
      cx += (tx-cx)*.3; cy += (ty-cy)*.3;
      cur.style.transform = 'translate3d(' + cx + 'px,' + cy + 'px,0)';
      if(Math.abs(tx-cx) + Math.abs(ty-cy) > .5) requestAnimationFrame(passo); else rodando = false;
    };
    addEventListener('mousemove', function(e){
      tx = e.clientX; ty = e.clientY;
      if(!cur.classList.contains('on')){ cx = tx; cy = ty; cur.classList.add('on'); }
      if(!rodando){ rodando = true; requestAnimationFrame(passo); }
    }, { passive: true });
    document.addEventListener('mouseleave', function(){ cur.classList.remove('on'); });
    document.addEventListener('mouseover', function(e){ cur.classList.toggle('grande', !!(e.target.closest && e.target.closest('a,button,summary,video'))); }, { passive: true });
  }

  // Partículas
  var story = document.getElementById('story');
  var cv = document.getElementById('gl');
  var caps = story ? story.querySelectorAll('.c') : [];
  var pr = story ? story.querySelectorAll('.prog i') : [];
  var N = toque ? 2200 : 3800;
  var visivel = false, pronto = false, falhou = false, R, S, C, M, raf = 0, morph = 0;
  var mouse = { x: 0, y: 0, ativo: 0 };

  function amostra(desenha, escala){
    var c = document.createElement('canvas'); c.width = c.height = 200;
    var x = c.getContext('2d'); x.fillStyle = '#fff'; x.strokeStyle = '#fff'; desenha(x);
    var d = x.getImageData(0,0,200,200).data, pts = [];
    for(var y=0;y<200;y+=2) for(var X=0;X<200;X+=2) if(d[(y*200+X)*4+3] > 128) pts.push([(X-100)/100*escala, -(y-100)/100*escala]);
    var out = new Float32Array(N*3);
    for(var i=0;i<N;i++){ var p = pts[(i*7919) % pts.length]; out[i*3] = p[0] + (Math.random()-.5)*.02; out[i*3+1] = p[1] + (Math.random()-.5)*.02; out[i*3+2] = (Math.random()-.5)*.08; }
    return out;
  }
  function rrect(x, a, b, w, h, r){ x.beginPath(); x.moveTo(a+r,b); x.arcTo(a+w,b,a+w,b+h,r); x.arcTo(a+w,b+h,a,b+h,r); x.arcTo(a,b+h,a,b,r); x.arcTo(a,b,a+w,b,r); x.closePath(); }

  function inicia(){
    if(pronto || falhou || !window.THREE || !cv) return;
    try{
      R = new THREE.WebGLRenderer({ canvas: cv, antialias: false, alpha: true, powerPreference: 'low-power' });
      R.setPixelRatio(1);
      S = new THREE.Scene();
      C = new THREE.PerspectiveCamera(45, 1, .1, 100); C.position.z = 7.2;
      var A = amostra(function(x){ x.lineWidth = 8; x.beginPath(); x.arc(100,100,86,0,7); x.stroke(); x.lineWidth = 3; x.beginPath(); x.arc(100,100,72,0,7); x.stroke(); x.font = '700 72px Arial'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('R$',100,105); }, 2.3);
      var B = amostra(function(x){ x.lineWidth = 6; rrect(x,52,8,96,184,20); x.stroke(); x.fillRect(84,18,32,5); x.fillRect(66,34,68,32); [80,104,128,152].forEach(function(y){ x.beginPath(); x.arc(74,y+5,5,0,7); x.fill(); x.fillRect(84,y+2,50,7); }); }, 2.5);
      var Cc = amostra(function(x){ [38,62,86,116,154].forEach(function(v,i){ x.fillRect(18+i*35,186-v,23,v); }); x.lineWidth = 7; x.beginPath(); x.moveTo(16,126); x.lineTo(66,94); x.lineTo(108,104); x.lineTo(172,28); x.stroke(); x.beginPath(); x.moveTo(178,20); x.lineTo(153,25); x.lineTo(172,45); x.closePath(); x.fill(); }, 2.4);
      var sem = new Float32Array(N); for(var i=0;i<N;i++) sem[i] = Math.random()*6.283;
      var g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(A, 3));
      g.setAttribute('pB', new THREE.BufferAttribute(B, 3));
      g.setAttribute('pC', new THREE.BufferAttribute(Cc, 3));
      g.setAttribute('sem', new THREE.BufferAttribute(sem, 1));
      M = new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
        uniforms: { uM: { value: 0 }, uT: { value: 0 }, uMouse: { value: new THREE.Vector3(9, 9, 0) }, uSize: { value: toque ? 4.4 : 4.4 } },
        vertexShader: [
          'attribute vec3 pB; attribute vec3 pC; attribute float sem;',
          'uniform float uM; uniform float uT; uniform vec3 uMouse; uniform float uSize;',
          'void main(){',
          '  float a = clamp(uM, 0.0, 1.0), b = clamp(uM - 1.0, 0.0, 1.0);',
          '  a = a*a*(3.0-2.0*a); b = b*b*(3.0-2.0*b);',
          '  vec3 p = mix(mix(position, pB, a), pC, b);',
          '  p.xy += vec2(sin(uT*1.2 + sem), cos(uT + sem*1.3)) * 0.03;',
          '  vec2 d = p.xy - uMouse.xy; float d2 = dot(d, d);',
          '  p.xy += d * max(0.0, 0.6 - d2) * 0.9 * uMouse.z;',
          '  vec4 mv = modelViewMatrix * vec4(p, 1.0);',
          '  gl_PointSize = uSize * (7.0 / -mv.z);',
          '  gl_Position = projectionMatrix * mv;',
          '}'].join('\n'),
        fragmentShader: [
          'void main(){',
          '  float r = length(gl_PointCoord - 0.5);',
          '  float a = smoothstep(0.5, 0.0, r);',
          '  gl_FragColor = vec4(0.17, 0.77, 0.6, a * 0.95);',
          '}'].join('\n')
      });
      S.add(new THREE.Points(g, M));
      ajusta(); addEventListener('resize', ajusta, { passive: true });
      if(!toque) story.addEventListener('mousemove', function(e){
        var r = cv.getBoundingClientRect(); mouse.x = (e.clientX - r.left)/r.width*2-1; mouse.y = -((e.clientY - r.top)/r.height)*2+1; mouse.ativo = 1;
      }, { passive: true });
      pronto = true;
    }catch(e){ falhou = true; if(cv) cv.style.display = 'none'; }
  }
  function ajusta(){
    var w = cv.clientWidth, h = cv.clientHeight; if(!w || !h) return;
    R.setSize(w, h, false); C.aspect = w/h;
    C.position.z = w < 700 ? 10.5 : 7.2; C.updateProjectionMatrix();
    S.position.y = w < 1000 ? 1.1 : 0; S.position.x = w >= 1000 ? 1.9 : 0;
  }
  var v3 = null;
  function quadro(t){
    raf = 0;
    if(!visivel || !pronto) return;
    var s = t*.001;
    M.uniforms.uT.value = s;
    M.uniforms.uM.value += (morph - M.uniforms.uM.value) * .12;
    if(mouse.ativo){
      if(!v3) v3 = new THREE.Vector3();
      v3.set(mouse.x, mouse.y, .5).unproject(C).sub(C.position).normalize();
      var dist = -C.position.z / v3.z;
      M.uniforms.uMouse.value.set(C.position.x + v3.x*dist - S.position.x, C.position.y + v3.y*dist - S.position.y, 1);
    }
    S.rotation.y = Math.sin(s*.4)*.2 + mouse.x*.1;
    R.render(S, C);
    raf = requestAnimationFrame(quadro);
  }
  function liga(){ if(!raf && visivel && pronto) raf = requestAnimationFrame(quadro); }

  if(story && 'IntersectionObserver' in window){
    new IntersectionObserver(function(es){
      es.forEach(function(en){ visivel = en.isIntersecting; if(visivel){ inicia(); liga(); } });
    }, { rootMargin: '100px 0px' }).observe(story);
  }

  addEventListener('three-pronto', function(){ if(visivel){ inicia(); liga(); } });

  // Lê a rolagem no máximo uma vez por quadro
  var atual = -1, pend = false;
  function rolou(){
    pend = false;
    if(story && visivel){
      var r = story.getBoundingClientRect(), total = r.height - innerHeight;
      var prog = Math.max(0, Math.min(1, -r.top / total));
      morph = prog * 2;
      var i = Math.min(2, Math.floor(prog * 3.0001));
      if(i !== atual){ atual = i; caps.forEach(function(c,k){ c.classList.toggle('on', k === i); }); pr.forEach(function(d,k){ d.classList.toggle('on', k <= i); }); }
    }
    if(ws.length && !reduz){
      var fr = faixa.getBoundingClientRect();
      if(fr.top < innerHeight && fr.bottom > 0){
        var q = (innerHeight*.85 - fr.top) / (innerHeight*.55);
        var n = Math.round(Math.max(0, Math.min(1, q)) * ws.length);
        for(var k=0;k<ws.length;k++) ws[k].classList.toggle('on', k < n);
      }
    }
  }
  addEventListener('scroll', function(){ if(!pend){ pend = true; requestAnimationFrame(rolou); } }, { passive: true });
  if(story){ var r0 = story.getBoundingClientRect(); visivel = r0.top < innerHeight && r0.bottom > 0; }
  rolou();
})();
