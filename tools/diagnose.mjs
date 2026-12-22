import {spawnSync} from 'node:child_process'
import {mkdirSync,writeFileSync} from 'node:fs'
mkdirSync('review',{recursive:true})
for(const name of ['rates','links','jewelry','ribbons']){
 const run=spawnSync(process.execPath,['--experimental-transform-types','tests/'+name+'.mjs'],{encoding:'utf8'})
 const log=run.stdout+run.stderr
 writeFileSync('review/'+name+'.log',log)
 console.log(name,run.status===0?'PASS':log.match(/AssertionError.*|TypeError.*/)?.[0]??'ERROR','— review/'+name+'.log')
 if(run.status!==0)process.exitCode=1
}
