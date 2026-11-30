/* Review-only append plan. Existing quantity, price, card ID and evidence columns remain fixed. */
"use strict";
const base=Object.freeze(["Normal","Reverse Holo","Holo","Cosmos Holo","Prerelease Holo","Staff Holo","Pokémon Center Holo","Pitch Black Stamp","30th Celebration Holo","30th Celebration Cosmos","30th Celebration Pokémon Center","World Championships Normal","World Championships Staff","Winner Normal","Ace Trainer Normal","Asia Championship (Review)"]);
const extras=Object.freeze([
 ["worlds-top-32","Worlds Top 32"],["worlds-top-16","Worlds Top 16"],
 ["worlds-quarter-finalist","Worlds Quarter-Finalist"],["worlds-semi-finalist","Worlds Semi-Finalist"],
 ["worlds-finalist","Worlds Finalist"],["worlds-champion","Worlds Champion"],["game-on","Game On"]
]);
function plan(headers,cardRows){
  if(!Array.isArray(headers)||headers.length!==55||headers[40]!=="Card ID"||headers[21]!=="Total"||headers[38]!=="Collection Value (BHD)"||headers[53]!=="Printing ID"||headers[54]!=="Status"||base.some((label,i)=>headers[5+i]!==label||headers[22+i]!==label+" Price (BHD)"))throw Error("Unexpected sheet layout");
  if(!Array.isArray(cardRows)||cardRows.length!==117||cardRows.some((c,i)=>c.row!==i+13||c.cardId!=="MEP-"+String(i+1).padStart(3,"0")))throw Error("Unexpected existing identities");
  const variantColumns=extras.map(([variantId,label],i)=>({variantId,label,quantityColumn:56+i,priceColumn:63+i,status:"REVIEW_ONLY"}));
  return {status:"PLAN_ONLY",existingColumnCount:55,newColumnCount:69,variantColumns,collapsedGroups:[{startColumn:56,endColumn:62},{startColumn:63,endColumn:69}],appendCard:{cardId:"MEP-131",number:131,row:130,status:"REVIEW_ONLY"},totalFormulaTemplate:"=SUM(F{row}:U{row},BD{row}:BJ{row})",valueFormulaTemplate:'=IF(B{row}="","",SUMPRODUCT(F{row}:U{row},W{row}:AL{row})+SUMPRODUCT(BD{row}:BJ{row},BK{row}:BQ{row}))',liveWrites:false};
}
module.exports={plan,base,extras};
