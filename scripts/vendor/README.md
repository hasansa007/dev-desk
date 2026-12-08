# vendor

Third-party files shipped as they are, never edited, so nothing is downloaded at run time.

| File | What | Version | Licence | sha256 |
|---|---|---|---|---|
| `mermaid-11.17.2.min.js` | Mermaid, `dist/mermaid.min.js` from the npm package | 11.17.2 | MIT, `mermaid.LICENSE` | `581ed7d74bd9048d0e3a91363927d72ef22942d7722546b27f7cc29e35390eb8` |

No longer used by `dev diagram render`, which draws the page itself since ADR 0066; kept until its removal is decided. To upgrade: `npm pack
mermaid@<version>`, copy `package/dist/mermaid.min.js` here under the new name, update `MERMAID_JS` in
`scripts/dev.py` and this table, render a diagram and click a box before committing.
