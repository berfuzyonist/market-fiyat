const test=require("node:test");
const assert=require("node:assert/strict");
const shelf=require("../../js/shelf.js");
const offer={market:"a101",url:"https://www.a101.com.tr/kapida/sut",items:[["Süt 1 L",65]],
  seen:"2027-01-01T12:00:00+03:00",start:"2027-01-01T12:00:00+03:00",end:"2027-01-03T12:00:00+03:00"};
test("Kaynak, geçerlilik süresi ve duraklatılmış market",()=>{
  const rows=shelf.verifiedRows([offer,{...offer,url:"https://example.com/"},{...offer,end:"2027-01-04T00:00:00Z"}]);
  assert.equal(rows.length,1);
  const {seen,end}=rows[0], groups=[];
  shelf.merge(groups,rows,seen-1);
  shelf.merge(groups,rows,seen,["a101"]);
  shelf.merge(groups,rows,end);
  assert.equal(groups.length,0);
  shelf.merge(groups,rows,seen);
  assert.equal(groups[0].offers[0].url,offer.url);
  assert.equal(groups[0].offers[0].price,65);
});
test("Afişin son gününden sonraki gece yarısı fiyat kalkar",()=>{
  const rows=shelf.verifiedRows([{...offer,market:"koop",url:"https://www.tkkoop.com.tr/assets/images/kampanya/x.pdf",end:"2027-01-12T00:00:00+03:00"}]);
  assert.equal(rows.length,1);
  const groups=[];
  shelf.merge(groups,rows,Date.parse("2027-01-11T21:00:00Z")/1000);
  assert.equal(groups.length,0);
});
