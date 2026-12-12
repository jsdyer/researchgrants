import {makeIndex, select, countryName, byYear, byCountry, programmes} from './europe-model.mjs';

const get = key => document.getElementById('eu-'+key);
const format = n => n.toLocaleString('en-CA');
const euros = new Intl.NumberFormat('en-CA', {style:'currency',currency:'EUR'});
const money = cents => euros.format(cents/100);
const roles = ['Coordinator','Participant','Associated partner','Third party','Partner','International partner'];
const programme = code => {
  if (/^FP[1-7]$/.test(code)) return 'Framework Programme '+code.slice(2);
  return ({HORIZON:'Horizon Europe',H2020:'Horizon 2020'})[code] || code;
};
const dateLabel = day => new Date(day+'T00:00:00Z').toLocaleDateString('en-CA', {
  timeZone:'UTC',month:'short',day:'numeric',year:'numeric'
});
const pageSize = 12;
const rankPreview = 5;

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
  let projects, page = 0, results = [], subset = [], pool = [], expanded = false;
  const anchor = () => scope.value === 'canada' ? 'CA' : get('country').value;
  const partnerField = () => get(scope.value === 'canada' ? 'country' : 'partner');
  const partner = () => anchor() ? partnerField().value : '';
  async function changeScope() {
    const archive = scope.value === 'canada';
    const key = scope.value;
    get('status').textContent = 'Loading EU projects…';
    get('ready').hidden = true;
    get('edition').textContent = '';
    scope.disabled = get('submit').disabled = get('canada').disabled = true;
    get('caution').hidden = get('wide').hidden = get('releases').hidden = !archive;
    get('releases').replaceChildren();
    get('bulk').hidden = get('shortcuts').hidden = archive;
    get('programme-label').hidden = !archive;
    get('partner-label').hidden = true;
    get('country-name').textContent = archive ? 'Working with Canada' : 'Country on the team';
    get('country').disabled = get('programme').disabled = true;
    get('country').replaceChildren(new Option(archive ? 'Any partner' : 'All countries',''));
    get('partner').replaceChildren(new Option('Any partner',''));
    get('programme').replaceChildren(new Option('All programmes',''));
    get('caution').textContent = '';
    expanded = false;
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
      for (const code of countries) {
        if (!archive || code !== 'CA') get('country').add(new Option(countryName(code),code));
      }
      get('country').disabled = get('programme').disabled = false;
      if (archive) {
        const breakdown = new Map(programmes(projects));
        for (const [code,count] of breakdown) {
          get('programme').add(new Option(programme(code)+' ('+format(count)+')', code));
        }
        const horizon = breakdown.get('HORIZON') || 0;
        const entries = Object.entries(stamp.releases);
        get('edition').textContent = format(projects.length)+' projects with Canadian teams · We check '+
          entries.length+' CORDIS programme files monthly. Last checked '+dateLabel(stamp.checked)+'.';
        const extras = stamp.additional.length;
        get('caution').textContent = 'This view includes '+format(horizon)+' Horizon Europe projects and '+
          format(projects.length-horizon)+' from other programmes. '+
          (extras ? format(extras)+' projects come from a separate CORDIS search on '+dateLabel(stamp.baseline.edition)+
            ' and are missing from these releases. ' : '')+
          'For projects in both sources we keep the newer details. Each link downloads a programme file (ZIP).';
        for (const [code,release] of entries) {
          const item = node('li');
          const link = node('a',programme(code));
          link.href = release.url;
          link.referrerPolicy = 'no-referrer';
          item.append(link, ' · '+dateLabel(release.edition)+' · '+
            format(release.canada)+(release.canada === 1 ? ' Canadian project' : ' Canadian projects'));
          get('releases').append(item);
        }
      } else {
        get('edition').textContent = format(projects.length)+' projects · '+format(stamp.canada)+' with Canadian partners · '+
          'CORDIS file from '+dateLabel(stamp.edition)+'. We check monthly for updates. Last checked '+dateLabel(stamp.checked)+'.';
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
    const context = [anchor(),partner()].filter(Boolean).map(countryName).join(' + ');
    const count = format(results.length)+(results.length === 1 ? ' matching project' : ' matching projects');
    get('status').textContent = results.length
      ? [context,count,'Showing '+format(start+1)+'–'+format(stop)].filter(Boolean).join(' · ')
      : 'No matching projects. Try fewer words, another country or a different programme.';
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
      const chosen = [anchor(),partner()].filter(Boolean);
      const matches = member => chosen.some(code => member.org.codes.includes(code));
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
      for (const code of chosen) {
        const institutions = ordered.filter(m=>m.org.codes.includes(code)).map(m=>m.org.name);
        item.append(node('p',countryName(code)+' · '+[...new Set(institutions)].join(' · ')));
      }
      item.append(team,actions);
      get('list').append(item);
    }
  }

  function rankCountries() {
    const year = get('year').value, base = anchor();
    const eligible = year ? pool.filter(p=>p.year===year) : pool;
    const ranking = byCountry(eligible,base);
    get('collaboration').hidden = !ranking.length;
    if (!ranking.length) return;
    const title = base ? 'Top partners for '+countryName(base) : 'Countries on project teams';
    const top = ranking[0];
    get('rank-heading').textContent = partner()
      ? 'Compare other partners for '+countryName(base)
      : title+' · '+countryName(top.code)+' on '+format(top.count)+(top.count === 1 ? ' project' : ' projects');
    get('rank-note').textContent = (base ?
      'Choose a partner to see shared projects. Choose it again to remove the filter. ' :
      'Choose a country to explore its partners. ')+
      'Each project counts once per country, even if several institutions there took part. One project can appear in several bars.';
    const rows = get('rank');
    rows.replaceChildren();
    for (const {code,count} of ranking.slice(0,expanded ? ranking.length : rankPreview)) {
      const row = button('',()=>{
        const field = base ? partnerField() : get('country');
        field.value = field.value === code ? '' : code;
        if (base) search(true);
        else countryChanged();
        // If the country becomes the anchor its own bar disappears.
        const selected = rows.querySelector('[data-country="'+code+'"]');
        const focus = selected || get('rank-heading');
        focus.focus({preventScroll:true});
      });
      row.dataset.country = code;
      row.setAttribute('aria-pressed',String(partner() === code));
      row.setAttribute('aria-label',countryName(code)+', '+format(count)+(count === 1 ? ' project' : ' projects'));
      const bar = node('span'), fill = node('i');
      bar.className = 'bar';
      fill.style.width = count/top.count*100+'%';
      bar.append(fill);
      row.append(node('span',countryName(code)),bar,node('strong',format(count)));
      rows.append(row);
    }
    get('expand').hidden = ranking.length <= rankPreview;
    get('expand').textContent = expanded ? 'Show top '+rankPreview : 'Show all '+format(ranking.length)+' countries';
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
    rankCountries();
    draw();
  }

  function search(keepYear = false) {
    if (get('submit').disabled) return;
    const base = anchor();
    const archive = scope.value === 'canada';
    const selectedYear = keepYear ? get('year').value : '';
    const code = get('programme').value;
    get('partner-label').hidden = archive || !base;
    const byProgramme = code ? projects.filter(p=>p.programme === code) : projects;
    pool = select(byProgramme,get('query').value,base);
    subset = partner() ? select(pool,'',partner()) : pool;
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
    if (years.some(item=>item.year===selectedYear)) get('year').value = selectedYear;
    restrict();
  }

  function countryChanged() {
    if (scope.value !== 'canada') {
      const field = get('partner');
      field.replaceChildren(new Option('Any partner',''));
      for (const code of choices.get(scope.value).countries) {
        if (code !== anchor()) field.add(new Option(countryName(code),code));
      }
    }
    search(true);
  }
  get('search').onsubmit = event => {event.preventDefault();if (!get('submit').disabled) search();};
  get('country').onchange = countryChanged;
  get('partner').onchange = get('programme').onchange = () => search(true);
  get('expand').onclick = () => {
    expanded = !expanded;
    rankCountries();
    get('rank').scrollTop = 0;
    get('rank').querySelector('button')?.focus();
  };
  get('year').onchange = restrict;
  get('sort').onchange = restrict;
  get('clear').onclick = () => {
    get('query').value = get('country').value = get('programme').value = get('partner').value = '';
    expanded = false;
    get('sort').value = 'latest';
    picked.clear();
    search();
    get('query').focus();
  };
  get('canada').onclick = () => {get('country').value = 'CA';countryChanged();};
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
