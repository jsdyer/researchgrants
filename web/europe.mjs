import {makeIndex, select, countryName, byYear} from './europe-model.mjs';

const get = key => document.getElementById('eu-'+key);
const format = n => n.toLocaleString('en-CA');
const euros = new Intl.NumberFormat('en-CA', {style:'currency',currency:'EUR'});
const money = cents => euros.format(cents/100);
const roles = ['Coordinator','Participant','Associated partner','Third party','Partner','International partner'];
const programme = code => ({HORIZON:'Horizon Europe',H2020:'Horizon 2020'})[code] || code;
const pageSize = 12;

function node(tag, text) {
  const result = document.createElement(tag);
  if (text !== undefined) result.textContent = text;
  return result;
}

function button(text, action) {
  const result = node('button',text);
  result.type = 'button';
  result.className = 'secondary';
  result.addEventListener('click',action);
  return result;
}

function projectLink(p) {
  const link = node('a',[p.acronym,p.title].filter(Boolean).join(' · '));
  link.href = 'https://cordis.europa.eu/project/id/'+encodeURIComponent(p.id);
  link.referrerPolicy = 'no-referrer';
  return link;
}

function details(p) {
  const heading = node('h3');
  heading.append(projectLink(p));
  const {name,place} = p.team[0].org;
  return [heading, node('strong',p.cents === null ? 'EU funding unknown' : money(p.cents)+' maximum EU funding'),
    node('p',[programme(p.programme),p.start && p.end ? p.start+' to '+p.end : 'Dates unknown',
      p.status.toLowerCase()].filter(Boolean).join(' · ')),
    node('p','Led by '+[name,place].filter(Boolean).join(' · ')),
    node('p',format(p.team.length)+' team entries · Project '+p.id)];
}

async function load(path) {
  const response = await fetch('./cordis/'+path+'.json');
  if (!response.ok) throw new Error('CORDIS index unavailable');
  return response.json();
}

