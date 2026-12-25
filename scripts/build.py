"""Render searchable inputs, edition summaries and canonical result pages offline."""
from decimal import Decimal
from html import escape
import json
from pathlib import Path
from statistics import median
import shutil
from urllib.parse import urlencode
from xml.etree import ElementTree as ET
from project_pages import project_pages, write_transfers, lookup
from search_metadata import add_search_metadata

ROOT=Path(__file__).resolve().parents[1]
def esc(value):return escape(str(value),quote=True)
def link(url,text):return f'<a href="{esc(url)}">{esc(text)}</a>'
def fmt(value):return f'{value:,}' if isinstance(value,int) else str(value)
def read(path):return json.loads(path.read_bytes())
def agency(row):
    return row[10] if len(row) > 10 else 'NSERC'


def match(row,p,c):
    if p.get('agency') and agency(row) != p['agency']:
        return False
    return (not p.get('group') or row[1]==p['group']) and (not p.get('facet') or str(row[c['facetIndex']]).casefold()==p['facet'].casefold()) and all(w in ' '.join(map(str,row)).casefold() for w in p.get('q','').casefold().split()) and (p.get('where') is None or row[p['where'][0]]==p['where'][1])

def highlights(rows,c):
    if not rows: return 'No matching records in this edition.'
    slug=c['id']
    if slug=='billclock':
        parts=[]
        for i,stage in [(6,'first to second reading'),(9,'first reading to royal assent')]:
            values=[r[i] for r in rows if isinstance(r[i],int)]
            if values: parts.append(f'The median from {stage} was {median(values):g} days across {len(values):,} bills with both dates.')
        return ' '.join(parts)
    if slug=='researchgrants':
        lines = []
        measures = {'NSERC': 'expenditures', 'SSHRC': 'payments', 'CIHR': 'fiscal payment records'}
        for funder in sorted({agency(r) for r in rows}):
            agency_rows = [r for r in rows if agency(r) == funder]
            year = max(r[2] for r in agency_rows)
            period = [r for r in agency_rows if r[2] == year]
            total = sum(Decimal(r[7]) for r in period)
            lines.append(f'In fiscal year {year}, {funder} recorded {len(period):,} {measures[funder]} '
                         f'totalling CAD {total:,.2f} for this selection.')
        return ' '.join(lines)
    if slug=='pollutantledger':
        return f'{len(rows):,} facilities have reported releases in this selection. Their earliest release year is {min(r[6] for r in rows)} and their latest is {max(r[7] for r in rows)}.'
    if slug=='saraatlas':
        return f'This selection contains {len(rows):,} Schedule 1 entries, including separately listed populations. {sum(bool(r[6]) for r in rows):,} have a dated assessment matched in the Parks Canada export.'
    if slug=='consultationwatch':
        dates=sorted(r[4] for r in rows if r[4])
        if rows[0][1]=='Accepting input' and all(r[1]=='Accepting input' for r in rows) and dates:return f'{len(rows):,} consultations are accepting input in this capture. The earliest stated deadline is {dates[0]}.'
        return f'{len(rows):,} register entries match. Departments marked {sum(r[6]=="Recorded as published" for r in rows):,} of these as having a published report.'
    if slug=='terminalpulse':
        return ' '.join(f'{r[1]} in {r[3]}: {fmt(r[4])}. Change from the comparable 2019 period: {r[6] or "unavailable"}.' for r in rows[:2])
    return f'{len(rows):,} district results match across {len({r[1] for r in rows})} election editions. Candidate totals and the winning margin refer to each edition’s boundaries.'

