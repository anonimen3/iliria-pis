(() => {
  const form=document.getElementById('articlejump');
  if(form) form.addEventListener('submit',e=>{
    e.preventDefault();
    const n=document.getElementById('article-number').value.trim().toLowerCase().replace(/^чл\.\s*/,'').replace(/\.$/,'');
    const target=document.getElementById('чл-'+n);
    const msg=document.getElementById('jump-msg');
    if(target){location.hash=target.id;target.scrollIntoView();msg.textContent='';}
    else msg.textContent='Няма такъв член.';
  });
  const legal=document.querySelector('.legal');
  if(!legal) return;
  const status=document.createElement('span');
  status.className='copy-status no-print';
  status.setAttribute('role','status');
  legal.append(status);
  let timer;
  function show(message){
    clearTimeout(timer);
    status.textContent=message;
    status.classList.add('visible');
    timer=setTimeout(()=>{status.classList.remove('visible');status.textContent='';},2500);
  }
  async function copy(url){
    if(navigator.clipboard && window.isSecureContext){
      try{await navigator.clipboard.writeText(url);return true;}catch(error){}
    }
    const input=document.createElement('textarea');
    input.value=url;input.className='copy-fallback';
    document.body.append(input);input.select();
    try{return document.execCommand('copy');}
    catch(error){return false;}
    finally{input.remove();}
  }
  legal.querySelectorAll('p[id^="чл-"] > .article-num').forEach(number=>{
    const button=document.createElement('button');
    button.type='button';
    button.className='article-link no-print';
    button.textContent='Връзка';
    button.title='Копиране на връзка към '+number.textContent;
    button.setAttribute('aria-label',button.title);
    button.addEventListener('click',async()=>{
      const url=new URL(location.href);
      url.search='';url.hash=number.parentElement.id;
      if(await copy(url.href)){show('Връзката е копирана.');}
      else window.prompt('Копирайте връзката:',url.href);
    });
    number.after(button);
  });
})();
