// Run from the repository root with dependencies in the temporary script directory.
import { readFileSync, readdirSync } from 'node:fs'
import { JSDOM } from 'jsdom'

const dom = new JSDOM('')
globalThis.window = dom.window
globalThis.document = dom.window.document
const {default: mermaid} = await import('mermaid')
mermaid.initialize({startOnLoad: false, securityLevel: 'strict'})
const pages = ['README.md', 'AGENTS.md', 'docs/canonical-docs-index.md',
  'docs/wave-0-3.md', 'docs/contracts/mock-existence.md', 'docs/testing/capability-matrix.md',
  'docs/platform/agents/README.md', 'docs/platform/inventory/README.md',
  'docs/testing/karval-pglite.md', 'docs/contracts/fastapi-mock.md', 'docs/contracts/sdk-2a.md',
  'docs/platform/next-waves.md', 'docs/testing/karval-assets.md',
  'docs/platform/governance-docs.md', 'docs/platform/governance-proof.md',
  'docs/operations/agent-delivery.md',
  ...readdirSync('docs/governance', {recursive: true})
    .filter(p => p.endsWith('.md')).map(p => 'docs/governance/' + p)]
let total = 0
for (const file of pages) {
  const text = readFileSync(file, 'utf8')
  const blocks = [...text.matchAll(/^```mermaid[ \t]*\r?\n([\s\S]*?)^```[ \t]*\r?$/gm)]
  if (blocks.length !== (text.match(/^```mermaid/gm) || []).length)
    throw Error(file + ' unclosed diagram')
  for (const [, source] of blocks) {
    console.log(file, ++total)
    await mermaid.parse(source)
  }
}
if (!total) throw Error('Missing diagrams')
