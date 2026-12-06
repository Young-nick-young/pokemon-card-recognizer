/**
 * MEP read-only integration candidate. No inventory mutation, no new web app.
 * Run testMEPInventoryRead from Apps Script editor.
 */
const MEP_BOOK_ID = "1EsYzX-JqWqzksqaOBrvn6xu6RnIzWhqNJhcW2UQAKsE";
const MEP_SHEET_ID = 2129390169;
const MEP_SHEET_NAME = "Mega Evolution Promo Cards";
const MEP_VARIANTS = Object.freeze({"normal":"Normal","reverse-holo":"Reverse Holo","holo":"Holo","cosmos-holo":"Cosmos Holo","prerelease-holo":"Prerelease Holo","staff-holo":"Staff Holo","pokemon-center-holo":"Pokémon Center Holo","pitch-black-stamp":"Pitch Black Stamp","30th-celebration-holo":"30th Celebration Holo","30th-celebration-cosmos":"30th Celebration Cosmos","30th-celebration-pokemon-center":"30th Celebration Pokémon Center","world-championships-normal":"World Championships Normal","world-championships-staff":"World Championships Staff","winner-normal":"Winner Normal","ace-trainer-normal":"Ace Trainer Normal","asia-championship":"Asia Championship (Review)","worlds-top-32":"Worlds Top 32","worlds-top-16":"Worlds Top 16","worlds-quarter-finalist":"Worlds Quarter-Finalist","worlds-semi-finalist":"Worlds Semi-Finalist","worlds-finalist":"Worlds Finalist","worlds-champion":"Worlds Champion","game-on":"Game On"});
const MEP_COLUMNS = Object.freeze({"normal":6,"reverse-holo":7,"holo":8,"cosmos-holo":9,"prerelease-holo":10,"staff-holo":11,"pokemon-center-holo":12,"pitch-black-stamp":13,"30th-celebration-holo":14,"30th-celebration-cosmos":15,"30th-celebration-pokemon-center":16,"world-championships-normal":17,"world-championships-staff":18,"winner-normal":19,"ace-trainer-normal":20,"asia-championship":21,"worlds-top-32":56,"worlds-top-16":57,"worlds-quarter-finalist":58,"worlds-semi-finalist":59,"worlds-finalist":60,"worlds-champion":61,"game-on":62});
function mepProjectInventory_(headers, rows) {
  if (!Array.isArray(headers) || headers.length !== 69 ||
      headers[0] !== "Image" || headers[1] !== "Card #" ||
      headers[2] !== "Card Name" || headers[21] !== "Total" ||
      headers[38] !== "Collection Value (BHD)" || headers[40] !== "Card ID" ||
      headers[52] !== "Card ID" || headers[53] !== "Printing ID" ||
      headers[54] !== "Status") {
    throw new Error("MEP header layout changed");
  }
  for (const [id, col] of Object.entries(MEP_COLUMNS)) {
    const priceCol = col <= 21 ? col + 17 : col + 7;
    if (headers[col - 1] !== MEP_VARIANTS[id] ||
        headers[priceCol - 1] !== MEP_VARIANTS[id] + " Price (BHD)") {
      throw new Error("MEP variant layout changed: " + id);
    }
  }
  if (!Array.isArray(rows) || rows.length !== 118) throw new Error("Unexpected MEP row count");
  const cards = [], seen = new Set();
  let nonblankQuantityCells = 0;
  for (let i = 0; i < rows.length; i++) {
    const values = rows[i], row = i + 13;
    const expected = i < 117 ? i + 1 : 131;
    const number = Number(values[1]);
    const suffix = String(expected).padStart(3, "0");
    const name = String(values[2] || "").trim();
    if (number !== expected || !name || values[40] !== "MEP-" + suffix ||
        seen.has(number)) throw new Error("MEP identity mismatch at row " + row);
    seen.add(number);
    for (const col of Object.values(MEP_COLUMNS)) {
      if (values[col-1] !== "" && values[col-1] != null) nonblankQuantityCells++;
    }
    cards.push({number, name, row, cardId:"mep-" + suffix,
      legacyCardId:"MEP-" + suffix, status:"REVIEW_ONLY"});
  }
  return {success:true, setId:"mega-evolution-promos", status:"REVIEW_ONLY",
    cardCount:cards.length, variantCategoryCount:Object.keys(MEP_COLUMNS).length,
    nonblankQuantityCells, inventoryWritesEnabled:false, cards};
}
function getMEPInventoryPreview_() {
  const book = SpreadsheetApp.openById(MEP_BOOK_ID);
  if (book.getId() !== MEP_BOOK_ID) throw new Error("Wrong MEP workbook");
  const sheet = book.getSheetByName(MEP_SHEET_NAME);
  if (!sheet || sheet.getSheetId() !== MEP_SHEET_ID) throw new Error("Wrong MEP tab");
  if (sheet.getMaxColumns() !== 69 || sheet.getFrozenRows() !== 12) throw new Error("MEP sheet structure changed");
  const values = sheet.getRange(12, 1, 119, 69).getDisplayValues();
  return mepProjectInventory_(values[0], values.slice(1));
}
function routeMEPInventoryRequest_(api, params) {
  if (!params || params.setId !== "mega-evolution-promos") return {success:false,error:"Invalid MEP set"};
  if (api === "mepPreview") return getMEPInventoryPreview_();
  if (api === "changeQuantity") return mepAccountChange_(params);
  return {success:false,error:"Unknown MEP request."};
}
function testMEPInventoryRead() {
  const preview = getMEPInventoryPreview_();
  if (preview.cardCount !== 118 || preview.cards[117].number !== 131 ||
      preview.cards[117].row !== 130 || preview.nonblankQuantityCells !== 0)
    throw new Error("Unexpected MEP staging state");
  const result = {status:"PASS",cardCount:preview.cardCount,
    variantCategories:preview.variantCategoryCount,
    first:preview.cards[0].cardId,last:preview.cards[117].cardId,
    lastRow:preview.cards[117].row,
    nonblankQuantityCells:preview.nonblankQuantityCells,productionWrites:0};
  console.log(JSON.stringify(result));
  return result;
}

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
const MEP_RELEASE_REGISTRY = Object.freeze([{"cardId":"mep-001","printingId":"mep-001:prerelease-holo","variantId":"prerelease-holo","row":13},{"cardId":"mep-001","printingId":"mep-001:staff-holo","variantId":"staff-holo","row":13},{"cardId":"mep-002","printingId":"mep-002:prerelease-holo","variantId":"prerelease-holo","row":14},{"cardId":"mep-002","printingId":"mep-002:staff-holo","variantId":"staff-holo","row":14},{"cardId":"mep-003","printingId":"mep-003:prerelease-holo","variantId":"prerelease-holo","row":15},{"cardId":"mep-003","printingId":"mep-003:staff-holo","variantId":"staff-holo","row":15},{"cardId":"mep-004","printingId":"mep-004:prerelease-holo","variantId":"prerelease-holo","row":16},{"cardId":"mep-004","printingId":"mep-004:staff-holo","variantId":"staff-holo","row":16},{"cardId":"mep-005","printingId":"mep-005:cosmos-holo","variantId":"cosmos-holo","row":17},{"cardId":"mep-006","printingId":"mep-006:cosmos-holo","variantId":"cosmos-holo","row":18},{"cardId":"mep-007","printingId":"mep-007:cosmos-holo","variantId":"cosmos-holo","row":19},{"cardId":"mep-008","printingId":"mep-008:cosmos-holo","variantId":"cosmos-holo","row":20},{"cardId":"mep-009","printingId":"mep-009:holo","variantId":"holo","row":21},{"cardId":"mep-009","printingId":"mep-009:pokemon-center-holo","variantId":"pokemon-center-holo","row":21},{"cardId":"mep-010","printingId":"mep-010:holo","variantId":"holo","row":22},{"cardId":"mep-010","printingId":"mep-010:pokemon-center-holo","variantId":"pokemon-center-holo","row":22},{"cardId":"mep-011","printingId":"mep-011:holo","variantId":"holo","row":23},{"cardId":"mep-012","printingId":"mep-012:holo","variantId":"holo","row":24},{"cardId":"mep-013","printingId":"mep-013:holo","variantId":"holo","row":25},{"cardId":"mep-014","printingId":"mep-014:prerelease-holo","variantId":"prerelease-holo","row":26},{"cardId":"mep-014","printingId":"mep-014:staff-holo","variantId":"staff-holo","row":26},{"cardId":"mep-015","printingId":"mep-015:prerelease-holo","variantId":"prerelease-holo","row":27},{"cardId":"mep-015","printingId":"mep-015:staff-holo","variantId":"staff-holo","row":27},{"cardId":"mep-016","printingId":"mep-016:prerelease-holo","variantId":"prerelease-holo","row":28},{"cardId":"mep-016","printingId":"mep-016:staff-holo","variantId":"staff-holo","row":28},{"cardId":"mep-017","printingId":"mep-017:prerelease-holo","variantId":"prerelease-holo","row":29},{"cardId":"mep-017","printingId":"mep-017:staff-holo","variantId":"staff-holo","row":29},{"cardId":"mep-018","printingId":"mep-018:cosmos-holo","variantId":"cosmos-holo","row":30},{"cardId":"mep-019","printingId":"mep-019:cosmos-holo","variantId":"cosmos-holo","row":31},{"cardId":"mep-020","printingId":"mep-020:cosmos-holo","variantId":"cosmos-holo","row":32},{"cardId":"mep-021","printingId":"mep-021:cosmos-holo","variantId":"cosmos-holo","row":33},{"cardId":"mep-022","printingId":"mep-022:pokemon-center-holo","variantId":"pokemon-center-holo","row":34},{"cardId":"mep-022","printingId":"mep-022:holo","variantId":"holo","row":34},{"cardId":"mep-023","printingId":"mep-023:holo","variantId":"holo","row":35},{"cardId":"mep-024","printingId":"mep-024:holo","variantId":"holo","row":36},{"cardId":"mep-025","printingId":"mep-025:holo","variantId":"holo","row":37},{"cardId":"mep-026","printingId":"mep-026:holo","variantId":"holo","row":38},{"cardId":"mep-027","printingId":"mep-027:holo","variantId":"holo","row":39},{"cardId":"mep-028","printingId":"mep-028:ace-trainer-normal","variantId":"ace-trainer-normal","row":40},{"cardId":"mep-029","printingId":"mep-029:holo","variantId":"holo","row":41},{"cardId":"mep-030","printingId":"mep-030:holo","variantId":"holo","row":42},{"cardId":"mep-031","printingId":"mep-031:holo","variantId":"holo","row":43},{"cardId":"mep-031","printingId":"mep-031:pokemon-center-holo","variantId":"pokemon-center-holo","row":43},{"cardId":"mep-032","printingId":"mep-032:holo","variantId":"holo","row":44},{"cardId":"mep-033","printingId":"mep-033:holo","variantId":"holo","row":45},{"cardId":"mep-034","printingId":"mep-034:holo","variantId":"holo","row":46},{"cardId":"mep-035","printingId":"mep-035:holo","variantId":"holo","row":47},{"cardId":"mep-036","printingId":"mep-036:holo","variantId":"holo","row":48},{"cardId":"mep-037","printingId":"mep-037:holo","variantId":"holo","row":49},{"cardId":"mep-038","printingId":"mep-038:holo","variantId":"holo","row":50},{"cardId":"mep-039","printingId":"mep-039:holo","variantId":"holo","row":51},{"cardId":"mep-040","printingId":"mep-040:holo","variantId":"holo","row":52},{"cardId":"mep-041","printingId":"mep-041:holo","variantId":"holo","row":53},{"cardId":"mep-042","printingId":"mep-042:holo","variantId":"holo","row":54},{"cardId":"mep-043","printingId":"mep-043:holo","variantId":"holo","row":55},{"cardId":"mep-044","printingId":"mep-044:holo","variantId":"holo","row":56},{"cardId":"mep-045","printingId":"mep-045:holo","variantId":"holo","row":57},{"cardId":"mep-046","printingId":"mep-046:holo","variantId":"holo","row":58},{"cardId":"mep-047","printingId":"mep-047:holo","variantId":"holo","row":59},{"cardId":"mep-048","printingId":"mep-048:holo","variantId":"holo","row":60},{"cardId":"mep-049","printingId":"mep-049:holo","variantId":"holo","row":61},{"cardId":"mep-050","printingId":"mep-050:holo","variantId":"holo","row":62},{"cardId":"mep-051","printingId":"mep-051:holo","variantId":"holo","row":63},{"cardId":"mep-052","printingId":"mep-052:holo","variantId":"holo","row":64},{"cardId":"mep-053","printingId":"mep-053:holo","variantId":"holo","row":65},{"cardId":"mep-054","printingId":"mep-054:holo","variantId":"holo","row":66},{"cardId":"mep-055","printingId":"mep-055:holo","variantId":"holo","row":67},{"cardId":"mep-056","printingId":"mep-056:holo","variantId":"holo","row":68},{"cardId":"mep-057","printingId":"mep-057:holo","variantId":"holo","row":69},{"cardId":"mep-058","printingId":"mep-058:holo","variantId":"holo","row":70},{"cardId":"mep-059","printingId":"mep-059:holo","variantId":"holo","row":71},{"cardId":"mep-060","printingId":"mep-060:holo","variantId":"holo","row":72},{"cardId":"mep-061","printingId":"mep-061:holo","variantId":"holo","row":73},{"cardId":"mep-062","printingId":"mep-062:holo","variantId":"holo","row":74},{"cardId":"mep-063","printingId":"mep-063:holo","variantId":"holo","row":75},{"cardId":"mep-064","printingId":"mep-064:prerelease-holo","variantId":"prerelease-holo","row":76},{"cardId":"mep-064","printingId":"mep-064:staff-holo","variantId":"staff-holo","row":76},{"cardId":"mep-065","printingId":"mep-065:prerelease-holo","variantId":"prerelease-holo","row":77},{"cardId":"mep-065","printingId":"mep-065:staff-holo","variantId":"staff-holo","row":77},{"cardId":"mep-066","printingId":"mep-066:prerelease-holo","variantId":"prerelease-holo","row":78},{"cardId":"mep-066","printingId":"mep-066:staff-holo","variantId":"staff-holo","row":78},{"cardId":"mep-067","printingId":"mep-067:prerelease-holo","variantId":"prerelease-holo","row":79},{"cardId":"mep-067","printingId":"mep-067:staff-holo","variantId":"staff-holo","row":79},{"cardId":"mep-068","printingId":"mep-068:cosmos-holo","variantId":"cosmos-holo","row":80},{"cardId":"mep-069","printingId":"mep-069:cosmos-holo","variantId":"cosmos-holo","row":81},{"cardId":"mep-070","printingId":"mep-070:holo","variantId":"holo","row":82},{"cardId":"mep-070","printingId":"mep-070:pokemon-center-holo","variantId":"pokemon-center-holo","row":82},{"cardId":"mep-071","printingId":"mep-071:holo","variantId":"holo","row":83},{"cardId":"mep-072","printingId":"mep-072:holo","variantId":"holo","row":84},{"cardId":"mep-073","printingId":"mep-073:holo","variantId":"holo","row":85},{"cardId":"mep-074","printingId":"mep-074:prerelease-holo","variantId":"prerelease-holo","row":86},{"cardId":"mep-074","printingId":"mep-074:staff-holo","variantId":"staff-holo","row":86},{"cardId":"mep-075","printingId":"mep-075:prerelease-holo","variantId":"prerelease-holo","row":87},{"cardId":"mep-075","printingId":"mep-075:staff-holo","variantId":"staff-holo","row":87},{"cardId":"mep-076","printingId":"mep-076:prerelease-holo","variantId":"prerelease-holo","row":88},{"cardId":"mep-076","printingId":"mep-076:staff-holo","variantId":"staff-holo","row":88},{"cardId":"mep-077","printingId":"mep-077:prerelease-holo","variantId":"prerelease-holo","row":89},{"cardId":"mep-077","printingId":"mep-077:staff-holo","variantId":"staff-holo","row":89},{"cardId":"mep-078","printingId":"mep-078:cosmos-holo","variantId":"cosmos-holo","row":90},{"cardId":"mep-079","printingId":"mep-079:cosmos-holo","variantId":"cosmos-holo","row":91},{"cardId":"mep-080","printingId":"mep-080:holo","variantId":"holo","row":92},{"cardId":"mep-080","printingId":"mep-080:pokemon-center-holo","variantId":"pokemon-center-holo","row":92},{"cardId":"mep-081","printingId":"mep-081:holo","variantId":"holo","row":93},{"cardId":"mep-082","printingId":"mep-082:prerelease-holo","variantId":"prerelease-holo","row":94},{"cardId":"mep-082","printingId":"mep-082:staff-holo","variantId":"staff-holo","row":94},{"cardId":"mep-083","printingId":"mep-083:prerelease-holo","variantId":"prerelease-holo","row":95},{"cardId":"mep-083","printingId":"mep-083:staff-holo","variantId":"staff-holo","row":95},{"cardId":"mep-084","printingId":"mep-084:prerelease-holo","variantId":"prerelease-holo","row":96},{"cardId":"mep-084","printingId":"mep-084:staff-holo","variantId":"staff-holo","row":96},{"cardId":"mep-085","printingId":"mep-085:prerelease-holo","variantId":"prerelease-holo","row":97},{"cardId":"mep-085","printingId":"mep-085:staff-holo","variantId":"staff-holo","row":97},{"cardId":"mep-086","printingId":"mep-086:cosmos-holo","variantId":"cosmos-holo","row":98},{"cardId":"mep-087","printingId":"mep-087:cosmos-holo","variantId":"cosmos-holo","row":99},{"cardId":"mep-088","printingId":"mep-088:holo","variantId":"holo","row":100},{"cardId":"mep-088","printingId":"mep-088:pokemon-center-holo","variantId":"pokemon-center-holo","row":100},{"cardId":"mep-089","printingId":"mep-089:holo","variantId":"holo","row":101},{"cardId":"mep-090","printingId":"mep-090:holo","variantId":"holo","row":102},{"cardId":"mep-091","printingId":"mep-091:holo","variantId":"holo","row":103},{"cardId":"mep-094","printingId":"mep-094:30th-celebration-cosmos","variantId":"30th-celebration-cosmos","row":106},{"cardId":"mep-095","printingId":"mep-095:30th-celebration-cosmos","variantId":"30th-celebration-cosmos","row":107},{"cardId":"mep-096","printingId":"mep-096:30th-celebration-cosmos","variantId":"30th-celebration-cosmos","row":108},{"cardId":"mep-097","printingId":"mep-097:30th-celebration-cosmos","variantId":"30th-celebration-cosmos","row":109},{"cardId":"mep-098","printingId":"mep-098:30th-celebration-cosmos","variantId":"30th-celebration-cosmos","row":110},{"cardId":"mep-099","printingId":"mep-099:30th-celebration-holo","variantId":"30th-celebration-holo","row":111},{"cardId":"mep-100","printingId":"mep-100:30th-celebration-holo","variantId":"30th-celebration-holo","row":112},{"cardId":"mep-101","printingId":"mep-101:30th-celebration-holo","variantId":"30th-celebration-holo","row":113},{"cardId":"mep-101","printingId":"mep-101:30th-celebration-pokemon-center","variantId":"30th-celebration-pokemon-center","row":113},{"cardId":"mep-102","printingId":"mep-102:30th-celebration-holo","variantId":"30th-celebration-holo","row":114},{"cardId":"mep-103","printingId":"mep-103:30th-celebration-holo","variantId":"30th-celebration-holo","row":115},{"cardId":"mep-104","printingId":"mep-104:30th-celebration-holo","variantId":"30th-celebration-holo","row":116},{"cardId":"mep-105","printingId":"mep-105:30th-celebration-holo","variantId":"30th-celebration-holo","row":117},{"cardId":"mep-106","printingId":"mep-106:30th-celebration-holo","variantId":"30th-celebration-holo","row":118},{"cardId":"mep-107","printingId":"mep-107:30th-celebration-holo","variantId":"30th-celebration-holo","row":119},{"cardId":"mep-108","printingId":"mep-108:30th-celebration-holo","variantId":"30th-celebration-holo","row":120},{"cardId":"mep-109","printingId":"mep-109:30th-celebration-holo","variantId":"30th-celebration-holo","row":121},{"cardId":"mep-110","printingId":"mep-110:30th-celebration-holo","variantId":"30th-celebration-holo","row":122},{"cardId":"mep-111","printingId":"mep-111:prerelease-holo","variantId":"prerelease-holo","row":123},{"cardId":"mep-111","printingId":"mep-111:staff-holo","variantId":"staff-holo","row":123},{"cardId":"mep-112","printingId":"mep-112:prerelease-holo","variantId":"prerelease-holo","row":124},{"cardId":"mep-112","printingId":"mep-112:staff-holo","variantId":"staff-holo","row":124},{"cardId":"mep-113","printingId":"mep-113:prerelease-holo","variantId":"prerelease-holo","row":125},{"cardId":"mep-113","printingId":"mep-113:staff-holo","variantId":"staff-holo","row":125},{"cardId":"mep-114","printingId":"mep-114:prerelease-holo","variantId":"prerelease-holo","row":126},{"cardId":"mep-114","printingId":"mep-114:staff-holo","variantId":"staff-holo","row":126},{"cardId":"mep-117","printingId":"mep-117:holo","variantId":"holo","row":129},{"cardId":"mep-117","printingId":"mep-117:pokemon-center-holo","variantId":"pokemon-center-holo","row":129},{"cardId":"mep-131","printingId":"mep-131:normal","variantId":"normal","row":130}].map(p=>Object.freeze({...p,column:MEP_COLUMNS[p.variantId],status:"ACTIVE",reviewed:true,size:"standard",releaseStatus:"released"})));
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
function mepCommitTransaction_(request) {
  // This gate is deliberately OFF unless explicitly enabled by the owner later.
  // Only the account-checked private helper invokes this function.
  const props=PropertiesService.getScriptProperties();
  if(props.getProperty("MEP_RELEASE_ENABLED")!=="YES") throw Error("MEP writes disabled");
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
    const registry=MEP_RELEASE_REGISTRY;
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
    const body=sheet.getRange(13,1,118,69), formulas=body.getFormulas(), notes=body.getNotes(), actual=body.getValues();
    for(const p of registry) {
      const i=p.row-13,j=p.column-1;
      if(formulas[i][j]!==mepLedgerFormula_(p.printingId)||notes[i][j]!=="APPROVED:"+p.printingId) throw Error("MEP printing cell not provisioned");
      if(actual[i][j]!==(balances.get(p.printingId)||0)) throw Error("MEP ledger projection mismatch");
      approvedCells[p.row+":"+p.column]=p.printingId;
    }
    if(request.action==="undo") {
      const original=entries.find(e=>e.transactionId===request.undoOf);
      if(!original||original.delta!==request.expectedUndoQuantity) throw Error("Undo amount mismatch");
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


/** Initialize only after approving the reviewed release subset. Run once in the original project editor.
 * Uses the existing Google account; no device key.
 * Adds one hidden ledger tab, initializes approved quantity cells to ledger-backed zero,
 * leaves every unresolved cell blank, and never deploys the web app.
 */
function initializeMEPRelease() {
  const lock=LockService.getScriptLock(); lock.waitLock(30000);
  const props=PropertiesService.getScriptProperties();
  try {
    if(props.getProperty("MEP_RELEASE_ENABLED")||props.getProperty("MEP_LEDGER_SHEET_ID")) throw Error("MEP already initialized or partially configured; stop.");
    const owner=mepEditorAccount_();
    const book=SpreadsheetApp.openById(MEP_BOOK_ID);
    if(book.getId()!==MEP_BOOK_ID||book.getSheetByName("MEP Transaction Ledger")) throw Error("Wrong workbook or existing ledger");
    const preview=getMEPInventoryPreview_();
    if(preview.nonblankQuantityCells!==0) throw Error("Existing quantities: stop without modifying inventory");
    const sheet=book.getSheetByName(MEP_SHEET_NAME);
    const formulas=sheet.getRange(13,1,118,69).getFormulas();
    for(const p of MEP_RELEASE_REGISTRY) if(formulas[p.row-13][p.column-1]!==""||sheet.getRange(p.row,p.column).getValue()!=="") throw Error("MEP quantity cell occupied; stop before provisioning");
    const ledger=book.insertSheet("MEP Transaction Ledger");
    ledger.getRange(1,1,1,MEP_WRITE_KEYS.length).setValues([MEP_WRITE_KEYS]);
    ledger.hideSheet();
    // Each physical quantity cell is a formula; no secondary quantity writes.
    // Preserve unrelated rows/columns and all existing hidden evidence.
    for(const p of MEP_RELEASE_REGISTRY){
      const cell=sheet.getRange(p.row,p.column);
      if(cell.getValue()!==""||cell.getFormula()!=="") throw Error("Quantity cell already occupied: "+p.printingId);
      cell.setFormula(mepLedgerFormula_(p.printingId)).setNote("APPROVED:"+p.printingId).setBackground("#ffffff");
    }
    SpreadsheetApp.flush();
    const verified=getMEPInventoryPreview_();
    if(verified.nonblankQuantityCells!==MEP_RELEASE_REGISTRY.length||ledger.getLastRow()!==1) throw Error("MEP initialization verification failed");
    props.setProperties({MEP_OWNER_EMAIL:owner,MEP_LEDGER_SHEET_ID:String(ledger.getSheetId()),MEP_RELEASE_ENABLED:"NO"});
    props.deleteProperty("MEP_DEVICE_KEY");
    console.log("MEP initialized: "+MEP_RELEASE_REGISTRY.length+" quantity cells; writes DISABLED. No deployment.");
  } finally {lock.releaseLock();}
}
function mepEditorAccount_() {
  const active=String(Session.getActiveUser().getEmail()||"").trim().toLowerCase();
  const effective=String(Session.getEffectiveUser().getEmail()||"").trim().toLowerCase();
  if(!active||active!==effective) throw Error("Run from the project owner's Google account.");
  return active;
}
function configureMEPAccountAccess() {
  const owner=mepEditorAccount_();
  const props=PropertiesService.getScriptProperties();
  const lock=LockService.getScriptLock(); lock.waitLock(30000);
  try {
    props.setProperty("MEP_RELEASE_ENABLED","NO");
    props.setProperty("MEP_OWNER_EMAIL",owner);
    props.deleteProperty("MEP_DEVICE_KEY");
    const result=testMEPReleaseReadiness();
    console.log("MEP Google account configured; old device key removed; writes remain disabled.");
    return result;
  } finally {lock.releaseLock();}
}
function mepRequireAccount_() {
  const owner=String(PropertiesService.getScriptProperties().getProperty("MEP_OWNER_EMAIL")||"").trim().toLowerCase();
  const active=String(Session.getActiveUser().getEmail()||"").trim().toLowerCase();
  if(!owner||!active||owner!==active) throw Error("Sign in with the Google account that owns the MEP inventory.");
}
function mepAccountChange_(params){
  // Validate callback before mutation: only the scanner's own callback shape.
  if(!/^sheetWrite_[0-9]+_[0-9]+$/.test(String(params.callback||""))) throw Error("Invalid MEP callback");
  const tx=String(params.transactionId||""),cardId=String(params.cardId||""),variantId=String(params.variantId||""),undoOf=String(params.undoOf||"");
  const rawDelta=String(params.quantityDelta||"");
  if(!/^[A-Za-z0-9_-]{16,128}$/.test(tx)||! /^-?[0-9]{1,3}$/.test(rawDelta)) throw Error("Invalid MEP transaction");
  const delta=Number(rawDelta);
  if(!delta||Math.abs(delta)>999|| (delta<0&&!/^[A-Za-z0-9_-]{16,128}$/.test(undoOf)) || (delta>0&&undoOf)) throw Error("Invalid MEP quantity or undo");
  const props=PropertiesService.getScriptProperties();
  if(props.getProperty("MEP_RELEASE_ENABLED")!=="YES") throw Error("MEP inventory writes are not enabled.");
  mepRequireAccount_();
  const p=MEP_RELEASE_REGISTRY.find(p=>p.cardId===cardId&&p.variantId===variantId);
  if(!p) throw Error("Unverified MEP printing");
  return mepCommitTransaction_({setId:"mega-evolution-promos",action:delta>0?"add":"undo",transactionId:tx,cardId,printingId:p.printingId,variantId,expectedRow:p.row,expectedColumn:p.column,...(delta>0?{quantity:delta}:{undoOf,expectedUndoQuantity:-delta})});
}

function testMEPReleaseReadiness() {
  const props=PropertiesService.getScriptProperties();
  const preview=getMEPInventoryPreview_();
  const book=SpreadsheetApp.openById(MEP_BOOK_ID), sheet=book.getSheetByName(MEP_SHEET_NAME), ledger=book.getSheetByName("MEP Transaction Ledger");
  if(!ledger||String(ledger.getSheetId())!==props.getProperty("MEP_LEDGER_SHEET_ID")||!props.getProperty("MEP_OWNER_EMAIL")) throw Error("MEP initialization missing");
  if(preview.nonblankQuantityCells!==MEP_RELEASE_REGISTRY.length) throw Error("MEP enabled cell count changed");
  const range=sheet.getRange(13,1,118,69), formulas=range.getFormulas(),notes=range.getNotes(),values=range.getValues();
  const entries=mepReadLedger_(ledger);
  if(entries.length!==0) throw Error("Expected empty ledger before activation");
  for(const p of MEP_RELEASE_REGISTRY){const i=p.row-13,j=p.column-1;if(formulas[i][j]!==mepLedgerFormula_(p.printingId)||notes[i][j]!=="APPROVED:"+p.printingId||values[i][j]!==0)throw Error("MEP cell verification failed: "+p.printingId);}
  const result={status:"PASS",cards:preview.cardCount,enabledPrintings:MEP_RELEASE_REGISTRY.length,ledgerEvents:0,writesEnabled:props.getProperty("MEP_RELEASE_ENABLED")==="YES"};
  console.log(JSON.stringify(result));return result;
}
