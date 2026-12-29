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
