/* Validation for Decap CMS; the Python generator independently checks the source files. */
(() => {
  const tracked=new Set(['acts','gazette','treaties','court']);
  let index=null;
  fetch('./pis-index.json?t='+Date.now(),{cache:'no-store'})
    .then(r=>{if(!r.ok)throw Error('HTTP '+r.status);return r.json();})
    .then(data=>{index=data;})
    .catch(error=>console.warn('PIS: индексът на идентификаторите не е зареден.',error));

  function reject(message){
    // Explain the failed save even in versions of CMS that display a generic error.
    window.alert(message);
    throw new Error(message);
  }
  function validate(entry){
    const data=entry.get('data');
    let collection=entry.get('collection');
    if(collection && typeof collection.get==='function') collection=collection.get('name');
    if(!tracked.has(collection)){
      const path=String(entry.get('path')||'');
      const match=path.match(/(?:^|\/)content\/(acts|gazette|treaties|court)\//);
      if(match)collection=match[1];
    }
    if(!tracked.has(collection)){
      const route=String(window.location.hash||'').match(/(?:^|\/)collections\/(acts|gazette|treaties|court)(?:\/|$)/);
      if(route)collection=route[1];
    }
    if(!tracked.has(collection) || !data)return data;
    const code=String(data.get('code')||'');
    const slug=String(entry.get('slug')||'');
    const existing=entry.get('newRecord')===false || (entry.get('newRecord')!==true && Boolean(entry.get('path')&&slug));
    if(!/^[a-z0-9][a-z0-9_-]*$/.test(code)){
      reject('Невалиден идентификатор. Използвайте малки латински букви, цифри, тире или долна черта.');
    }
    if(existing && slug && code!==slug){
      reject('Постоянният код трябва да съвпада с името на файла: '+slug+'. Редактирайте съществуващия запис, без да сменяте кода.');
    }
    const entries=index && Array.isArray(index[collection])?index[collection]:[];
    const another=item=>!existing || item.slug!==slug;
    if(entries.some(item=>another(item)&&item.code===code)){
      reject('Идентификаторът '+code+' вече е зает. Отворете съществуващия запис или въведете друг код.');
    }
    if(collection==='gazette'){
      const yearText=String(data.get('year')||'');
      const number=Number(data.get('number'));
      const dateText=String(data.get('date')||'');
      const year=Number(yearText);
      const date=new Date(dateText+'T00:00:00Z');
      if(!/^\d{4}$/.test(yearText)||year<1000||!Number.isInteger(number)||number<1){
        reject('Въведете валидни година и положителен номер на ДВ.');
      }
      if(!/^\d{4}-\d{2}-\d{2}$/.test(dateText)||!Number.isFinite(date.getTime())||date.toISOString().slice(0,10)!==dateText){
        reject('Въведете валидна календарна дата.');
      }
      if(date.getUTCFullYear()!==year)reject('Годината на броя и годината на датата трябва да съвпадат.');
      if(data.get('kind')!=='Извънреден' && date.getUTCDay()!==5){
        reject('Редовният Държавен вестник се издава в петък. Проверете датата или вида на броя.');
      }
      const codeMatch=code.match(/^(\d{4})-(\d{3,4})$/);
      if(!codeMatch||Number(codeMatch[1])!==year||Number(codeMatch[2])!==number){
        reject('Кодът трябва да съвпада с годината и номера, например '+year+'-'+String(number).padStart(3,'0')+'.');
      }
      if(entries.some(item=>another(item)&&Number(item.year)===year&&Number(item.number)===number)){
        reject('ДВ, бр. '+number+' от '+year+' г. вече съществува. Редактирайте този брой вместо да създавате втори.');
      }
    }
    return data;
  }
  if(window.CMS && typeof window.CMS.registerEventListener==='function'){
    window.CMS.registerEventListener({name:'preSave',handler:({entry})=>validate(entry)});
  }else{
    console.error('PIS: Decap CMS validation hook unavailable.');
  }
})();
