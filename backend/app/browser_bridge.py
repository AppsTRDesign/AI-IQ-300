"""A small script the in-app browser adds to the pages it shows (preview server, frame proxy, remote gateway).

The page runs in an iframe on another origin, so the app could not see where it went: the address bar kept the first
address after a click on a link, there was no back / forward, and a page broken by a script error looked fine. The
script tells the app (postMessage to the parent frame only) the page's address and title, and its console errors,
warnings and failed resources; it takes back / forward / reload from the parent. In a page opened on its own (a new tab)
it does nothing. It changes nothing in the page."""
from __future__ import annotations

import re

BRIDGE_JS = r"""(function(){
if(window.__aiiqBridge||window.parent===window)return;window.__aiiqBridge=1;
var P=window.parent;
function post(m){try{m.aiiq=1;P.postMessage(m,"*")}catch(e){}}
function nav(load,start){post({t:"nav",load:!!load,start:!!start,url:location.href,title:document.title||""})}
function str(a){try{return typeof a==="string"?a:a instanceof Error?(a.stack||a.message):JSON.stringify(a)}catch(e){return String(a)}}
["error","warn"].forEach(function(k){var o=console[k];console[k]=function(){
  try{post({t:"log",level:k,text:[].map.call(arguments,str).join(" ").slice(0,800)})}catch(e){}
  return o.apply(console,arguments)}});
addEventListener("error",function(e){var t=e.target;
  if(t&&t!==window&&(t.src||t.href)){post({t:"log",level:"error",text:"Failed to load: "+(t.src||t.href)});return}
  post({t:"log",level:"error",text:String(e.message||"Script error").slice(0,800)+(e.filename?" ("+e.filename.split("/").pop()+":"+e.lineno+")":"")})},true);
addEventListener("unhandledrejection",function(e){var r=e.reason;post({t:"log",level:"error",text:"Unhandled promise rejection: "+str(r&&r.message?r.message:r).slice(0,800)})});
addEventListener("load",function(){nav(true)});
addEventListener("hashchange",function(){nav()});
addEventListener("popstate",function(){nav()});
["pushState","replaceState"].forEach(function(k){var o=history[k];history[k]=function(){var r=o.apply(this,arguments);nav();return r}});
addEventListener("message",function(e){if(e.source!==P||!e.data||e.data.aiiq!==1)return;
  var c=e.data.cmd;if(c==="back")history.back();else if(c==="forward")history.forward();else if(c==="reload")location.reload()});
nav(false,true);
})();"""

_TAG = ("<script data-aiiq-bridge>" + BRIDGE_JS + "</script>").encode()
_HEAD = re.compile(rb"<head\b[^>]*>", re.I)
_HTML = re.compile(rb"<html\b[^>]*>", re.I)
_DOCTYPE = re.compile(rb"^\s*(?:\xef\xbb\xbf)?\s*<!doctype[^>]*>", re.I)


def inject(html: bytes) -> bytes:
    """The page with the bridge as the first script (it sees the page's own errors from the start)."""
    if b"data-aiiq-bridge" in html[:4096]:
        return html
    for rx in (_HEAD, _HTML, _DOCTYPE):
        m = rx.search(html, 0, 65536)
        if m:
            return html[:m.end()] + _TAG + html[m.end():]
    return _TAG + html
