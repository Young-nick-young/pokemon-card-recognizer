const test=require("node:test"),assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const source=fs.readFileSync(require("node:path").join(__dirname,"mep_apps_script_staging_test.gs"),"utf8");
test("isolated Apps Script adapter: full pilot against simulated Sheets services",()=>{
 let created=0,locked=false,released=false;
 const sheets=[];
 class Sheet{
  constructor(name){this.name=name;this.cells=new Map();this.notes=new Map();this.cols=26;}
  key(r,c){return r+":"+c;}
  setName(n){this.name=n;return this;}
  getMaxColumns(){return this.cols;}
  insertColumnsAfter(c,n){this.cols+=n;}
  getLastRow(){return Math.max(0,...[...this.cells.keys()].map(k=>Number(k.split(":")[0])));}
  appendRow(row){this.getRange(this.getLastRow()+1,1,1,row.length).setValues([row]);}
  getRange(r,c,rr=1,cc=1){
   const s=this,key=s.key(r,c);
   function read(row,col){
    const v=s.cells.get(s.key(row,col))??"";
    if(typeof v==="string"&&v.startsWith("=SUMIF")){
      const id=v.match(/,"([^"]+)",/)[1],log=sheets.find(x=>x.name==="Transaction log");
      let sum=0;for(let i=2;i<=log.getLastRow();i++)if(log.cells.get(log.key(i,5))===id)sum+=log.cells.get(log.key(i,9));
      return sum;
    }
    if(typeof v==="string"&&v.startsWith("=SUM(")){let sum=0;for(let i=6;i<=21;i++)sum+=Number(read(row,i)||0);return sum;}
    return v;
   }
   return {setValues(values){assert.equal(values.length,rr);values.forEach((row,i)=>{assert.equal(row.length,cc);row.forEach((v,j)=>s.cells.set(s.key(r+i,c+j),v));});return this;},setValue(v){s.cells.set(key,v);return this;},setNote(v){s.notes.set(key,v);return this;},setFormula(v){s.cells.set(key,v);return this;},getValue(){return read(r,c);},getNote(){return s.notes.get(key)||"";},getValues(){return Array.from({length:rr},(_,i)=>Array.from({length:cc},(_,j)=>read(r+i,c+j)));}};
  }
 }
 const ctx=vm.createContext({console:{log(){}},LockService:{getScriptLock(){return {waitLock(){assert.equal(locked,false);locked=true;},releaseLock(){assert.equal(locked,true);locked=false;released=true;}}}},SpreadsheetApp:{create(){assert.equal(locked,true);created++;sheets.push(new Sheet("Sheet1"));return {getSheets:()=>sheets,insertSheet(n){const x=new Sheet(n);sheets.push(x);return x;},getUrl:()=>"test://isolated"};},flush(){assert.equal(locked,true);}}});
 vm.runInContext(source,ctx);const result=vm.runInContext("runMEPStagingTest()",ctx);
 assert.equal(result.status,"PASS");assert.equal(created,1);assert.equal(released,true);assert.equal(result.ledgerEvents,3);assert.equal(result.normalHolo,0);assert.equal(result.pokemonCenterHolo,1);assert.equal(result.productionWrites,0);
 assert.equal(sheets[1].getLastRow(),4);
});
test("script contains no existing spreadsheet access or public web endpoint",()=>{assert.doesNotMatch(source,/openById|openByUrl|getActiveSpreadsheet|function\s+doPost|function\s+doGet/);});
