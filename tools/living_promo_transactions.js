/* MEP candidate transaction contract. Pure logic; no network or live sheet writes.
 * Ledger is append-only; quantity is derived from committed events, not a second write.
 * Call only under an exclusive server-side lock with a freshly read registry and ledger.
 */
(function(root){
  "use strict";
  const SET="mega-evolution-promos";
  const fail=message=>{throw new Error(message);};
  function validateId(id){if(typeof id!=="string"||!/^[A-Za-z0-9_-]{16,128}$/.test(id))fail("Invalid transaction ID");}
  function indexRegistry(rows){
    const ids=new Map(),seen=new Set();
    for(const r of rows){
      if(!r||typeof r.cardId!=="string"||!/^mep-(?!000)[0-9]{3}$/.test(r.cardId)||typeof r.printingId!=="string"||!r.printingId.startsWith(r.cardId+":")||!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(r.printingId.slice(r.cardId.length+1)))fail("Invalid registry identity");
      if(!Number.isSafeInteger(r.row)||r.row<13||seen.has(r.row)||ids.has(r.printingId))fail("Duplicate or invalid registry row");
      if(r.status!=="ACTIVE")fail("Unapproved printing");
      seen.add(r.row);ids.set(r.printingId,r);
    }
    return ids;
  }
  function planTransaction(registry,ledger,request){
    const ids=indexRegistry(registry);
    if(!request||request.setId!==SET||!["add","undo"].includes(request.action))fail("Wrong set or action");
    validateId(request.transactionId);
    const byTx=new Map(),undone=new Set(),quantities=new Map();
    for(const e of ledger){
      validateId(e.transactionId);
      if(byTx.has(e.transactionId)||e.setId!==SET||!["add","undo"].includes(e.action))fail("Corrupt ledger");
      const target=ids.get(e.printingId);
      if(!target||target.cardId!==e.cardId||target.row!==e.row)fail("Registry/ledger mismatch");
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
    if(!target||target.cardId!==request.cardId||target.row!==request.expectedRow)fail("Stale or invalid printing row");
    if(original&&original.printingId!==request.printingId)fail("Undo target mismatch");
    const delta=request.action==="add"?request.quantity:-original.delta;
    if(request.action==="add"&&(!Number.isSafeInteger(delta)||delta<1||delta>999))fail("Invalid add quantity");
    if(request.action==="undo"&&request.quantity!=null)fail("Undo quantity must be derived from original add");
    const event={setId:SET,transactionId:request.transactionId,action:request.action,cardId:target.cardId,printingId:target.printingId,row:target.row,delta,undoOf:original?original.transactionId:null};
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
  const api=Object.freeze({planTransaction});
  if(typeof module!=="undefined"&&module.exports)module.exports=api;
  else root.LivingPromoTransactions=api;
})(typeof globalThis!=="undefined"?globalThis:this);
