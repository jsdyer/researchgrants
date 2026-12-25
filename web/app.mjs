import {readSnapshot} from './compact.mjs';
import {selectRows, sourceLink, fileNumber, fileKey, groupFiles, yearly, money, official} from './model.mjs';
const base = new URL('./', import.meta.url);
const $ = id => document.getElementById(id);
const group = $('group'), facet = $('facet'), query = $('query'), output = $('rows'), status = $('status');
const params = new URLSearchParams(location.search);
let rows = [], found = [], page = 0, serial = 0;
const take = 20;
const cached = new Map();

async function fetchJSON(path) {
  const response = await fetch(new URL(path, base));
  if (!response.ok) throw new Error('Download failed');
  return response.json();
}
function el(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}
function options(select, labels, first) {
  select.replaceChildren();
  if (first) select.add(new Option(first, ''));
  for (const label of labels) select.add(new Option(label, label));
}
function field(dl, label, value) {
  dl.append(el('dt', label), el('dd', String(value)));
}
let files, transfers;
function link(label, href) {
  const a=el('a',label);
  a.href=href;
  a.referrerPolicy='no-referrer';
  return a;
}
function search(row,q,agency='') {
  return '?'+new URLSearchParams({group:row[1],agency,q})+'#matches';
}
function historyPanel(row) {
  const key=fileKey(row);
  const entries=key ? transfers[key] || files.get(key) : [row];
  const years=yearly(entries);
  const panel=el('details');
  panel.open=row===found[page*take];
  panel.append(el('summary',key ? 'Funding by year · '+money(years.reduce((n,y)=>n+y.cents,0))+' CAD across '+years.length+' reported '+(years.length===1?'year':'years') : 'About this fiscal amount'));
  if (!key) {
    panel.append(el('p','No usable agency file number was supplied. This amount covers one row. Explore the recipient or title to look for other years.'));
    return panel;
  }
  panel.append(el('p','All saved rows for '+row[10]+' file '+fileNumber(row)+', including other locations and years your filters may hide. Only years with a matching row appear.'));
  const max=Math.max(1,...years.map(y=>Math.abs(y.cents)));
  for (const y of years) {
    const line=el('div'); line.className='year';
    const bar=el('span'); bar.className='bar'; bar.setAttribute('aria-hidden','true');
    const fill=el('i'); fill.style.width=(100*Math.abs(y.cents)/max)+'%';
    if(y.cents<0)fill.className='negative';
    bar.append(fill);
    line.append(el('span',y.year),bar,el('strong',money(y.cents)+(y.count>1?' ('+y.count+' rows)':'')));
    panel.append(line);
  }
  if(years.some(y=>y.cents<0)) panel.append(el('small','Bars show size. A minus sign marks a negative amount.'));
  if(transfers[key]) {
    const places=el('p','This file appears in several locations. ');
    for(const place of new Set(entries.map(r=>r[1]))) {
      places.append(link(place,search(entries.find(r=>r[1]===place),'file:'+fileNumber(row),row[10])),' ');
    }
    panel.append(places);
  }
  return panel;
}
function draw(cfg) {
  output.replaceChildren();
  for (const row of found.slice(page * take, (page + 1) * take)) {
    const item=el('li'), title=el('h3'), id=fileNumber(row);
    const project=row[10]==='NSERC' && cfg.projects.find(p=>p.file===id);
    const destination=search(row,id?'file:'+id:row[0],row[10]);
    const profile=project && 'results/'+project.slug+'/';
    title.append(link(row[0],profile || destination));
    item.append(el('p',row[10]+' · Fiscal '+row[2]+' · '+row[3]),title);
    const credit=el('p');
    if(row[6])credit.append(link(row[6],search(row,'name:'+row[6])),' · ');
    credit.append(el('strong',money(Math.round(Number(row[7])*100))+' CAD'));
    item.append(credit);
    const actions=el('div'); actions.className='actions';
    if(profile)actions.append(link('Explore this project',profile));
    const [label,url]=official(row,cfg);
    if(sourceLink(url))actions.append(link(label,url));
    if(row[10]==='NSERC' && !profile)actions.append(link('Annual file (CSV)',cfg.inputs.awards.replace('{year}',row[2])));
    actions.append(link(id?'Link to this file':'Search this title',destination));
    item.append(actions,historyPanel(row));
    const details=el('dl');
    for(const i of [9,4,5,8]) if(row[i] && (i!==9 || id)) field(details,cfg.columns[i],row[i]);
    item.append(details);
    output.append(item);
  }
  status.textContent = found.length ? found.length.toLocaleString('en-CA')+' matches · Showing '+(page*take+1)+'–'+Math.min((page+1)*take,found.length) : 'No matches. Try another search or change the filters.';
  $('jump').hidden=false;
  $('jump').textContent = found.length
    ? 'View '+found.length.toLocaleString('en-CA')+(found.length===1?' match':' matches')+' ↓'
    : 'No matches. Try fewer filters.';
  $('prev').disabled=page===0; $('next').disabled=(page+1)*take>=found.length;
}
async function main() {
  const [cfg,index] = await Promise.all([fetchJSON('config.json'),fetchJSON('data/index.json')]);
  transfers=await fetchJSON("data/shared-files.json");
  options(group,index.groups.map(i=>i.label),cfg.allowAll?'All '+cfg.groupLabel.toLowerCase():'');
  const requested=cfg.locationAliases?.[params.get('group')] ?? params.get('group'); const defaults=cfg.defaultGroup;
  const hasSearch=['q','facet','extra','scope'].some(k=>params.has(k));
  group.value=!requested&&cfg.allowAll&&hasSearch?'':index.groups.some(g=>g.label===requested)?requested:(index.groups.some(g=>g.label===defaults)?defaults:(cfg.allowAll?'':index.groups.at(-1).label));
  query.value=params.get('q')||'';
  const agency = $('agency');
  agency.value = ['NSERC','SSHRC','CIHR'].includes(params.get('agency')) ? params.get('agency') : '';
  const order = $('order');
  const orders = new Map([
    ['amount', (a,b) => Number(b[7]) - Number(a[7])],
    ['latest', (a,b) => String(b[2]).localeCompare(String(a[2]))],
    ['earliest', (a,b) => String(a[2]).localeCompare(String(b[2]))]
  ]);
  if (orders.has(params.get('order'))) order.value=params.get('order');
  order.addEventListener('change',()=>filter(true));
  function filter(updateURL) {
    page=0;
    const extra = $('extra')?.value;
    const near = $('radius')?.value;
    const lat = $('latitude')?.value, lon = $('longitude')?.value;
    if (near && (!lat || !lon)) {status.textContent='Enter latitude and longitude to search within this radius.'; output.replaceChildren(); found=[]; $('next').disabled=true; $('prev').disabled=true; return;}
    const rad = degree => degree * Math.PI / 180;
    function inRadius(row) {
      if (!near) return true;
      if (!row[10] || !row[11]) return false;
      const a=Math.sin(rad(row[10]-Number(lat))/2)**2 + Math.cos(rad(Number(lat)))*Math.cos(rad(row[10]))*Math.sin(rad(row[11]-Number(lon))/2)**2;
      return 12742*Math.asin(Math.sqrt(Math.min(1,a)))<=Number(near);
    }
    found=selectRows(rows,query.value,facet.value,cfg.facetIndex,r=>(!extra||r[cfg.extraFacet]===extra)&&(!agency.value||(r[10]??'NSERC')===agency.value)&&inRadius(r));
    if (orders.has(order.value)) found.sort(orders.get(order.value));
    if(updateURL) {
      const url=new URL(location.href);
      for(const [key,val] of [['group',group.value],['facet',facet.value],['q',query.value.trim()],['extra',extra],['agency',agency.value],['order',order.value]]) {
        if(val) url.searchParams.set(key,val); else url.searchParams.delete(key);
      }
      if(!group.value && cfg.allowAll) url.searchParams.set('scope','all'); else url.searchParams.delete('scope');
      history.replaceState(null,'',url);
    }
    draw(cfg);
  }
  async function load(selectedFacet='', updateURL=true, selectedExtra='') {
    const seq=++serial;
    status.textContent='Loading records…'; $('jump').hidden=true; output.replaceChildren(); $('prev').disabled=true; $('next').disabled=true;
    try {
      const list=index.groups.filter(g=>!group.value||g.label===group.value);
      const data=await Promise.all(list.map(async g=>{
        if(!cached.has(g.file)) cached.set(g.file,await readSnapshot('data/'+g.file));
        return cached.get(g.file);
      }));
      if(seq!==serial)return;
      rows=data.flat(); files=groupFiles(rows); const values=[...new Set(rows.map(r=>String(r[cfg.facetIndex]??'')).filter(Boolean))].sort((a,b)=>a.localeCompare(b,'en',{numeric:true}));
      options(facet,values,'All'); facet.value=values.includes(selectedFacet)?selectedFacet:'';
      if ($('extra')) {
        const choices=[...new Set(rows.map(r=>r[cfg.extraFacet]).filter(Boolean))].sort();
        options($('extra'),choices,'All'); $('extra').value=choices.includes(selectedExtra)?selectedExtra:'';
      }
      filter(updateURL);
    } catch { if(seq===serial){ rows=[];found=[];status.textContent='Could not load these records. Choose another group or reload to retry.'; } }
  }
  group.addEventListener('change',()=>load());
  $('extra')?.addEventListener('change',()=>filter(true));
  agency.addEventListener('change',()=>filter(true));
  facet.addEventListener('change',()=>filter(true));
  $('form').addEventListener('submit', e => {
    e.preventDefault();
    filter(true);
    if (found.length && $('matches').getBoundingClientRect().top > innerHeight * .62) {
      $('matches').focus({preventScroll:true});
      $('matches').scrollIntoView({block:'start'});
    }
  });
  $('clear').addEventListener('click',()=>{order.value='';query.value='';facet.value='';agency.value='';if($('extra'))$('extra').value='';if($('radius'))$('radius').value='';filter(true);query.focus();});
  for(const [id,step] of [['prev',-1],['next',1]]) $(id).addEventListener('click',()=>{page+=step;draw(cfg);status.focus();});
  await load(params.get('facet')||'',false,params.get('extra')||'');
  if(location.hash==='#matches') $('matches').scrollIntoView();
}
main().catch(()=>{status.textContent='The search index could not be loaded. The saved results below are available.';});
