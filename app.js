const events = [
  {name:'World Health Expo Dubai',subtitle:'formerly Arab Health · 全球醫療產業展',start:'2027-01-25',end:'2027-01-28',city:'杜拜，阿聯酋',region:'intl',regionLabel:'中東',url:'https://www.worldhealthexpo.com/events/healthcare/dubai/',topics:['smart','telehealth','care'],tags:['醫療設備','數位健康','醫院照護'],kind:'國際綜合醫療',accent:'#66a884'},
  {name:'HKTDC 香港國際醫療及保健展',subtitle:'Hong Kong International Medical and Healthcare Fair',start:'2027-05-17',end:'2027-05-19',city:'香港會議展覽中心',region:'asia',regionLabel:'香港',url:'https://www.hktdc.com/event/hkmedicalfair/en/fair-at-a-glance',topics:['assistive','care','smart'],tags:['醫療器材','復健照護','智慧醫療'],kind:'亞洲醫療照護',accent:'#88b879'},
  {name:'Medical Japan Tokyo',subtitle:'日本醫療與照護科技展',start:'2027-05-26',end:'2027-05-28',city:'東京，日本',region:'asia',regionLabel:'日本',url:'https://www.medical-jpn.jp/en-gb.html',topics:['assistive','care','smart'],tags:['醫療器材','長照','智慧醫療'],kind:'亞洲醫療照護',accent:'#6ea7a0'},
  {name:'台灣國際醫療暨健康照護展',subtitle:'MEDICAL TAIWAN · TAITRA 主辦',start:'2027-07-08',end:'2027-07-10',city:'台北南港展覽館 1 館',region:'tw',regionLabel:'台灣',url:'https://www.medicaltaiwan.com.tw/zh-tw/menu/089055A5365EB33CD0636733C6861689/info.html',topics:['assistive','care','smart','telehealth'],tags:['輔具復健','智慧長照','AI 智慧醫療'],kind:'台灣重點展',accent:'#d58b65'},
  {name:'MEDICAL FAIR THAILAND',subtitle:'國際醫院、診斷、醫療與復健設備展',start:'2027-09-08',end:'2027-09-10',city:'曼谷 BITEC，泰國',region:'asia',regionLabel:'泰國',url:'https://www.medicalfair-thailand.com/event-overview/',topics:['assistive','care','smart'],tags:['復健設備','醫院照護','醫療器材'],kind:'亞洲醫療照護',accent:'#cb9f5c'},
  {name:'REHACARE INTERNATIONAL',subtitle:'國際復健、預防、融合與照護展',start:'2027-09-15',end:'2027-09-18',city:'杜塞道夫，德國',region:'intl',regionLabel:'歐洲',url:'https://www.rehacare.com/en/Visit/Preparation/Opening_hours',topics:['assistive','care','smart'],tags:['輔具','復健','照護科技'],kind:'輔具與復健',accent:'#8a9cba'},
  {name:'MEDICA',subtitle:'全球醫療技術與醫療照護展',start:'2027-11-15',end:'2027-11-18',city:'杜塞道夫，德國',region:'intl',regionLabel:'歐洲',url:'https://www.medica-tradefair.com/en/Exhibit/Information/At_a_glance',topics:['assistive','care','smart','telehealth'],tags:['醫療科技','數位醫療','復健照護'],kind:'國際綜合醫療',accent:'#68a7a1'}
];
const topicNames={assistive:'輔具復健',care:'長照照護',telehealth:'遠距醫療',smart:'智慧醫療'};
const monthNames=['一月','二月','三月','四月','五月','六月','七月','八月','九月','十月','十一月','十二月'];
const dateOnly=s=>new Date(`${s}T12:00:00`);
const dateRange=(a,b)=>{const x=dateOnly(a),y=dateOnly(b),fmt=d=>`${d.getFullYear()}.${String(d.getMonth()+1).padStart(2,'0')}.${String(d.getDate()).padStart(2,'0')}`;return `${fmt(x)} — ${fmt(y)}`};
function renderEvents(){
 const q=document.querySelector('#search-input').value.trim().toLocaleLowerCase(),region=document.querySelector('#region-filter').value,month=document.querySelector('#month-filter').value,topic=document.querySelector('.topic-chip.active')?.dataset.topic||'all';
 const shown=events.filter(e=>(region==='all'||e.region===region)&&(month==='all'||String(dateOnly(e.start).getMonth()+1)===month)&&(topic==='all'||e.topics.includes(topic))&&(!q||[e.name,e.subtitle,e.city,e.regionLabel,...e.tags,...e.topics.map(t=>topicNames[t])].join(' ').toLocaleLowerCase().includes(q)));
 document.querySelector('#result-count').textContent=`${String(shown.length).padStart(2,'0')} 場展覽`;
 document.querySelector('#empty-state').hidden=shown.length>0;
 document.querySelector('#event-grid').innerHTML=shown.map(e=>`<article class="event-card" style="--card-accent:${e.accent}"><div class="event-top"><span class="event-type">${e.kind}</span><span class="event-region">${e.regionLabel}　↗</span></div><h3 class="event-name">${e.name}</h3><div class="event-subtitle">${e.subtitle}</div><div class="event-meta"><span class="meta-icon">⌖</span>${e.city}</div><div class="tag-row">${e.tags.map(t=>`<span class="event-tag">${t}</span>`).join('')}</div><div class="event-bottom"><span class="event-date">${dateRange(e.start,e.end)}</span><a class="event-link" href="${e.url}" target="_blank" rel="noopener">主辦單位官網 <span>↗</span></a></div></article>`).join('');
}
document.querySelectorAll('.topic-chip').forEach(btn=>btn.addEventListener('click',()=>{document.querySelector('.topic-chip.active')?.classList.remove('active');btn.classList.add('active');renderEvents()}));
['#search-input','#region-filter','#month-filter'].forEach(sel=>document.querySelector(sel).addEventListener('input',renderEvents));
document.querySelector('#clear-filters').addEventListener('click',()=>{document.querySelector('#search-input').value='';document.querySelector('#region-filter').value='all';document.querySelector('#month-filter').value='all';document.querySelector('.topic-chip.active')?.classList.remove('active');document.querySelector('[data-topic="all"]').classList.add('active');renderEvents()});
document.querySelector('#today-label').textContent=`${new Intl.DateTimeFormat('zh-TW',{year:'numeric',month:'long',timeZone:'Asia/Taipei'}).format(new Date())}`;
renderEvents();

