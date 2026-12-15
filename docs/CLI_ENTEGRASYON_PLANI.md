# CLI entegrasyon planı / CLI integration plan (2026-12-15)

Kapsam: Codex CLI, Claude Code ve Antigravity CLI'ı (agy) ana model veya alt ajan olarak AI IQ 300'e tam bağlamak.
Bulut ve yerel modellerin ayarlarına ve davranışına dokunulmaz. Bulgular ve ölçümler: `eval/agents-benchmark/FINDINGS5.md`.

Scope: fully integrate Codex CLI, Claude Code and Antigravity CLI (agy) into AI IQ 300 as the main model or a
sub-agent. Cloud and local models' settings and behaviour stay unchanged. Findings and measurements: `eval/agents-benchmark/FINDINGS5.md`.

## 1. İlkeler / Principles

- TR: Yeni özellik yok; yalnızca genel (göreve özgü olmayan) uyum ve verim düzeltmeleri.
- TR: Çalışan sistemler yeniden yazılmaz. Taşınan kod satır satır aynı davranır ve eski sürümle karşılaştırılarak doğrulanır.
- TR: Her iddia canlı ölçümle desteklenir. Sahte (mock) test, canlı test sayılmaz.
- TR: Anahtarlar, abonelik kimlik dosyaları ve kullanıcı verisi hiçbir dosyaya veya zipe yazılmaz. Codex ve Claude Code'un oturum açma/kapatma komutları denenmez.
- EN: No new features; only general (not task-specific) integration and efficiency fixes.
- EN: Working systems are not rewritten. Moved code behaves line for line the same and is checked against the previous version.
- EN: Every claim is backed by a live measurement. A mock test does not count as a live test.
- EN: Keys, subscription credential files and user data are never written to files or the zip. Codex / Claude Code sign-in and sign-out commands are never probed.

## 2. Ana model akışı / Main-model flow

| Adım / Step | Kod / Code |
|---|---|
| Tur başlar: önceki arka plan sıkıştırması beklenir / turn starts: a pending background compress is awaited | `external_main.execute` (`BG_COMPRESS`) |
| Bağlam: proje, kurallar, bellek, ledger, beceriler, MCP (değişince yeniden) / context: project, rules, memory, ledger, skills, MCP (resent on change) | `external_main._context` |
| Uygulamanın 64 aracı MCP köprüsüyle verilir / the app's 64 tools via the MCP bridge | `agent_bridge.py`, `agent_mcp.py` |
| Program çalışır, olaylar akar / the program runs, events stream | `adapter.main_argv`, `adapter.parse` |
| Tur sonu: çıktı/belge/değişiklik kartları, durum, ledger, iz, bellek / turn end: outputs/docs/changes cards, state, ledger, trace, memory | `external_main._finish` |
| Token: turun kendi payı, bağlam dağılımı, eşik aşılırsa oto sıkıştırma / tokens: the turn's own share, context breakdown, auto compress past the threshold | `adapter.turn_usage`, `_breakdown`, `_auto_compress` |

## 3. Ölçülen program farkları / Measured program differences

| Konu / Topic | Codex CLI | Claude Code | Antigravity CLI |
|---|---|---|---|
| İstem / prompt | stdin | stdin | `-p` argümanı / argument |
| Sistem metni / system text | ilk istemin başında / head of first prompt | `--append-system-prompt` | ilk istemin başında / head of first prompt |
| Oturum sürdürme / resume | `exec resume <id>` | `--resume <id>` | `--conversation <id>` |
| Kullanım / usage | oturum toplamı / session total | çalışmanın kendisi / per run | oturum toplamı / session total |
| Sıkıştırma / compress | özet → yeni oturum / summary → new session | kendi `/compact` / own `/compact` | özet → yeni oturum / summary → new session |
| Kota / quota | rollout günlükleri / rollout logs | istek içinde (Eşitle) / inside a request (Sync) | `agy usage` (haftalık / weekly) |
| MCP araç şeması / tool schemas | ertelenmiş / deferred | ToolSearch | `call_mcp_tool` + şema dosyası / schema file |

## 4. Modüler adaptör yapısı / Modular adapter structure

TR: Programa özgü her şey `backend/app/cli_agents/` paketinde, her program için tek dosyadadır. Ortak kod
(`external_agents.py`, `agents/external_main.py`, `tools/agent_tools.py`, `llm/router.py`, ön yüz) hiçbir programın adını
yazmaz; kayıt defterini (`REGISTRY`) izler.

