'use strict';
const $ = s => document.querySelector(s);
let META = {};

async function init(){
  try{ META = await fetch('/api/meta').then(r=>r.json());
    $('#m-n').textContent = (META.n_samples||0).toLocaleString();
  }catch(e){}
}

function setMsg(t, err=true){ const m=$('#msg'); m.textContent=t||''; m.style.color=err?'var(--red)':'var(--dim)'; }

async function run(login){
  login=(login||'').trim().replace(/^@/,'');
  if(!login){ setMsg('请输入 GitHub 用户名'); return; }
  setMsg('正在拉取 '+login+' 的 GitHub 数据并评分…', false);
  $('#go').disabled=true;
  try{
    const r=await fetch('/api/score?login='+encodeURIComponent(login)).then(r=>r.json());
    if(r.error){ setMsg(r.error); $('#result').style.display='none'; return; }
    render(r); setMsg('');
  }catch(e){ setMsg('请求失败，请重试'); }
  finally{ $('#go').disabled=false; }
}

function render(r){
  $('#avatar').src=r.avatar||'';
  $('#who-name').textContent=r.name||r.login;
  const a=$('#who-login'); a.textContent='@'+r.login; a.href='https://github.com/'+r.login;
  $('#tier-icon').textContent=r.tier_icon;
  $('#tier-name').textContent=r.tier;
  $('#tier-blurb').textContent=r.tier_blurb;
  animateNum($('#composite'), r.composite);
  animateNum($('#beat'), r.beat);

  const dims=$('#dims'); dims.innerHTML='';
  for(const [name,val] of Object.entries(r.dimensions)){
    const d=document.createElement('div'); d.className='dim';
    d.innerHTML=`<span class="lbl">${name}</span>
      <span class="track"><span class="fill" style="width:0%"></span></span>
      <span class="val">${val.toFixed(0)}</span>`;
    dims.appendChild(d);
    requestAnimationFrame(()=>{ d.querySelector('.fill').style.width=val+'%'; });
  }

  const sig=$('#signal');
  if(r.has_star_project){
    sig.className='signal ok';
    sig.innerHTML=`✅ <b>高星代表作信号达标</b>：代表作 ${r.top_repo?('<b>'+r.top_repo+'</b> '):''}${r.max_stars}★ —— 这正是大厂「高星直通二面」最看重的硬通货。`;
  }else{
    sig.className='signal no';
    sig.innerHTML=`⚠️ <b>还没有 50★ 以上的代表作</b>（当前最高 ${r.max_stars}★）。秋招前集中火力打磨一个能打的项目，比多刷十道题管用。`;
  }

  const ul=$('#advice'); ul.innerHTML='';
  r.advice.forEach(t=>{ const li=document.createElement('li'); li.textContent=t; ul.appendChild(li); });

  $('#result').style.display='block';
  window._last=r;
  $('#result').scrollIntoView({behavior:'smooth',block:'nearest'});
}

function animateNum(el, target){
  const t=Number(target)||0; let cur=0; const step=Math.max(t/24,0.5);
  const tick=()=>{ cur=Math.min(cur+step,t); el.textContent=t<100&&t%1?cur.toFixed(1):Math.round(cur); if(cur<t) requestAnimationFrame(tick); };
  tick();
}

$('#go').onclick=()=>run($('#login').value);
$('#login').addEventListener('keydown',e=>{ if(e.key==='Enter') run($('#login').value); });
document.querySelectorAll('.eg').forEach(a=>a.onclick=()=>{ $('#login').value=a.dataset.u; run(a.dataset.u); });
$('#copy').onclick=()=>{
  const r=window._last; if(!r) return;
  const txt=`我的 GitHub 开源战力 ${r.composite} 分「${r.tier}」，击败了 ${r.beat.toFixed(0)}% 的开发者 ⚔️\n最强项：${r.strength.name} ${r.strength.score.toFixed(0)}　短板：${r.weakness.name} ${r.weakness.score.toFixed(0)}\n测你的 → github.com/wei011/github-zhanli`;
  navigator.clipboard.writeText(txt).then(()=>setMsg('战绩文案已复制，去群里炫吧 ⚔️', false));
};
init();
