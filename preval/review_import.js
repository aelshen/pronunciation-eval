// Validate the entire selection before changing either set of results.
function preparedReviews(rows){
 requireValue(rows.length,"No complete replies found.");
 const main=[],controls=[];
 for(const row of rows){
  if(row.source==="calibration")controls.push(row);
  else if(row.source==="human")main.push(row);
  else if(row.source==="simulation")throw new Error("Simulations belong in the separate QA exercise.");
  else throw new Error("Choose a model review or calibration download. Practice replies cannot be scored.");
 }
 const result={};
 if(main.length)result.model=summarizeReviews(main);
 if(controls.length){
  requireValue(packet.calibration,"This report has no matching calibration key. Open the report from the calibration queue.");
  const reviewers=calibrationRows(controls,{...packet.calibration,names:packet.names},"calibration");
  result.calibration=reviewers.map(r=>{
   const m=auditReviewer(r),same=m.consistency("2.1");
   return {n:m.n,hits:m.hits,edits:m.edits,falseAlarms:m.falseAlarms,originals:m.originals,unsure:m.unsure,
            same:m.same,clarityEdits:m.clarityEdits,clarityOriginals:m.clarityOriginals,clarityRepeat:same};
  });
 }
 return result;
}
function renderCalibration(group,hasModel){
 const section=$("calibrationResults");section.replaceChildren();
 section.hidden=!group.length;
 section.classList.toggle("withModel",hasModel);
 $("emptyReviews").hidden=Boolean(group.length||hasModel);
 if(!group.length)return;
 const panel=el("div",undefined,"calLong");section.append(panel);
 panel.append(el("p","Reviewer calibration · Separate from model scores","kicker"),
   el("h2","Did the listener notice the audio cutting out?"),
   el("p","These are human judgments on deliberately edited and unchanged practice recordings. Exact repeats count only toward repeat agreement."));
 for(const [index,m] of group.entries()){
  if(hasModel){
   const line=el("p",undefined,"calShort printOnly");
   line.append(el("strong","Separate calibration"+(group.length>1?" · Reviewer "+(index+1):"")+". "),
    "Dropouts detected "+ratio(m.hits,m.edits)+", false alarms "+ratio(m.falseAlarms,m.originals)+
    ", repeat agreement "+ratio(m.same.equal,m.same.n)+". The reviewer marked speech unclear on "+
    ratio(m.clarityEdits,m.edits)+" edited and "+ratio(m.clarityOriginals,m.originals)+" unchanged clips.");
   section.append(line);
  }
  const box=el("div",undefined,"ledger");
  if(group.length>1)panel.append(el("h3","Reviewer "+(index+1)));
  for(const [label,value] of [["Dropouts detected",ratio(m.hits,m.edits)],["False alarms",ratio(m.falseAlarms,m.originals)],["Same answer on repeats",ratio(m.same.equal,m.same.n)]]){
   const cell=el("div");cell.append(el("div",value,"big"),el("div",label,"muted"));box.append(cell);
  }
  panel.append(box);
  const grid=el("div",undefined,"data");
  table(grid,["Question","Edited clips","Unchanged clips","Same on repeat"],[
   ["Did the audio cut out? · Yes",ratio(m.hits,m.edits),ratio(m.falseAlarms,m.originals),ratio(m.same.equal,m.same.n)],
   ["2.1 · Could you make out every word? · No",ratio(m.clarityEdits,m.edits),ratio(m.clarityOriginals,m.originals),ratio(m.clarityRepeat.equal,m.clarityRepeat.n)]]);
  panel.append(grid,el("p",m.n+" completed calibration "+(m.n===1?"rating":"ratings")+" · "+m.unsure+" unsure on unique dropout checks. Repeat agreement uses pairs with two Yes/No answers.","muted"));
 }
 if(!hasModel)panel.append(el("p","Model evaluation · No ratings loaded for the "+d.pilot_size+" model replies. Calibration is optional and does not change those scores.","modelEmpty"));
}
const saved={model:{reviews:d.reviewers,shared:d.agreement},calibration:packet.savedCalibration||[]};
let imported={},live={};
function displayReviews(){
 const model=imported.model||live.model||saved.model;
 const calibration=imported.calibration||live.calibration||saved.calibration;
 showReviews(model.reviews,model.shared);
 renderCalibration(calibration,model.reviews.length>0);
 $("clear").hidden=!Object.keys(imported).length;
 const kind=live.model?"model":live.calibration?"calibration":null;
 $("localInfo").textContent=!kind?"":imported[kind]?
   "Showing the imported "+kind+" ratings. Remove imported reviews to see your work in this tab.":
   "Completed "+kind+" replies from this tab are included automatically.";
}
function reportError(e){
 $("notice").className="error";
 $("notice").textContent=(e instanceof SyntaxError||e instanceof TypeError?"Choose a JSONL review download.":e.message)+" Report unchanged.";
}
$("add").onclick=()=>$("files").click();
$("files").onchange=async function(){
 const files=Array.from(this.files);this.value="";if(!files.length)return;
 try{
  const rows=[],seenFiles=new Set();
  for(const file of files){
   const content=(await file.text()).trim();
   if(seenFiles.has(content))continue;
   seenFiles.add(content);
   for(const line of content.split(/\r?\n/))if(line.trim())rows.push(JSON.parse(line));
  }
  const incoming=preparedReviews(rows);
  Object.assign(imported,incoming);
  displayReviews();
  const counts=[];
  for(const [source,label] of [["human","model"],["calibration","calibration"]]){
   const n=rows.filter(x=>x.source===source).length;
   if(n)counts.push(n+" "+label+" "+(n===1?"review":"reviews"));
  }
  $("notice").className="";
  $("notice").textContent=counts.join(" and ")+" loaded locally."+(seenFiles.size<files.length?" Identical downloads counted once.":"");
 }catch(e){reportError(e)}
};
$("clear").onclick=()=>{imported={};displayReviews();$("notice").textContent="";$("notice").className=""};
displayReviews();

// The review workspace keeps the same report iframe alive across tab changes.
// The parent sends only anonymous completed answers, without free text.
if(parent!==window){
 document.body.classList.add("embedded");
 const origin=location.protocol==="file:"?"*":location.origin;
 const send=(type,page)=>parent.postMessage({type:"speech-report:"+type,page},origin);
 const go=document.querySelector('#reviews .buttons a');
 go.textContent="Model evaluation";
 go.onclick=e=>{e.preventDefault();send("annotation")};
 for(const link of document.querySelectorAll('footer a[href^="annotation.html#"]')){
  link.onclick=e=>{e.preventDefault();send("rubric",link.hash.slice(1))};
 }
 window.addEventListener("message",e=>{
  if(e.source!==parent)return;
  if(e.origin!==location.origin&&!(location.protocol==="file:"&&e.origin==="null"))return;
  if(e.data?.type==="speech-report:pause"){pauseAll();return}
  if(e.data?.type!=="speech-report:refresh")return;
  try{
   live=e.data.rows.length?preparedReviews(e.data.rows):{};
   displayReviews();
   if(e.data.reviews)location.hash="reviews";
  }catch(error){reportError(error)}
 });
 send("ready");
}
