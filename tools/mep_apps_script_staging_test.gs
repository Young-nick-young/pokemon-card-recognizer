/* MEP column-based candidate transaction contract. Pure logic; no network or live sheet writes.
 * Ledger is append-only; quantity is derived from committed events, not a second write.
 * Call only under an exclusive server-side lock with a freshly read registry and ledger.
 */
(function(root){
  "use strict";
  const SET="mega-evolution-promos";
  const fail=message=>{throw new Error(message);};
  const VARIANTS=Object.freeze({"normal":"Normal","reverse-holo":"Reverse Holo","holo":"Holo","cosmos-holo":"Cosmos Holo","prerelease-holo":"Prerelease Holo","staff-holo":"Staff Holo","pokemon-center-holo":"Pokémon Center Holo","pitch-black-stamp":"Pitch Black Stamp","30th-celebration-holo":"30th Celebration Holo","30th-celebration-cosmos":"30th Celebration Cosmos","30th-celebration-pokemon-center":"30th Celebration Pokémon Center","world-championships-normal":"World Championships Normal","world-championships-staff":"World Championships Staff","winner-normal":"Winner Normal","ace-trainer-normal":"Ace Trainer Normal","asia-championship":"Asia Championship (Review)","worlds-top-32":"Worlds Top 32","worlds-top-16":"Worlds Top 16","worlds-quarter-finalist":"Worlds Quarter-Finalist","worlds-semi-finalist":"Worlds Semi-Finalist","worlds-finalist":"Worlds Finalist","worlds-champion":"Worlds Champion","game-on":"Game On"});
  const COLUMNS=Object.freeze({"normal":6,"reverse-holo":7,"holo":8,"cosmos-holo":9,"prerelease-holo":10,"staff-holo":11,"pokemon-center-holo":12,"pitch-black-stamp":13,"30th-celebration-holo":14,"30th-celebration-cosmos":15,"30th-celebration-pokemon-center":16,"world-championships-normal":17,"world-championships-staff":18,"winner-normal":19,"ace-trainer-normal":20,"asia-championship":21,"worlds-top-32":56,"worlds-top-16":57,"worlds-quarter-finalist":58,"worlds-semi-finalist":59,"worlds-finalist":60,"worlds-champion":61,"game-on":62});
  const TAB=0;
  const BOOK="MEP_ISOLATED_TEST";
  function resolveObservedTarget(target,snapshot){
    if(!snapshot||snapshot.workbookId!==BOOK||snapshot.sheetId!==TAB||snapshot.headerRow!==12||!Array.isArray(snapshot.headers)||!snapshot.cardIds||!snapshot.cardNumbers)fail("Wrong workbook or sheet snapshot");
    const h=snapshot.headers, label=VARIANTS[target.variantId];
    if(!label||h[0]!=="Image"||h[1]!=="Card #"||h[2]!=="Card Name")fail("Wrong sheet schema");
    const idIndex=h.indexOf("Card ID"), total=h.indexOf("Total");
    if(idIndex!==40||h.lastIndexOf("Card ID")!==idIndex||total!==21||h.lastIndexOf("Total")!==total||target.column!==COLUMNS[target.variantId]||h[target.column-1]!==label||h.indexOf(label)!==h.lastIndexOf(label))fail("Variant column mismatch");
    if(snapshot.cardIds[target.row]!==target.cardId.toUpperCase()||String(snapshot.cardNumbers[target.row]).padStart(3,"0")!==target.cardId.slice(-3))fail("Wrong observed card identity");
    if(!snapshot.approvedCells||snapshot.approvedCells[target.row+":"+target.column]!==target.printingId)fail("Observed cell is not approved for this printing");
  }
  function validateId(id){if(typeof id!=="string"||!/^[A-Za-z0-9_-]{16,128}$/.test(id))fail("Invalid transaction ID");}
  function indexRegistry(rows){
    const ids=new Map(),seen=new Set();
    for(const r of rows){
      if(!r||typeof r.cardId!=="string"||!/^mep-(?!000)[0-9]{3}$/.test(r.cardId)||typeof r.printingId!=="string"||!r.printingId.startsWith(r.cardId+":")||!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(r.printingId.slice(r.cardId.length+1)))fail("Invalid registry identity");
      if(!Number.isSafeInteger(r.row)||r.row<13||seen.has(r.row+":"+r.column)||ids.has(r.printingId))fail("Duplicate or invalid registry row");
      if(r.status!=="ACTIVE"||!Object.hasOwn(VARIANTS,r.variantId)||r.variantId==="asia-championship"||r.printingId!==r.cardId+":"+r.variantId||!Number.isSafeInteger(r.column)||r.column!==COLUMNS[r.variantId]||r.reviewed!==true||r.size!=="standard"||r.releaseStatus!=="released")fail("Unapproved printing");
      seen.add(r.row+":"+r.column);ids.set(r.printingId,r);
    }
    return ids;
  }
  function planTransaction(registry,ledger,request,snapshot){
    const ids=indexRegistry(registry);
    if(!request||request.setId!==SET||!["add","undo"].includes(request.action))fail("Wrong set or action");
    validateId(request.transactionId);
    const byTx=new Map(),undone=new Set(),quantities=new Map();
    for(const e of ledger){
      validateId(e.transactionId);
      if(byTx.has(e.transactionId)||e.setId!==SET||!["add","undo"].includes(e.action))fail("Corrupt ledger");
      const target=ids.get(e.printingId);
      if(!target||target.cardId!==e.cardId||target.row!==e.row||target.column!==e.column||target.variantId!==e.variantId)fail("Registry/ledger mismatch");
      if(!Number.isSafeInteger(e.delta)||e.delta===0||Math.abs(e.delta)>999)fail("Corrupt quantity");
      if(e.action==="add"){
        if(e.delta<1||e.undoOf!==null)fail("Invalid add event");
      }else{
        const original=byTx.get(e.undoOf);
        if(!original||original.action!=="add"||undone.has(e.undoOf)||original.printingId!==e.printingId||e.delta!==-original.delta)fail("Invalid undo event");
        undone.add(e.undoOf);
      }
      const qty=(quantities.get(e.printingId)||0)+e.delta;
      if(!Number.isSafeInteger(qty)||qty<0)fail("Invalid ledger balance");
      quantities.set(e.printingId,qty);byTx.set(e.transactionId,e);
    }
    const original=request.action==="undo"?byTx.get(request.undoOf):null;
    if(request.action==="undo"){
      validateId(request.undoOf);
      if(!original||original.action!=="add")fail("Unknown original add");
    }else if(request.undoOf!=null)fail("Unexpected undo reference");
    const target=ids.get(request.printingId);
    if(!target||target.cardId!==request.cardId||target.row!==request.expectedRow||target.column!==request.expectedColumn||target.variantId!==request.variantId)fail("Stale or invalid printing row");
    resolveObservedTarget(target,snapshot);
    if(original&&original.printingId!==request.printingId)fail("Undo target mismatch");
    const delta=request.action==="add"?request.quantity:-original.delta;
    if(request.action==="add"&&(!Number.isSafeInteger(delta)||delta<1||delta>999))fail("Invalid add quantity");
    if(request.action==="undo"&&request.quantity!=null)fail("Undo quantity must be derived from original add");
    const event={setId:SET,transactionId:request.transactionId,action:request.action,cardId:target.cardId,printingId:target.printingId,row:target.row,column:target.column,variantId:target.variantId,delta,undoOf:original?original.transactionId:null};
    const existing=byTx.get(event.transactionId);
    if(existing){
      if(Object.keys(event).some(k=>event[k]!==existing[k]))fail("Transaction ID reused with different payload");
      return {status:"DUPLICATE",append:null,event:existing,quantity:quantities.get(target.printingId)||0};
    }
    if(original&&undone.has(original.transactionId))fail("Already undone");
    const quantity=(quantities.get(target.printingId)||0)+delta;
    if(!Number.isSafeInteger(quantity)||quantity<0)fail("Invalid resulting quantity");
    return {status:"PLAN_ONLY",append:event,event,quantity};
  }
  const api=Object.freeze({planTransaction,VARIANTS,COLUMNS});
  if(typeof module!=="undefined"&&module.exports)module.exports=api;
  else root.LivingPromoColumnTransactions=api;
})(typeof globalThis!=="undefined"?globalThis:this);


