export function fold(value) {
  return String(value ?? '').normalize('NFD').replace(/\p{M}/gu, '').toLocaleLowerCase('en-CA');
}

export function selectRows(rows, query, facet, facetIndex, extra = () => true) {
  const exact = /^(file|name):(.+)$/i.exec(query.trim());
  if (exact) return rows.filter(row => (!facet || String(row[facetIndex])===facet) && extra(row) &&
    fold(exact[1].toLowerCase()==='file' ? fileNumber(row) : row[6])===fold(exact[2]));
  const words = fold(query).trim().split(/\s+/u).filter(Boolean);
  return rows.filter(row => (!facet || String(row[facetIndex]) === facet) && extra(row) &&
    (!words.length || words.every(word => fold(row.filter(cell => typeof cell !== 'string' ||
      !/^https?:\/\//i.test(cell)).join(' ')).includes(word))));
}

export function sourceLink(value) {
  try {
    const url = new URL(value);
    return ['http:', 'https:'].includes(url.protocol) && !url.username && !url.password ? url.href : '';
  } catch { return ''; }
}

export function fileNumber(row) {
  const id = String(row[9] ?? '').trim();
  return /^(?:-|n\/?a|unknown|not available|0)?$/i.test(id) ? '' : id;
}
export function fileKey(row) {
  return fileNumber(row) ? JSON.stringify([row[10] || 'NSERC', fileNumber(row)]) : '';
}
export function groupFiles(rows) {
  const groups = new Map();
  for (const row of rows) {
    const key = fileKey(row);
    if (!key) continue;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(row);
  }
  return groups;
}
export const money = cents => (cents / 100).toLocaleString('en-CA', {
  style:'currency', currency:'CAD', minimumFractionDigits: cents % 100 ? 2 : 0
});
export function yearly(rows) {
  const totals = new Map();
  for (const row of rows) {
    const year = row[2];
    const entry = totals.get(year) || {year, cents:0, count:0};
    entry.cents += Math.round(Number(row[7])*100);
    entry.count++;
    totals.set(year,entry);
  }
  return [...totals.values()].sort((a,b)=>String(a.year).localeCompare(String(b.year)));
}
export function official(row, cfg) {
  const title=row[0], year=row[2], agency=row[10] || 'NSERC';
  if (agency === 'NSERC') {
    const id = fileNumber(row);
    const project = cfg.projects.find(p=>p.file===id);
    const record = project?.records[year];
    if (record) return ['Read the NSERC award record', cfg.nsercDatabase+'/'+record];
    const url = new URL(cfg.nsercDatabase);
    const term = id || title.slice(0,128).replace(/\s+\S*$/, m=>title.length>128?'':m);
    url.search = new URLSearchParams({fiscal_year_from:Math.min(...cfg.fiscalYears,Number(year)),
      fiscal_year_to:Math.max(...cfg.fiscalYears,Number(year)),keywords:term,report_type:0,op:'Search'});
    return ['Find '+(id?'this file':'this title')+' at NSERC', url.href];
  }
  return agency === 'SSHRC' ? ['Download SSHRC payments (CSV)',cfg.inputs.sshrc.replace('{year}',year)]
    : ['Download CIHR investments (Excel)',cfg.inputs.cihr[year]];
}
