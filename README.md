# prefix-lists

Curated, versioned CIDR prefix catalog for [BGPLite](https://github.com/ruhex/BGPLite) (`bgp.vhex.dev`).

## Structure

- `manifest.json` — single machine-readable catalog consumed by BGPLite (`PrefixCatalogs`) and updated by `he-prefixes`.
- `lists/countries/*.txt` — country prefix lists.
- `lists/services/*.txt` — cloud, CDN, and service prefix lists.
- `rules/*.exclude.txt` — mandatory exclusion blocks verified in CI (e.g. `91.108.0.0/18` excluded from `lists/countries/ru.txt`).
- `archive/` — historical dated snapshots and raw intermediate dumps (not part of `manifest.json`).
- `scripts/validate.py` — CI validator checking manifest schema, relative paths, canonical CIDRs, community uniqueness, and exclusion rules.

## Community scheme

Each list defines a server-independent `communityValue` combined by BGPLite with `<Bgp.Asn>:<communityValue>`:

| Range | Category | Examples |
|---|---|---|
| `100`, `200`, `500–599` | Reserved by BGPLite | custom prefixes, custom ASNs, user URL sources |
| `1000 + ISO-3166` | Countries (`country`) | `ru` → `1643` |
| `2001–2999` | Clouds & CDNs (`cdn`, `cloud`) | `cloudflare` → `2001`, `aws` → `2002`, `google` → `2003`, `microsoft` → `2004`, `gcp` → `2005` |
| `3001–3999` | Services (`service`) | `apple` → `3001`, `meta` → `3002`, `openai` → `3003`, `telegram` → `3004`, `youtube` → `3005` |

Legacy production communities are carried in `deprecatedCommunities` during peer migration.

## Validation

```bash
python3 scripts/validate.py
```
