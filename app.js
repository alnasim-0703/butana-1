// جامعة البطانة — menu, header, search, themes, motion
(function(){
if(location.search.indexOf('shot=1')>-1)document.documentElement.classList.add('noanim');
  var root=document.documentElement;
  // ui prefs
  var prefs={};try{prefs=JSON.parse(localStorage.getItem('ub-ui')||'{}');}catch(e){}
  function save(){try{localStorage.setItem('ub-ui',JSON.stringify(prefs));}catch(e){}}
  if(!prefs.theme&&matchMedia('(prefers-color-scheme:dark)').matches)prefs.theme='dark';
  if(prefs.theme)root.dataset.theme=prefs.theme;
  if(prefs.font)root.dataset.font=prefs.font;
  if(prefs.motion)root.dataset.motion=prefs.motion;

  var header=document.getElementById('siteHeader');
  var lastY=0;
  if(header){
    addEventListener('scroll',function(){
      var y=scrollY;
      header.classList.toggle('scrolled',y>10);
      header.classList.toggle('compact',y>60);
      if(y>240&&y>lastY+4)header.classList.add('hide');
      else if(y<lastY-4||y<240)header.classList.remove('hide');
      lastY=y;
    },{passive:true});
  }
  var btn=document.getElementById('menuBtn'),nav=document.getElementById('mainNav');
  if(btn&&nav){btn.addEventListener('click',function(){nav.classList.toggle('open');if(header)header.classList.remove('hide');});}
  document.querySelectorAll('.sub-toggle').forEach(function(t){
    t.addEventListener('click',function(e){
      if(matchMedia('(max-width:760px)').matches){
        e.preventDefault();
        var li=t.closest('.has-sub');
        li.classList.toggle('open');
        t.setAttribute('aria-expanded',li.classList.contains('open'));
      }
    });
  });
  var y=document.getElementById('year');if(y){y.textContent=new Date().getFullYear();}

  // page transitions
  var motionOff=function(){return root.dataset.motion==='off'||matchMedia('(prefers-reduced-motion:reduce)').matches;};
  requestAnimationFrame(function(){requestAnimationFrame(function(){document.body.classList.add('ready');});});
  addEventListener('pageshow',function(e){if(e.persisted)document.body.classList.remove('leave');});
  document.addEventListener('click',function(e){
    var a=e.target.closest&&e.target.closest('a');
    if(!a||motionOff())return;
    var href=a.getAttribute('href')||'';
    if(a.target==='_blank'||!href||href.charAt(0)==='#'||/^(https?:)?\/\//.test(href)&&a.origin!==location.origin)return;
    if(a.origin&&a.origin!==location.origin)return;
    e.preventDefault();
    document.body.classList.add('leave');
    setTimeout(function(){location.href=a.href;},170);
  });

  // reveal on scroll
  var revs=document.querySelectorAll('.rev');
  revs.forEach(function(el,i){el.style.setProperty('--i',el.dataset.i||(i%6));});
  if('IntersectionObserver'in window&&!motionOff()){
    var io=new IntersectionObserver(function(es){
      es.forEach(function(en){if(en.isIntersecting){en.target.classList.add('in');io.unobserve(en.target);}});
    },{threshold:.12,rootMargin:'0px 0px -6% 0px'});
    revs.forEach(function(el){io.observe(el);});
  }else{revs.forEach(function(el){el.classList.add('in');});}

  // stagger grids
  document.querySelectorAll('.news-grid,.col-grid,.svc-grid').forEach(function(g){
    Array.prototype.forEach.call(g.children,function(c,i){c.style.setProperty('--i',i%6);});
  });
  // make grid children reveal individually on home
  document.querySelectorAll('.rev .news-card,.rev .col-card,.rev .svc-card').forEach(function(c){
    c.classList.add('rev');
  });

  // counters
  var counters=document.querySelectorAll('[data-count]');
  if(counters.length){
    var cio=new IntersectionObserver(function(es){
      es.forEach(function(en){
        if(!en.isIntersecting)return;
        var el=en.target,target=+el.dataset.count,t0=null;
        cio.unobserve(el);
        if(motionOff()||document.documentElement.classList.contains('noanim')){el.textContent=target+'+';return;}
        function step(ts){
          if(!t0)t0=ts;
          var p=Math.min((ts-t0)/1100,1),v=Math.round(target*(1-Math.pow(1-p,3)));
          el.textContent=v+(p===1?'+':'');
          if(p<1)requestAnimationFrame(step);
        }
        requestAnimationFrame(step);
      });
    },{threshold:.4});
    counters.forEach(function(el){cio.observe(el);});
  }

  // ui controls
  var fab=document.getElementById('uiFab'),panel=document.getElementById('uiPanel');
  if(fab&&panel){
    fab.addEventListener('click',function(){panel.hidden=!panel.hidden;});
    document.addEventListener('click',function(e){
      if(!panel.hidden&&!e.target.closest('#uiPanel')&&!e.target.closest('#uiFab'))panel.hidden=true;
    });
  }
  function bindToggle(id,key,val,apply){
    var b=document.getElementById(id);
    if(!b)return;
    if(prefs[key]===val)b.classList.add('on');
    b.addEventListener('click',function(){
      if(prefs[key]===val){delete prefs[key];delete root.dataset[key];b.classList.remove('on');}
      else{prefs[key]=val;root.dataset[key]=val;b.classList.add('on');}
      save();if(apply)apply();
    });
  }
  bindToggle('uiTheme','theme','dark');
  bindToggle('uiFont','font','large');
  bindToggle('uiMotion','motion','off',function(){
    if(motionOff()){revs.forEach(function(el){el.classList.add('in');});document.body.classList.add('ready');}
  });

  // search page
  var q=document.getElementById('q'),res=document.getElementById('results');
  if(q&&res){
    var idx=null;
    fetch('/assets/search-index.json').then(function(r){return r.json()}).then(function(d){idx=d;run();});
    function norm(s){return (s||'').replace(/[أإآ]/g,'ا').replace(/ة/g,'ه').replace(/ى/g,'ي').replace(/ؤ/g,'و').replace(/ئ/g,'ي');}
    function run(){
      var v=norm(q.value.trim());
      if(!v){res.innerHTML='';return;}
      if(!idx){res.innerHTML='<p class="sr-none">جارٍ تحميل الفهرس…</p>';return;}
      var hits=idx.filter(function(it){return norm(it.t+' '+it.x).indexOf(v)>-1}).slice(0,30);
      res.innerHTML=hits.length?hits.map(function(it){
        return '<a class="sr-item" href="'+it.u+'"><b>'+it.t+'</b>'+(it.d?'<time>'+it.d+'</time>':'')+'<small>'+it.x+'</small></a>';
      }).join(''):'<p class="sr-none">لا توجد نتائج مطابقة</p>';
    }
    q.addEventListener('input',run);
  }
})();
