import test from 'node:test';
import assert from 'node:assert/strict';
import { makeIndex, select, byYear, countryName, byCountry, programmes } from '../web/europe-model.mjs';

const data = {
  organizations:[['01','École de Montréal','EDM','Montréal','CA'],['02','Test University','TU','London','UK']],
  projects:[
    ['1','X','Offshore currents','2024-01-01','2026-06-30','SIGNED',100,[[1,0],[0,1],[0,2]],['oceanography']],
    ['2','Y','Astrophysics','2025-01-01','2026-07-31','SIGNED',210,[[1,0]],[]],
    ['3','Z','Ocean fish','2025-01-01','2027-03-31','SIGNED',230,[[0,0]],[]]
  ]
};
const {projects,countries} = makeIndex(data);
test('search across accents, subjects, localities and institutions',()=>{
  assert.deepEqual(countries,['CA','UK']);
  assert.equal(countryName('EL'),'Greece');
  assert.equal(select(projects,'Montreal ocean','UK')[0].id,'1');
  assert.equal(select(projects,'ASTRO','CA').length,0);
  assert.equal(select(projects,'united kingdom','').length,2);
});
test('one project per year and country regardless of number of partners',()=>{
  assert.equal(select(projects,'','CA').length,2);
  assert.deepEqual(byYear(projects),[{year:'2024',count:1,cents:100},{year:'2025',count:2,cents:440}]);
});

test('collaboration counts distinct projects even with duplicate partners or missing countries',()=>{
  assert.deepEqual(byCountry(projects),[{code:'CA',count:2},{code:'UK',count:2}]);
  assert.deepEqual(byCountry(projects,'CA'),[{code:'UK',count:1}]);
  assert.deepEqual(byCountry(projects,'UK'),[{code:'CA',count:1}]);
  assert.deepEqual(byCountry(projects,'DE'),[]);
  const extra = makeIndex({organizations:[...data.organizations,
      ['03','Another University','','','DE;HU'],['04','Unknown','','','']],
    projects:[['4','NEW','New project','','','',null,[[0,0],[2,1],[3,1]],[],'FP4']]});
  assert.deepEqual(byCountry(extra.projects,'CA'),[{code:'DE',count:1},{code:'HU',count:1}]);
  assert.deepEqual(byCountry(select(extra.projects,'no such word','CA'),'CA'),[]);
});
test('programme options and counts follow each collection',()=>{
  assert.deepEqual(programmes([{programme:'FP5'},{programme:'HORIZON'},{programme:'FP5'},{programme:'NEW'}]),
    [['FP5',2],['HORIZON',1],['NEW',1]]);
  assert.deepEqual(programmes([]),[]);
});
