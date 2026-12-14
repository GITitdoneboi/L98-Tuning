
// SPDX-License-Identifier: GPL-3.0-only
// Layout and sums based on PCM Hammer, Apps/PcmLibrary/Misc/FileValidator.cs
// https://github.com/PcmHammer/PcmHammer/blob/a8c8d9cbadd9eb3e7c4aabdcdaa3302bcf56ebd6/Apps/PcmLibrary/Misc/FileValidator.cs
function inspect(x){
 if(x.length!==2097152)throw Error('Expected 2,097,152 bytes')
 const v=new DataView(x.buffer,x.byteOffset,x.length),os=String.fromCharCode(...x.slice(65550,65558))
 const labels=['Operating system','Engine operations','Engine diagnostics','Fuel system','System','Speedometer']
 let result=['OS '+os+(os==='12624402'?' matches':' MISMATCH')],ok=os==='12624402',ranges=[]
 for(const [i,p] of [36,72,107,142,177,212].entries()){
 let s=v.getUint32(65536+p),e=v.getUint32(65540+p)
 if(e>=x.length||s%2||!(e%2)||e-s<36||ranges.some(([l,h])=>s<=h&&e>=l))throw Error('Invalid segment table at '+labels[i])
 ranges.push([s,e])
 let sum=0
 for(let j=s;j<e;j+=2)sum=(sum+v.getUint16(j))&65535
 result.push(labels[i]+(sum?' FAILED':' OK'))
 if(sum)ok=false
 }
 return {ok,result:result.join('\n')}
}
function identical(x,y){return x.length===y.length&&x.every((v,i)=>v===y[i])}

const x=require('fs').readFileSync('work/test.bin');console.log(inspect(x));let y=Buffer.from(x);y[0x18000]^=1;console.log(inspect(y),identical(x,y),identical(x,x))
