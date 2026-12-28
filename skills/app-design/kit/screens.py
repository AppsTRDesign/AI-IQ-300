"""An app's screens as a prototype that can be tapped through in a phone frame, before any app code is written: iPhone or Android manner, light and dark.
Usage: <new folder> home,list,detail,cart,profile --name "Lavanta" [--brand "#hex"] [--style ios|android] [--lang tr]  |  list

Writes app.html (all screens linked: rows open the detail, tabs change, back goes back, sheets, switches, a toast) and board.html (every screen side by side, to
judge the whole). Fill the [[...]] marks with the real content of the app, look at it with app-design/shots, then build it with the theme of
app-design/tokens. Give an app of your own screens: copy a <section class="screen"> and its parts.
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "_lib"))
sys.path.insert(0, str(HERE.parents[2] / "web-design" / "kit"))
sys.path.insert(0, str(HERE.parent))
import icons as ic  # noqa: E402
import webkit as wk  # noqa: E402
from tokens import css, themes  # noqa: E402

ROW = '<button class="row" data-go="detail"><span class="pic">{i_%s}</span><span class="grow"><b>[[%s]]</b><small>[[%s]]</small></span><span class="end">[[%s]]</span></button>'
ROWS = "".join(ROW % x for x in (("image", "first one", "one fact", "value"), ("image", "second one", "one fact", "value"), ("image", "third one", "one fact", "value"), ("image", "fourth one", "one fact", "value")))
FIELD = '<label class="field"><span>[[%s]]</span><input type="%s" autocomplete="%s" placeholder=" " %s></label>'
# name: (what it is for, title, tab icon or "", action icon at the right, body, foot)
S: dict[str, tuple[str, str, str, str, str, str]] = {
    "welcome": ("first start: what the app is for, in one picture and one sentence", "", "", "", '<div class="mid"><div class="hero">{i_sparkles}</div><h1>[[what it does for you, under 8 words]]</h1><p>[[one sentence more]]</p></div>', '<button class="main" data-go="signup">[[Begin]]</button><button class="plain" data-go="signin">[[I have an account]]</button>'),
    "permission": ("asks for one right with its reason, before the system does", "", "", "", '<div class="mid"><div class="hero">{i_bell}</div><h1>[[what the user gets from notifications]]</h1><p>[[how many, about what; it can be changed]]</p></div>', '<button class="main" data-go="home">[[Allow]]</button><button class="plain" data-go="home">[[Not now]]</button>'),
    "signin": ("sign in: e-mail, password, passkey", "[[Sign in]]", "", "", '<form class="stack" data-to="home">' + FIELD % ("E-mail", "email", "email", 'required inputmode="email"') + FIELD % ("Password", "password", "current-password", "required") + '<button class="link" type="button">[[Forgot password?]]</button><button class="main">[[Sign in]]</button><button class="second" type="button" data-go="home">{i_fingerprint} [[With passkey]]</button></form>', ""),
    "signup": ("new account in as few fields as possible", "[[New account]]", "", "", '<form class="stack" data-to="permission">' + FIELD % ("Name", "text", "name", "required") + FIELD % ("E-mail", "email", "email", "required") + FIELD % ("Password", "password", "new-password", 'required minlength="8"') + '<button class="main">[[Create account]]</button><p class="note">[[by going on you accept the terms]]</p></form>', ""),
    "home": ("the next useful thing first, then ways on", "[[Good morning, Ada]]", "house", "bell", '<button class="lead" data-go="detail"><small>[[today]]</small><b>[[the next thing that matters]]</b><span>[[when, where]]</span></button><div class="quick"><button data-go="list">{i_search}<span>[[action 1]]</span></button><button data-go="form">{i_plus}<span>[[action 2]]</span></button><button data-go="map">{i_map-pin}<span>[[action 3]]</span></button><button data-go="chat">{i_message-circle}<span>[[action 4]]</span></button></div><h2>[[For you]]</h2><div class="rail"><button class="tile" data-go="detail"><span class="pic">{i_image}</span><b>[[one]]</b><small>[[fact]]</small></button><button class="tile" data-go="detail"><span class="pic">{i_image}</span><b>[[two]]</b><small>[[fact]]</small></button><button class="tile" data-go="detail"><span class="pic">{i_image}</span><b>[[three]]</b><small>[[fact]]</small></button></div><h2>[[Recent]]</h2><div class="group">' + ROWS + "</div>", ""),
    "list": ("search, filters, results", "[[Everything]]", "layout-list", "sliders-horizontal", '<label class="search">{i_search}<input type="search" placeholder="[[Search]]" data-filter></label><div class="chips"><button aria-pressed="true">[[All]]</button><button aria-pressed="false">[[kind a]]</button><button aria-pressed="false">[[kind b]]</button><button aria-pressed="false">[[kind c]]</button></div><div class="group" data-rows>' + ROWS + '</div><div class="empty" hidden><div class="hero">{i_search-x}</div><b>[[Nothing found]]</b><p>[[what to try instead]]</p></div>', ""),
    "detail": ("one thing: picture, facts, one main action in the thumb's reach", " ", "", "heart", '<div class="cover">{i_image}</div><h1>[[its name]]</h1><p class="sub">[[place or kind]] · {i_star} [[4.8]] ([[120]])</p><div class="facts"><div><small>[[fact]]</small><b>[[value]]</b></div><div><small>[[fact]]</small><b>[[value]]</b></div><div><small>[[fact]]</small><b>[[value]]</b></div></div><p>[[two or three sentences that help to decide]]</p>', '<div class="bar"><span><small>[[from]]</small><b>[[price]]</b></span><button class="main" data-go="cart">[[main action]]</button></div>'),
    "cart": ("what was chosen, sum, pay", "[[Cart]]", "shopping-bag", "", '<div class="group"><div class="row"><span class="pic">{i_image}</span><span class="grow"><b>[[product]]</b><small>[[choice]]</small></span><span class="step"><button aria-label="[[less]]" data-n="-1">{i_minus}</button><output>1</output><button aria-label="[[more]]" data-n="1">{i_plus}</button></span></div></div><dl class="sums"><dt>[[Subtotal]]</dt><dd>[[0]]</dd><dt>[[Delivery]]</dt><dd>[[0]]</dd><dt><b>[[Total]]</b></dt><dd><b>[[0]]</b></dd></dl>', '<button class="main" data-go="done">[[Pay]] · [[0]]</button>'),
    "form": ("one thing entered or booked, with the right keyboard", "[[New]]", "", "", '<form class="stack" data-to="done">' + FIELD % ("What", "text", "off", "required") + FIELD % ("Date", "date", "off", "required") + '<fieldset class="seg"><legend>[[Time]]</legend><label><input type="radio" name="t" checked>[[18:00]]</label><label><input type="radio" name="t">[[19:00]]</label><label><input type="radio" name="t">[[20:00]]</label></fieldset>' + FIELD % ("Note", "text", "off", "") + '<button class="main">[[Save]]</button></form>', ""),
    "done": ("it worked: what happens now", "", "", "", '<div class="mid"><div class="hero ok">{i_check}</div><h1>[[It is done]]</h1><p>[[what happens now, and when]]</p></div>', '<button class="main" data-go="home">[[To the start]]</button><button class="plain" data-go="activity">[[See it]]</button>'),
    "activity": ("what happened, by day", "[[Activity]]", "activity", "", '<h2>[[Today]]</h2><div class="group">' + ROW % ("circle-check", "something done", "time", "+ 1") + ROW % ("clock", "something waiting", "time", "waits") + '</div><h2>[[Yesterday]]</h2><div class="group">' + ROW % ("circle-check", "something done", "time", "+ 1") + "</div>", ""),
    "stats": ("numbers that say something: one figure, one chart", "[[This week]]", "chart-column", "", '<div class="big"><small>[[what is counted]]</small><b>[[1 240]]</b><span class="up">{i_trending-up} [[12 % more than last week]]</span></div><div class="bars" role="img" aria-label="[[the days in words]]"><i style="--v:.4"><span>[[M]]</span></i><i style="--v:.7"><span>[[T]]</span></i><i style="--v:.55"><span>[[W]]</span></i><i style="--v:.9" class="on"><span>[[T]]</span></i><i style="--v:.6"><span>[[F]]</span></i><i style="--v:.3"><span>[[S]]</span></i><i style="--v:.2"><span>[[S]]</span></i></div><h2>[[Goals]]</h2><div class="group pad"><label>[[goal]] <progress max="100" value="64"></progress></label><label>[[goal]] <progress max="100" value="30"></progress></label></div>', ""),
    "chat": ("a talk: bubbles, state, box to write", "[[Name]]", "message-circle", "phone", '<div class="talk"><p class="in">[[their message]]</p><p class="out">[[my message]]</p><p class="in">[[their answer]]</p></div>', '<form class="write" data-say><input aria-label="[[Message]]" placeholder="[[Message]]" enterkeyhint="send"><button class="round" aria-label="[[Send]]">{i_send}</button></form>'),
    "map": ("places on a map with a sheet of the nearest", "[[Near you]]", "map", "locate", '<div class="map">{i_map-pin}{i_map-pin}{i_map-pin}</div><div class="over"><i></i><b>[[3 places near you]]</b><div class="group">' + ROW % ("map-pin", "place", "0.4 km, open", "4.7") + ROW % ("map-pin", "place", "0.9 km, open", "4.5") + "</div></div>", ""),
    "notices": ("notifications, the new ones first", "[[Notifications]]", "", "check-check", '<div class="group">' + ROW % ("bell-dot", "something new", "5 min", "") + ROW % ("bell", "older", "1 day", "") + "</div>", ""),
    "profile": ("the person, their things, the way to the settings", "[[Me]]", "circle-user", "settings", '<div class="who"><span class="face">[[AK]]</span><b>[[Ada Kaya]]</b><small>[[ada@example.com]]</small></div><div class="group">' + ROW % ("package", "My orders", "2 open", "") + ROW % ("heart", "Saved", "12", "") + ROW % ("credit-card", "Payment", "card ending 11", "") + '</div><div class="group"><button class="row" data-go="settings"><span class="pic">{i_settings}</span><span class="grow"><b>[[Settings]]</b></span></button></div>', ""),
    "settings": ("switches, language, leaving, deleting", "[[Settings]]", "", "", '<h2>[[Notifications]]</h2><div class="group"><label class="row"><span class="grow"><b>[[Reminders]]</b><small>[[one hour before]]</small></span><input type="checkbox" role="switch" checked></label><label class="row"><span class="grow"><b>[[Offers]]</b></span><input type="checkbox" role="switch"></label></div><h2>[[Look]]</h2><div class="group"><label class="row"><span class="grow"><b>[[Dark theme]]</b></span><input type="checkbox" role="switch" data-dark></label></div><h2>[[Account]]</h2><div class="group"><button class="row" data-go="welcome"><span class="grow"><b>[[Sign out]]</b></span></button><button class="row bad" data-ask><span class="grow"><b>[[Delete my account]]</b></span></button></div>', ""),
    "empty": ("nothing there yet: what it will be, how to begin", "[[My list]]", "", "", '<div class="mid"><div class="hero">{i_inbox}</div><h1>[[Nothing here yet]]</h1><p>[[what will stand here, and why it is good]]</p></div>', '<button class="main" data-go="form">[[Add the first one]]</button>'),
    "offline": ("no connection: what still works", "[[Everything]]", "", "", '<div class="warn">{i_wifi-off} [[No connection. You see what was saved at 14:05.]]</div><div class="group">' + ROWS + "</div>", '<button class="second">[[Try again]]</button>'),
    "loading": ("the shape of what comes", "[[Everything]]", "", "", '<div class="group" aria-busy="true">' + '<div class="row sk"><span class="pic"></span><span class="grow"><i></i><i></i></span></div>' * 6 + "</div>", ""),
}
CSS = """*{box-sizing:border-box}[hidden]{display:none!important}body{margin:0;background:#e9eaec;color:var(--ink);font:var(--body);-webkit-font-smoothing:antialiased}button,input{font:inherit;color:inherit}button{cursor:pointer}
.phone{position:relative;width:390px;height:844px;overflow:hidden;background:var(--bg);color:var(--ink)}.frame{margin:24px auto;border-radius:52px;border:10px solid #16181c;box-shadow:0 24px 60px #0004;box-sizing:content-box}
.screen{position:absolute;inset:0;display:flex;flex-direction:column;background:var(--bg);transition:translate .3s cubic-bezier(.2,.8,.2,1),opacity .2s}.app .screen:not(.on){visibility:hidden;opacity:0;translate:24px 0}
.sys{display:flex;justify-content:space-between;align-items:center;height:47px;padding:12px 28px 0;font:600 15px/1 system-ui}.sys span:last-child{display:flex;gap:5px}.sys .i{width:17px;height:17px}
.top{display:grid;grid-template-columns:48px 1fr 48px;align-items:center;min-height:52px;padding:0 8px}.top button{display:grid;place-items:center;width:48px;height:48px;border:0;border-radius:50%;background:none;color:var(--brand-text)}.top h1{margin:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font:var(--label);font-size:1.06rem;text-align:center}
.top.large{grid-template-columns:1fr 48px;padding:4px 8px 4px 16px}.top.large h1{font:var(--title);text-align:start}.android .top h1{text-align:start}.android .top.large h1{font:var(--heading)}
.i{display:inline-block;width:1.4em;height:1.4em;flex:none;fill:none;stroke:currentColor;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round;vertical-align:-.3em}
.body{flex:1;overflow-y:auto;scrollbar-width:none;padding:8px 16px 24px}.body>h1{font:var(--title);margin:16px 0 4px}.body h2{font:var(--label);color:var(--muted);margin:24px 0 8px}.body p{margin:12px 0}.sub,.note,small{color:var(--muted);font:var(--small)}.sub .i{width:15px;height:15px;color:var(--wait);fill:currentColor}
.foot{display:grid;gap:8px;padding:12px 16px 34px;background:var(--bg)}.tabs~*{}.tabs{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;padding:6px 6px 28px;border-top:1px solid var(--line);background:var(--card)}
.tabs button{display:grid;justify-items:center;gap:3px;min-height:50px;padding:4px 2px;border:0;background:none;color:var(--muted);font:500 11px/1.2 system-ui}.tabs button span{display:grid;place-items:center;height:28px;padding:0 16px;border-radius:14px}.tabs [aria-current]{color:var(--brand-text);font-weight:700}.android .tabs [aria-current] span{background:var(--soft);color:var(--on-soft)}
.main,.second,.plain{display:flex;align-items:center;justify-content:center;gap:8px;width:100%;min-height:52px;padding:0 20px;border:0;border-radius:var(--r);font:var(--label);font-size:1rem}.android .main,.android .second{border-radius:26px}.main{background:var(--brand);color:var(--on-brand)}.second{background:var(--soft);color:var(--on-soft)}.plain,.link{background:none;border:0;color:var(--brand-text)}.link{min-height:44px;justify-self:end}
:is(.main,.second,.row,.tile,.lead):active{scale:.98}button:focus-visible,input:focus-visible{outline:3px solid color-mix(in srgb,var(--brand) 45%,transparent);outline-offset:2px}
.stack{display:grid;gap:16px;padding-top:12px}.field{display:grid;gap:6px;font:var(--label)}.field input,.search,.write input{width:100%;min-height:52px;padding:0 16px;border:1px solid var(--line);border-radius:var(--r);background:var(--card);font:var(--body)}.stack.tried input:invalid{border-color:var(--bad)}
.search{display:flex;align-items:center;gap:10px;color:var(--muted)}.search input{flex:1;min-width:0;border:0;outline:0;background:none;color:var(--ink)}.search:focus-within{border-color:var(--brand)}.chips{display:flex;gap:8px;overflow-x:auto;scrollbar-width:none;margin:12px -16px;padding:0 16px}.chips button{flex:none;min-height:40px;padding:0 16px;border:1px solid var(--line);border-radius:20px;background:var(--card)}.chips [aria-pressed=true]{background:var(--brand);border-color:var(--brand);color:var(--on-brand)}
.group{overflow:hidden;border-radius:calc(var(--r) + 2px);background:var(--card);border:1px solid var(--line)}.group+.group{margin-top:16px}.group.pad{display:grid;gap:16px;padding:16px}.group.pad progress{display:block;width:100%;height:10px;margin-top:8px;accent-color:var(--brand)}
.row{display:flex;align-items:center;gap:12px;width:100%;min-height:64px;padding:10px 14px;border:0;border-bottom:1px solid var(--line);background:none;text-align:start}.row:last-child{border-bottom:0}.row b,.row small{display:block}.row b{font-weight:600}.grow{flex:1;min-width:0}.end{color:var(--muted);font-variant-numeric:tabular-nums}.row.bad b{color:var(--bad)}
.pic{display:grid;place-items:center;width:44px;height:44px;flex:none;border-radius:12px;background:var(--soft);color:var(--on-soft)}.lead{display:grid;gap:6px;width:100%;padding:20px;border:0;border-radius:calc(var(--r) + 6px);background:var(--brand);color:var(--on-brand);text-align:start}.lead small{color:inherit;opacity:.85}.lead b{font:var(--heading)}
.quick{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-top:16px}.quick button{display:grid;justify-items:center;gap:6px;min-height:76px;padding:12px 4px;border:0;border-radius:var(--r);background:var(--soft);color:var(--on-soft);font:var(--small)}.rail{display:grid;grid-auto-flow:column;grid-auto-columns:150px;gap:12px;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;margin:0 -16px;padding:0 16px}.tile{display:grid;gap:4px;padding:0;border:0;background:none;text-align:start;scroll-snap-align:start;scroll-margin:16px}.tile .pic{width:100%;height:110px;margin-bottom:4px}
.cover{display:grid;place-items:center;height:260px;margin:-8px -16px 0;background:var(--soft);color:var(--on-soft)}.cover .i{width:56px;height:56px}.facts{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:16px 0}.facts div{padding:12px;border-radius:var(--r);background:var(--card);border:1px solid var(--line)}.facts b{display:block}.bar{display:flex;align-items:center;gap:16px}.bar b{display:block;font:var(--heading);white-space:nowrap}
.step{display:flex;align-items:center;gap:4px}.step button{display:grid;place-items:center;width:44px;height:44px;border:1px solid var(--line);border-radius:50%;background:none}.step output{min-width:22px;text-align:center}.sums{display:grid;grid-template-columns:1fr auto;gap:10px;margin:20px 0}.sums dd{margin:0;text-align:end}
.seg{display:grid;grid-auto-flow:column;gap:8px;margin:0;padding:0;border:0}.seg legend{padding:0 0 6px;font:var(--label)}.seg label{display:grid;place-items:center;min-height:48px;border:1px solid var(--line);border-radius:var(--r);background:var(--card)}.seg input{position:absolute;opacity:0}.seg label:has(:checked){background:var(--soft);border-color:var(--brand);font-weight:600}
.mid,.empty{display:grid;justify-items:center;align-content:center;min-height:100%;padding:0 16px;text-align:center}.mid h1{font:var(--title);margin:24px 0 0;text-wrap:balance}.mid p{color:var(--muted)}.hero{display:grid;place-items:center;width:120px;height:120px;border-radius:36px;background:var(--soft);color:var(--brand-text)}.hero .i{width:52px;height:52px}.hero.ok{border-radius:50%;background:var(--ok);color:var(--card)}
.big b{display:block;font:700 3rem/1.1 inherit;font-size:3rem;line-height:1.1}.up{color:var(--ok);font:var(--label)}.bars{display:flex;align-items:end;gap:10px;height:190px;margin:24px 0;padding-bottom:26px}.bars i{position:relative;flex:1;height:calc(100% * var(--v));border-radius:8px;background:var(--soft)}.bars .on{background:var(--brand)}.bars span{position:absolute;inset:auto 0 -24px;text-align:center;font:var(--small);font-style:normal;color:var(--muted)}
.talk{display:flex;flex-direction:column;gap:8px;min-height:100%;justify-content:end}.talk p{max-width:78%;margin:0;padding:10px 14px;border-radius:18px}.in{align-self:start;background:var(--card);border:1px solid var(--line)}.out{align-self:end;background:var(--brand);color:var(--on-brand)}.write{display:flex;gap:8px}.write input{border-radius:26px}.round{display:grid;place-items:center;width:52px;height:52px;flex:none;border:0;border-radius:50%;background:var(--brand);color:var(--on-brand)}
.map{position:absolute;inset:99px 0 0;background:linear-gradient(35deg,transparent 48%,var(--card) 48% 52%,transparent 52%) 0 0/140px 120px,linear-gradient(-60deg,transparent 47%,var(--card) 47% 53%,transparent 53%) 0 0/200px 170px,var(--line);color:var(--brand)}.map .i{position:absolute;width:38px;height:38px;fill:var(--card);left:22%;top:20%}.map .i:nth-child(2){left:58%;top:12%}.map .i:nth-child(3){left:66%;top:36%}.over{position:absolute;inset:auto 0 84px;padding:8px 16px 16px;border-radius:24px 24px 0 0;background:var(--bg);box-shadow:0 -8px 30px #0002}.screen:not(:has(.tabs)) .over{bottom:0;padding-bottom:34px}.over>i{display:block;width:36px;height:5px;margin:0 auto 12px;border-radius:3px;background:var(--line)}.over .group{margin-top:12px}
.who{display:grid;justify-items:center;gap:4px;padding:12px 0 24px}.face{display:grid;place-items:center;width:84px;height:84px;margin-bottom:8px;border-radius:50%;background:var(--brand);color:var(--on-brand);font:var(--heading)}[role=switch]{appearance:none;position:relative;width:52px;height:32px;flex:none;margin:0;border-radius:16px;background:var(--muted);transition:background .15s}[role=switch]::after{content:"";position:absolute;inset:3px auto 3px 3px;width:26px;border-radius:50%;background:#fff;transition:translate .15s}[role=switch]:checked{background:var(--brand)}[role=switch]:checked::after{translate:20px 0}
.warn{display:flex;gap:10px;margin-bottom:16px;padding:14px;border-radius:var(--r);background:var(--soft);font:var(--small)}.sk .pic,.sk i{background:var(--line);animation:p 1.2s infinite alternate}.sk i{display:block;height:12px;margin:8px 0;border-radius:6px;width:70%}.sk i+i{width:40%}@keyframes p{to{opacity:.45}}
.toast{position:absolute;z-index:9;inset:auto 16px 110px;padding:14px 16px;border-radius:14px;background:var(--ink);color:var(--bg);opacity:0;translate:0 12px;transition:.2s;pointer-events:none}.toast.on{opacity:1;translate:0 0}dialog{width:calc(100% - 48px);max-width:320px;padding:22px;border:0;border-radius:22px;background:var(--card);color:var(--ink)}dialog::backdrop{background:#0007}dialog p{color:var(--muted)}
.board{display:flex;flex-wrap:wrap;gap:32px;padding:32px}.board figure{margin:0;width:273px}.board .phone{zoom:.7;border-radius:40px;border:1px solid var(--line)}.board figcaption{padding:10px 4px;font:var(--small)}.dark{color-scheme:dark;DARKVARS}@media (max-width:480px){.frame{margin:0;border:0;border-radius:0;width:100%;height:100dvh}.app .sys{display:none}.app .screen{padding-top:env(safe-area-inset-top)}}@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}"""
JS = """const app = document.querySelector(".app"), back = [], $ = (s, r = app) => r.querySelector(s), all = (s, r = app) => [...r.querySelectorAll(s)];
const show = (name, push = true) => { const to = document.getElementById(name), now = $(".screen.on"); if (!to) return toast(app.dataset.none); if (to === now) return; if (push) back.push(now.id); now.classList.remove("on"); to.classList.add("on"); all(".body", to).forEach(b => { b.scrollTop = 0; }); location.replace("#" + name); };
const toast = t => { const e = $(".toast"); e.textContent = t; e.classList.add("on"); clearTimeout(e.t); e.t = setTimeout(() => e.classList.remove("on"), 2200); };
app.addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return;
  if (b.dataset.tab !== undefined) { back.length = 0; show(b.dataset.go, false); } else if (b.dataset.go) show(b.dataset.go); else if (b.hasAttribute("data-back")) show(back.pop() || all(".screen")[0].id, false);
  else if (b.dataset.n) { const o = $("output", b.parentElement); o.textContent = Math.max(1, +o.textContent + +b.dataset.n); } else if (b.closest(".chips")) all("button", b.parentElement).forEach(x => x.setAttribute("aria-pressed", x === b)); else if (b.hasAttribute("data-ask")) $("dialog").showModal(); });
all("form[data-to]").forEach(f => { f.noValidate = true; f.addEventListener("submit", e => { e.preventDefault(); f.classList.add("tried"); if (f.checkValidity()) show(f.dataset.to); else f.querySelector(":invalid").focus(); }); });
all("form[data-say]").forEach(f => f.addEventListener("submit", e => { e.preventDefault(); const i = $("input", f); if (!i.value.trim()) return; const p = document.createElement("p"); p.className = "out"; p.textContent = i.value; $(".talk", f.closest(".screen")).append(p); i.value = ""; p.scrollIntoView(); }));
all("[data-filter]").forEach(i => i.addEventListener("input", () => { const s = i.closest(".screen"), w = i.value.toLowerCase(); let n = 0; all("[data-rows] .row", s).forEach(r => { r.hidden = !r.textContent.toLowerCase().includes(w); n += !r.hidden; }); $("[data-rows]", s).hidden = !n; $(".empty", s).hidden = !!n; }));
all("[data-dark]").forEach(i => { i.checked = matchMedia("(prefers-color-scheme:dark)").matches; i.addEventListener("change", () => app.classList.toggle("dark", i.checked)); });
if (document.getElementById(location.hash.slice(1))) { $(".screen.on").classList.remove("on"); document.getElementById(location.hash.slice(1)).classList.add("on"); }"""


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if plain[:1] == ["list"]:
        print("\n".join(f"{k}: {v[0]}" for k, v in S.items()))
        return
    if len(plain) < 2:
        print(__doc__)
        raise SystemExit(2)
    names = [x.strip() for x in plain[1].split(",") if x.strip()]
    if bad := [n for n in names if n not in S]:
        raise SystemExit(f"unknown: {', '.join(bad)}; known: {', '.join(S)}")
    out, style, name = Path(plain[0]), o.get("style", "ios"), html.escape(o.get("name", "[[App]]"))
    out.mkdir(parents=True, exist_ok=True)
    t = themes(o.get("brand", "#2f6fed"), o.get("accent"))
    tabs = [n for n in names if S[n][2]]
    tabs = tabs if len(tabs) <= 5 else [n for n in tabs if n != "profile"][:4 if "profile" in tabs else 5] + ["profile"] * ("profile" in tabs)
    used: dict[str, str] = {}

    def icon(n: str) -> str:
        used.setdefault(n, "")
        return f'<svg class="i" aria-hidden="true"><use href="#{n}"/></svg>'

    def draw(n: str, on: bool) -> str:
        _, title, tab, act, body, foot = S[n]
        root = n in tabs
        bar = "" if not title else (f'<header class="top large"><h1>{title}</h1>' if root else f'<header class="top"><button data-back aria-label="[[Back]]">{{i_{"chevron-left" if style == "ios" else "arrow-left"}}}</button><h1>{title}</h1>') + (f'<button aria-label="[[{act}]]"{" data-go=notices" if act == "bell" and "notices" in names else " data-go=settings" if act == "settings" else ""}>{{i_{act}}}</button>' if act else "") + "</header>"
        nav = '<nav class="tabs">' + "".join(f'<button data-tab data-go="{x}"{" aria-current=page" if x == n else ""}><span>{{i_{S[x][2]}}}</span>[[{x}]]</button>' for x in tabs) + "</nav>" if root and len(tabs) > 1 else ""
        whole = (f'<section class="screen{" on" if on else ""}" id="{n}"><div class="sys" aria-hidden="true"><span>9:41</span><span>{{i_signal}}{{i_wifi}}{{i_battery-full}}</span></div>{bar}<div class="body">{body}</div>' + (f'<footer class="foot">{foot}</footer>' if foot else "") + nav + "</section>")
        for g in re.findall(r'data-go="?(\w+)', whole):  # a target that was not chosen: the nearest one, else none
            if g not in names:
                whole = re.sub(rf' data-go="?{g}"?', "", whole)
        whole = whole.replace('<span class="end">[[]]</span>', "")
        return re.sub(r"\{i_([\w-]+)\}", lambda m: icon(m[1]), whole)
    shots = [draw(n, i == 0) for i, n in enumerate(names)]
    ask = '<dialog><b>[[Delete it for good?]]</b><p>[[what is lost]]</p><form method="dialog" class="stack"><button class="main">[[Keep it]]</button><button class="plain">[[Delete]]</button></form></dialog>'
    for s in list(used):
        used[s] = ic.inner(s)
    sprite = '<svg hidden>' + "".join(f'<symbol id="{k}" viewBox="0 0 24 24">{v}</symbol>' for k, v in used.items()) + "</svg>"
    base = css(t, int(o.get("radius", 14)), o.get("font", "")) + CSS.replace("DARKVARS", "".join(f"--{k.replace('_', '-')}:{v};" for k, v in t["dark"].items()))
    head = f'<!DOCTYPE html>\n<html lang="{o.get("lang", "en")}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><meta name="description" content="{name}: [[what it does]]"><title>{name}</title>'
    (out / "app.css").write_text(base, encoding="utf-8")
    (out / "app.js").write_text(JS, encoding="utf-8")
    nl = "\n\n"
    (out / "app.html").write_text(f'{head}<link rel="stylesheet" href="app.css"></head>\n<body>{sprite}\n<main class="phone frame app {style}" data-none="[[This screen is not drawn yet]]">\n{nl.join(shots)}\n<div class="toast" role="status"></div>{ask}</main>\n<script src="app.js"></script></body></html>\n', encoding="utf-8")
    board = """<!DOCTYPE html>
<html lang="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>%s: every screen</title><link rel="stylesheet" href="app.css"></head>
<body><main class="board"></main><script>
fetch("app.html").then(r => r.text()).then(build).catch(() => { document.querySelector("main").textContent = "Open this page over http (app-design/shots does)"; });
function build(t) { const d = new DOMParser().parseFromString(t, "text/html"), a = d.querySelector(".app"); document.body.prepend(d.querySelector("svg[hidden]")); d.querySelectorAll(".screen").forEach(s => { const f = document.createElement("figure"), p = document.createElement("div"), c = document.createElement("figcaption"); p.className = "phone " + a.className.replace(/frame|app|phone/g, ""); s.classList.add("on"); c.textContent = s.id; p.append(s); f.append(p, c); document.querySelector("main").append(f); }); }
</script></body></html>
""" % (o.get("lang", "en"), name)
    (out / "board.html").write_text(board, encoding="utf-8")
    marks = len(set(re.findall(r"\[\[.*?\]\]", nl.join(shots) + ask)))
    lost = [n for n in names if n not in tabs and n != names[0] and not any(re.search(rf'data-(?:go|to)="?{n}\b', s) for s in shots)]
    print(f"{out / 'app.html'}: {len(names)} screens, tabs: {', '.join(tabs) or 'none'}; {marks} marks to fill" + (f"\nno way leads to: {', '.join(lost)} (give a button data-go=\"{lost[0]}\")" if lost else "") + "\nNext: fill the marks, app-design/shots FOLDER app.html board.html, then app-design/tokens for the app's own theme file")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
