// QA controls apply only to deliberate dropouts. Never assume a source pronunciation is correct.
const countPairs=typeof module!=="undefined" && module.exports?require("./agreement.js").agreement:agreement;

function auditReviewer(reviewer) {
  const rows=Array.from(reviewer.records.values());
  const first=rows.filter(x=>!x.repeat);
  const edited=first.filter(x=>x.changed);
  const original=first.filter(x=>!x.changed);
  const hits=edited.filter(x=>x.answers.QA==="Yes").length;
  const falseAlarms=original.filter(x=>x.answers.QA==="Yes").length;
  const missed=edited.filter(x=>x.answers.QA==="No").length;
  const unsure=first.filter(x=>x.answers.QA==="Can’t tell").length;
  const lowPlay=rows.filter(x=>x.played<.5).length;
  const repeats=rows.filter(x=>x.repeat && reviewer.records.has(x.repeat));
  function consistency(code) {
    return countPairs(repeats.map(x=>[reviewer.records.get(x.repeat).answers[code],x.answers[code]]));
  }
  const same=consistency("QA");
  const flags=[];
  if(edited.length>=3 && missed>=2)flags.push("Missed dropouts");
  if(original.length>=3 && falseAlarms>=2)flags.push("False alarms");
  if(first.length>=4 && unsure*2>=first.length)flags.push("Many unsure");
  if(rows.length>=4 && lowPlay*2>=rows.length)flags.push("Low playback");
  if(same.n>same.equal)flags.push("Changed on repeat");
  const incomplete=edited.length<3 || original.length<3 || same.n<2;
  return {name:reviewer.name, n:rows.length,hits,missed,edits:edited.length,originals:original.length,
          falseAlarms,unsure,lowPlay,same,flags,incomplete,consistency,
          clarityEdits:edited.filter(r=>r.answers["2.1"]==="No").length,
          clarityOriginals:original.filter(r=>r.answers["2.1"]==="No").length};
}

function calibrationRows(rows,packet,source){
  const key=new Map(packet.tasks.map(t=>[t.turn,t]));
  const reviewers=new Map();
  function check(ok,reason){if(!ok)throw new Error(reason)}
  check(rows.length,"No completed ratings found.");
  for(const row of rows){
    const item=key.get(row.turn);
    check(row.source===source && item && packet.version===row.version,
          "Use a download from this calibration queue. Model reviews and simulations are separate.");
    check(typeof row.rater==="string" && row.rater.trim(),"Missing reviewer code.");
    const code=row.rater.trim().toLowerCase();
    if(!reviewers.has(code))reviewers.set(code, {name:source==="simulation"?row.rater:"Reviewer "+(reviewers.size+1), records:new Map()});
    const review=reviewers.get(code);
    check(!review.records.has(row.turn),"Duplicate review. Choose one latest export per person.");
    check(row.transcript===item.script && row.mode==="transcript_visible_unlimited_replay","The reviewed script or review mode differs.");
    check(Number.isFinite(row.played_fraction) && row.played_fraction>=0 && row.played_fraction<=1,"Invalid playback coverage.");
    check(["Yes","No","Can’t tell"].includes(row.dropout),"Missing answer to the dropout question.");
    const answers={QA:row.dropout};
    for(const x of row.ratings){
      const options=x.id==="2.2"?["Low","Moderate","High"]:["Yes","No","Can’t tell","Does not apply"];
      check(Object.hasOwn(packet.names,x.id) && !Object.hasOwn(answers,x.id) && options.includes(x.answer),"Invalid or repeated rubric answer.");
      answers[x.id]=x.answer;
    }
    check(Object.keys(answers).length===Object.keys(packet.names).length+1,"Incomplete rubric answers.");
    review.records.set(row.turn, {answers, played:row.played_fraction, repeat:item.repeat_of,changed:Boolean(item.edit_seconds)});
  }
  return [...reviewers.values()];
}

if(typeof module!=="undefined" && module.exports)module.exports={auditReviewer,calibrationRows};