/**
 * Standalone Apps Script proof of concept, NOT a web app.
 * Run runMEPStagingTest once from a NEW standalone script.
 * Creates a fresh throwaway workbook; never opens the user's inventory.
 * Four corroborated ETB printings only; no production activation.
 */
function runMEPStagingTest() {
  const lock = LockService.getScriptLock();
  lock.waitLock(30000);
  try {
    const book = SpreadsheetApp.create("MEP isolated integration test");
    const sheet = book.getSheets()[0];
    sheet.setName("MEP TEST ONLY");
    if (sheet.getMaxColumns() < 69) sheet.insertColumnsAfter(sheet.getMaxColumns(),69-sheet.getMaxColumns());
    const ledger = book.insertSheet("Transaction log");
    const keys=["setId","transactionId","action","cardId","printingId","row","column","variantId","delta","undoOf"];
    ledger.getRange(1,1,1,keys.length).setValues([keys]);
    const api=globalThis.LivingPromoColumnTransactions;
    const headers=Array(69).fill("");
    ["Image","Card #","Card Name","Rarity","Card Type"].forEach((v,i)=>headers[i]=v);
    for(const [k,n] of Object.entries(api.COLUMNS)) headers[n-1]=api.VARIANTS[k];
    headers[21]="Total";headers[40]="Card ID";
    sheet.getRange(12,1,1,69).setValues([headers]);
    const registry=[];
    for(const [n,name] of [[9,"Alakazam"],[10,"Riolu"]]){
      const row=n+12,cardId="mep-"+String(n).padStart(3,"0");
      sheet.getRange(row,2,1,2).setValues([[n,name]]);
      sheet.getRange(row,41).setValue(cardId.toUpperCase());
      for(const variantId of ["holo","pokemon-center-holo"]){
        const column=api.COLUMNS[variantId],printingId=cardId+":"+variantId;
        registry.push({cardId,printingId,variantId,row,column,status:"ACTIVE",reviewed:true,size:"standard",releaseStatus:"released"});
        sheet.getRange(row,column).setNote(printingId).setFormula('=SUMIF(\'Transaction log\'!E2:E,"'+printingId+'",\'Transaction log\'!I2:I)');
      }
      sheet.getRange(row,22).setFormula("=SUM(F"+row+":U"+row+")");
    }
    function snapshot(){
      // Only the freshly created, local test book is accessible; no arbitrary ID input.
      const approvedCells={},cardIds={},cardNumbers={};
      for(const p of registry){
        cardIds[p.row]=sheet.getRange(p.row,41).getValue();
        cardNumbers[p.row]=sheet.getRange(p.row,2).getValue();
        approvedCells[p.row+":"+p.column]=sheet.getRange(p.row,p.column).getNote();
      }
      return {workbookId:"MEP_ISOLATED_TEST",sheetId:0,headerRow:12,headers:sheet.getRange(12,1,1,69).getValues()[0],approvedCells,cardIds,cardNumbers};
    }
    function submit(request){
      const last=ledger.getLastRow();
      const entries=last===1?[]:ledger.getRange(2,1,last-1,keys.length).getValues().map(row=>Object.fromEntries(keys.map((k,i)=>[k,k==="undoOf"&&row[i]===""?null:row[i]])));
      const plan=api.planTransaction(registry,entries,request,snapshot());
      if(plan.append) ledger.appendRow(keys.map(k=>plan.append[k]===null?"":plan.append[k]));
      SpreadsheetApp.flush();
      return plan;
    }
    function check(condition,message){if(!condition)throw Error(message);}
    const req=(p,tx,q)=>({setId:"mega-evolution-promos",action:"add",transactionId:tx,cardId:p.cardId,printingId:p.printingId,variantId:p.variantId,expectedRow:p.row,expectedColumn:p.column,quantity:q});
    const a=req(registry[0],"mep_test_add_000001",2),b=req(registry[1],"mep_test_add_000002",1);
    check(submit(a).quantity===2,"Add failed");
    check(submit(a).status==="DUPLICATE","Retry failed");
    check(submit(b).quantity===1,"Second printing failed");
    check(sheet.getRange(21,8).getValue()===2&&sheet.getRange(21,12).getValue()===1,"Wrong variant balance");
    const u={...a,action:"undo",transactionId:"mep_test_undo_00001",quantity:undefined,undoOf:a.transactionId};
    check(submit(u).quantity===0,"Undo failed");
    check(submit(u).status==="DUPLICATE","Undo retry failed");
    let blocked=false;
    try{submit({...b,transactionId:"mep_test_wrong_0001",expectedColumn:8});}catch(e){blocked=true;}
    check(blocked,"Wrong column not rejected");
    check(sheet.getRange(21,8).getValue()===0&&sheet.getRange(21,12).getValue()===1&&sheet.getRange(21,22).getValue()===1,"Final balances wrong");
    check(ledger.getLastRow()===4,"Duplicate ledger event");
    const result={status:"PASS",testWorkbook:book.getUrl(),ledgerEvents:3,normalHolo:0,pokemonCenterHolo:1,productionWrites:0};
    console.log(JSON.stringify(result));return result;
  } finally {lock.releaseLock();}
}
