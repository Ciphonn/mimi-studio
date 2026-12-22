import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const fixtures = new Map([
  ['portrait.jpg','a6f11efaa834706db23f275b6115058fa87fc7f14362681e6abe14e82749de3e'],
  ['woman_hands.jpg','70cbeb38e198c9862202e0979c21a99b40ca980d3e7b250176c85b1636a40f12'],
])
export const files = new Map()
const dir = process.env.CAPTURE_FIXTURES || join(tmpdir(),'vtuber-tracking-fixtures')
await mkdir(dir,{recursive:true})
for (const [name,hash] of fixtures) {
  const path = join(dir,name)
  let content
  try { content = await readFile(path) } catch (e) {
    if (e.code!=='ENOENT') throw e
    const response = await fetch('https://storage.googleapis.com/mediapipe-assets/'+name, {
      signal:AbortSignal.timeout(30000),
    })
    assert.ok(response.ok,name)
    content = Buffer.from(await response.arrayBuffer())
  }
  assert.equal(createHash('sha256').update(content).digest('hex'),hash,name)
  files.set(name,content)
  if (!process.env.CAPTURE_FIXTURES) await writeFile(path,content)
}

