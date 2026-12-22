// Run with node tests/check_viewer.cjs from any directory.
const fs = require('node:fs')
const vm = require('node:vm')
const path = require('node:path')
const assert = require('node:assert/strict')
const read = name => fs.readFileSync(path.join(__dirname, '../study', name), 'utf8')
const context = vm.createContext({pad: n => String(n).padStart(2, '0'), $: () => ({})})
for (const file of ['frames.js', 'ranges.js', 'local.js']) {
  vm.runInContext(read(file), context)
}
for (const [name, key] of [['静帧', 'stillKeys'], ['剪辑', 'clipKeys']]) {
  const keys = vm.runInContext(key, context)
  const rows = read(name+'手法.tsv').trimEnd().split(/\r?\n/).slice(1)
  assert.equal(keys.size, rows.length)
  for (const row of rows) {
    const file = row.split('/').pop()
    const prefix = file.split('_', 3).join('_') + '_'
    assert(keys.has(prefix), file)
  }
  console.log(name, keys.size)
}
