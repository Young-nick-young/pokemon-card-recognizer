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
  if (!params || params.setId !== "mega-evolution-promos")
    return {success:false,error:"Invalid MEP set"};
  if (api === "mepPreview") return getMEPInventoryPreview_();
  return {success:false,error:"MEP inventory writes are not enabled."};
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
