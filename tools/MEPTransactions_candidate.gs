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
  const TAB=2129390169;
  const BOOK="1EsYzX-JqWqzksqaOBrvn6xu6RnIzWhqNJhcW2UQAKsE";
  function resolveObservedTarget(target,snapshot){
    if(!snapshot||snapshot.workbookId!==BOOK||snapshot.sheetId!==TAB||snapshot.headerRow!==12||!Array.isArray(snapshot.headers)||!snapshot.cardIds||!snapshot.cardNumbers)fail("Wrong workbook or sheet snapshot");
    const h=snapshot.headers, label=VARIANTS[target.variantId];
    if(!label||h[0]!=="Image"||h[1]!=="Card #"||h[2]!=="Card Name")fail("Wrong sheet schema");
    const total=h.indexOf("Total");
    // The hidden review evidence deliberately has its own Card ID header at column 53.
    if(h[40]!=="Card ID"||h.some((v,i)=>v==="Card ID"&&i!==40&&i!==52)||(h[52]==="Card ID"&&(h[53]!=="Printing ID"||h[54]!=="Status"))||total!==21||h.lastIndexOf("Total")!==total||target.column!==COLUMNS[target.variantId]||h[target.column-1]!==label||h.indexOf(label)!==h.lastIndexOf(label))fail("Variant column mismatch");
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


/* Owner-side candidate. Not connected to doGet/doPost.
 * Explicit activation requires a reviewed registry, a dedicated ledger tab and
 * formula-backed quantity cells. This file does not create or initialize them.
 */
const MEP_WRITE_KEYS = Object.freeze(["setId","transactionId","action","cardId","printingId","row","column","variantId","delta","undoOf"]);
const MEP_PILOT_REGISTRY = Object.freeze([9,10].flatMap(n=>["holo","pokemon-center-holo"].map(variantId=>{
  const cardId="mep-"+String(n).padStart(3,"0");
  return Object.freeze({cardId,printingId:cardId+":"+variantId,variantId,row:n+12,column:variantId==="holo"?8:12,status:"ACTIVE",reviewed:true,size:"standard",releaseStatus:"released"});
})));
function mepLedgerFormula_(printingId) {
  return '=SUMIF(\'MEP Transaction Ledger\'!E2:E,"'+printingId+'",\'MEP Transaction Ledger\'!I2:I)';
}
function mepReadLedger_(ledger) {
  const last=ledger.getLastRow();
  if(last<1||last>20001) throw Error("MEP ledger size outside reviewed limits");
  const headers=ledger.getRange(1,1,1,MEP_WRITE_KEYS.length).getValues()[0];
  if(headers.some((x,i)=>x!==MEP_WRITE_KEYS[i])) throw Error("MEP ledger headers changed");
  return last===1?[]:ledger.getRange(2,1,last-1,MEP_WRITE_KEYS.length).getValues().map(row=>Object.fromEntries(MEP_WRITE_KEYS.map((k,i)=>[k,k==="undoOf"&&row[i]===""?null:row[i]])));
}
function mepOwnerTransaction_(request) {
  // This gate is deliberately OFF unless explicitly enabled by the owner later.
  // No public web route may invoke this function.
  const props=PropertiesService.getScriptProperties();
  if(props.getProperty("MEP_OWNER_PILOT_ENABLED")!=="YES") throw Error("MEP writes disabled");
  const owner=props.getProperty("MEP_OWNER_EMAIL"), active=Session.getActiveUser().getEmail();
  if(!owner||!active||owner.toLowerCase()!==active.toLowerCase()) throw Error("MEP owner authorization required");
  const ledgerId=props.getProperty("MEP_LEDGER_SHEET_ID");
  if(!ledgerId||!/^\d+$/.test(ledgerId)) throw Error("MEP ledger not configured");
  const lock=LockService.getScriptLock();
  lock.waitLock(30000);
  try {
    const book=SpreadsheetApp.openById(MEP_BOOK_ID);
    if(book.getId()!==MEP_BOOK_ID) throw Error("Wrong MEP workbook");
    const sheet=book.getSheetByName(MEP_SHEET_NAME);
    const ledger=book.getSheetByName("MEP Transaction Ledger");
    if(!sheet||sheet.getSheetId()!==MEP_SHEET_ID||!ledger||String(ledger.getSheetId())!==ledgerId||ledger.getSheetId()===sheet.getSheetId()) throw Error("MEP sheet or ledger identity mismatch");
    if(sheet.getMaxColumns()!==69||sheet.getFrozenRows()!==12) throw Error("MEP structure changed");
    const grid=sheet.getRange(12,1,119,69).getDisplayValues();
    const preview=mepProjectInventory_(grid[0],grid.slice(1));
    const registry=MEP_PILOT_REGISTRY;
    const cardIds={},cardNumbers={},approvedCells={};
    const activeCells=new Set(registry.map(p=>p.row+":"+p.column));
    for(const c of preview.cards) {
      cardIds[c.row]=c.legacyCardId;cardNumbers[c.row]=c.number;
      for(const col of Object.values(MEP_COLUMNS)) {
        if(!activeCells.has(c.row+":"+col)&&grid[c.row-12][col-1]!=="") throw Error("Unapproved quantity cell is populated");
      }
    }
    const entries=mepReadLedger_(ledger),balances=new Map();
    for(const e of entries) balances.set(e.printingId,(balances.get(e.printingId)||0)+e.delta);
    for(const p of registry) {
      const cell=sheet.getRange(p.row,p.column);
      if(cell.getFormula()!==mepLedgerFormula_(p.printingId)||cell.getNote()!=="APPROVED:"+p.printingId) throw Error("MEP printing cell not provisioned");
      if(cell.getValue()!==(balances.get(p.printingId)||0)) throw Error("MEP ledger projection mismatch");
      approvedCells[p.row+":"+p.column]=p.printingId;
    }
    const snapshot={workbookId:book.getId(),sheetId:sheet.getSheetId(),headerRow:12,headers:grid[0],cardIds,cardNumbers,approvedCells};
    const plan=globalThis.LivingPromoColumnTransactions.planTransaction(registry,entries,request,snapshot);
    if(plan.append) {
      // One durable write: the log is the source of truth; visible cells are formulas.
      ledger.appendRow(MEP_WRITE_KEYS.map(k=>plan.append[k]===null?"":plan.append[k]));
      SpreadsheetApp.flush();
    }
    const observed=sheet.getRange(plan.event.row,plan.event.column).getValue();
    if(observed!==plan.quantity) throw Error("MEP ledger may be committed; retry SAME transaction ID after checking projection");
    return {success:true,status:plan.status==="DUPLICATE"?"DUPLICATE":"COMMITTED",transactionId:plan.event.transactionId,cardId:plan.event.cardId,printingId:plan.event.printingId,quantity:plan.quantity};
  } finally {lock.releaseLock();}
}
