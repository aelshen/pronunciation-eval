// Paired binary decisions. Disclose the overlap and every exclusion, including abstentions.
function agreement(pairs) {
  let yy=0, yn=0, ny=0, nn=0;
  for (const [a,b] of pairs) {
    if (a==="Yes" && b==="Yes") yy++;
    if (a==="Yes" && b==="No")  yn++;
    if (a==="No"  && b==="Yes") ny++;
    if (a==="No"  && b==="No")  nn++;
  }
  const n=yy+yn+ny+nn, equal=yy+nn;
  const chanceNumerator=(yy+yn)*(yy+ny)+(ny+nn)*(yn+nn);
  const kappa=n>=2 && chanceNumerator<n*n ?
    (n*equal-chanceNumerator)/(n*n-chanceNumerator) : null;
  return {overlap:pairs.length,n,equal,kappa,yy,yn,ny,nn};
}

function compareReviewers(reviewers, code) {
  const out=[];
  for(let i=0;i<reviewers.length;i++)for(let j=i+1;j<reviewers.length;j++) {
    const a=reviewers[i],b=reviewers[j],pairs=[];
    for(const [turn,x] of a.records) {
      if(!x.repeat && b.records.has(turn))pairs.push([x.answers[code],b.records.get(turn).answers[code]]);
    }
    out.push({a:a.name,b:b.name,...agreement(pairs)});
  }
  return out;
}

if(typeof module!=="undefined" && module.exports)module.exports={agreement,compareReviewers};