def unusual_projects(rows):
    selected = {
        ('NSERC', '580719-2022'): ('Maple syrup for endurance?', 'Follow the annual payments for a study of maple syrup and endurance performance.'),
        ('NSERC', '573640-2022'): ('Whale songs on seismic instruments', 'An undergraduate award supported a project to track whale songs in the lower St. Lawrence using seismic waveforms.'),
        ('SSHRC', '766-2024-0636'): ('Vampires in Victorian Britain', 'A history scholarship explored how nineteenth-century Britain portrayed marginalized communities as vampires.'),
    }
    cards = []
    for (agency, number), (title, description) in selected.items():
        matches = [r for r in rows if r[10] == agency and r[9] == number]
        if not matches:
            continue
        first = matches[0]
        years = ', '.join(sorted({r[2] for r in matches}))
        total = sum(Decimal(r[7]) for r in matches)
        amount = f'{total:,.2f}'.removesuffix('.00')
        target = lookup('', first)
        cards.append(f'<a href="{esc(target)}"><strong>{esc(title)}</strong> {esc(description)}'
                     f'<small>{esc(first[3])} · {agency} · CAD ${amount} recorded for {esc(years)}</small></a>')
    return ('<section class="finds"><h2>What did the grants fund?</h2><div>' + ''.join(cards) +
            '</div></section>') if cards else ''