async function start() {
  const scope = get('scope');
  const choices = new Map();
  const picked = new Set();
  let projects, page = 0, results = [], subset = [];
  async function changeScope() {
    const archive = scope.value === 'canada';
    const key = scope.value;
    get('status').textContent = 'Loading EU projects…';
    get('ready').hidden = true;
    get('edition').textContent = '';
    scope.disabled = get('submit').disabled = get('canada').disabled = true;
    get('caution').hidden = get('wide').hidden = !archive;
    get('bulk').hidden = get('canada').hidden = archive;
    try {
      if (!choices.has(key)) {
        const data = await load(key);
        const stamp = archive ? data : await load('edition');
        if (!archive && (stamp.projects !== data.projects.length || stamp.edition !== data.edition)) {
          throw new Error('Release mismatch');
        }
        choices.set(key,{...makeIndex(data),stamp});
      }
      const selection = choices.get(key);
      const {stamp,countries} = selection;
      projects = selection.projects;
      picked.clear();
      get('country').replaceChildren(new Option('All countries',''));
      for (const code of countries) get('country').add(new Option(countryName(code),code));
      get('edition').textContent = format(projects.length)+' projects · '+(archive
        ? 'CORDIS export '+stamp.edition+' · Canadian teams only'
        : format(stamp.canada)+' with Canadian partners · CORDIS release '+stamp.edition+' · Checked '+stamp.checked);
      if (archive) {
        get('caution').textContent = 'Includes older programmes. Select a second country to find collaborations with Canada. '+
          'We excluded '+format(stamp.exported-stamp.canada)+' of '+format(stamp.exported)+' projects because no Canadian country code was recorded. This selection overlaps with Horizon Europe.';
      }
      get('ready').hidden = get('canada').disabled = get('submit').disabled = false;
      search();
    } catch {
      get('status').textContent = 'This collection could not be loaded. Switch collections or reload to retry.';
    } finally {
      scope.disabled = false;
    }
  }

  function toggle(p) {
    if (picked.has(p)) picked.delete(p);
    else if (picked.size < 2) picked.add(p);
    draw();
    if (picked.size === 2) get('comparison').focus();
  }

  function draw() {
    const start = page*pageSize;
    const stop = Math.min(start+pageSize,results.length);
    get('status').textContent = results.length
      ? format(results.length)+' matching projects · Showing '+format(start+1)+'–'+format(stop)
      : 'No matching projects. Try fewer words or another country.';
    get('prev').disabled = page === 0;
    get('next').disabled = stop >= results.length;
    get('comparison').hidden = !picked.size;
    get('picks').replaceChildren();
    for (const p of picked) {
      const card = node('article');
      card.append(...details(p),button('Remove '+(p.acronym || p.id),()=>toggle(p)));
      get('picks').append(card);
    }
    if (picked.size === 1) get('picks').append(node('p','Choose a second project here or try a different search.'));
    get('list').replaceChildren();
    for (const p of results.slice(start, stop)) {
      const item = node('li');
      item.append(...details(p));
      if (p.subjects.length) item.append(node('p',p.subjects.join(' · ')));
      const team = node('details'), list = node('div');
      team.append(node('summary','See the project team'),list);
      const country = get('country').value;
      const matches = member => Boolean(country && member.org.codes.includes(country));
      const ordered = [...p.team].sort((a,b)=>Number(matches(b))-Number(matches(a)));
      for (const {org,role} of ordered) {
        const row = node('p');
        row.append(node('strong',roles[role]+' · '),[org.name,org.place].filter(Boolean).join(' · '));
        list.append(row);
      }
      const actions = node('div');
      actions.className = 'actions';
      const compare = button(picked.has(p) ? 'Remove from comparison' : 'Compare',()=>toggle(p));
      compare.disabled = picked.size === 2 && !picked.has(p);
      compare.setAttribute('aria-label',compare.textContent+' '+(p.acronym || p.id));
      actions.append(compare);
      if (picked.size) {
        const jump = node('a','View comparison ('+picked.size+'/2)');
        jump.href='#eu-comparison';
        actions.append(jump);
      }
      if (scope.value === 'canada' && country !== 'CA') {
        item.append(node('p','Canada · '+ordered.filter(m=>m.org.codes.includes('CA')).map(m=>m.org.name).join(' · ')));
      }
      if (country) item.append(node('p',countryName(country)+' · '+ordered.filter(matches).map(m=>m.org.name).join(' · ')));
      item.append(team,actions);
      get('list').append(item);
    }
  }

  function restrict() {
    const year = get('year').value;
    const sort = get('sort').value;
    results = subset.filter(p => !year || p.year === year);
    results.sort((a,b) => {
      if (sort === 'funding') return (b.cents ?? -1)-(a.cents ?? -1);
      if (!a.start || !b.start) return Number(!a.start)-Number(!b.start);
      return (sort === 'latest' ? -1 : 1)*a.start.localeCompare(b.start);
    });
    for (const b of get('years').children) b.setAttribute('aria-pressed',String(b.dataset.year === year));
    page = 0;
    draw();
  }

  function search() {
    subset = select(projects,get('query').value,get('country').value);
    const years = byYear(subset);
    get('chart').hidden = !years.length;
    get('years').replaceChildren();
    get('year').replaceChildren(new Option('All years',''));
    const max = Math.max(...years.map(y=>y.count));
    for (const {year,count} of years) {
      get('year').add(new Option(year,year));
      const bar = node('span'), fill = node('i');
      bar.className = 'bar';
      fill.style.width = count/max*100+'%';
      bar.append(fill);
      const row = button('',()=>{
        get('year').value = get('year').value === year ? '' : year;
        restrict();
      });
      row.dataset.year = year;
      row.className = 'year';
      row.append(node('span',year),bar,node('strong',format(count)+(count === 1 ? ' project' : ' projects')));
      get('years').append(row);
    }
    restrict();
  }

  get('search').onsubmit = event => {event.preventDefault();if (!get('submit').disabled) search();};
  get('country').onchange = search;
  get('year').onchange = restrict;
  get('sort').onchange = restrict;
  get('clear').onclick = () => {
    get('query').value = get('country').value = '';
    get('sort').value = 'latest';
    picked.clear();
    search();
    get('query').focus();
  };
  get('canada').onclick = () => {get('country').value = 'CA';search();};
  for (const [key,step] of [['prev',-1],['next',1]]) get(key).onclick = () => {
    page += step;
    draw();
    get('status').focus();
  };
  scope.onchange = () => {
    const url = new URL(location.href);
    if (scope.value === 'canada') url.searchParams.set('eu','canada');
    else url.searchParams.delete('eu');
    url.hash = '';
    history.replaceState(null,'',url);
    changeScope();
  };
  if (new URL(location.href).searchParams.get('eu') === 'canada') scope.value = 'canada';
  await changeScope();
}
start().catch(()=>{
  get('status').textContent = 'The EU project search could not be loaded. Reload to retry or follow the CORDIS source below.';
});
