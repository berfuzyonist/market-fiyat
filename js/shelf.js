// Yerel raf fiyatları ve tarihli bülten teklifleri. Tüm zamanlar Unix saniyesidir.
(function(root){
"use strict";
const stores=["a101","koop","sok"];
const lifetime=48*3600;
const key=name=>name.trim().replace(/\s+/g," ").toLocaleLowerCase("tr");
function amount(raw){
  const text=String(raw).trim();
  if(!/^\d{1,6}([.,]\d{1,2})?$/.test(text))return null;
  return Number(text.replace(",","."))||null;
}
function valid(x){
  return x && stores.includes(x.market) && typeof x.name==="string" && x.name.trim().length>=3 &&
    x.name.length<=150 && amount(x.price)===x.price && x.price>0 && Number.isInteger(x.seen);
}
function localRows(data,now){
  return (Array.isArray(data)?data:[]).filter(x=>valid(x)&&x.seen<=now&&now<x.seen+lifetime)
    .map(({name,market,price,seen})=>({name,market,price,seen,end:seen+lifetime,source:"Rafım"}));
}
// Kaynağın kontrol saati sabittir. Sayfayı yenilemek geçerliliği uzatmaz.
function verifiedRows(data){
  const rows=[];
  for(const entry of Array.isArray(data)?data:[]){
    if(!entry||!Array.isArray(entry.items)||typeof entry.url!=="string")continue;
    const {market,url}=entry,kapida=market==="a101";
    if(!(kapida?url.startsWith("https://www.a101.com.tr/kapida/"):
        market==="koop"&&url.startsWith("https://www.tkkoop.com.tr/assets/images/kampanya/")))continue;
    const [seen,start,end]=[entry.seen,entry.start,entry.end].map(v=>Date.parse(v)/1000);
    if(![seen,start,end].every(Number.isInteger)||start>=end||seen>=end||
       end-seen>(kapida?lifetime:31*86400))continue;
    for(const item of entry.items){
      if(!Array.isArray(item))continue;
      const [name,price]=item;
      const x={market,name,price,seen,start,end,url,source:kapida?"A101 Kapıda":"Resmî afiş"};
      if(valid(x))rows.push(x);
    }
  }
  return rows;
}
function newsletterRows(data,market){
  if(!["a101","koop"].includes(market)||data?.market!==market||!Array.isArray(data.prices))return [];
  return data.prices.filter(Boolean).map(({name,price,seen,start,end}={})=>({market,name,price,seen,start,end,source:"Bülten"}))
    .filter(x=>valid(x)&&Number.isInteger(x.start)&&Number.isInteger(x.end)&&x.start<x.end&&x.end<=x.seen+31*86400);
}
// Ürün adı birebir eşleşir. Farklı gramajları veya aynı adı taşıyan belirsiz grupları birleştirme.
function merge(groups,extras,now,paused=[]){
  const active=extras.filter(x=>!paused.includes(x.market)&&x.seen<=now&&(x.start??x.seen)<=now&&now<x.end)
    .sort((a,b)=>b.seen-a.seen);
  if(!active.length)return;
  const byName=new Map(active.map(x=>[key(x.name),undefined]));
  for(const g of groups)for(const o of g.offers){
    const k=key(o.name);
    if(!byName.has(k))continue;
    const prev=byName.get(k);
    byName.set(k,prev===undefined||prev===g?g:null);
  }
  const localGroups=new Set();
  for(const x of active){
    const k=key(x.name);
    let g=byName.get(k);
    if(!g){
      g={offers:[],get p(){return this.offers[0]._p}};
      groups.push(g);
      localGroups.add(g);
      byName.set(k,g);
    }
    const i=g.offers.findIndex(o=>o.market===x.market),prev=g.offers[i];
    if(prev && prev.seen>=x.seen)continue;
    const base=prev||g.offers[0];
    const o={...x,id:prev?.id||x.market+":raf-"+Array.from(k,c=>c.codePointAt(0).toString(36)).join("-"),
      regular:x.price,cat:base?.cat||"",image:base?.image||"",url:x.url||prev?.url||"",promo:"",in_stock:true};
    if(prev)g.offers[i]=o;
    else g.offers.push(o);
  }
  // İkinci bir fiyat girildiğinde liste anahtarı en yeni fiyata göre değişmesin.
  for(const g of localGroups)g.offers.sort((a,b)=>stores.indexOf(a.market)-stores.indexOf(b.market));
}
const api={stores,key,lifetime,amount,localRows,newsletterRows,verifiedRows,merge};
if(typeof module!=="undefined")module.exports=api;
else root.MFS=api;
})(globalThis);
