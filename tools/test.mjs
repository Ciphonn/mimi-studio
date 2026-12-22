import {mkdirSync,readFileSync} from 'node:fs'
import {spawnSync} from 'node:child_process'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
mkdirSync('review',{recursive:true})
for(const manifest of ['tracking','mimi']){
  for(const line of readFileSync('tests/'+manifest+'.sha256','utf8').trim().split(/\r?\n/)){
    const [expected,file]=line.split(/\s+/)
    assert.equal(createHash('sha256').update(readFileSync(file)).digest('hex'),expected,file)
  }
}
console.log('Mimi and tracking assets verified')
const cases=process.argv[2]==='browser' ? ['viewer','language','transients','retry','capture','performance --production','speech'] :
  ['workflow','arms','arm-recovery','gloves','digits','drop','stops','pendulum','tracking-timing','performance-face','mouth-axes','articulation-test']
for (const item of cases){
  const [test,...flags]=item.split(' ')
  const proc=spawnSync(process.execPath,['--experimental-transform-types','tests/'+test+'.mjs',...flags],{stdio:'inherit'})
  if(proc.status!==0)throw proc.error??new Error(item+' failed')
}
