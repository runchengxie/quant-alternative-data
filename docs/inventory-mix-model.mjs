import {inventory,fmt} from './inventory-model.mjs';
import {inventoryNotes} from './inventory-notes.mjs';
export const screens=['closing','common','average','amount'];
export const closes=inventoryNotes.advantest.rows.map(r=>Number(r.end.slice(0,4)));

export function selection(params) {
  const id=params.get('company'),year=Number(params.get('year')),screen=params.get('screen');
  return {id:Object.hasOwn(inventoryNotes,id)?id:'advantest',year:closes.includes(year)?year:2024,
    screen:screens.includes(screen)?screen:'closing'};
}

export function sync(params,{id,year,screen}) {
  params.set('company',id);
  params.set('year',year);
  if(screen==='closing')params.delete('screen');
  else params.set('screen',screen);
  return params;
}

export function read(id,year) {
  const i=closes.indexOf(year);
  if(!Object.hasOwn(inventoryNotes,id)||i<0)throw new RangeError('No such close');
  const mix=inventoryNotes[id].rows[i],filing=inventory[id].rows[i];
  return {mix,filing,year,id,unit:inventory[id].unit,previous:inventoryNotes[id].rows[i-1],
    source:mix.url??filing.url};
}

export function include(r,screen) {
  // Only a paired assessment with a strictly higher total can carry "larger".
  if(!r.larger)return false;
  switch(screen) {
    case 'closing':return r.group==='both';
    case 'common':return r.group==='both'&&r.average_up!==undefined;
    case 'average':return r.average_up===true;
    case 'amount':return true;
    default:throw new RangeError('Unrecognized comparison');
  }
}

export function cases(screen) {
  const groups={finished:[],inputs:[],equal:[]};
  for(const id of Object.keys(inventoryNotes))for(const year of closes) {
    const c=read(id,year);
    if(include(c.mix,screen))groups[c.mix.larger].push(c);
  }
  return Object.entries(groups).map(([key,items])=>({key,items,
    hits:items.filter(x=>x.mix.outcome==='both').length,total:items.length}));
}

function componentChange(current,previous,key) {
  return (current[key]-previous[key])*(key==='allowance'?-1:1);
}

function componentKeys(id,m) {
  const keys=m.combined===undefined?['materials','work']:['combined'];
  keys.push('finished');
  for(const key of ['parts','other','allowance'])if(m[key]!==undefined)keys.push(key);
  if(id==='nintendo')keys.push('rounding');
  return keys;
}

export function scale(id) {
  const {rows}=inventoryNotes[id];
  return Math.max(1,...rows.flatMap((r,i)=>r.delta_total===undefined?[]:
    componentKeys(id,r).map(k=>Math.abs(componentChange(r,rows[i-1],k)))));
}

export function compare(id,year) {
  const item=read(id,year);
  const {mix:m,previous:p}=item;
  if(m.delta_total===undefined)return {...item,entries:[]};
  const keys=componentKeys(id,m);
  const changes=keys.map(key=>componentChange(m,p,key));
  const max=scale(id);
  const entries=keys.map((key,i)=>({key,amount:changes[i],width:50*Math.abs(changes[i])/max}));
  return {...item,entries};
}

export function business(start) {
  const {mix:a}=read('advantest',start);
  const {mix:b,filing:bF}=read('advantest',start+1);
  const {filing:aF}=read('advantest',start);
  if(b.delta_total===undefined)throw new RangeError('Change in recognition policy');
  const sales=bF.sales-aF.sales,systems=b.systems-a.systems;
  return {sales,systems,percent:fmt(systems/sales*100,1),other:sales-systems};
}