// GitHub Actions refreshes news.json every day at 08:00 Taiwan time.
async function refreshFeed(){
 const button=document.querySelector('#refresh-button');button.classList.add('loading');
 try{
  const response=await fetch(`news.json?t=${Date.now()}`,{cache:'no-store'});if(!response.ok)throw Error('feed unavailable');
  const data=await response.json(),items=(data.items||[]).slice(0,6);
  document.querySelector('#news-grid').innerHTML=items.length?items.map(item=>{const host=escapeHtml(item.source||'公開消息');const d=new Date(item.published_at);return `<article class="news-card"><span class="news-source">${host.toLocaleUpperCase()}</span><h3>${escapeHtml(item.title)}</h3><div style="display:flex;justify-content:space-between;align-items:center;margin-top:auto"><a href="${safeUrl(item.link)}" target="_blank" rel="noopener">閱讀消息 ↗</a><time>${Number.isNaN(d.getTime())?'':new Intl.DateTimeFormat('zh-TW',{month:'2-digit',day:'2-digit'}).format(d)}</time></div></article>`}).join(''):'<div class="feed-empty">今日同步暫無新消息。展覽日期與官方連結仍可於上方展覽列表查看。</div>';
  const syncedAt=new Date(data.generated_at);
  document.querySelector('#sync-time').textContent=Number.isNaN(syncedAt.getTime())?'每日 08:00（台灣時間）自動更新':`更新於 ${new Intl.DateTimeFormat('zh-TW',{month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',timeZone:'Asia/Taipei'}).format(syncedAt)} · 每日 08:00 自動同步`;
 }catch{
  document.querySelector('#news-grid').innerHTML='<div class="feed-empty">每日消息尚未同步成功。請稍後重試；展覽清單仍可正常瀏覽。</div>';
  document.querySelector('#sync-time').textContent='等待每日 08:00（台灣時間）同步';
 }finally{button.classList.remove('loading')}
}
function escapeHtml(s=''){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function safeUrl(s=''){try{const u=new URL(s);return ['https:'].includes(u.protocol)?u.href:'#'}catch{return '#'}}
document.querySelector('#refresh-button').addEventListener('click',refreshFeed);
refreshFeed();
