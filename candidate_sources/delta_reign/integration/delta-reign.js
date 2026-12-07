const DELTA_REIGN = Object.freeze({
  id: "delta-reign",
  name: "Delta Reign",
  setCode: "DLR",
  series: "Mega Evolution",
  officialCode: "ME06",
  datasetId: "me6",
  denominator: 103,
  maxCard: 141,
  imageSet: null,
  scriptUrl: "https://script.google.com/a/macros/ikns.edu.bh/s/AKfycbxzaDPrnUX_a8P7UXxAQ-lWCCbJ9RG_kiXzvUfERWk41cCDhdY5yIr8S1PK9CAD10vv/exec",
  inventorySetIdParam: true,
  variants: ["Normal", "Reverse Holo", "Holo", "Other"],
  dynamicVariants: false,
  schemaPackageUrl:
    RECOGNIZER_URL +
    "/api/v1/sets/delta-reign/package"
});

SetRegistry.register(
  DELTA_REIGN
);