EN: Everything program-specific lives in the `backend/app/cli_agents/` package, one file per program. The shared code
(`external_agents.py`, `agents/external_main.py`, `tools/agent_tools.py`, `llm/router.py`, the frontend) names no program; it
follows the registry (`REGISTRY`).

```
backend/app/cli_agents/
  __init__.py   REGISTRY = {id: adapter}  (ekran sırası / screen order)
  base.py       CliAgent: sözleşme / the contract
  codex.py      Codex CLI
  claude.py     Claude Code
  agy.py        Antigravity CLI
```

| Sözleşme / Contract | Görev / Job |
|---|---|
| `id`, `name`, `pid`, `aliases`, `named` | kimlik, seçici sağlayıcı kimliği, diğer adlar, mesajdaki adı / identity, picker provider id, other names, name in a message |
| `candidates()`, `probe()` | kurulum yerleri; oturum, modeller, efor / install places; sign-in, models, efforts |
| `sub_argv()`, `sub_line()`, `sub_result()` | alt ajan çalışması (JSON), yanıtı ve token kullanımı / sub-agent run (JSON), its answer and token usage |
| `main_argv()`, `prepare()`, `child_env()`, `attach_images()` | ana model turu / main-model turn |
| `prompt_via`, `system_in_prompt`, `needs_run_tool`, `default_window` | istem yolu ve davranış bayrakları / prompt path and behaviour flags |
| `parse()` | olay akışı → canlı metin, adımlar, kullanım / event stream → live text, steps, usage |
| `turn_usage()`, `request_meter()` | turun tokenleri, son isteğin boyutu ve kota / the turn's tokens, last request size and quota |
| `compress_argv()`, `compress_event()`, `compacts_itself` | oturum sıkıştırma / session compression |
| `login_argv()`, `login_paste()`, `login_code`, `logout_argv()`, `login_fallback()` | oturum açma/kapatma / sign in and out |
| `quota()`, `quota_costs_request` | plan kotası / plan quota |

### Yeni CLI ekleme / Adding a new CLI

1. TR: `cli_agents/<program>.py` içinde `CliAgent` alt sınıfı yazın; yukarıdaki yöntemleri doldurun.
2. TR: `cli_agents/__init__.py` içindeki `REGISTRY` satırına ekleyin.
3. TR: Ayarlar ekranı, model seçici, çoklu ajan seçici, kota ekranı ve `external_agent` aracı listeyi kendiliğinden alır (`/api/external-agents/list`).
4. TR: Canlı doğrulama: bir dosya yazan kısa tur, ikinci tur (oturum sürdürme ve token farkı), elle sıkıştırma.
5. EN: Write a `CliAgent` subclass in `cli_agents/<program>.py` and fill in the methods above.
6. EN: Add it to `REGISTRY` in `cli_agents/__init__.py`.
7. EN: The settings screen, model picker, multi-agent picker, quota screen and the `external_agent` tool pick it up by themselves (`/api/external-agents/list`).
8. EN: Live check: a short turn that writes a file, a second turn (resume and token difference), a manual compress.

### Doğrulama / Verification (2026-12-15)

| Kontrol / Check | Sonuç / Result |
|---|---|
| `build`, `main_argv`, `child_env`, `codex_models`, `agy_models`, `codex_quota` eski sürümle / vs previous version (3 program, 2×2×2×2 + 2×4×3×2 birleşim / combos) | 0 fark / 0 differences |
| Codex `request_meter` eski `_codex_usage` ile (4 oturum) / vs old `_codex_usage` (4 sessions) | aynı / same |
| Claude haiku canlı tur / live turn | `write_file`, değişiklik kartı / changes card, bağlam / context 31,410 / 386 / 628 |
| Codex canlı 2 tur / live 2 turns | 30,544 → 15,561 girdi / input (kümülatif düzeltme / cumulative fix) |
| agy canlı tur / live turn | `write_file`, düşünme satırı / reasoning line, bağlam / context 11,305 / 386 / 519 |
| Sıkıştırma / compress | Claude `native: true`; Codex özet / summary 310 token |

## 5. Açık işler / Open items

- TR: B8, B9 ve B11 tamamlandı (bkz. `eval/agents-benchmark/FINDINGS5.md` B ve D bölümleri): agy salt okuma kipinde tam komut kuralları, SearXNG bu makinede canlı, B11 iki koşuda ölçüldü. Açık: agy L5/L6 benchmark'ı (agy kotası dolu, yenilenince).
- EN: B8, B9 and B11 are done (see `eval/agents-benchmark/FINDINGS5.md` sections B and D): exact command rules for agy read mode, SearXNG live on this machine, B11 measured in two runs. Open: agy L5/L6 benchmark (agy quota exhausted, after the reset).
