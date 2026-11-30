"""Retain NSERC's fiscal-year expenditure rows, including separate instalments."""
from decimal import Decimal
from store_data import publish, table
from agency_payments import cihr_payments, sshrc_payments

def collect(source,config,stage):
    records=[]
    for year in config['fiscalYears']:
        path=source.get(str(year)+'awards.csv',config['inputs']['awards'].format(year=year))
        with path.open('rb') as raw:
            header=raw.readline()
        encoding='utf-8-sig' if header.startswith(b'\xef\xbb\xbf') or b'D\xc3\xa9partement' in header else 'cp1252'
        with table(path,encoding=encoding) as rows:
            for r in rows:
                fiscal=r['FiscalYear-Exercice financier']
                if str(year)!=fiscal: raise ValueError('Unexpected fiscal year')
                amount=Decimal(r['AwardAmount'])
                title=r['ApplicationTitle'].strip() or r['ProgramNameEN']
                area=r.get('ResearchSubjectEN','') or r.get('AreaOfApplicationEN','')
                records.append([title,r['ProvinceEN'] or r['CountryEN'] or 'Unspecified',fiscal,config['institutions'].get(r['OrganizationID'],r['Institution-Établissement'].strip()),r['ProgramNameEN'],area,r['Name-Nom'],format(amount,'.2f'),r['CompetitionYear-Année de concours'],r['ApplicationID'], 'NSERC'])
    for year in config['sshrcYears']:
        path = source.get(f'sshrc{year}.csv', config['inputs']['sshrc'].format(year=year))
        records.extend(sshrc_payments(path, year))
    for period, url in config['inputs']['cihr'].items():
        records.extend(cihr_payments(source.get(f'cihr{period}.xlsx', url), period))
    # The agencies use different English and French spellings for the same province.
    for row in records:
        row[1] = config['locationAliases'].get(row[1], row[1])
    records.sort(key=lambda r: (-int(r[2][:4]), r[3] or '', r[0], r[10]))
    return records, (f"NSERC fiscal years {min(config['fiscalYears'])}–{max(config['fiscalYears'])}; "
                     f"SSHRC fiscal years {min(config['sshrcYears'])}–{max(config['sshrcYears'])}; "
                     f"CIHR fiscal years {min(config['inputs']['cihr'])} to {max(config['inputs']['cihr'])}")

if __name__=='__main__': publish(collect)
