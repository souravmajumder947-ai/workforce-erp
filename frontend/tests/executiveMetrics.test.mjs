// Run from frontend: node --test tests/executiveMetrics.test.mjs (Node 24+)
import test from 'node:test'
import assert from 'node:assert/strict'
import {calendarDays,groupProduction,machineSummary} from '../src/executiveMetrics.ts'
const rows=[{day:'2026-11-10',site:'Demo Plant A',machine:'Corrugator A',tons:78,people:15,target:null,standard_people:null},{day:'2026-11-10',site:'Demo Plant B',machine:'Corrugator B',tons:52,people:12,target:null,standard_people:null}]
test('date coverage is inclusive and rejects reverse ranges',()=>{assert.equal(calendarDays('2026-11-01','2026-11-30'),30);assert.equal(calendarDays('2026-11-30','2026-11-01'),0)})
test('production groups reconcile on the recorded date and site',()=>{assert.deepEqual(groupProduction(rows,'day'),[{name:'2026-11-10',tons:130}]);assert.equal(groupProduction(rows,'site')[0].tons,78)})
test('machine calculations withhold unknown targets and no-manpower ratios',()=>{assert.equal(machineSummary(rows)[0].ratio,null);assert.equal(machineSummary(rows)[0].tonsPerEntry,5.2);assert.equal(machineSummary([{...rows[0],target:60}])[0].ratio,130);assert.equal(machineSummary([{...rows[0],people:0}])[0].tonsPerEntry,null);assert.deepEqual(machineSummary([]),[])})
