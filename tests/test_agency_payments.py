import csv
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from agency_payments import sshrc_payments
from build import highlights, match


class FiscalPaymentTests(unittest.TestCase):
    def test_sshrc_split_payments_and_earlier_batches(self):
        payment = {'Title-Titre':'Public history', 'Program':'Grants', 'Province_EN':'Ontario',
                   'Institution':'Institution A', 'SSHRC_Discipline_EN':'History', 'Name-Nom':'A',
                   'Amount-Montant':'1400', 'Competition_Year-Année_du_concours':'2020',
                   'Fiscal_Year-Exercice_financier':'2024', 'File_Number':'A-1'}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'payments.csv'
            with path.open('w', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=payment)
                writer.writeheader()
                writer.writerow(payment)
                writer.writerow(payment | {'Amount-Montant': '300.75'})
                writer.writerow(payment | {'Fiscal_Year-Exercice_financier': '2022'})
            records = list(sshrc_payments(path, 2024))
        self.assertEqual([r[7] for r in records], ['1400.00', '300.75'])
        self.assertTrue(all(r[9:] == ['A-1','SSHRC'] for r in records))

    def test_saved_nserc_summaries_keep_agency_and_fiscal_measure(self):
        cfg = {'id':'researchgrants', 'facetIndex':2}
        nserc = ['A','Ontario','2024','School','Grants','','','100.00','','1']
        cihr = nserc[:]
        cihr[2], cihr[7] = '2024-25', '555.20'
        cihr.append('CIHR')
        self.assertTrue(match(nserc, {'agency':'NSERC'}, cfg))
        self.assertFalse(match(cihr, {'agency':'NSERC'}, cfg))
        text = highlights([nserc, cihr],cfg)
        self.assertIn('100.00', text)
        self.assertIn('555.20', text)
        self.assertNotIn('655.20', text)
