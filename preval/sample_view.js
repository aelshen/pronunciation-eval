// The reader export and pending examples have separate manifests and uses.
(function showDataset(sample){
 const {train,candidates,splits,planned}=sample;
 $("sampleLead").textContent="We can teach a text reader with "+train.length+" labeled sentences. Each pair gives the same number two meanings. The new recordings need human verification before they can teach a voice.";
 table($("splitTable"),["Use","Pairs","Replies","What we do"],[
  ["Train",splits.train.pairs,splits.train.replies,"Learn which reading fits"],
  ["Development",splits.dev.pairs,splits.dev.replies,"Check and tune the reader"],
  ["Challenge",splits.challenge.pairs,splits.challenge.replies,"Test both meanings together"]
 ]);
 $("splitRule").textContent="Both readings stay in the same split. Written values and sentence patterns do not cross splits. The original "+sample.bank_size+" evaluation scripts and their human ratings stay out of training.";
 $("recordingCount").textContent="We collected "+candidates.length+" scenarios across all six categories with "+Object.keys(sample.audio).length+" distinct recordings. Two pairs reuse identical audio to change only the context.";
 $("candidateRule").textContent="Proposed after verification · "+planned.train+" for training and "+planned.dev+" for development. All are pending. The same synthetic speaker appears throughout, so these recordings cannot test a new speaker.";
 function pairs(rows,field){
  const groups=new Map();
  for(const r of rows){
   if(!groups.has(r[field]))groups.set(r[field],[]);
   groups.get(r[field]).push(r);
  }
  return groups;
 }
 const labels=pairs(train,"group"), examples=pairs(candidates,"pair");
 const values=$("valuePair"),choose=$("sampleChoose");
 for(const [k] of labels)values.add(new Option(k,k));
 function showLabels(){
  const box=$("trainPair");
  box.replaceChildren();
  for(const r of labels.get(values.value)){
   const p=el("p");
   p.append(el("strong",r.interpretation[0].toUpperCase()+r.interpretation.slice(1)+" · "),r.script,el("br"),"Say “"+r.spoken+"”");
   box.append(p);
  }
 }
 values.onchange=showLabels;showLabels();
 $("downloadTrain").onclick=()=>{
  const text=train.map(r=>JSON.stringify(r)+"\n").join("");
  const file=URL.createObjectURL(new Blob([text],{type:"application/x-ndjson"}));
  const a=el("a");a.href=file;a.download="supervision.jsonl";
  document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(file),5000);
 };
 for(const [k,rows] of examples){
  const words=[...new Set(rows.map(r=>r.focus.text))].join(" / ");
  choose.add(new Option(packet.categories[rows[0].category]+" · "+words,k));
 }
 function showPair(){
  pauseAll();
  const rows=examples.get(choose.value);
  const titles={continues:"Instruction continues",ends:"Instruction ends",unknown:"No preference supplied",
   preference:"Preference to collect",us:"Iowa",es:"Spain",noun:"Noun",verb:"Verb",
   local:"English menu",source:"Japanese requested"};
  const box=$("samplePair");
  box.replaceChildren();
  for(const r of rows){
   const card=player("Review only · "+(titles[r.condition]||r.focus.text),r.script,sample.audio[r.audio_path]);
   for(const [title,value] of [["Context",r.context],["Intended meaning",r.intent],["Risk to check",r.risk_to_check],["Verify with",r.verify_with]]){
    const p=el("p");p.append(el("strong",title+" · "),value);card.append(p);
   }
   box.append(card);
  }
  $("sampleRule").textContent=(rows[0].audio_path===rows[1].audio_path?"These contexts share the same recording. ":"")+
   "Keep both replies together for "+(rows[0].proposed_split==="train"?"training":"development")+
   " after review. Record accepted readings, the words and time span of any problem, the likely consequence and a verified correction. Leave disputed cases out.";
 }
 choose.onchange=showPair;showPair();
})(packet.dataset);