def build(root=ROOT):
    web=root/'web'; c=read(web/'config.json');tool=read(root/'tool.json'); snap=read(web/'data/index.json')
    dist=root/'dist'
    if dist.is_symlink():raise ValueError('Unsafe output path')
    if dist.exists():shutil.rmtree(dist)
    shutil.copytree(web,dist)
    allrows=[]
    for group in snap['groups']:
        rows=read(web/'data'/group['file'])
        if len(rows)!=group['count'] or any(r[1]!=group['label'] for r in rows):raise ValueError('Group count or key mismatch')
        allrows.extend(rows)
    if len(allrows)!=snap['count'] or not allrows:raise ValueError('Incomplete snapshot')
    write_transfers(dist,allrows)
    base='https://coolcode.ca'+tool['url'];paths=[]
    def render(route,title,desc,body):
        paths.append(route); prefix='../'*route.count('/') or './'; target=dist/route;target.mkdir(exist_ok=True,parents=True)
        sources=' · '.join(link(url,label) for label,url in c['sources'])
        related=' · '.join(link(url,label) for label,url in c['related'])
        shell=(web/'page.html').read_text()
        for token,value in {'TITLE':esc(title),'DESCRIPTION':esc(desc),'MARK':prefix+'grants.svg','CSS':prefix+'style.css?v=horizon','NAME':esc(c['name']),'TOOL':base,'BODY':body,'SOURCES':sources,'NOTE':esc(c['note']),'RELATED':related,'SLUG':tool['id'],'EDITION':esc(snap['period'])+' · Source checked '+esc(snap['checked_at'][:10]),'SOURCE_REPO':esc(tool['source'])}.items():
            shell=shell.replace('{{'+token+'}}',value)
        if route:
            graph={'@context':'https://schema.org','@type':'WebPage','url':base+route,
                   'name':title,'description':desc,'inLanguage':'en-CA',
                   'breadcrumb':{'@type':'BreadcrumbList','itemListElement':[
                        {'@type':'ListItem','position':i,'item':url,'name':name}
                        for i,(url,name) in enumerate([(base,c['name'])]+
                            ([(base+'results/',c['directoryTitle'])] if route!='results/' else [])+
                            [(base+route,title)],1)]}}
            data=json.dumps(graph,ensure_ascii=False).replace('<',r'\u003c')
            shell=shell.replace('</head>',f'<link rel="canonical" href="{base+route}"><script type="application/ld+json">{data}</script>'
                f'<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">'
                f'<meta property="og:type" content="website"><meta property="og:url" content="{base+route}"></head>')
        else:
            dataset={'@type':'Dataset','@id':base+'#dataset','name':tool['dataset']['title'],
                     'description':c['description']+' '+snap['period'],'url':base+'#sources',
                     'creator':[{'@type':'Organization','name':name} for name in c['creators']],'license':c['license'],
                     'isBasedOn':[url for _,url in c['sources']]}
            shell=add_search_metadata(shell,tool,category='ReferenceApplication',datasets=[dataset])
        shell=shell.replace('</head>','<meta property="og:image" content="https://coolcode.ca/assets/coolcode-share.png"><meta name="twitter:card" content="summary"></head>')
        (target/'index.html').write_text(shell)
    def links():
        return '<ul class="pages">'+''.join('<li>'+link(base+'results/'+p['slug']+'/',p['title'])+'</li>' for p in c['pages'])+'</ul>'
    projects,nav,project_links=project_pages(base,c,allrows,render)
    listings=[]
    for p in c['pages']:
        selected=[r for r in allrows if match(r,p,c)]
        if not selected:raise ValueError('Empty example: '+p['slug'])
        intro=highlights(selected,c)
        query={k:p[k] for k in ['group','facet','q','agency'] if p.get(k)}
        if p.get('where'):query['extra']=p['where'][1]
        if p.get('facet') and selected:query['facet']=selected[0][c['facetIndex']]
        url=base+('?'+urlencode(query) if query else '')
        columns = [0, 6, 10, 2, 3, 7, 4]
        table='<div class="scroll"><table><thead><tr>'+''.join('<th>'+esc(c['columns'][i])+'</th>' for i in columns)+'</tr></thead><tbody>'
        for row in selected[:25]:
            values = [agency(row) if i == 10 else row[i] for i in columns]
            target=projects.get(row[9]) if agency(row)=='NSERC' else None
            cells='<td>'+link(target or lookup(base,row),values[0])+'</td>'
            cells += ''.join('<td>' + esc(fmt(v) if v not in ('', None) else '—') + '</td>' for v in values[1:])
            table += '<tr>' + cells + '</tr>'
        table+='</tbody></table></div>'
        render('results/'+p['slug']+'/',p['title'],intro or c['description'],'<h1>'+esc(p['title'])+'</h1><p class="intro">'+esc(intro)+'</p>'+(nav if p['slug']=='dalhousie-research-funding' else '')+'<p>'+link(url,'Explore these records')+'</p><p>Showing '+str(min(len(selected),25))+' of '+fmt(len(selected))+' matching records.</p>'+table+'<p>'+link(base+'results/','Browse all saved results')+'</p>')
        listings.append((p,intro))
    directory='<h1>'+esc(c['directoryTitle'])+'</h1>'+nav+''.join('<section><h2>'+link(base+'results/'+p['slug']+'/',p['title'])+'</h2><p>'+esc(intro)+'</p></section>' for p,intro in listings)
    render('results/',c['directoryTitle'],c['description'],directory)
    body=(web/'search.html').read_text().replace('{{PROJECTS}}',project_links).replace('{{FINDS}}',unusual_projects(allrows))
    for token,value in {'HEADING':esc(c['name']),'DESCRIPTION':esc(c['description']),'GROUP':esc(c['columns'][1]),'FACET':esc(c['columns'][c['facetIndex']]),'EXAMPLE':esc(c['example']),'RESULTS':links(),'TOTAL':fmt(snap['count']),'SNAP':esc(snap['period'])}.items():body=body.replace('{{'+token+'}}',value)
    body=body.replace('<!-- europe -->', (web/'europe.html').read_text())
    body=body.replace('<!-- extra-control -->', '<label>'+esc(c['columns'][c['extraFacet']])+'<select id="extra"></select></label>' if 'extraFacet' in c else '')
    body=body.replace('<!-- distance-control -->', (web/'distance.html').read_text() if (web/'distance.html').is_file() else '')
    render('',c['searchTitle'],c['description'],body)
    for name in ['page.html','search.html','europe.html']:(dist/name).unlink()
    xml=ET.Element('urlset',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for path in sorted(paths):ET.SubElement(ET.SubElement(xml,'url'),'loc').text=base+path
    ET.ElementTree(xml).write(dist/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    from browser_copy import publish
    publish(dist)
    (dist/'.nojekyll').touch()

if __name__=='__main__':build()
