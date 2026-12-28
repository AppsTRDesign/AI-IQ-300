"""The tested sections of the web-design kit (page.py and template.py build pages from them): markup, icons, styles."""
from __future__ import annotations


def ic(name: str) -> str:
    return f'<svg class="i" aria-hidden="true"><use href="images/icons.svg#{name}"/></svg>'


# id: (what it is for, link label, icons it uses, markup)
SECTIONS: dict[str, tuple[str, str, list[str], str]] = {
    "hero": ("first screen: what it is and for whom, one more line, the main button, a picture of the thing itself", "", ["arrow-right"], """
<section class="wrap hero">
  <div>
    <span class="badge">[[short place or kind, e.g. Moda · coffee and cakes]]</span>
    <h1>[[what it is and for whom, under 10 words]]</h1>
    <p>[[one line more: what makes it this place]]</p>
    <div class="actions"><a class="btn" href="#[[main section id]]">[[main action]] {i_arrow-right}</a><a class="btn ghost" href="#[[second section id]]">[[second action]]</a></div>
  </div>
  <img src="images/hero.svg" alt="[[what the picture shows]]" width="800" height="600">
</section>"""),
    "menu": ("menu or price list in groups, prices aligned", "[[Menu]]", [], """
<section class="wrap" id="menu">
  <h2>[[Menu]]</h2>
  <div class="split">
    <div><h3>[[group 1, e.g. Coffee]]</h3>
      <dl class="prices">
        <div><dt>[[item]]</dt><dd>[[price]]</dd><p>[[one line about it]]</p></div>
        <div><dt>[[item]]</dt><dd>[[price]]</dd><p>[[one line about it]]</p></div>
        <div><dt>[[item]]</dt><dd>[[price]]</dd><p>[[one line about it]]</p></div>
      </dl></div>
    <div><h3>[[group 2, e.g. Cakes]]</h3>
      <dl class="prices">
        <div><dt>[[item]]</dt><dd>[[price]]</dd><p>[[one line about it]]</p></div>
        <div><dt>[[item]]</dt><dd>[[price]]</dd><p>[[one line about it]]</p></div>
        <div><dt>[[item]]</dt><dd>[[price]]</dd><p>[[one line about it]]</p></div>
      </dl></div>
  </div>
</section>"""),
    "cards": ("products, services or rooms as cards with a picture, a badge, a price", "[[Services]]", [], """
<section class="wrap" id="cards">
  <h2>[[Services]]</h2>
  <div class="grid">
    <a class="card" href="#booking"><img src="images/cards-1.svg" alt="[[what it shows]]" width="400" height="300" loading="lazy"><div class="in"><span class="badge">[[kind]]</span><h3>[[name]]</h3><p>[[one line of facts]]</p><p class="price">[[price]]</p></div></a>
    <a class="card" href="#booking"><img src="images/cards-2.svg" alt="[[what it shows]]" width="400" height="300" loading="lazy"><div class="in"><span class="badge">[[kind]]</span><h3>[[name]]</h3><p>[[one line of facts]]</p><p class="price">[[price]]</p></div></a>
    <a class="card" href="#booking"><img src="images/cards-3.svg" alt="[[what it shows]]" width="400" height="300" loading="lazy"><div class="in"><span class="badge">[[kind]]</span><h3>[[name]]</h3><p>[[one line of facts]]</p><p class="price">[[price]]</p></div></a>
  </div>
</section>"""),
    "about": ("the place and the people: a picture beside a few honest sentences and facts", "[[About]]", [], """
<section class="wrap split" id="about">
  <img src="images/about.svg" alt="[[what the picture shows]]" width="800" height="600" loading="lazy">
  <div><h2>[[About us]]</h2><p>[[two or three true sentences: since when, who, what they care about]]</p>
    <ul class="facts"><li><b>[[number or year]]</b> [[what it counts]]</li><li><b>[[number]]</b> [[what it counts]]</li></ul></div>
</section>"""),
    "steps": ("how it goes, in 3-4 numbered steps", "[[How it works]]", [], """
<section class="wrap" id="steps">
  <h2>[[How it works]]</h2>
  <ol class="steps">
    <li><h3>[[step]]</h3><p>[[one sentence]]</p></li>
    <li><h3>[[step]]</h3><p>[[one sentence]]</p></li>
    <li><h3>[[step]]</h3><p>[[one sentence]]</p></li>
  </ol>
</section>"""),
    "gallery": ("pictures of the place or the work, in a grid that keeps their shape", "[[Gallery]]", [], """
<section class="wrap" id="gallery">
  <h2>[[Gallery]]</h2>
  <div class="gallery">
    <img src="images/gallery-1.svg" alt="[[what it shows]]" width="600" height="450" loading="lazy">
    <img src="images/gallery-2.svg" alt="[[what it shows]]" width="600" height="450" loading="lazy">
    <img src="images/gallery-3.svg" alt="[[what it shows]]" width="600" height="450" loading="lazy">
    <img src="images/gallery-4.svg" alt="[[what it shows]]" width="600" height="450" loading="lazy">
  </div>
</section>"""),
    "hours": ("opening hours, address with a map link, phone", "[[Hours and address]]", ["clock", "map-pin", "phone"], """
<section class="wrap split" id="hours">
  <div><h2>[[Hours and address]]</h2>
    <dl class="hours"><dt>[[Monday-Friday]]</dt><dd>[[08:00-20:00]]</dd><dt>[[Saturday]]</dt><dd>[[09:00-22:00]]</dd><dt>[[Sunday]]</dt><dd>[[09:00-20:00]]</dd></dl></div>
  <div class="contact">
    <p>{i_map-pin} <a href="https://www.google.com/maps/search/?api=1&amp;query=[[address for the map, + between words]]" target="_blank" rel="noopener">[[street, number, district, city]]</a></p>
    <p>{i_phone} <a href="tel:[[+905551112233]]">[[0555 111 22 33]]</a></p>
    <p>{i_clock} [[today's hours or a note, e.g. kitchen closes 21:30]]</p>
  </div>
</section>"""),
    "faq": ("the questions people really ask, opening one by one", "[[Questions]]", [], """
<section class="wrap" id="faq">
  <h2>[[Questions]]</h2>
  <details><summary>[[question]]</summary><p>[[answer]]</p></details>
  <details><summary>[[question]]</summary><p>[[answer]]</p></details>
  <details><summary>[[question]]</summary><p>[[answer]]</p></details>
</section>"""),
    "booking": ("booking or contact form that checks itself and says what went wrong in words", "[[Booking]]", ["send"], """
<section class="wrap split" id="booking">
  <div><h2>[[Book a table]]</h2><p>[[what happens after sending, e.g. we confirm by phone within an hour]]</p></div>
  <form data-check novalidate data-done="[[what the visitor sees after sending]]">
    <div class="row">
      <div class="field"><label for="f-name">[[Name]]</label><input id="f-name" name="name" autocomplete="name" required data-msg="[[Write your name]]"></div>
      <div class="field"><label for="f-tel">[[Phone]]</label><input id="f-tel" name="tel" type="tel" autocomplete="tel" required data-msg="[[Write a phone number]]"></div>
    </div>
    <div class="row">
      <div class="field"><label for="f-date">[[Date]]</label><input id="f-date" name="date" type="date" required data-msg="[[Choose a day]]"></div>
      <div class="field"><label for="f-time">[[Time]]</label><input id="f-time" name="time" type="time" required data-msg="[[Choose a time]]"></div>
      <div class="field"><label for="f-n">[[People]]</label><input id="f-n" name="people" type="number" min="1" max="20" value="2" required data-msg="[[1 to 20 people]]"></div>
    </div>
    <div class="field"><label for="f-note">[[Note (optional)]]</label><textarea id="f-note" name="note"></textarea></div>
    <button class="btn" type="submit">{i_send} [[Send booking]]</button>
  </form>
</section>"""),
    "cta": ("one last call to act, on the brand colour", "", [], """
<section class="wrap"><div class="cta-band"><h2>[[one sentence that asks to act]]</h2><a class="btn" href="#[[section id]]">[[action]]</a></div></section>"""),
    # ---- first screens -------------------------------------------------------------------------------------------
    "hero-center": ("first screen in the middle: a product or service where words lead, the picture wide below", "", ["arrow-right"], """
<section class="wrap hero-center">
  <span class="badge">[[what is new or what kind, 2-4 words]]</span>
  <h1>[[what it is and for whom, under 10 words]]</h1>
  <p>[[one line more: the result people get]]</p>
  <div class="actions"><a class="btn" href="[[main link]]">[[main action]] {i_arrow-right}</a><a class="btn ghost" href="[[second link]]">[[second action]]</a></div>
  <img src="images/hero-wide.svg" alt="[[what the picture shows]]" width="1200" height="640">
</section>"""),
    "hero-full": ("first screen as one full-width picture with the words on it: hotel, restaurant, event, place", "", ["chevron-down"], """
<section class="hero-full">
  <img src="images/hero-wide.svg" alt="[[what the picture shows]]" width="1600" height="900" fetchpriority="high">
  <div class="wrap"><h1>[[what it is and for whom, under 10 words]]</h1><p>[[one line more]]</p>
    <div class="actions"><a class="btn" href="[[main link]]">[[main action]]</a></div></div>
</section>"""),
    "hero-search": ("first screen with a search over it: homes, rooms, jobs, courses, a large catalogue", "", ["search"], """
<section class="wrap hero-center">
  <h1>[[what can be found here, under 10 words]]</h1><p>[[how many and where, only true numbers]]</p>
  <form class="finder" role="search" action="[[list page].html]" method="get">
    <div class="field"><label for="q">[[What]]</label><input id="q" name="q" type="search" placeholder="[[an example]]"></div>
    <div class="field"><label for="where">[[Where]]</label><input id="where" name="where" placeholder="[[an example]]"></div>
    <div class="field"><label for="kind">[[Kind]]</label><select id="kind" name="kind"><option value="">[[Any]]</option><option>[[kind 1]]</option><option>[[kind 2]]</option></select></div>
    <button class="btn" type="submit">{i_search} [[Search]]</button>
  </form>
</section>"""),
    "page-head": ("the top of an inner page: where one is, the title, one line", "", ["chevron-right"], """
<section class="wrap page-head">
  <nav class="crumbs" aria-label="[[You are here]]"><a href="index.html">[[Home]]</a>{i_chevron-right}<span aria-current="page">[[this page]]</span></nav>
  <h1>[[page title]]</h1><p>[[one line about this page]]</p>
</section>"""),
    # ---- what it offers ------------------------------------------------------------------------------------------
    "features": ("what it does, in boxes of different size (the important one is large)", "[[Features]]", ["zap", "shield-check", "refresh-cw", "bar-chart-3"], """
<section class="wrap" id="features">
  <h2>[[what people can do with it]]</h2>
  <div class="bento">
    <article class="big"><h3>[[the most important thing]]</h3><p>[[two sentences: what it does and what that saves]]</p><img src="images/feature-1.svg" alt="[[what it shows]]" width="720" height="420" loading="lazy"></article>
    <article>{i_zap}<h3>[[second thing]]</h3><p>[[one sentence]]</p></article>
    <article>{i_shield-check}<h3>[[third thing]]</h3><p>[[one sentence]]</p></article>
    <article class="wide">{i_bar-chart-3}<h3>[[fourth thing]]</h3><p>[[one or two sentences]]</p></article>
  </div>
</section>"""),
    "rows": ("two or three things told one by one, picture and words changing sides", "[[How it helps]]", ["check"], """
<section class="wrap rows" id="rows">
  <div class="split"><div><h2>[[first thing]]</h2><p>[[two sentences]]</p><ul class="ticks"><li>{i_check}[[fact]]</li><li>{i_check}[[fact]]</li></ul></div><img src="images/row-1.svg" alt="[[what it shows]]" width="800" height="600" loading="lazy"></div>
  <div class="split"><div><h2>[[second thing]]</h2><p>[[two sentences]]</p><ul class="ticks"><li>{i_check}[[fact]]</li><li>{i_check}[[fact]]</li></ul></div><img src="images/row-2.svg" alt="[[what it shows]]" width="800" height="600" loading="lazy"></div>
</section>"""),
    "pricing": ("plans side by side with a monthly / yearly switch, the usual choice marked", "[[Pricing]]", ["check"], """
<section class="wrap" id="pricing">
  <h2>[[Pricing]]</h2>
  <fieldset class="seg" data-price-switch><legend class="sr">[[Billing]]</legend><label><input type="radio" name="bill" value="month" checked> [[Monthly]]</label><label><input type="radio" name="bill" value="year"> [[Yearly]]</label></fieldset>
  <div class="plans">
    <article><h3>[[plan 1]]</h3><p class="amount"><b data-month="[[0]]" data-year="[[0]]">[[0]]</b> [[currency / month]]</p><p>[[for whom]]</p><ul class="ticks"><li>{i_check}[[what is in it]]</li><li>{i_check}[[what is in it]]</li></ul><a class="btn ghost" href="[[link]]">[[Choose]]</a></article>
    <article class="best"><span class="badge">[[Most chosen]]</span><h3>[[plan 2]]</h3><p class="amount"><b data-month="[[0]]" data-year="[[0]]">[[0]]</b> [[currency / month]]</p><p>[[for whom]]</p><ul class="ticks"><li>{i_check}[[what is in it]]</li><li>{i_check}[[what is in it]]</li><li>{i_check}[[what is in it]]</li></ul><a class="btn" href="[[link]]">[[Choose]]</a></article>
    <article><h3>[[plan 3]]</h3><p class="amount"><b data-month="[[0]]" data-year="[[0]]">[[0]]</b> [[currency / month]]</p><p>[[for whom]]</p><ul class="ticks"><li>{i_check}[[what is in it]]</li><li>{i_check}[[what is in it]]</li></ul><a class="btn ghost" href="[[link]]">[[Choose]]</a></article>
  </div>
  <p class="muted">[[tax, cancelling, trial: the honest small print]]</p>
</section>"""),
    "compare": ("a table that compares plans or products line by line; on a phone it scrolls with its first column kept", "[[Compare]]", ["check", "minus"], """
<section class="wrap" id="compare">
  <h2>[[Compare]]</h2>
  <div class="scroll-x" tabindex="0" role="region" aria-label="[[Comparison table]]"><table class="cmp"><thead><tr><th scope="col">[[What]]</th><th scope="col">[[A]]</th><th scope="col">[[B]]</th><th scope="col">[[C]]</th></tr></thead>
    <tbody><tr><th scope="row">[[feature]]</th><td>{i_check}<span class="sr">[[yes]]</span></td><td>{i_check}<span class="sr">[[yes]]</span></td><td>{i_minus}<span class="sr">[[no]]</span></td></tr>
    <tr><th scope="row">[[limit]]</th><td>[[value]]</td><td>[[value]]</td><td>[[value]]</td></tr></tbody></table></div>
</section>"""),
    "stats": ("three or four true figures in one row", "", [], """
<section class="wrap"><dl class="stats"><div><dt>[[what it counts]]</dt><dd>[[true number]]</dd></div><div><dt>[[what it counts]]</dt><dd>[[true number]]</dd></div><div><dt>[[what it counts]]</dt><dd>[[true number]]</dd></div></dl></section>"""),
    "quotes": ("what customers really said, with name and source; leave the section out when there are none", "[[Reviews]]", ["star"], """
<section class="wrap" id="quotes">
  <h2>[[What customers say]]</h2>
  <div class="grid"><figure class="quote"><blockquote>[[a real quote the user gave]]</blockquote><figcaption><b>[[name]]</b> [[role or source, with a link]]</figcaption></figure><figure class="quote"><blockquote>[[a real quote the user gave]]</blockquote><figcaption><b>[[name]]</b> [[role or source]]</figcaption></figure></div>
</section>"""),
    "logos": ("names or logos of real partners, brands or certificates", "", [], """
<section class="wrap logos" aria-label="[[Partners]]"><p>[[Works with / Trusted by]]</p><ul><li>[[name]]</li><li>[[name]]</li><li>[[name]]</li><li>[[name]]</li></ul></section>"""),
    "team": ("the people: picture, name, what they do", "[[Team]]", [], """
<section class="wrap" id="team">
  <h2>[[Team]]</h2>
  <ul class="people"><li><img src="images/person-1.svg" alt="" width="320" height="360" loading="lazy"><h3>[[name]]</h3><p>[[what they do]]</p></li><li><img src="images/person-2.svg" alt="" width="320" height="360" loading="lazy"><h3>[[name]]</h3><p>[[what they do]]</p></li><li><img src="images/person-3.svg" alt="" width="320" height="360" loading="lazy"><h3>[[name]]</h3><p>[[what they do]]</p></li></ul>
</section>"""),
    "work": ("finished work as large pictures with one line each: agency, builder, architect, photographer", "[[Work]]", ["arrow-up-right"], """
<section class="wrap" id="work">
  <h2>[[Work]]</h2>
  <div class="work"><a href="[[link]]"><img src="images/work-1.svg" alt="[[what it shows]]" width="900" height="600" loading="lazy"><span><b>[[project]]</b> [[what was done, year]] {i_arrow-up-right}</span></a><a href="[[link]]"><img src="images/work-2.svg" alt="[[what it shows]]" width="900" height="600" loading="lazy"><span><b>[[project]]</b> [[what was done, year]] {i_arrow-up-right}</span></a><a href="[[link]]"><img src="images/work-3.svg" alt="[[what it shows]]" width="900" height="600" loading="lazy"><span><b>[[project]]</b> [[what was done, year]] {i_arrow-up-right}</span></a></div>
</section>"""),
    "timeline": ("a history, a programme of a day or a course plan, along one line", "[[Programme]]", [], """
<section class="wrap" id="timeline">
  <h2>[[Programme]]</h2>
  <ol class="timeline"><li><time>[[time or year]]</time><h3>[[what]]</h3><p>[[one sentence]]</p></li><li><time>[[time or year]]</time><h3>[[what]]</h3><p>[[one sentence]]</p></li><li><time>[[time or year]]</time><h3>[[what]]</h3><p>[[one sentence]]</p></li></ol>
</section>"""),
    "events": ("coming dates as rows: day, what, where, a button", "[[Dates]]", ["calendar"], """
<section class="wrap" id="events">
  <h2>[[Coming dates]]</h2>
  <ul class="dates"><li><time datetime="[[2027-01-15]]"><b>[[15]]</b>[[Jan]]</time><div><h3>[[what]]</h3><p>[[where, from when]]</p></div><a class="btn ghost" href="[[link]]">[[Tickets]]</a></li><li><time datetime="[[2027-01-22]]"><b>[[22]]</b>[[Jan]]</time><div><h3>[[what]]</h3><p>[[where, from when]]</p></div><a class="btn ghost" href="[[link]]">[[Tickets]]</a></li></ul>
</section>"""),
    "posts": ("articles or news: one large, the others in a list", "[[Articles]]", [], """
<section class="wrap" id="posts">
  <h2>[[Articles]]</h2>
  <div class="posts"><a class="lead" href="[[article.html]]"><img src="images/post-1.svg" alt="" width="900" height="560" loading="lazy"><p class="muted">[[date · topic]]</p><h3>[[title]]</h3><p>[[two lines]]</p></a>
  <ul><li><a href="[[article.html]]"><p class="muted">[[date · topic]]</p><h3>[[title]]</h3></a></li><li><a href="[[article.html]]"><p class="muted">[[date · topic]]</p><h3>[[title]]</h3></a></li><li><a href="[[article.html]]"><p class="muted">[[date · topic]]</p><h3>[[title]]</h3></a></li></ul></div>
</section>"""),
    "article": ("a text to read: right line length, contents beside it, pictures with captions", "", [], """
<article class="wrap read" id="article">
  <aside class="toc"><b>[[On this page]]</b><nav><a href="#s1">[[part 1]]</a><a href="#s2">[[part 2]]</a></nav></aside>
  <div class="prose"><p class="lead">[[the first paragraph says the answer]]</p><h2 id="s1">[[part 1]]</h2><p>[[text]]</p><figure><img src="images/article-1.svg" alt="[[what it shows]]" width="1000" height="560" loading="lazy"><figcaption>[[caption]]</figcaption></figure><h2 id="s2">[[part 2]]</h2><p>[[text]]</p><blockquote>[[one sentence worth standing alone]]</blockquote></div>
</article>"""),
    # ---- shop ----------------------------------------------------------------------------------------------------
    "products": ("shop list: filters beside it (a drawer on a phone), sorting, number of results, products that go into the cart", "[[Products]]", ["sliders-horizontal", "shopping-bag"], """
<section class="wrap shop" id="products" data-shop>
  <div class="shop-bar"><h2>[[Products]]</h2><output data-count></output><button class="btn ghost filters-btn" type="button" popovertarget="filters">{i_sliders-horizontal} [[Filters]]</button>
    <label class="inline">[[Sort]] <select data-sort><option value="">[[Featured]]</option><option value="price">[[Price: low to high]]</option><option value="-price">[[Price: high to low]]</option></select></label></div>
  <div class="shop-body"><form class="filters" id="filters" popover data-filters><fieldset><legend>[[Kind]]</legend><label><input type="checkbox" name="kind" value="a"> [[kind a]]</label><label><input type="checkbox" name="kind" value="b"> [[kind b]]</label></fieldset><button class="btn ghost" type="reset">[[Clear]]</button></form>
  <div class="grid" data-items>
    <article class="card" data-id="p1" data-kind="a" data-price="100" data-name="[[product 1]]"><a href="product.html"><img src="images/product-1.svg" alt="[[what it shows]]" width="600" height="600" loading="lazy"></a><div class="in"><h2 class="h3"><a href="product.html">[[product 1]]</a></h2><p class="price">[[100]]</p><button class="btn" type="button" data-add>{i_shopping-bag} [[Add to cart]]</button></div></article>
    <article class="card" data-id="p2" data-kind="b" data-price="140" data-name="[[product 2]]"><a href="product.html"><img src="images/product-2.svg" alt="[[what it shows]]" width="600" height="600" loading="lazy"></a><div class="in"><h2 class="h3"><a href="product.html">[[product 2]]</a></h2><p class="price">[[140]]</p><button class="btn" type="button" data-add>{i_shopping-bag} [[Add to cart]]</button></div></article>
    <article class="card" data-id="p3" data-kind="a" data-price="80" data-name="[[product 3]]"><a href="product.html"><img src="images/product-3.svg" alt="[[what it shows]]" width="600" height="600" loading="lazy"></a><div class="in"><h2 class="h3"><a href="product.html">[[product 3]]</a></h2><p class="price">[[80]]</p><button class="btn" type="button" data-add>{i_shopping-bag} [[Add to cart]]</button></div></article>
  </div></div>
  <div class="empty" data-empty hidden><p>[[Nothing fits these filters]]</p></div>
</section>"""),
    "product": ("one product: pictures, name, price, choices, amount, delivery facts, details that open", "", ["truck", "rotate-ccw", "shopping-bag"], """
<section class="wrap split product" id="product">
  <div class="shots"><img src="images/product-1.svg" alt="[[what it shows]]" width="900" height="900" fetchpriority="high"><div><img src="images/product-2.svg" alt="[[second view]]" width="300" height="300"><img src="images/product-3.svg" alt="[[third view]]" width="300" height="300"></div></div>
  <div class="card-less" data-id="p1" data-price="100" data-name="[[product 1]]"><h1>[[product 1]]</h1><p class="amount"><b>[[100]]</b></p><p>[[two sentences: what it is, what it is made of]]</p>
    <fieldset class="seg"><legend>[[Size]]</legend><label><input type="radio" name="size" value="S" checked> S</label><label><input type="radio" name="size" value="M"> M</label><label><input type="radio" name="size" value="L"> L</label></fieldset>
    <div class="buy"><label class="inline">[[Amount]] <input type="number" min="1" max="99" value="1" data-amount></label><button class="btn" type="button" data-add>{i_shopping-bag} [[Add to cart]]</button></div>
    <ul class="ticks"><li>{i_truck}[[delivery time and cost]]</li><li>{i_rotate-ccw}[[return right]]</li></ul>
    <details open><summary>[[Details]]</summary><p>[[measures, material, care]]</p></details><details><summary>[[Delivery and returns]]</summary><p>[[text]]</p></details></div>
</section>"""),
    "cart": ("the cart, kept in the browser: amounts, removing, sum, empty state", "", ["trash-2"], """
<section class="wrap" id="cart" data-cart data-t-remove="[[Remove]]" data-t-amount="[[Amount]]">
  <h1>[[Cart]]</h1>
  <div class="cart"><ul data-lines></ul><aside class="sum"><dl><dt>[[Subtotal]]</dt><dd data-sum>0</dd><dt>[[Delivery]]</dt><dd>[[cost or free from]]</dd></dl><a class="btn" href="checkout.html">[[Go to checkout]]</a></aside></div>
  <div class="empty" data-empty hidden><p>[[Your cart is empty]]</p><a class="btn" href="products.html">[[See products]]</a></div>
</section>"""),
    "checkout": ("checkout in one page: contact, address, delivery, payment choice, the order beside it", "", ["lock"], """
<section class="wrap" id="checkout"><h1>[[Checkout]]</h1>
  <div class="cart" data-cart><form data-check novalidate data-done="[[Order received]]">
    <fieldset><legend>[[Contact]]</legend><div class="field"><label for="c-mail">[[E-mail]]</label><input id="c-mail" name="email" type="email" autocomplete="email" required data-msg="[[Write a valid e-mail]]"></div><div class="field"><label for="c-tel">[[Phone]]</label><input id="c-tel" name="tel" type="tel" autocomplete="tel" required data-msg="[[Write a phone number]]"></div></fieldset>
    <fieldset><legend>[[Address]]</legend><div class="field"><label for="c-name">[[Name]]</label><input id="c-name" name="name" autocomplete="name" required data-msg="[[Write your name]]"></div><div class="field"><label for="c-adr">[[Address]]</label><textarea id="c-adr" name="address" autocomplete="street-address" required data-msg="[[Write the address]]"></textarea></div><div class="row"><div class="field"><label for="c-zip">[[Post code]]</label><input id="c-zip" name="zip" autocomplete="postal-code" inputmode="numeric" required data-msg="[[Write the post code]]"></div><div class="field"><label for="c-city">[[City]]</label><input id="c-city" name="city" autocomplete="address-level2" required data-msg="[[Write the city]]"></div></div></fieldset>
    <fieldset><legend>[[Payment]]</legend><label class="pick"><input type="radio" name="pay" value="card" checked> [[Card, on the payment provider's page]]</label><label class="pick"><input type="radio" name="pay" value="transfer"> [[Bank transfer]]</label></fieldset>
    <button class="btn" type="submit">{i_lock} [[Place order]]</button></form>
  <aside class="sum"><h2>[[Your order]]</h2><ul data-lines data-short></ul><dl><dt>[[Total]]</dt><dd data-sum>0</dd></dl></aside></div>
</section>"""),
    # ---- getting in touch ----------------------------------------------------------------------------------------
    "contact": ("contact: a short form beside phone, mail, address", "[[Contact]]", ["mail", "phone", "map-pin", "send"], """
<section class="wrap split" id="contact">
  <div class="contact"><h2>[[Contact]]</h2><p>{i_phone} <a href="tel:[[+905551112233]]">[[0555 111 22 33]]</a></p><p>{i_mail} <a href="mailto:[[mail]]">[[mail]]</a></p><p>{i_map-pin} [[address]]</p></div>
  <form data-check novalidate data-done="[[what the visitor sees after sending]]"><div class="field"><label for="k-name">[[Name]]</label><input id="k-name" name="name" autocomplete="name" required data-msg="[[Write your name]]"></div><div class="field"><label for="k-mail">[[E-mail]]</label><input id="k-mail" name="email" type="email" autocomplete="email" required data-msg="[[Write a valid e-mail]]"></div><div class="field"><label for="k-msg">[[Message]]</label><textarea id="k-msg" name="message" required data-msg="[[Write your message]]"></textarea></div><button class="btn" type="submit">{i_send} [[Send]]</button></form>
</section>"""),
    "newsletter": ("one field for news by mail, with what comes and how often", "", ["mail"], """
<section class="wrap"><form class="news" data-check novalidate data-done="[[Check your inbox to confirm]]"><div><h2>[[what they get]]</h2><p>[[how often, and that it can be left at any time]]</p></div><div class="field"><label for="n-mail">[[E-mail]]</label><input id="n-mail" name="email" type="email" autocomplete="email" required data-msg="[[Write a valid e-mail]]"></div><button class="btn" type="submit">[[Subscribe]]</button></form></section>"""),
    "video": ("one film with its picture first; it loads only when played", "[[Film]]", ["play"], """
<section class="wrap" id="video"><h2>[[Film]]</h2><video controls preload="none" playsinline poster="images/video.svg" width="1280" height="720"><source src="[[media/film.mp4]]" type="video/mp4"><track kind="captions" src="[[media/film.vtt]]" srclang="[[tr]]" label="[[Türkçe]]"></video></section>"""),
    "downloads": ("files or shop badges with version and size", "[[Download]]", ["download"], """
<section class="wrap" id="downloads"><h2>[[Download]]</h2><ul class="files"><li><div><b>[[file or system]]</b><p class="muted">[[version, size, date]]</p></div><a class="btn" href="[[file]]" download>{i_download} [[Download]]</a></li><li><div><b>[[file or system]]</b><p class="muted">[[version, size, date]]</p></div><a class="btn ghost" href="[[file]]" download>{i_download} [[Download]]</a></li></ul></section>"""),
    "jobs": ("open positions as rows", "[[Jobs]]", ["arrow-right"], """
<section class="wrap" id="jobs"><h2>[[Open positions]]</h2><ul class="files"><li><div><b>[[position]]</b><p class="muted">[[place, full / part time]]</p></div><a class="btn ghost" href="[[link]]">[[Details]] {i_arrow-right}</a></li></ul></section>"""),
}
EXTRA_CSS = """/* page.py sections: price lists, facts, gallery, contact lines, call band */
.prices{margin:0}.prices>div{display:grid;grid-template-columns:1fr auto;gap:2px 16px;padding:12px 0;border-bottom:1px dashed var(--line)}
.prices dt{display:flex;align-items:baseline;gap:8px;font-weight:600}.prices dt::after{content:"";flex:1;min-width:16px;border-bottom:2px dotted var(--line)}.prices dd{margin:0;font-weight:700;font-variant-numeric:tabular-nums}.prices p{grid-column:1/-1;margin:0;color:var(--muted);font-size:.92rem}
.facts{display:flex;gap:32px;flex-wrap:wrap;padding:0;list-style:none}.facts b{display:block;font:700 1.8rem var(--display);color:var(--brand-text,var(--brand))}
.gallery{display:grid;gap:12px;grid-template-columns:repeat(auto-fill,minmax(min(240px,100%),1fr))}.gallery:has(>:nth-child(4):last-child){grid-template-columns:1fr 1fr}.gallery img{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:var(--r-s)}
.contact p{display:flex;gap:10px;align-items:center}.contact .i{color:var(--brand-text,var(--brand))}
.cta-band{display:flex;flex-wrap:wrap;gap:16px 32px;align-items:center;justify-content:space-between;padding:32px;border-radius:var(--r);background:var(--brand);color:var(--on-brand)}
.cta-band h2{margin:0}.cta-band .btn{background:var(--on-brand);color:var(--brand)}
.i{display:inline-block;width:1.25em;height:1.25em;flex:none;fill:none;stroke:currentColor;stroke-width:var(--icon-stroke,1.75);stroke-linecap:round;stroke-linejoin:round;vertical-align:-.2em}
.theme{position:fixed;right:16px;bottom:16px;z-index:20;width:44px;padding:0;border-radius:50%;background:var(--card)}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.hero-center{display:grid;justify-items:center;text-align:center;gap:16px;padding-top:72px}.hero-center h1{max-width:18ch;margin:0}.hero-center p{max-width:56ch;margin:0;font-size:1.15rem;color:var(--muted)}.hero-center .actions{display:flex;gap:12px;flex-wrap:wrap;justify-content:center}.hero-center>img{margin-top:32px;border-radius:var(--r);width:100%}
.hero-full{position:relative;display:grid;align-items:end;min-height:min(86svh,820px);padding:0;overflow:clip}.hero-full>img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}.hero-full::after{content:"";position:absolute;inset:0;background:linear-gradient(to top,#000000b8,#0000 70%)}.hero-full .wrap{position:relative;z-index:1;padding:64px 0;color:#fff}.hero-full h1{max-width:16ch}.hero-full p{font-size:1.2rem;max-width:52ch}
.finder{display:grid;gap:12px;align-items:end;width:100%;max-width:920px;margin-top:16px;padding:16px;text-align:start;background:var(--card);border:1px solid var(--line);border-radius:var(--r);box-shadow:var(--sh);grid-template-columns:repeat(auto-fit,minmax(min(180px,100%),1fr))}.finder .field{margin:0}
.page-head{padding-bottom:16px}.page-head h1{margin-bottom:.25em}.page-head>p{color:var(--muted);font-size:1.1rem;max-width:60ch}.crumbs{display:flex;align-items:center;gap:6px;margin-bottom:20px;font-size:.9rem;color:var(--muted)}.crumbs a{padding:6px 0;color:inherit}.crumbs .i{width:1em;height:1em}
.bento{display:grid;gap:16px}.bento article{padding:24px;border:1px solid var(--line);border-radius:var(--r);background:var(--card)}.bento h3{margin:12px 0 6px}.bento p{margin:0;color:var(--muted)}.bento .i{width:28px;height:28px;color:var(--brand-text,var(--brand))}.bento img{margin-top:20px;border-radius:var(--r-s)}
@media(min-width:800px){.bento{grid-template-columns:repeat(4,1fr)}.bento article{grid-column:span 2}.bento .big{grid-row:span 2}.bento .wide{grid-column:span 2}}
.rows{display:grid;gap:72px}.rows .split{align-items:center}.rows img{border-radius:var(--r)}@media(min-width:900px){.rows .split:nth-child(even)>div{order:2}}
.ticks{display:grid;gap:10px;margin:0 0 20px;padding:0;list-style:none}.ticks li{display:flex;gap:10px;align-items:flex-start}.ticks .i{margin-top:.2em;color:var(--brand-text,var(--brand))}
.seg{display:inline-flex;gap:4px;margin:0 0 24px;padding:4px;border:1px solid var(--line);border-radius:99px;background:var(--card)}.seg legend{float:left;padding:0 8px;line-height:44px;font-weight:600}.seg label{display:grid;place-items:center;min-height:44px;margin:0;padding:0 18px;border-radius:99px;cursor:pointer}.seg input{position:absolute;opacity:0}.seg label:has(:checked){background:var(--brand);color:var(--on-brand)}.seg label:has(:focus-visible){outline:3px solid color-mix(in srgb,var(--brand) 40%,transparent)}
.plans{display:grid;gap:20px;align-items:start;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr))}.plans article{display:grid;gap:8px;padding:28px;border:1px solid var(--line);border-radius:var(--r);background:var(--card)}.plans .best{border:2px solid var(--brand)}.plans .badge{justify-self:start}.plans h3,.plans p{margin:0}.amount b{font:700 2.2rem/1.1 var(--display);font-variant-numeric:tabular-nums}.plans .ticks{margin:12px 0}
.scroll-x{position:relative;overflow-x:auto}.cmp{width:100%;border-collapse:collapse}.cmp th,.cmp td{padding:14px 16px;border-bottom:1px solid var(--line);text-align:center;white-space:nowrap}.cmp th:first-child{position:sticky;left:0;text-align:start;background:var(--bg);white-space:normal;min-width:140px}
.stats{display:grid;gap:24px;margin:0;padding:32px 0;border-block:1px solid var(--line);grid-template-columns:repeat(auto-fit,minmax(150px,1fr))}.stats div{display:flex;flex-direction:column-reverse}.stats dt{color:var(--muted)}.stats dd{margin:0;font:700 clamp(2rem,4vw,3rem)/1.1 var(--display);font-variant-numeric:tabular-nums}
.quote{margin:0;padding:24px;border:1px solid var(--line);border-radius:var(--r);background:var(--card)}.quote blockquote{margin:0 0 16px;font-size:1.1rem}.quote figcaption{color:var(--muted)}.quote b{display:block;color:var(--ink)}
.logos{display:flex;flex-wrap:wrap;gap:12px 32px;align-items:center;padding:24px 0;color:var(--muted)}.logos p{margin:0}.logos ul{display:flex;flex-wrap:wrap;gap:12px 32px;margin:0;padding:0;list-style:none;font-weight:700;font-size:1.1rem}
.people{display:grid;gap:24px;margin:0;padding:0;list-style:none;grid-template-columns:repeat(auto-fit,minmax(min(200px,100%),1fr))}.people img{width:100%;aspect-ratio:8/9;object-fit:cover;border-radius:var(--r)}.people h3{margin:14px 0 2px}.people p{margin:0;color:var(--muted)}
.work{display:grid;gap:28px 20px}.work a{color:inherit;text-decoration:none}.work img{width:100%;aspect-ratio:3/2;object-fit:cover;border-radius:var(--r)}.work span{display:block;padding-top:12px;color:var(--muted)}.work b{color:var(--ink)}@media(min-width:800px){.work{grid-template-columns:1fr 1fr}.work a:first-child{grid-column:1/-1}.work a:first-child img{aspect-ratio:21/9}}
.timeline{margin:0;padding:0 0 0 24px;border-left:2px solid var(--line);list-style:none}.timeline li{position:relative;padding:0 0 28px}.timeline li::before{content:"";position:absolute;left:-31px;top:.5em;width:12px;height:12px;border-radius:50%;background:var(--brand)}.timeline time{font-weight:700;color:var(--brand-text,var(--brand));font-variant-numeric:tabular-nums}.timeline h3,.timeline p{margin:2px 0}
.dates,.files{margin:0;padding:0;list-style:none}.dates li,.files li{display:flex;flex-wrap:wrap;gap:12px 24px;align-items:center;padding:18px 0;border-bottom:1px solid var(--line)}.dates li>div,.files li>div{flex:1 1 200px}.dates time{min-width:56px;text-align:center;color:var(--muted)}.dates time b{display:block;font:700 1.8rem/1 var(--display);color:var(--ink)}.dates h3,.dates p,.files p{margin:0}
.posts{display:grid;gap:32px}.posts a{color:inherit;text-decoration:none}.posts a:hover h3{text-decoration:underline;text-underline-offset:4px}.posts img{width:100%;border-radius:var(--r)}.posts .lead h3{font-size:1.7rem}.posts p{margin:12px 0 4px}.posts ul{margin:0;padding:0;list-style:none}.posts li{padding:0 0 16px;border-bottom:1px solid var(--line)}@media(min-width:900px){.posts{grid-template-columns:1.6fr 1fr}}
.read{display:grid;gap:32px;padding-block:32px}.prose{max-width:68ch;font-size:1.08rem;line-height:1.75}.prose .lead{font-size:1.3rem;line-height:1.55}.prose h2{margin-top:1.6em;scroll-margin-top:88px}.prose figure{margin:28px 0}.prose figure img{border-radius:var(--r-s)}figcaption{font-size:.9rem;color:var(--muted)}.prose blockquote{margin:28px 0;padding-left:20px;border-left:3px solid var(--accent);font:500 1.35rem/1.4 var(--display)}.toc nav{display:grid;gap:8px;margin-top:8px}.toc a{padding:4px 0;color:var(--muted);text-decoration:none}@media(min-width:1000px){.read{grid-template-columns:200px 1fr;gap:64px}.toc{position:sticky;top:96px;align-self:start}}
.shop-bar{display:flex;flex-wrap:wrap;gap:12px 20px;align-items:center;margin-bottom:20px}.shop-bar h2{margin:0}.shop-bar output{flex:1;color:var(--muted)}.inline{display:inline-flex;align-items:center;gap:8px;margin:0}.inline select,.inline input{width:auto}.card h3 a{color:inherit;text-decoration:none}.shop .card img{aspect-ratio:1}.shop .btn{width:100%}.shop-bar .btn{width:auto}
.filters fieldset,#checkout fieldset{margin:0 0 20px;padding:0;border:0}.filters legend,#checkout legend{padding:0 0 8px;font-weight:700}#checkout legend{font-size:1.2rem}.filters label{display:flex;gap:10px;align-items:center;min-height:36px;font-weight:400}
@media(min-width:900px){.shop-body{display:grid;grid-template-columns:200px 1fr;gap:32px}.filters[popover]{display:block;position:static;width:auto;margin:0;padding:0;border:0;background:none;color:inherit}.filters-btn{display:none}}
@media(max-width:899px){.filters[popover]{inset:auto 0 0 0;width:100%;max-width:none;margin:0;padding:24px;border:0;border-radius:var(--r) var(--r) 0 0;background:var(--card);color:inherit;box-shadow:var(--sh)}.filters::backdrop{background:#0007}}
.shots{display:grid;gap:12px}.shots img{width:100%;border-radius:var(--r);object-fit:cover}.shots>div{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.buy{display:flex;flex-wrap:wrap;gap:12px;margin:8px 0 24px}.buy input{width:80px}.buy .btn{flex:1 1 200px}.product .seg{display:flex;width:fit-content;border-radius:var(--r-s)}.product .seg label{border-radius:8px}
.cart{display:grid;gap:32px}.cart ul{margin:0;padding:0;list-style:none}.cart li{display:grid;grid-template-columns:1fr auto auto;gap:12px;align-items:center;padding:16px 0;border-bottom:1px solid var(--line)}.cart li input{width:76px}.sum{align-self:start;padding:24px;border:1px solid var(--line);border-radius:var(--r);background:var(--card)}.sum dl{display:grid;grid-template-columns:1fr auto;gap:8px;margin:0 0 16px}.sum dd{margin:0;font-weight:700;font-variant-numeric:tabular-nums}.sum .btn{width:100%}@media(min-width:900px){.cart{grid-template-columns:1fr 340px}}
.link-btn{border:0;background:none;color:var(--muted);font:inherit;text-decoration:underline;cursor:pointer;min-height:44px}.pick{display:flex;gap:10px;align-items:center;min-height:48px;padding:0 14px;border:1px solid var(--line);border-radius:var(--r-s);font-weight:400}.pick:has(:checked){border-color:var(--brand)}
.news{display:grid;gap:16px 32px;align-items:end;padding:32px;border-radius:var(--r);background:color-mix(in srgb,var(--brand) 8%,var(--card))}.news h2,.news p,.news .field{margin:0}@media(min-width:800px){.news{grid-template-columns:1.4fr 1fr auto}}
.top .cart-link{position:relative;display:inline-grid;place-items:center;width:44px;height:44px;color:var(--ink)}.cart-link output{position:absolute;top:2px;right:0;min-width:18px;padding:0 5px;border-radius:9px;background:var(--brand);color:var(--on-brand);font-size:12px;line-height:18px;text-align:center}.cart-link output:empty{display:none}
"""