// Keep the recommendations next to their evidence. Rebuild the listener examples
// on every review import or removal, without using comments or reviewer names.
function showCollectionPlan(groups){
 const info=d.collection,study=Object.entries(info.reader),categories=info.groups;
 const chapter=slug=>document.querySelector('#spec [data-chapter="'+slug+'"]');
 const link=(title,dst)=>{const a=el("a",title);a.href="#"+dst;return a};
 const check=(id)=>{
  const scores=info.local[id];
  if(!scores)return "";
  const flags=Object.values(scores).filter(p=>!p).length;
  return flags+" of "+Object.keys(scores).length+(Object.keys(scores).length===1?" voice flagged":" voices flagged");
 };
 const flags=k=>all.map(m=>name(m)+" ("+ratio(systems[m].categories[k].flags,categories[k].n)+")").join(", ")+".";
 const multi=k=>ratio(categories[k].multiple,categories[k].n)+" have multiple draft readings.";
 const split=k=>all.length>1?" Word flags differed by voice on "+categories[k].split_decisions+" scripts.":"";
 const timing=d.timing?.expanded;
 const med=categories.drug;
 const form=k=>all.map(m=>name(m)+" ("+ratio(info.forms[k].flags[m]||0,info.forms[k].n)+")").join(", ");
 const formKinds=Object.keys(info.forms);
 const byName=info.local;
 const same=(id,pass)=>byName[id]&&Object.values(byName[id]).every(v=>v===pass);
 const place=all.length>1&&same("place-houston-ny",false)&&same("place-houston-tx",true)&&same("place-mackinac-mi",false)?
  "Every voice flagged Houston Street and Mackinac Bridge. All passed Houston, Texas.":"Word flags · "+flags("place");
 const reader=study.find(([,r])=>r.missed_reading)?.[1].missed_reading;
 const correct=study.map(([m,r])=>name(m)+" ("+r.text_correct_audio_flagged+")").join(", ");
 const numbers=reader?"The text reader changed “"+reader.script+"” to “"+reader.rewrite+"” The target was “"+reader.expected+"”":
  "Word flags · "+flags("number");
 const topics={
  "Medication identity":["drug","Word flags · "+flags("drug")+" Only "+ratio(med.alternative,med.n)+" have a competing reading in the guide.","notice","Medication pair"],
  "Timing in directions":[null,timing?.both_pass?
   "In "+ratio(timing.shorter_and_both_pass,timing.both_pass)+" controlled Kokoro pairs, both word checks passed and removing the period shortened the longest gap.":
   "Replies with a gap of at least 200 ms · "+all.map(s=>name(s)+" "+d.systems[s].programmatic.with_gap).join(", ")+". No controlled pause test for this run.","forest","Route pair"],
  "Local destinations":["place",place,"locality","Place pair"],
  "Units and short forms":["short","Unit flags · "+form("unit")+". Abbreviation flags · "+form("abbreviation")+".",null,null],
  "Number readings":["number",numbers+(correct?" Audio flags after a correct rewrite · "+correct+".":""),"","Reader labels"],
  "Borrowed words":["borrowed",multi("borrowed")+split("borrowed")+" Flags · "+flags("borrowed"),"menu","Language pair"],
  "Personal names":["name",multi("name")+" The scripts have no personal preference audio.","contact","Contact pair"],
  "Meaning and stress":["homograph",ratio(categories.homograph.stress,categories.homograph.n)+" contrasts involve stress. The full-reply sound distance ignores stress. Flags · "+flags("homograph"),"permit","Meaning pair"]
 };
 const box=chapter("priorities");
 let scope=box.querySelector(".auditScope");
 if(!scope){
  scope=el("p",undefined,"auditScope");
  box.querySelector(".chapterHead").after(scope);
 }
 const screen=d.diagnostics.pairs[0]?.drug;
 const coverage=all.length===2&&screen?
  " Of "+screen.n+" scripts, "+screen.both+" drew flags from both voices, "+(screen.left_only+screen.right_only)+" from one and "+(screen.n-screen.both-screen.left_only-screen.right_only)+" from neither.":"";
 scope.replaceChildren(el("strong","Proposed audit · "), "Check all "+(med.n*all.length)+" medication recordings."+coverage+
   (timing?.both_pass?" Test "+timing.both_pass+" paired directions with listeners.":"")+" Reserve these recordings for evaluation.");

 for(const row of box.querySelectorAll("tbody tr")){
  const key=row.cells[0].querySelector("strong")?.textContent;
  if(!Object.hasOwn(topics,key))continue;
  const [cat,why,pair,demo]=topics[key];
  const cell=row.cells[0];
  cell.replaceChildren(el("strong",key),el("p",why));
  if(cat)groups.forEach((s,index)=>{
   const rows=s.rows.filter(x=>{
    const short=x.t.category==="number"&&formKinds.includes(x.t.kind);
    return short?cat==="short":x.t.category===cat;
   });
   if(!rows.length)return;
   const lines=[];
   for(const [choose,text] of [
    [x=>x.decision==="Fail"&&!x.flag,"word passed, reviewer raised a concern"],
    [x=>x.decision==="Fail"&&x.flag,"both raised concerns"],
    [x=>x.decision==="Pass"&&x.flag,"word flagged, reviewer passed the reply"],
    [x=>x.decision==="Unresolved","unresolved"]]){
    const chosen=rows.filter(choose);
    if(chosen.length)lines.push(topicList(chosen)+" · "+text+".");
   }
   if(lines.length){
    const item=el("p",undefined,"pilotEvidence");
    item.append(link(groups.length===1?"Pilot":"Reviewer "+(index+1),"reviews")," · "+lines.join(" "));
    cell.append(item);
   }
  });
  const supply=row.cells[1];
  if(demo&&!supply.querySelector(".pairJump")){
   const a=link(demo+" →","dataset"+(pair?"/"+pair:""));
   a.className="pairJump";supply.append(a);
  }
 }
 for(const [row,ids] of [
  [0,[["Bridge","place-mackinac-mi"]]],
  [1,[["Manhattan","place-houston-ny"],["Texas","place-houston-tx"]]],
  [3,[["Fifth Ave.","number-abbreviation-ave"]]]]){
  const cell=chapter("local").querySelector("tbody").rows[row].cells[0];
  const values=ids.filter(([,id])=>byName[id]).map(([tag,id])=>tag+" · "+check(id)+".");
  cell.querySelector(".localResult")?.remove();
  if(values.length)cell.append(el("p",values.join(" "),"localResult"));
 }
 const s=groups.length===1?groups[0]:null;
 const missed=s?.missed.filter(x=>x.medicine);
 const medLine=$("medPriority");
 medLine.textContent=missed?.length===1?"The word check passed "+topicList(missed)+". The reviewer questioned the reply. Include automatic passes in the pharmacist’s identity checks.":
  ratio(med.alternative,med.n)+" scripts have a competing reading. Verify identities and alternatives, including a sample of passes.";
 const timingLine=$("routePriority");
 timingLine.textContent=timing?.both_pass?ratio(timing.shorter_and_both_pass,timing.both_pass)+" pairs had shorter pauses without the period. Check when and where drivers would turn before changing the voice.":
  "Check whether pauses obscure when or where to turn. Test abbreviated instructions against written-out ones.";
}
