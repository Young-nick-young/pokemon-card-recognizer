#!/usr/bin/env node
"use strict";
// Execute actual candidate scanner adapter and request contract without network writes.
const fs = require("fs");
const path = require("path");
const assert = require("assert").strict;
const [frontend, packageFile] = process.argv.slice(2);
if (!frontend || !packageFile) throw Error("Usage: node validate_variant_requests.js <frontend> <public-package.json>");
const read = name => fs.readFileSync(path.join(frontend, name), "utf8");
const pkg = JSON.parse(fs.readFileSync(packageFile, "utf8"));
const adapterAPI = require(path.resolve(frontend,"js/schema-v1-adapter.js"));
const requests = require(path.resolve(frontend,"js/inventory-request.js"));
let config, registrations = 0;
const sharedUrl = new Function("localStorage","window",read("js/config.js")+"\nreturn typeof MEGA_INVENTORY_SCRIPT_URL === 'undefined' ? undefined : MEGA_INVENTORY_SCRIPT_URL;")({getItem:()=>null},{});
new Function("SetRegistry","RECOGNIZER_URL","MEGA_INVENTORY_SCRIPT_URL",read("js/sets/"+pkg.setId+".js"))(
  {register: value => {config=value; registrations++;}}, "https://candidate.invalid", sharedUrl
);
assert.equal(registrations,1);
assert.equal(config.id,pkg.setId);
assert.ok(config.schemaPackageUrl.endsWith("/api/v1/sets/"+pkg.setId+"/package"));
const adapter = adapterAPI.createAdapter({setConfig:config,packageData:pkg});
assert.equal(adapter.getDisplayAuthority(),"schema-v1");
const source = read("js/app.js");
const start=source.indexOf("function getVariantsForCard(");
const end=source.indexOf("function getCardCollectorNumber(",start);
assert.ok(start>=0 && end>start,"Cannot locate actual scanner variant selector");
const getVariants=new Function("ACTIVE_SET","getActiveSetSchemaAdapter",
    source.slice(start,end)+"\nreturn getVariantsForCard;")(config,()=>adapter);
assert.equal(adapter.cards.length,pkg.cards.length);
let pairs=0, rejected=0;
for (const [i,card] of adapter.cards.entries()) {
  const expected=pkg.cards[i];
  assert.equal(card.cardId,expected.cardId);
  const options=getVariants(card);
  assert.deepEqual(options.map(v=>v.variantId),expected.variants,card.cardId+" displayed options");
  for (const {variantId} of pkg.variants) {
    const args={activeSet:config,card,variant:variantId,schemaAdapter:adapter};
    if (!expected.variants.includes(variantId)) {
      assert.throws(()=>requests.createWriteTarget(args),card.cardId+"/"+variantId+" excluded");
      rejected++;
      continue;
    }
    const target=requests.createWriteTarget(args);
    assert.equal(target.mode,"canonical");
    for (const quantityDelta of [1,-1]) {
      const parameters=requests.buildRequestParameters({writeTarget:target,quantityDelta,
        transactionId:"onboarding_validation_0001",callbackName:"sheetWrite_test_123",cacheBust:1});
      assert.equal(parameters.setId,pkg.setId);
      assert.equal(parameters.cardId,card.cardId);
      assert.equal(parameters.variantId,variantId);
      assert.equal(parameters.quantityDelta,String(quantityDelta));
      assert.equal(parameters.api,"changeQuantity");
    }
    pairs++;
  }
}
assert.equal(pairs+rejected,pkg.cards.length*pkg.variants.length);
console.log("PASS: "+pkg.cards.length+" cards, "+pairs+" Add/Undo request pairs, "+rejected+" excluded requests rejected; no network writes");
