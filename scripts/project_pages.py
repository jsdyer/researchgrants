"""Reviewed award stories and shared-file indexes derived from retained fiscal rows."""
from collections import defaultdict
from decimal import Decimal
from html import escape as esc
import json
import re
from urllib.parse import urlencode


def link(url,label):
    return f'<a href="{esc(url)}">{esc(label)}</a>'


def key(row):
    return (row[10], row[9].strip()) if row[9] and row[9].strip() else None


def write_transfers(dist,rows):
    # Only duplicate the columns needed for charts of files spanning locations.
    groups=defaultdict(list)
    for row in rows:
        if k:=key(row):
            groups[k].append([None,row[1],row[2],None,None,None,None,row[7]])
    shared={json.dumps(k,separators=(',',':'),ensure_ascii=False):v for k,v in groups.items()
            if len({r[1] for r in v})>1}
    (dist/'data/shared-files.json').write_text(json.dumps(shared,ensure_ascii=False,separators=(',',':')))


def lookup(base,row):
    q='file:'+row[9].strip() if key(row) else row[0]
    return base+'?'+urlencode(dict(group=row[1],agency=row[10],q=q))+'#matches'


def project_pages(base,c,rows,render):
    route='results/dalhousie-engineering/'
    heading='Four Dalhousie engineering grants'
    intro='Follow marine robotics, analog circuits, photonics and electronic modelling from the project proposal to the fiscal amounts recorded by NSERC.'
    projects=c['projects']
    targets={p['file']:base+'results/'+p['slug']+'/' for p in projects}
    if len(targets)!=len(projects) or len(set(targets.values()))!=len(projects):
        raise ValueError('Duplicate featured file or slug')
    by_file=defaultdict(list)
    for row in rows:
        if row[10]=='NSERC' and row[9] in targets:
            by_file[row[9]].append(row)
    landing=link(base+route,heading)
    links='<div class="actions">'+''.join(link(targets[p['file']],p['name']) for p in projects)+'</div>'
    nav=landing+links
    cards=[]
    for p in projects:
        file=p['file']
        if not re.fullmatch('[a-z0-9-]+',p['slug']) or not by_file[file]:
            raise ValueError('Check featured project '+file)
        records=sorted(by_file[file],key=lambda r:r[2])
        row=records[-1]
        if any(r[3]!='Dalhousie University' for r in records):
            raise ValueError('Check project institution '+file)
        amounts=defaultdict(Decimal)
        for r in records:
            amounts[r[2]]+=Decimal(r[7])
        if not p['records'] or not set(p['records'])<=amounts.keys() or not all(str(x).isdigit() for x in p['records'].values()):
            raise ValueError('Check reviewed NSERC references for '+file)
        total=sum(amounts.values())
        maximum=max(abs(v) for v in amounts.values()) or 1
        bars=''
        for year,amount in amounts.items():
            source=p['records'].get(year)
            if source:
                official=c['nsercDatabase']+'/'+str(source)
            else:
                official=c['nsercDatabase']+'?'+urlencode(dict(fiscal_year_from=year,fiscal_year_to=year,
                                keywords=file,report_type=0,op='Search'))
            label=year+'–'+str(int(year)+1)[-2:]
            bars+=f'<div class="year">{link(official,label)}<span class="bar" aria-hidden="true"><i style="width:{abs(amount)/maximum*100:.3f}%"></i></span><strong>${amount:,.2f}</strong></div>'
        total_line=f'CAD ${total:,.2f} in {len(records)} saved fiscal rows'
        title=p['name']+' · '+p['topic']
        cards.append(f'<section class="card"><h2>{link(targets[file],title)}</h2><p>{esc(p["summary"])}</p><strong>{total_line}</strong>{bars}</section>')
        aliases=' · '.join(dict.fromkeys(r[6] for r in records))
        people=' · '.join(link(base+'?'+urlencode(dict(group=row[1],extra=row[3],q='name:'+name))+'#matches',name)
                          for name in dict.fromkeys(r[6] for r in records))
        latest=max(p['records'])
        read=link(c['nsercDatabase']+'/'+str(p['records'][latest]),'Read the '+latest+' NSERC award summary and team details')
        others='<div class="actions">'+''.join(link(targets[o['file']],o['name']) for o in projects if o!=p)+'</div>'
        body=f'''<article class="project"><p>{landing}</p><h1>{esc(title)}</h1>
        <p class="intro">{esc(p['summary'])}</p><p class="actions">{read}</p>
        <h2>{esc(row[0])}</h2><p>{esc(aliases)} · Dalhousie University</p>
        <p>{esc(row[4].strip())} · Competition {esc(str(row[8]))} · NSERC file {esc(file)}</p>
        <section class="card"><h2>{total_line}</h2>
        <p>Select a fiscal year to open the official NSERC record or search. Look for the award summary, co-researchers and instalment details.</p>{bars}
        <p>Only fiscal years with a matching row in this edition appear. Funding outside those years may be missing. A competition year can precede several payments.</p></section>
        <p>{link(lookup(base,row),'Inspect the original fiscal rows')}</p>
        <p>Search Dalhousie records under each published spelling. A name can refer to more than one person.</p><p>{people}</p>
        <p>These descriptions summarize proposed work. Check the linked records for the original wording.</p>
        <h2>Explore the other projects</h2>{others}</article>'''
        render('results/'+p['slug']+'/',title+' at Dalhousie University',p['summary']+' '+total_line+'.',body)
    body=f'''<article class="project"><h1>{heading}</h1><p class="intro">{intro}</p>{links}
    <p>Open a project for its full title and file number. Select any year to read the NSERC entry. Each chart scales to that project’s largest fiscal amount. Compare the dollar labels across projects. Totals cover the saved years only.</p>
    <p>Look for a connection in {link(c['nsercDatabase']+'/788921','the marine training record')}. NSERC lists Chen, Zhizhang D among the co-researchers. Compare that role with the project led by Zhizhang Chen below.</p>
    {''.join(cards)}<p>{link(base+'results/dalhousie-research-funding/','See the wider Dalhousie funding records')}</p></article>'''
    render(route,heading,intro,body)
    return targets,nav,links
