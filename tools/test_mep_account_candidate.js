const test=require("node:test"),assert=require("node:assert/strict"),vm=require("node:vm"),fs=require("node:fs"),path=require("node:path");
const source=fs.readFileSync(path.join(__dirname,"MEPInventory_account_candidate.gs"),"utf8");
function fixture(){
 const props={MEP_RELEASE_ENABLED:"NO",MEP_OWNER_EMAIL:"owner@example.invalid",MEP_DEVICE_KEY:"old"},calls=[];
 let active="owner@example.invalid";
 const context=vm.createContext({PropertiesService:{getScriptProperties:()=>({getProperty:k=>props[k]||null,setProperty:(k,v)=>props[k]=v,deleteProperty:k=>delete props[k]})},Session:{getActiveUser:()=>({getEmail:()=>active}),getEffectiveUser:()=>({getEmail:()=>"owner@example.invalid"})},LockService:{getScriptLock:()=>({waitLock(){},releaseLock(){}})},console:{log(){}}});
 vm.runInContext(source,context);context.mepCommitTransaction_=r=>{calls.push(r);return {success:true};};context.testMEPReleaseReadiness=()=>({status:"PASS"});
 const req={setId:"mega-evolution-promos",callback:"sheetWrite_123_456",transactionId:"test_mep_12345678",cardId:"mep-009",variantId:"holo",quantityDelta:"2"};
 return {props,calls,ctx:context,req,setActive:x=>active=x};
}
test("Google account gate, no key or signature required",()=>{const f=fixture(),send=p=>f.ctx.routeMEPInventoryRequest_("changeQuantity",p);assert.throws(()=>send(f.req),/not enabled/);f.props.MEP_RELEASE_ENABLED="YES";f.setActive("");assert.throws(()=>send(f.req),/Sign in/);f.setActive("other@example.invalid");assert.throws(()=>send(f.req),/Sign in/);assert.equal(f.calls.length,0);f.setActive("owner@example.invalid");assert.equal(send(f.req).success,true);assert.equal(f.calls[0].expectedColumn,8);assert.equal(send({...f.req,quantityDelta:"-2",undoOf:f.req.transactionId,transactionId:"test_undo_12345678"}).success,true);assert.equal(f.calls[1].undoOf,f.req.transactionId);assert.throws(()=>send({...f.req,cardId:"mep-092",variantId:"worlds-champion"}),/Unverified/);});
test("configuration retires exposed key and does not activate",()=>{const f=fixture();f.props.MEP_RELEASE_ENABLED="YES";assert.equal(f.ctx.configureMEPAccountAccess().status,"PASS");assert.equal(f.props.MEP_DEVICE_KEY,undefined);assert.equal(f.props.MEP_RELEASE_ENABLED,"NO");assert.equal(f.props.MEP_OWNER_EMAIL,"owner@example.invalid");});
