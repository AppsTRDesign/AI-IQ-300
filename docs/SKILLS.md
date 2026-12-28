# Skills and roles: where they come from

Back to the [README](../README.md) · [Türkçe](SKILLS.tr.md)

The skills in `skills/` and the roles in `agents/` are written for AI IQ 300, and so are their tools (`skills/<name>/kit/`, `agents/<name>/kit/`, `skills/_lib/`). While they were written, ways of working were learned from these open projects. No program code of theirs is included; ideas were put into our own words and tools.

| Project | Licence | What was learned for |
|---|---|---|
| [Modern Web Guidance](https://github.com/GoogleChrome/modern-web-guidance) (Google Chrome) | Apache-2.0 | web-design: current HTML and CSS instead of scripts |
| [Strix](https://github.com/usestrix/strix) | Apache-2.0 | security: the kinds of holes and how each is proven |
| [Marketing Skills](https://github.com/coreyhaines31/marketingskills) | MIT | marketing: offers, launch, e-mail, tests |
| [Claude SEO](https://github.com/AgriciDaniel/claude-seo) | MIT | seo: audit order, schema |
| [GEO SEO](https://github.com/zubair-trabzada/geo-seo-claude) | MIT | seo: being found in AI answers |
| [Context7](https://github.com/upstash/context7) | MIT | packages: `find_docs` asks its public documentation service |
| [claude-mem](https://github.com/thedotmack/claude-mem) | Apache-2.0 | planner, code-review: ways of working |

The logos in the README come from [Simple Icons](https://github.com/simple-icons/simple-icons) (CC0) and [Lobe Icons](https://github.com/lobehub/lobe-icons) (MIT); the marks belong to their owners.

## Services the tools ask

Only when the tool is used, with nothing but the question itself: Context7 (documentation), OpenStreetMap and OSRM (addresses, routes), Crossref and Open Library (sources), Frankfurter (exchange rates of the European Central Bank), Cloudflare DNS (domain records).

## Programs that are installed on request

HyperFrames, Remotion and OpenMontage come from their makers under their own licences when you choose them: Remotion is free for persons and companies of up to three people, OpenMontage is AGPL-3.0.

## A tool of your own

Put `name.py` into `skills/<skill>/kit/`. It opens with a docstring: what it does, then `Usage: ...`. It is listed at once for every model and runs with `python skills/kit.py <skill>/<name>`. `@skill-maker` writes and checks one for you.
