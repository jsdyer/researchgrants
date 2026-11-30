"""Agency-specific fiscal payments. Ignore companion investigator and partner tables."""
from decimal import Decimal

from store_data import table


def money(value):
    amount = Decimal(str(value))
    if not amount.is_finite():
        raise ValueError('Invalid fiscal payment')
    return format(amount, '.2f')


def sshrc_payments(path, year):
    matched = False
    with table(path) as rows:
        for row in rows:
            if row['Fiscal_Year-Exercice_financier'] != str(year):
                # Some annual extracts carry separately labelled older batch
                # reports. Only count rows belonging to this annual cohort.
                if not row['Fiscal_Year-Exercice_financier'].isdigit():
                    raise ValueError('Invalid SSHRC payment fiscal year')
                continue
            matched = True
            yield [row['Title-Titre'].strip() or row['Program'], row['Province_EN'] or 'Unspecified',
                   str(year), row['Institution'], row['Program'], row['SSHRC_Discipline_EN'],
                   row['Name-Nom'], money(row['Amount-Montant']), row['Competition_Year-Année_du_concours'],
                   row['File_Number'], 'SSHRC']
    if not matched:
        raise ValueError(f'No SSHRC payments for fiscal year {year}')


def worksheet_records(sheet):
    rows = iter(sheet.values)
    names = [str(value).split('_', 1)[0] for value in next(rows)]
    for row in rows:
        yield dict(zip(names, row))


def cihr_payments(path, period):
    from openpyxl import load_workbook
    workbook = load_workbook(path, data_only=True, read_only=True)
    try:
        places = {}
        for row in worksheet_records(workbook['Institutions_Etablissements']):
            code = row['InstitutionCode']
            if code in places:
                raise ValueError(f'CIHR repeated institution code {code}')
            places[code] = row['InstitutionProvinceEN'] or row['InstitutionCountryEN'] or 'Unspecified'
        for row in worksheet_records(workbook['G&A_S&B']):
            if str(row['FiscalYear']) != period.replace('-', ''):
                raise ValueError('CIHR fiscal year differs from its annual file')
            inst = row['InstitutionPaidCode']
            if inst not in places:
                raise ValueError(f'CIHR missing institution geography for {inst}')
            name = ' '.join(str(row[k]) for k in ('FirstName', 'MiddleName', 'FamilyName') if row[k])
            competition = str(row['CompetitionDate'] or '')[:4]
            yield [row['ApplicationTitle'] or row['ProgramNameEN'], places[inst], period,
                   row['InstitutionPaidNameEN'] or row['InstitutionPaidNameFR'], row['ProgramNameEN'] or row['ProgramNameFR'],
                   row['PrimaryThemeEN'] or '', name, money(row['AmountPaidFY']), competition,
                   str(row['FundingReferenceNumber'] or ''), 'CIHR']
    finally:
        workbook.close()
