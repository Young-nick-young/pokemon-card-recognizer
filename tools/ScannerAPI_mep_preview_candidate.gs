/* Candidate replacement for ScannerAPI.gs.
 * Existing Schema V1 and Ascended Heroes routes unchanged.
 * MEP preview only; no live MEP writes.
 */
function doGet(e) {
  const params = (e && e.parameter) ? e.parameter : {};
  const api = params.api || "";
  const callback = params.callback || "";
  const requestedSetId = String(params.setId || "").trim();
  let result;
  try {
    if (requestedSetId === "mega-evolution-promos") {
      result = routeMEPInventoryRequest_(api, params);
    } else {
      const configGetter = getScannerApiSchemaV1ConfigGetter_(requestedSetId);
      if (configGetter) {
        result = routeScannerApiSchemaV1Request_(api, params, configGetter());
      } else if (requestedSetId === "") {
        result = routeScannerApiAscendedHeroesRequest_(api, params);
      } else {
        result = {success:false,error:"Unknown set: " + requestedSetId};
      }
    }
  } catch (error) {
    result = {success:false,error:String(error.message || error)};
  }
  return createScannerApiResponse_(result, callback);
}
function getScannerApiSchemaV1ConfigGetter_(setId) {
  const registry = {
    "perfect-order": getPerfectOrderInventoryConfig_,
    "chaos-rising": getChaosRisingInventoryConfig_,
    "pitch-black": getPitchBlackInventoryConfig_,
    "30th-celebration": get30thCelebrationInventoryConfig_,
    "mega-evolution": getMegaEvolutionInventoryConfig_,
    "phantasmal-flames": getPhantasmalFlamesInventoryConfig_,
    "30th-c": get30thClassicCollectionInventoryConfig_
  };
  return Object.prototype.hasOwnProperty.call(registry,setId) ? registry[setId] : null;
}
function routeScannerApiSchemaV1Request_(api, params, config) {
  if (api === "cards") return getSchemaV1InventoryCards_(config);
  if (api === "changeQuantity") return changeSchemaV1InventoryQuantity_(config, params);
  return {success:false,error:"Unknown API request."};
}
function routeScannerApiAscendedHeroesRequest_(api, params) {
  if (api === "cards") return getAscendedHeroesScannerCards_();
  if (api === "changeQuantity") return changeAscendedHeroesQuantity_(Number(params.row),params.variant,Number(params.change),params.transactionId || "");
  return {success:false,error:"Unknown API request."};
}
function createScannerApiResponse_(result, callback) {
  if (callback && !/^[A-Za-z_$][A-Za-z0-9_$]*$/.test(callback)) {
    return ContentService.createTextOutput(JSON.stringify({success:false,error:"Invalid callback."})).setMimeType(ContentService.MimeType.JSON);
  }
  const json = JSON.stringify(result);
  if (callback) return ContentService.createTextOutput(callback + "(" + json + ");").setMimeType(ContentService.MimeType.JAVASCRIPT);
  return ContentService.createTextOutput(json).setMimeType(ContentService.MimeType.JSON);
}
