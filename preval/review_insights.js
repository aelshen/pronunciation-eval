// One row per reviewed reply. Never pool listeners or count a second rubric No as a second reply.
function reviewInsights(observations,tasks){
 const rows=observations.map(o=>{
  const t=tasks[o.turn],answers=o.answers;
  const concerns=Object.keys(answers).filter(k=>answers[k]==="No").sort();
  const unsure=Object.keys(answers).filter(k=>answers[k]==="Can’t tell").sort();
  const pronunciation=concerns.some(k=>k.startsWith("1."));
  return {...o,t,concerns,unsure,pronunciation,flag:!t.screened,medicine:t.category==="drug",
   clear:answers["2.1"]==="Yes",easy:answers["2.2"]==="Low"};
 }).sort((a,b)=>a.t.number-b.t.number);
 const failed=rows.filter(x=>x.decision==="Fail"),passed=rows.filter(x=>x.decision==="Pass");
 const undecided=rows.filter(x=>x.decision==="Unresolved");
 const missed=failed.filter(x=>!x.flag),extra=passed.filter(x=>x.flag);
 const pronunciation=rows.filter(x=>x.pronunciation);
 const medicines=rows.filter(x=>x.medicine);
 const policies=[
  ["Only flagged words",x=>x.flag],
  ["Flags + every medicine",x=>x.flag||x.medicine],
  ["Every reply",()=>true]
 ].map(([label,rule])=>({label,sent:rows.filter(rule).length,covered:failed.filter(rule).length}));
 return {rows,failed,passed,undecided,missed,extra,pronunciation,medicines,policies,
  clear:rows.filter(x=>x.clear).length,easy:pronunciation.filter(x=>x.easy).length,
  context:pronunciation.filter(x=>x.answers["1.1"]==="No").length,
  multiple:pronunciation.filter(x=>x.concerns.filter(k=>k.startsWith("1.")).length>1).length,
  missingImpact:failed.filter(x=>x.impact==="unspecified").length,
  agreement:failed.length+passed.length-missed.length-extra.length};
}
function humanHeading(groups){
 const s=groups[0],only=groups.length===1;
 const striking=only&&s.pronunciation.length&&s.clear===s.rows.length;
 $("humanTitle").textContent=striking?"A clear reply can still sound wrong":"What did reviewers notice in the full reply?";
 let intro="Listen to the whole answer. Can you make out the words, do they fit the context and can you act on them?";
 if(striking){
  const n=s.rows.length;
  intro="One reviewer could make out every word "+(n===1?"in this reply":"in all "+n+" replies")+". ";
  if(s.context===s.pronunciation.length){
   intro+="The reviewer questioned whether the pronunciation fit the context in "+s.context+
    (s.context===1?" reply.":" replies.");
   if(s.multiple)intro+=" In "+s.multiple+" of those, they also flagged a sound or stress problem.";
  }else intro+="The reviewer questioned the pronunciation in "+s.pronunciation.length+".";
 }else if(only){
  intro="One reviewer rated "+s.rows.length+(s.rows.length===1?" reply.":" replies.")+
   " They could make out every word in "+s.clear+" and raised pronunciation concerns in "+s.pronunciation.length+".";
 }else if(groups.length){
  intro=groups.length+" reviewers rated whole replies. Each person’s results appear separately. Agreement below uses only shared replies.";
 }
 $("humanLead").textContent=intro;
 const meds=only?s.pronunciation.filter(x=>x.medicine):[];
 $("collectionLink").textContent=meds.length?"The reviewer raised a pronunciation concern in the "+topicList(meds)+
  (meds.length===1?" reply. ":" replies. ")+"Ask a second reviewer to verify the marked words. The number experiment used separate training examples and cannot establish a fix for these cases.":
  "Use confirmed problems to design new examples. Separate pronunciation variants from errors that change a driver’s action.";
}
function topicList(rows){
 const labels=rows.slice(0,3).map(x=>"“"+x.t.target+"”");
 if(rows.length>3)labels.push((rows.length-3)+" more");
 return new Intl.ListFormat("en").format(labels);
}
function replayRow(x,shortLabel){
 const t=x.t,item=el("details",undefined,"clipReview"),summary=el("summary");
 const label=el("span",shortLabel||("Reply "+t.number+" · "+t.target));
 const detail=el("span",x.decision==="Unresolved"?"Unresolved":x.decision==="Fail"?"Reviewer concern":"Reviewer pass","muted");
 summary.append(label,detail);
 const box=el("div",undefined,"replayPanel noPrint"),script=el("p"),words=t.script.split(/\s+/);
 words.forEach((w,i)=>{if(i)script.append(" ");script.append(x.marked.includes(i)?el("mark",w):w)});
 const q=x.concerns.length?x.concerns:x.unsure;
 const status="Word check "+(x.flag?"flagged":"passed")+" “"+t.target+"”. ";
 const reasons=q.map(k=>k+" "+packet.names[k]).join(" · ");
 const decision=x.decision==="Unresolved"?"Uncertain":x.decision==="Fail"?"Reviewer flagged":"Passed";
 const badge=el("p",status+decision+(reasons?" · "+reasons:"")+". Effort "+x.answers["2.2"].toLowerCase()+".","muted");
 const playback=el("div",undefined,"clipButtons");
 const audio=el("audio");audio.controls=true;audio.preload="none";
 audio.setAttribute("aria-label","Reply "+t.number+" · "+t.script);
 let stop=null,frame;
 function track(){
  if(stop===null||audio.paused)return;
  if(audio.currentTime>=stop){stop=null;audio.pause();return}
  frame=requestAnimationFrame(track);
 }
 audio.onplay=()=>{
  document.querySelectorAll("audio").forEach(other=>{if(other!==audio)other.pause()});
  cancelAnimationFrame(frame);track();
 };
 audio.onpause=()=>{cancelAnimationFrame(frame);stop=null};
 function listen(a=0,b=null){
  audio.currentTime=a;stop=b;
  cancelAnimationFrame(frame);
  if(!audio.paused)track();
  else audio.play().catch(()=>{stop=null});
 }
 function action(text,a,b){
  const button=el("button",text);
  button.onclick=()=>listen(a,b);playback.append(button);
 }
 action("Play whole reply",0,null);
 for(const [a,b] of x.links)action("Play marked span · "+a.toFixed(2)+"–"+b.toFixed(2)+" s",a,b);
 box.append(el("p","Reply "+t.number+" · "+name(t.system)+" · "+packet.categories[t.category],"kicker"),script,badge,playback,audio);
 if(x.marked.length)box.append(el("p","Highlight shows the reviewer’s word selection.","muted"));
 if(t.sounds)box.append(el("p",t.edits+" changes ÷ "+t.sounds+" reference sounds = "+rate(t.edits/t.sounds)+" across the full reply.","muted"));
 item.ontoggle=()=>{
  if(!item.open){audio.pause();return}
  if(!audio.hasAttribute("src"))audio.src=t.audio;
 };
 item.append(summary,box);return item;
}
function reviewCases(target,s){
 const seen=new Set(),examples=[];
 function add(x,label,why){
  if(!x||seen.has(x.turn))return;
  seen.add(x.turn);examples.push({x,label,why});
 }
 const miss=s.missed.find(x=>x.medicine)||s.missed[0];
 const flagged=s.extra[0],unsure=s.undecided[0];
 if(miss)add(miss,"Word passed",miss.medicine?
  "Ask a pharmacy reviewer to check the spoken name and any plausible mix-up.":
  "Check the full sentence for an issue the single-word test could miss.");
 if(flagged)add(flagged,"Word flagged","Check for a valid variant or a recognizer mistake before changing the voice.");
 if(unsure)add(unsure,unsure.flag?"Word flagged":"Word passed",unsure.t.category==="name"?
  "Confirm acceptable pronunciations with the named person before deciding.":
  "Get a second judgment before counting this as a pass or failure.");
 if(!examples.length){
  if(s.failed.length)add(s.failed[0],"Word flagged","Both checks raised concerns. Verify whether they point to the same word.");
  else add(s.passed[0],"Word passed","Both checks passed. Keep a sample of passes in the next independent review.");
 }
 target.append(el("h2",miss||flagged?"Where the checks differ":unsure?"What needs confirmation":"Listen to an example"));
 for(const {x,label,why} of examples){
  const item=el("div",undefined,"reviewExample");
  item.append(replayRow(x,x.t.target+" · "+label.toLowerCase()),el("p",why,"muted"));target.append(item);
 }
 target.append(el("p","Expand a word to hear the whole reply and any linked span.","muted noPrint"));
}
function collectionPlan(s){
 const box=el("details",undefined,"listen noPrint"),counts=el("div",undefined,"data");
 box.append(el("summary","Which labels need a second review?"));
 const marked=s.failed.filter(x=>x.marked.length),located=s.failed.filter(x=>x.links.length);
 if(s.failed.length)box.append(el("p","Of "+s.failed.length+" replies the reviewer flagged, "+marked.length+
  " have a marked word, "+located.length+" have an audio span linked to a concern and "+
  (s.failed.length-s.missingImpact)+" have a severity rating. A selection shows where to listen. Ask an independent reviewer to describe what they heard before choosing a correction."));
 const next={
  drug:"Verify the spoken name, plausible alternatives and risk with a pharmacy reviewer.",
  name:"Confirm the person’s preferred pronunciation if available. Keep justified variants.",
  place:"Ask a local speaker to check the route name using the same region.",
  homograph:"Pair the spelling with another meaning. Label the clue that changes the reading.",
  number:"Record the intended expansion and the action a listener would take.",
  borrowed:"Check both established local and source-language pronunciations."
 };
 const groups=[];
 for(const [key,title] of Object.entries(packet.categories)){
  const group=s.rows.filter(x=>x.t.category===key);
  if(!group.length)continue;
  const disputes=group.filter(x=>x.decision==="Fail"),uncertain=group.filter(x=>x.decision==="Unresolved");
  const cues=group.filter(x=>x.flag||x.decision!=="Pass");
  groups.push([title,ratio(disputes.length,group.length),uncertain.length,
   ratio(group.filter(x=>x.flag).length,group.length),cues.length?topicList(cues):"—",next[key]]);
 }
 table(counts,["Category","Failed / reviewed","Unsure","Word flags","Script targets to revisit","Next step"],groups);
 box.append(counts,el("p","The table groups replies by the script’s test category. A human concern can be anywhere in that reply. Use these examples to plan new data. Keep the review recordings out of training.","muted"));
 return box;
}
function presentReviewer(article,r,s,count,index){
 const n=s.rows.length,f=s.failed.length,p=s.passed.length,u=s.undecided.length,graded=f+p;
 const heading=el("div",undefined,"reviewLine");
 heading.append(el("strong",count>1?"Reviewer "+(index+1):"One reviewer"),el("span",n+" of "+d.pilot_size+" reviewed"),
  el("span",p+" passed"),el("span",f+" failed"),el("span",u+" unresolved"));
 article.append(heading);
 const grid=el("div",undefined,"grid reviewGrid"),left=el("div"),right=el("aside");
 left.append(el("h2","Which replies would we send for review?"));
 const data=el("div",undefined,"data");
 const plans=s.policies.filter((x,i)=>i!==1||s.rows.some(x=>x.medicine));
 table(data,["Review rule","Replies sent","Concerns included"],
  plans.map((a,i)=>{
   const row=[a.label,ratio(a.sent,n),ratio(a.covered,f)];
   return i===1&&plans.length===3&&a.covered>plans[0].covered?emph(row):row;
  }));
 left.append(data);
 const added=s.rows.filter(x=>x.medicine&&!x.flag),found=added.filter(x=>x.decision==="Fail");
 if(added.length){
  const explanation=el("p");
  if(added.length===1&&found.length){
   explanation.append(el("strong","One extra listen. "),"The word check passed "+topicList(added)+
    ". Reviewing every medicine would bring that reply to a person.");
  }else{
   explanation.append(el("strong","Medication review. "),"The additional sample includes "+topicList(added)+
    ". The reviewer flagged "+found.length+" of "+added.length+" additional replies.");
  }
  left.append(explanation);
 }
 if(graded){
  left.append(el("p","The word check and the reviewer agreed on "+s.agreement+" of "+graded+
   " graded replies. The check examines one expression. The reviewer judges the whole reply.","muted"));
 }else left.append(el("p","No replies have a definite grade. A dash means there is no denominator.","muted"));
 left.append(el("p","Each reply counts once, even with several issues. Unresolved replies count toward workload only. Test this rule on new recordings before relying on it.","muted"));
 reviewCases(right,s);
 grid.append(left,right);article.append(grid);
 const note=el("div",undefined,"note reviewTakeaway");
 if(s.pronunciation.length){
  const low="Listening took little effort in "+s.easy+" of "+s.pronunciation.length+" replies with pronunciation concerns.";
  note.append(el("strong",low+" "));
 }
 if(s.missingImpact)note.append("Severity was missing for "+s.missingImpact+" of "+f+" failed replies. ");
 if(r.counts.safety_review)note.append("Review "+r.counts.safety_review+" explicit safety or critical-impact flags individually. ");
 else if(s.missingImpact)note.append("No safety flags were recorded. The impact remains uncertain. ");
 const gap=s.medicines.filter(x=>x.answers["1.1"]==="No"&&x.t.competition===false);
 if(gap.length)note.append("The word check had no competing reading to test for "+topicList(gap)+". Confirm what listeners heard before assigning a correction.");
 else if(s.medicines.length)note.append("Verify flagged and unflagged drug names independently before using them as training labels.");
 else note.append("Ask a second listener to rate the same replies before drawing conclusions.");
 article.append(note);
 const list=el("details",undefined,"listen noPrint");
 list.append(el("summary","Explore "+n+(n===1?" reviewed reply":" reviewed replies")+" with audio and marked words"));
 for(const x of s.rows)list.append(replayRow(x));
 list.ontoggle=()=>{if(!list.open)list.querySelectorAll("audio").forEach(a=>a.pause())};
 article.append(list,collectionPlan(s));
}
