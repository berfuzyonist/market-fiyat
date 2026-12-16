const test=require("node:test"),assert=require("node:assert/strict");
const Q=require("../../js/quicklist.js"),C=require("../../js/core.js");
test("adet ile paket ağırlığını ayırır, ondalık virgülü korur",()=>{
  const rows=Q.parse("• 2 adet süt, 1,5 L su\n2 kg pirinç; 3× çay");
  assert.deepEqual(rows.map(x=>[x.name,x.qty]),[["süt",2],["1,5 L su",1],["2 kg pirinç",1],["çay",3]]);
});
test("öneriler ürün başına tek güncel teklif verir",()=>{
  const offers=[{name:"Süt",price:9,stale:true},{name:"Süt",price:17},{name:"Süt",price:16},{name:"Süt",price:7,na:"soon"}];
  const rows=Q.suggest(Q.parse("süt\nçay"),offers,C,o=>o.name);
  assert.deepEqual(rows,[[offers[2]],[]]);
  assert.equal(C.preferred(offers),offers[2]);
  assert.equal(C.preferred([offers[0]]),offers[0]);
});
test("tarihsiz teklif güncel sayılmaz",()=>{
  assert.equal(C.enrich({market:"sok",price:3}).stale,true);
});
