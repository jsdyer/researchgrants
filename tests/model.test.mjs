import test from 'node:test';
import assert from 'node:assert/strict';
import {selectRows,sourceLink} from '../web/model.mjs';
test('search supports new records, accents, extra words and exact facets',()=>{
 const rows=[['Montréal','QC','2023',51],['Halifax','NS','2025',17],['Other','QC','2025',27]];
 assert.deepEqual(selectRows(rows,'montreal 51','2023',2),[rows[0]]);
 assert.deepEqual(selectRows(rows,'','2025',2),rows.slice(1));
 assert.deepEqual(selectRows(rows,'other','',2),[rows[2]]);
});
test('external source links must use a public web scheme',()=>{
 assert.equal(sourceLink('javascript:alert(1)'),'');
 assert.equal(sourceLink('https://user:pw@example.org/'),'');
 assert.equal(sourceLink('https://example.org/'),'https://example.org/');
});

import {fileNumber,groupFiles,yearly,official} from '../web/model.mjs';
const row=(agency,id,year,amount)=>['Signal processing','NS',year,'Dal','','','Cada, Michael',amount,'',id,agency];
test('exact links preserve punctuation and separate agencies, unnamed files and split rows',()=>{
  const rows=[row('NSERC','A','2024','1.05'),row('NSERC','A','2024','-0.03'),
    row('SSHRC','A','2022','42.00'),row('NSERC','AA','2023','20.00'),row('NSERC','-','2021','1.00')];
  assert.equal(fileNumber(rows[4]),'');
  assert.equal(groupFiles(rows).size,3);
  assert.deepEqual(yearly(rows.slice(0,2)),[{year:'2024',cents:102,count:2}]);
  assert.deepEqual(selectRows(rows,'file:A','',2,r=>r[10]==='NSERC'),rows.slice(0,2));
  assert.equal(selectRows(rows,'name:Cada, Michael','2023',2).length,1);
});
test('only a reviewed year gets a direct NSERC detail link',()=>{
  const cfg={projects:[{file:'A&B',records:{2024:123}}],nsercDatabase:'https://example.org/db',fiscalYears:[2021,2025],
    inputs:{sshrc:'https://example.org/{year}.csv',cihr:{'2024-25':'https://example.org/source.xlsx'}}};
  assert.equal(official(row('NSERC','A&B','2024'),cfg)[1],'https://example.org/db/123');
  const url=new URL(official(row('NSERC','A&B','2025'),cfg)[1]);
  assert.equal(url.searchParams.get('keywords'),'A&B');
  assert.equal(url.searchParams.get('fiscal_year_from'),'2021');
  assert.equal(new URL(official(row('NSERC','-','2021'),cfg)[1]).searchParams.get('keywords'),'Signal processing');
  assert.equal(official(row('SSHRC','A&B','2024'),cfg)[1],'https://example.org/2024.csv');
  assert.equal(official(row('CIHR','A&B','2024-25'),cfg)[1],'https://example.org/source.xlsx');
});
