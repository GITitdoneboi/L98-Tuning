const fs=require('fs'),t=JSON.parse(fs.readFileSync('work/tables.json','utf8').replace(/^\uFEFF/,'')),b=fs.readFileSync('outputs/E38-Read1/E38_12624402_READ1.bin')
for(const [i,a] of t.entries()){
let p=Number(a.addr),n=a.bits/8
if(p<0x1c0000||p+a.r*a.c*n>b.length)throw Error(i)
a.values=Array.from({length:a.r*a.c},(_,k)=>{let j=p+k*n;return (n==4?b.readFloatBE(j):a.flag=='0x01'?b.readIntBE(j,n):b.readUIntBE(j,n))/(Number(a.eq.split('/')[1])||1)})
a.lo=Math.min(...a.values);a.hi=Math.max(...a.values)
if(a.x.length!=a.c||a.y.length!=a.r||[0,9,11,12,14,15,23,24].includes(i))console.log(i,a.r,a.c,a.x.length,a.y.length,a.lo,a.hi,a.units)
}
for(const [i,j] of [[23,24],[14,15],[9,11]]){const d=t[i].values.map((x,k)=>x-t[j].values[k]);console.log(i,d.filter(x=>x>0).length,d.filter(x=>x<0).length,Math.min(...d),Math.max(...d),JSON.stringify(t[i].x)==JSON.stringify(t[j].x),JSON.stringify(t[i].y)==JSON.stringify(t[j].y))}
console.log(t[0].values.slice(0,5),t[0].values.slice(-5),t[0].values.filter((v,k,l)=>v<l[k-1]).length,t[23].x)
const fmt=x=>+x.toFixed(5)
const delta={...t[23],name:'High minus low octane • base spark',note:'Calculated difference between matching cells. The same unit and load-axis uncertainties apply.',addr:'derived',lo:0,hi:2,values:t[23].values.map((x,i)=>x-t[24].values[i])}
const grid=a=>{
let axis=(v,n)=>Array.from({length:n},(_,k)=>v.length===n&&v[k]!=null?v[k]:'#'+k)
let col=axis(a.x,a.c),row=axis(a.y,a.r)
return `<details><summary>${a.name} <small> · ${a.r} × ${a.c}</small></summary><p>${a.note}</p>
<p>${a.addr} · Columns in ${a.xu}, rows in ${a.yu} · Values in ${a.units||'unspecified units'} · Range ${fmt(a.lo)} to ${fmt(a.hi)}</p>
<div><table><thead><tr><th>↓ / →</th>${col.map(x=>'<th>'+x+'</th>').join('')}</tr></thead><tbody>${row.map((y,i)=>'<tr><th>'+y+'</th>'+col.map((x,j)=>{let v=a.values[i*a.c+j],q=(v-a.lo)/(a.hi-a.lo||1);return '<td style="background:hsl(172 53% '+(97-36*q)+'%)">'+fmt(v)+'</td>'}).join('')+'</tr>').join('')}</tbody></table></div></details>`
}
let order=[delta,...[23,24,14,15,0,9,11,12].map(i=>t[i])]
let html=`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>E38 calibration review</title>
<style>body{max-width:1100px;margin:4% auto;padding:0 4%;font:16px/1.5 system-ui;color:#142f42;background:#f5f8fa}h1{line-height:1.1}h2{color:#066860}details,article{padding:14px 18px;background:white;border-bottom:1px solid #d5e2e6}summary{cursor:pointer;font-weight:600}small{font-weight:400;color:#496471}div{max-height:63vh;overflow:auto}table{font:13px monospace;border-spacing:1px;text-align:right}th,td{padding:7px}th{background:#183849;color:white;position:sticky;left:0}thead th{top:0;z-index:2}thead th:first-child{z-index:3}code{overflow-wrap:anywhere}aside{border-left:4px solid #c48522;padding:15px;background:#fff4da}</style>
<small>HOLDEN VE • L98 / E38 • 14 DEC 2026</small><h1>Calibration review · OS 12624402</h1>
<p>Two independent 2 MiB images matched byte for byte. Both passed all six segment sums. This report describes stored values. It cannot establish factory origin or which tables the engine uses.</p>
<aside>Experimental LSxHunter XDF v1.2. The publisher's coverage summary is broader than the downloaded file. It contains no normal target idle RPM table. The image checks cannot validate the definition or establish recovery support.</aside>
<h2>What the two reads show</h2><article>
<b>Base spark</b> · The high-octane value exceeds the low-octane value in 756 of 1,089 cells. The other 333 match. Maximum difference is 2 degrees under the XDF scale. The load axis and units remain provisional.<p>
<b>Idle</b> · Both catalyst warm-up airflow maps contain 10 in every cell under the supplied scaling. No value unit is specified. These maps cannot tell us the warm idle speed.</p>
<p><b>Fuel</b> · The open-loop airflow table is uniform at approximately 1.00. The gasoline drive and park/neutral tables differ in 225 of 561 cells. Their row labels are missing and the units are unverified. Do not infer actual air/fuel ratios from these values.</p>
<b>MAF</b> · All 101 entries are nondecreasing and the curve plateaus at about 526.89 under the provisional g/s scale. This is a lookup curve, not measured peak flow.</article>
<h2>Explore the tables</h2><p>Expand a table to view cells. Darker shading means a higher value within that table. # denotes a zero-based index where labels are missing. Values are rounded to five decimal places. Axis labels, names and limitations come from the XDF.</p>
${order.concat(t.filter(a=>!order.includes(a))).map(grid).join('')}
<h2>Source record</h2><p>Read 1 and read 2 main image SHA-256<br><code>${require('crypto').createHash('sha256').update(b).digest('hex')}</code></p><p>All 30 tables decoded in big-endian row order from the XDF addresses, plus one calculated difference. The two switch constants are omitted because their on/off meanings are unresolved. No BIN data was changed.</p>`
if((html.match(/<details>/g)||[]).length!==31||/undefined|NaN/.test(html))throw Error('check')
fs.writeFileSync('outputs/E38-Calibration-Review.html',html)
