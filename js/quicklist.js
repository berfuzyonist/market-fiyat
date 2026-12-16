// Metin hiçbir ağ isteğine eklenmez. Sadece açıkça yazılan adetleri ayrıştır.
(function(root){
const maxRows=25;
function parse(input){
  return input.split(/\n|;|,(?!\d)/).map(s=>s.trim().replace(/^(?:[-*•✓]|\d+[.)])\s+/,"")).filter(Boolean).map(text=>{
    const m=text.match(/^([1-9]\d?)\s*(?:adet\s+|[x×]\s*)(.+)$/iu);
    return {text,qty:m?Number(m[1]):1,name:m?m[2].trim():text};
  });
}

// Tüm satırlar için tek dizin. Her anahtar sözcük tam eşleşmelidir.
function suggest(lines,offers,core,groupKey){
  const tokens=new Map();
  for(const line of lines){
    for(const word of core.searchWords(line.name))tokens.set(word,[]);
  }
  for(const offer of offers){
    if(!core.usable(offer)||offer.stale)continue;
    const words=core.searchWords(offer.name);
    for(const word of new Set(words))tokens.get(word)?.push(offer);
  }
  return lines.map(line=>{
    const words=core.searchWords(line.name);
    if(!words.length)return [];
    const rows=words.map(w=>tokens.get(w)).sort((a,b)=>a.length-b.length);
    const byGroup=new Map();
    for(const o of rows[0]){
      const parts=core.searchWords(o.name);
      if(!words.every(word=>parts.includes(word)))continue;
      const key=groupKey(o), prev=byGroup.get(key);
      if(!prev||prev.price>o.price)byGroup.set(key,o);
    }
    return [...byGroup.values()].map(o=>({o,score:core.searchScore(o.name,o.cat,words)}))
      .sort((a,b)=>b.score-a.score||a.o.price-b.o.price).slice(0,6).map(x=>x.o);
  });
}
const api={parse,suggest,maxRows};
if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.MFQuick=api;
})(typeof window!=="undefined"?window:globalThis);
