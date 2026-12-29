"use strict";
// Run the same calculations as the offline report. No external packages or browser needed.
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {agreement,compareReviewers}=require("../qa/agreement.js");
const {auditReviewer,calibrationRows}=require("../qa/metrics.js");
const input=fs.readFileSync(path.resolve(__dirname,"../reports/qa/report.html"),"utf8");
const packet=JSON.parse(/<script type="application\/json" id="packet">(.*?)<\/script>/.exec(input)[1]);
const rows=packet.demo;
const yes="Yes",no="No";
assert.equal(agreement([[yes,yes],[no,no]]).kappa,1);
assert.equal(agreement([[yes,no],[no,yes]]).kappa,-1);
assert.equal(agreement([[yes,yes],[yes,yes]]).kappa,null);
assert.equal(agreement([[no,no],["Can’t tell",no]]).n,1);
assert.equal(agreement([[yes,"Does not apply"],[no,no]]).overlap,2);
assert.throws(()=>calibrationRows(rows,packet,"calibration"),/calibration queue/);
assert.throws(()=>calibrationRows([...rows,rows[0]],packet,"simulation"),/Duplicate/);
assert.throws(()=>calibrationRows([{...rows[0],played_fraction:2}],packet,"simulation"),/playback/);
assert.throws(()=>calibrationRows([{...rows[0],version:"older"}],packet,"simulation"),/calibration queue/);
const people=calibrationRows(rows,packet,"simulation");
const report=Object.fromEntries(people.map(x=>[x.name,auditReviewer(x)]));
const pairs=compareReviewers(people,"QA");
assert.deepEqual([people.length,pairs.length],[4,6]);
assert(pairs.every(p=>p.n===8 && p.overlap===8));
for(const person of Object.values(report)){
 assert.equal(person.edits,4);assert.equal(person.originals,4);assert.equal(person.same.n,2);
 console.log(person.name,"· edited clips detected",person.hits+"/"+person.edits,"· false alarms",person.falseAlarms+"/"+person.originals,"· low playback",person.lowPlay+"/"+person.n,"· repeat agreement",person.same.equal+"/"+person.same.n,"·",person.flags.join(", ")||"No flags");
}
assert.deepEqual(report["Always approve"].flags,["Missed dropouts","Low playback"]);
assert.equal(report["Always approve"].same.equal,2);
assert.equal(report["Waveform only"].hits,4);
assert.deepEqual(report["Waveform only"].flags,["Low playback"]);
assert(report["Alternating"].flags.includes("Changed on repeat"));
assert.equal(report["Waveform + playback"].lowPlay,0);
const some=auditReviewer(calibrationRows([rows[0]],packet,"simulation")[0]);
assert(some.incomplete && !some.flags.length && some.same.n===0);
console.log("Validated simulation only. No human ratings are present.");

// Exercise the exact importer bundled in the customer report, using invented answers.
// No personal downloads or browser dependencies are needed.
const demo=fs.readFileSync(path.resolve(__dirname,"../reports/demo/report.html"),"utf8");
assert.match(demo,/<article id="spec"/);
assert.match(demo,/<article id="method"/);
assert.match(demo,/href="#spec\/splits"/);
for(const chapter of ["priorities","local","borrowed","input"]){
  assert.ok(demo.includes('data-chapter="'+chapter+'"'));
  assert.ok(demo.includes('href="#spec/'+chapter+'"'));
}
assert.ok(demo.includes("no driver audio in this run"));
assert.doesNotMatch(demo,/href="[^"]*\.md(?:#|")/);
assert.doesNotMatch(demo,/<article id="notes"|id="toNotes"|Private walkthrough|What to say/);
const evidence=JSON.parse(/<script id="evidence" type="application\/json">(.*?)<\/script>/.exec(demo)[1]);
assert(!Object.hasOwn(evidence,"savedCalibration"));
assert.equal(evidence.calibration.version,packet.version);
const source=demo.slice(demo.indexOf("function requireValue("),demo.indexOf("function renderCalibration("));
const prepare=require("node:vm").runInNewContext(source+"\npreparedReviews",{
  packet:evidence,calibrationRows,auditReviewer,compareReviewers
});
const [turn,task]=Object.entries(evidence.tasks)[0];
const practice=evidence.calibration.tasks[0];
const common={mode:"transcript_visible_unlimited_replay",rater:"test",spans:[],
  ratings:Object.keys(evidence.names).map(id=>({id,answer:id==="2.2"?"Low":"Yes"}))};
const model={...common,source:"human",turn,version:evidence.version,transcript:task.script};
const control={...common,source:"calibration",turn:practice.turn,version:evidence.calibration.version,
  transcript:practice.script,played_fraction:1,dropout:"No"};
assert.equal(prepare([control]).model,undefined);
assert.equal(prepare([model]).calibration,undefined);
const combined=prepare([control,model]);
assert.equal(combined.calibration[0].n,1);
assert.equal(combined.model.reviews[0].reviewed,1);
assert.throws(()=>prepare([control,rows[0]]),/Simulations/);
assert.throws(()=>prepare([model,{...control,version:"stale"}]),/calibration queue/);
assert.throws(()=>prepare([control,{...model,turn:practice.turn}]),/outside the current model queue/);
assert.throws(()=>prepare([control,control]),/Duplicate/);
console.log("Verified calibration and model imports stay separate.");

// Test the workload calculation independently of the contents of any real review.
const analyze=require("node:vm").runInNewContext(
 fs.readFileSync(path.resolve(__dirname,"../preval/review_insights.js"),"utf8")+"\nreviewInsights");
const testTasks={
 a:{number:1,screened:true,category:"drug"},b:{number:2,screened:false,category:"number"},
 c:{number:3,screened:false,category:"name"},d:{number:4,screened:false,category:"place"},
 e:{number:5,screened:true,category:"borrowed"}
};
const positive=Object.fromEntries(common.ratings.map(x=>[x.id,x.answer]));
const obs=(turn,decision,changes={})=>({turn,decision,answers:{...positive,...changes},impact:"unspecified"});
const results=analyze([obs("a","Fail",{"1.1":no,"1.2":no}),obs("b","Pass"),obs("c","Unresolved",{"1.1":"Can’t tell"}),
 obs("d","Fail",{"3.1":no}),obs("e","Pass")],testTasks);
assert.deepEqual(Array.from(results.policies,p=>[p.sent,p.covered]),[[3,1],[4,2],[5,2]]);
assert.equal(results.agreement,2);
assert.equal(results.multiple,1);
assert.equal(results.pronunciation.length,1);
assert.equal(results.failed.length,2);
assert.equal(results.missed[0].turn,"a");
assert.equal(results.extra[0].turn,"b");
assert.equal(results.undecided[0].turn,"c");
assert.equal(results.missingImpact,2);
assert.equal(analyze([obs("a","Pass")],testTasks).policies[1].covered,0);
assert.equal(combined.model.reviews[0].observations.length,1);
assert(!JSON.stringify(combined.model).includes('"rater"'));
console.log("Verified routing, whole-reply counts, separate pronunciation concerns and abstentions.");
