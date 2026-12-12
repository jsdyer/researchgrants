const regions = new Intl.DisplayNames('en-CA', {type:'region'});
const aliases = {UK:'GB', EL:'GR'};
const names = new Map();

export function countryName(code) {
  if (!names.has(code)) {
    const name = /^[A-Z]{2}$/.test(code) ? regions.of(aliases[code] || code) : code;
    names.set(code, name || 'Unspecified');
  }
  return names.get(code);
}

function normalize(value) {
  return value.normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
}

export function makeIndex(data) {
  const countries = new Set();
  const organizations = data.organizations.map(([id,name,shortName,city,region]) => {
    const codes = region.split(';').filter(Boolean);
    codes.forEach(c => countries.add(c));
    const place = [city, ...codes.map(countryName)].filter(Boolean).join(', ');
    return {id, name, place, codes, search:normalize([id,name,shortName,place].join(' '))};
  });
  const projects = data.projects.map(([id, acronym, title, start, end, status, cents, members, subjects, programme]) => {
    const team = members.map(([idx, role]) => ({org:organizations[idx], role}));
    const search = normalize([id,acronym,title,programme,...subjects].join(' '));
    return {id,acronym,title,start,end,status,cents,team,subjects,search,programme,year:start.slice(0,4) || 'Unknown'};
  });
  return {projects, countries:[...countries].sort((a,b)=>countryName(a).localeCompare(countryName(b),'en'))};
}

export function select(projects, query, country) {
  const words = normalize(query).split(' ').filter(Boolean);
  return projects.filter(p =>
    (!country || p.team.some(({org}) => org.codes.includes(country))) &&
    words.every(w => p.search.includes(w) || p.team.some(({org}) => org.search.includes(w)))
  );
}

export function byYear(projects) {
  const totals = new Map();
  for (const p of projects) {
    const row = totals.get(p.year) || {year:p.year, count:0, cents:0};
    row.count++;
    row.cents += p.cents;
    totals.set(p.year,row);
  }
  return [...totals.values()].sort((a,b)=>a.year.localeCompare(b.year));
}

// A country counts once per project even when several universities take part.
// Keep the anchor fixed while visitors switch partners in the chart.
export function byCountry(projects, anchor = '') {
  const counts = new Map();
  for (const project of projects) {
    const onTeam = new Set(project.team.flatMap(({org}) => org.codes));
    if (anchor && !onTeam.has(anchor)) continue;
    onTeam.delete(anchor);
    for (const code of onTeam) counts.set(code,(counts.get(code) || 0)+1);
  }
  return Array.from(counts,([code,count])=>({code,count}))
    .sort((a,b)=>b.count-a.count || countryName(a.code).localeCompare(countryName(b.code),'en'));
}

export function programmes(projects) {
  const counts = new Map();
  for (const p of projects) {
    if (p.programme) counts.set(p.programme,(counts.get(p.programme) || 0)+1);
  }
  return [...counts].sort((a,b)=>b[1]-a[1] || a[0].localeCompare(b[0]));
}
