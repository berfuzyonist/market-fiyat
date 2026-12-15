const test=require("node:test");
const assert=require("node:assert/strict");
const shelf=require("../../js/shelf.js");
const now=1800000000;
const local={name:"Süt 1 L",price:39.9,market:"a101",seen:now};
const original={name:"Süt 1 L",market:"sok",id:"sok:82",price:45,seen:now-86400};

test("Türkçe fiyat ve 48 saatlik raf süresi",()=>{
  assert.equal(shelf.amount(" 19,99 "),19.99);
  for(const s of ["0","-1","2e3","1.123","1,2.3","Infinity"])assert.equal(shelf.amount(s),null);
  assert.equal(shelf.localRows([local],now+shelf.lifetime-1).length,1);
  assert.deepEqual(shelf.localRows([local],now+shelf.lifetime),[]);
  assert.deepEqual(shelf.localRows([{...local,market:"unknown"},null,{...local,price:"1"}],now),[]);
});
test("Aynı ad aynı grup, farklı gramaj ayrı grup, duraklatılan market gizli",()=>{
  const groups=[{offers:[original]}];
  const rows=shelf.localRows([local,{...local,name:"SÜT 2 L"},{...local,market:"koop"}],now);
  shelf.merge(groups,rows,now,["koop"]);
  assert.equal(groups.length,2);
  assert.deepEqual(groups[0].offers.map(x=>x.market),["sok","a101"]);
  assert.equal(groups[1].offers[0].name,"SÜT 2 L");
});
test("Şok raf fiyatı katalog kimliğini korur, daha yeni taramayı ezmez",()=>{
  const groups=[{offers:[original]}];
  shelf.merge(groups,shelf.localRows([{...local,market:"sok"}],now),now);
  assert.equal(groups[0].offers.length,1);
  assert.equal(groups[0].offers[0].id,original.id);
  assert.equal(groups[0].offers[0].price,39.9);
  assert.equal(original.price,45);
  const next=[{offers:[{...original,seen:now+1}]}];
  shelf.merge(next,shelf.localRows([{...local,market:"sok"}],now),now+1);
  assert.equal(next[0].offers[0].price,45);
});
test("Bültendeki fiyat yalnız geçerlilik aralığında ve kendi marketinde görünür",()=>{
  const data={market:"koop",prices:[{...local,start:now+10,end:now+100}]};
  const rows=shelf.newsletterRows(data,"koop");
  assert.deepEqual(shelf.newsletterRows(data,"a101"),[]);
  for(const t of [now,now+10,now+99,now+100]){
    const groups=[];
    shelf.merge(groups,rows,t);
    assert.equal(groups.length,Number(t>=now+10&&t<now+100));
    if(groups.length)assert.equal(groups[0].offers[0].market,"koop");
  }
});
