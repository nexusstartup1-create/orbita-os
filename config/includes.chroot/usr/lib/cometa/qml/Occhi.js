.pragma library
// Gli occhi e le mani di Astro dentro una pagina. Girano in un mondo a parte (ApplicationWorld): la pagina non può né vederli né cambiarli.
// Di una password non si legge il valore e non la si scrive mai. "manda" vuol dire che quel pulsante spedisce un modulo.
var CORPO = `
const V=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>3&&r.height>3&&s.visibility!=='hidden'&&s.display!=='none'&&+s.opacity>.05&&!e.disabled};
const N=e=>{const l=e.labels&&e.labels[0];return String(e.getAttribute('aria-label')||(e.isContentEditable||/^(INPUT|TEXTAREA|SELECT)$/.test(e.tagName)?'':e.innerText)||(l&&l.innerText)||e.placeholder||e.title||(/^(submit|button)$/.test(e.type)?e.value:'')||e.name||(e.querySelector&&e.querySelector('img[alt]')||{}).alt||'').split(/[ \\n\\t]+/).join(' ').trim().slice(0,90)};
const M=e=>{const f=e.form||e.closest('form');if(!f)return e.isContentEditable||e.tagName==='TEXTAREA';const get=(f.getAttribute('method')||'').toLowerCase()!=='post';return !get||!!f.querySelector('textarea,input[type=password],input[type=email],input[type=tel],[contenteditable=true]')};
const T=e=>e.type==='password'||/^cc-|one-time-code/.test(e.autocomplete||'')?'password':e.tagName==='SELECT'?'scelta':e.tagName==='TEXTAREA'||e.isContentEditable||(e.tagName==='INPUT'&&!/^(submit|button|checkbox|radio|file|image|reset|range|color|hidden)$/.test(e.type))?'campo':e.tagName==='A'?'link':'pulsante';
`;
var AZIONI = {
    vedi: `(()=>{${CORPO}const k=[],o=[],h=innerHeight;
for(const e of document.querySelectorAll('a[href],button,input,textarea,select,summary,[role=button],[role=link],[role=tab],[role=menuitem],[role=option],[role=checkbox],[role=switch],[role=combobox],[role=textbox],[contenteditable=true]')){if(o.length>=220)break;if(e.type==='hidden'||!V(e))continue;const r=e.getBoundingClientRect();if(r.bottom<0||r.top>h||r.right<0||r.left>innerWidth)continue;const cx=Math.min(innerWidth-2,Math.max(1,r.left+r.width/2)),cy=Math.min(h-2,Math.max(1,r.top+r.height/2)),s=document.elementFromPoint(cx,cy);if(s&&!e.contains(s)&&!s.contains(e)&&!(e.labels&&[...e.labels].some(l=>l.contains(s))))continue;const t=T(e),n=N(e);if(!n&&t!=='campo'&&t!=='password')continue;k.push(e);
o.push({i:k.length,t:t,n:n,v:t==='password'?'':t==='scelta'?String((e.selectedOptions[0]||{}).text||'').slice(0,60)+' tra: '+[...e.options].slice(0,12).map(x=>x.text.trim()).join(', ').slice(0,200):t==='campo'?String(e.isContentEditable?e.innerText:e.value||'').slice(0,160):e.type==='checkbox'||e.type==='radio'?(e.checked?'attivo':'spento'):'',x:Math.round(cx),y:Math.round(cy),u:t==='link'?e.href.slice(0,300):'',manda:(e.type==='submit'||e.type==='image'||t==='campo'||(e.tagName==='BUTTON'&&!!e.form&&e.type!=='button'))&&M(e)})}
self.__astro=k;const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT),r=document.createRange();let x='',n;while((n=w.nextNode())&&x.length<6000){const s=n.nodeValue.trim();if(!s||/^(SCRIPT|STYLE|NOSCRIPT)$/.test(n.parentElement.tagName))continue;r.selectNode(n);const b=r.getBoundingClientRect();if(b.height>0&&b.bottom>0&&b.top<h&&V(n.parentElement))x+=s+' '}
return JSON.stringify({pagina:1,titolo:document.title.slice(0,120),indirizzo:location.href.slice(0,300),testo:x.slice(0,6000),sotto:document.documentElement.scrollHeight>scrollY+h+40,cose:o})})()`,
    premi: `(d=>{const e=(self.__astro||[])[+d-1];if(!e||!e.isConnected)return '';e.focus();e.click();return 'ok'})`,
    riempi: `(d=>{${CORPO}const p=JSON.parse(d),e=(self.__astro||[])[p[0]-1],t=String(p[1]);if(!e||!e.isConnected||T(e)==='password')return '';e.focus();
if(e.tagName==='SELECT'){const o=[...e.options].find(o=>o.text.trim().toLowerCase()===t.trim().toLowerCase())||[...e.options].find(o=>o.text.toLowerCase().includes(t.trim().toLowerCase()));if(!o)return '';e.value=o.value}
else if(e.isContentEditable){document.execCommand('selectAll');document.execCommand('insertText',false,t);return 'ok'}
else{const s=Object.getOwnPropertyDescriptor(e.tagName==='TEXTAREA'?HTMLTextAreaElement.prototype:HTMLInputElement.prototype,'value').set;s.call(e,t)}
e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));return 'ok'})`,
    scorri: `(d=>{scrollBy({top:(d==='su'?-1:1)*innerHeight*.8});return 'ok'})`,
    fuoco: `(()=>{${CORPO}const e=document.activeElement;return !e||e===document.body?'niente':T(e)==='password'?'password':(T(e)==='campo'&&M(e))?'manda':'ok'})()`
};
