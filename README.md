# prefix-lists

Git-репозиторий с готовыми prefix-lists для различных сервисов и стран. Remote: `git@github.com:ruhex/prefix-lists.git`.

## Содержимое
| Файл | Описание |
|---|---|
| `ru_prefixes_summarized.txt` | Суммаризированные RU-префиксы (репо-версия) |
| `ru_prefixes_rejected.txt` | Отклонённые RU-префиксы |
| `ru_prefixes_he_2026-12-02.txt` | Дополнение из bgp.he.net country/RU: 43 CIDR, покрытие-диф с 2026-11-08 (сбор продолжается) |
| `cloudflare-as13335-roa-v4.txt` | IPv4 ROA Cloudflare (AS13335) |
| `cloudflare-official.txt` | Официальные префиксы Cloudflare |
| `aws_prefixes.txt` | Префиксы AWS |
| `microsoft_prefixes.txt` | Префиксы Microsoft |
| `openai_prefixes.txt` | Префиксы OpenAI |
| `youtube_prefixes.txt` | Префиксы YouTube |
| `google_prefixes.txt` | Полный список анонсов Google (AS15169), bgp.he.net, 2026-11-22 |
| `google_prefixes_summarized.txt` | Суммаризированные префиксы Google (AS15169), 76 суперсетей |

## Git
- Remote: `git@github.com:ruhex/prefix-lists.git`
- Последний коммит: `c2a0bcb split 91.108.0.0/18 (Telegram block) into RU sub-allocations`

## Связанные проекты
- `../prefix-lists-generated/` — сгенерированные из этого репо артефакты (`ru_routes.rsc`, альтернативный `ru_prefixes_summarized.txt`)
- `../cidr/`, `../routing/` — данные и скрипты построения
