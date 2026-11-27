/* Storefront behaviour: nav, sliders, carousels, gallery, quantity, add-to-cart, Meta Pixel mirror, chat tracking */
(function () {
  "use strict";
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var csrf = function () { var m = $('meta[name="csrf-token"]'); return m ? m.content : ""; };

  /* ---- toast ---- */
  var toastTimer;
  window.toast = function (msg, isError) {
    var t = $("#toast"); if (!t) return;
    t.textContent = msg; t.classList.toggle("is-error", !!isError); t.classList.add("is-show");
    clearTimeout(toastTimer); toastTimer = setTimeout(function () { t.classList.remove("is-show"); }, 2600);
  };

  /* ---- Meta Pixel mirror: fire the same event the server already logged (same eventID => de-duplicated) ---- */
  window.fireMeta = function (ev) {
    if (!ev || !window.fbq) return;
    window.fbq("track", ev.name, ev.data || {}, { eventID: ev.id });
  };
  try {
    var pe = $("#pending-events");
    if (pe) JSON.parse(pe.textContent || "[]").forEach(window.fireMeta);
  } catch (e) {}

  /* ---- mobile nav + filters ---- */
  var navBtn = $("[data-nav-toggle]"), nav = $("[data-nav]");
  if (navBtn && nav) navBtn.addEventListener("click", function () {
    var open = nav.classList.toggle("is-open"); navBtn.setAttribute("aria-expanded", open);
  });
  var ft = $("[data-filters-toggle]");
  if (ft) ft.addEventListener("click", function () { $("[data-filters]").classList.toggle("is-open"); });

  /* ---- hero slider ---- */
  $$("[data-hero]").forEach(function (root) {
    var track = $(".hero-track", root), slides = $$(".hero-slide", root), i = 0, timer;
    if (slides.length < 2) return;
    var dotsWrap = $("[data-hero-dots]", root);
    slides.forEach(function (_, n) {
      var b = document.createElement("button"); b.setAttribute("aria-label", "Go to slide " + (n + 1));
      b.addEventListener("click", function () { go(n, true); }); dotsWrap.appendChild(b);
    });
    function go(n, user) {
      i = (n + slides.length) % slides.length; track.style.transform = "translateX(-" + i * 100 + "%)";
      $$("button", dotsWrap).forEach(function (d, k) { d.classList.toggle("is-active", k === i); });
      if (user) restart();
    }
    function restart() { clearInterval(timer); if (!matchMedia("(prefers-reduced-motion: reduce)").matches) timer = setInterval(function () { go(i + 1); }, 6000); }
    $("[data-hero-prev]", root).addEventListener("click", function () { go(i - 1, true); });
    $("[data-hero-next]", root).addEventListener("click", function () { go(i + 1, true); });
    var x0 = null;
    root.addEventListener("touchstart", function (e) { x0 = e.touches[0].clientX; }, { passive: true });
    root.addEventListener("touchend", function (e) { if (x0 === null) return; var dx = e.changedTouches[0].clientX - x0; if (Math.abs(dx) > 40) go(i + (dx < 0 ? 1 : -1), true); x0 = null; });
    root.addEventListener("mouseenter", function () { clearInterval(timer); }); root.addEventListener("mouseleave", restart);
    go(0); restart();
  });

  /* ---- product carousels ---- */
  $$("[data-carousel]").forEach(function (c) {
    var id = c.getAttribute("data-carousel");
    function step(dir) { c.scrollBy({ left: dir * Math.max(240, c.clientWidth * 0.8), behavior: "smooth" }); }
    var p = $('[data-carousel-prev="' + id + '"]'), n = $('[data-carousel-next="' + id + '"]');
    if (p) p.addEventListener("click", function () { step(-1); }); if (n) n.addEventListener("click", function () { step(1); });
  });

  /* ---- product gallery (images + videos) ---- */
  $$("[data-gallery]").forEach(function (g) {
    var stage = $("[data-stage]", g);
    $$("[data-thumb]", g).forEach(function (t) {
      t.addEventListener("click", function () {
        $$("[data-thumb]", g).forEach(function (x) { x.classList.remove("is-active"); }); t.classList.add("is-active");
        var kind = t.dataset.kind, src = t.dataset.src, embed = t.dataset.embed, el;
        if (kind === "video") {
          if (embed) { el = document.createElement("iframe"); el.src = embed; el.allowFullscreen = true; el.title = "Product video"; }
          else { el = document.createElement("video"); el.src = src; el.controls = true; el.playsInline = true; el.autoplay = true; }
        } else { el = document.createElement("img"); el.src = src; el.alt = ""; }
        stage.innerHTML = ""; stage.appendChild(el);
      });
    });
  });

  /* ---- quantity stepper ---- */
  $$("[data-qty]").forEach(function (q) {
    var input = $("[data-qty-input]", q), max = parseInt(input.max || "99", 10);
    $("[data-qty-minus]", q).addEventListener("click", function () { input.value = Math.max(1, (+input.value || 1) - 1); });
    $("[data-qty-plus]", q).addEventListener("click", function () { input.value = Math.min(max, (+input.value || 1) + 1); });
  });

  /* ---- add to cart (AJAX) ---- */
  document.addEventListener("click", function (e) {
    var btn = e.target.closest("[data-add-to-cart]"); if (!btn) return;
    e.preventDefault();
    var qtyEl = btn.dataset.qtySource ? $(btn.dataset.qtySource) : null, qty = qtyEl ? qtyEl.value : 1;
    var body = new URLSearchParams({ qty: qty }), label = btn.textContent;
    btn.classList.add("is-loading");
    fetch(btn.dataset.url, { method: "POST", body: body, headers: { "X-CSRFToken": csrf(), "X-Requested-With": "XMLHttpRequest" }, credentials: "same-origin" })
      .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
      .then(function (res) {
        btn.classList.remove("is-loading");
        window.toast(res.d.message, !res.ok);
        var badge = $("[data-cart-count]");
        if (badge && res.d.count !== undefined) { badge.textContent = res.d.count; badge.hidden = !res.d.count; }
        if (res.ok) { window.fireMeta(res.d.event); btn.textContent = "Added ✓"; setTimeout(function () { btn.textContent = label; }, 1400); }
      })
      .catch(function () { btn.classList.remove("is-loading"); window.toast("Could not add to cart. Please try again.", true); });
  });

  /* ---- confirm destructive forms ---- */
  document.addEventListener("submit", function (e) {
    var msg = e.target.getAttribute && e.target.getAttribute("data-confirm");
    if (msg && !window.confirm(msg)) e.preventDefault();
  });

  /* ---- chat icon click => Meta "Contact" event (browser + server, same event id) ---- */
  $$("[data-chat]").forEach(function (a) {
    a.addEventListener("click", function () {
      var id = (window.crypto && crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random()).replace(/-/g, "");
      var channel = a.dataset.chat;
      window.fireMeta({ name: "Contact", id: id, data: { channel: channel } });
      fetch("/t/event/", { method: "POST", keepalive: true, credentials: "same-origin",
        headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
        body: JSON.stringify({ name: "Contact", event_id: id, channel: channel }) });
    });
  });
})();
