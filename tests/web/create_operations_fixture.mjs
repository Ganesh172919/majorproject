// Fictional document controls, never real claims or an accuracy dataset.
import fs from 'node:fs'
import path from 'node:path'
import {deflateSync} from 'node:zlib'
const root=path.resolve(import.meta.dirname,'../..')
const output=path.resolve(process.argv[2]??path.join(root,'.build/review-operations/fixtures'))
if(!output.startsWith(path.join(root,'.build')+path.sep))throw new Error('Fixture output must remain inside .build')
const token=process.argv[3]??'FIXTURE'
if(!/^[A-Za-z0-9-]{1,40}$/.test(token))throw new Error('Use a nonpersonal ASCII fixture token')
fs.mkdirSync(output,{recursive:true})
function pdf(lines){
  const text='BT /F1 12 Tf 50 780 Td '+lines.map((line,index)=>(index?'0 -22 Td ':'')+'('+line.replace(/[\\()]/g,'\\$&')+') Tj').join('\n')+' ET'
  const objects=['<< /Type /Catalog /Pages 2 0 R >>','<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
    '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
    '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',`<< /Length ${Buffer.byteLength(text)} >>\nstream\n${text}\nendstream`]
  let result='%PDF-1.4\n';const offsets=[0]
  objects.forEach((object,index)=>{offsets.push(Buffer.byteLength(result));result+=`${index+1} 0 obj\n${object}\nendobj\n`})
  const xref=Buffer.byteLength(result)
  result+=`xref\n0 ${objects.length+1}\n0000000000 65535 f \n`+offsets.slice(1).map(offset=>String(offset).padStart(10,'0')+' 00000 n \n').join('')
  result+=`trailer\n<< /Size ${objects.length+1} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`
  return result
}
const title=['FABRICATED WORKFLOW CONTROL '+token,'Currency: INR','Bill Date: 2024-03-15','Gross Total: 1000.00']
fs.writeFileSync(path.join(output,'invoice-exact.pdf'),pdf([...title,'80048 Research Panel 2 400.00 800.00','80049 Research Service 1 200.00 200.00']))
fs.writeFileSync(path.join(output,'invoice-gap.pdf'),pdf([...title,'80048 Research Panel 1 990.00 990.00']))
// A tiny text-free image tests abstention; no OCR or demographic values are fabricated.
function chunk(type,data){
  const tag=Buffer.from(type),body=Buffer.concat([tag,data]);let crc=0xffffffff
  for(const byte of body){crc^=byte;for(let bit=0;bit<8;bit++)crc=(crc>>>1)^((crc&1)?0xedb88320:0)}
  const size=Buffer.alloc(4),checksum=Buffer.alloc(4);size.writeUInt32BE(data.length);checksum.writeUInt32BE((crc^0xffffffff)>>>0)
  return Buffer.concat([size,body,checksum])
}
const ihdr=Buffer.alloc(13);ihdr.writeUInt32BE(1,0);ihdr.writeUInt32BE(1,4);ihdr[8]=8;ihdr[9]=2
fs.writeFileSync(path.join(output,'image-only.png'),Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),
  chunk('IHDR',ihdr),chunk('IDAT',deflateSync(Buffer.from([0,11,22,33]))),chunk('IEND',Buffer.alloc(0))]))
console.log(JSON.stringify({fixture_files:3,scope:'fictional software controls'}))
