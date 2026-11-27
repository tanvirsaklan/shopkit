/* Live search suggestions. Starts after SEARCH_MIN_CHARS characters (default 3, set in .env). */
(function () {
  "use strict";
  var form = document.querySelector("[data-search]"); if (!form) return;
  var input = form.querySelector("input[name=q]"), list = form.querySelector(".suggest");
  var min = (window.SHOP_CFG && window.SHOP_CFG.minChars) || 3, cur = (window.SHOP_CFG && window.SHOP_CFG.currency) || "";
  var timer, ctrl, active = -1;
  function money(n) { return cur + Number(n).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function esc(s) { var d = document.createElement("div"); d.textContent = s; return d.innerHTML; }
  function close() { list.hidden = true; active = -1; input.setAttribute("aria-expanded", "false"); }
  function render(data, q) {
    if (!data.results.length) { list.innerHTML = '<li class="suggest__msg">No products match “' + esc(q) + '”.</li>'; list.hidden = false; return; }
    list.innerHTML = data.results.map(function (r) {
      return '<li role="option"><a href="' + r.url + '"><img src="' + r.image + '" alt="" loading="lazy">' +
        '<span class="suggest__name">' + esc(r.name) + '<small>' + esc(r.category) + (r.in_stock ? "" : " · Sold out") + '</small></span>' +
        '<span class="suggest__price">' + money(r.price) + (r.old_price ? "<s>" + money(r.old_price) + "</s>" : "") + "</span></a></li>";
    }).join("") + '<li class="suggest__all"><a href="' + form.action + "?q=" + encodeURIComponent(q) + '">See all results</a></li>';
    list.hidden = false; active = -1;
  }
  input.addEventListener("input", function () {
    clearTimeout(timer); var q = input.value.trim();
    if (q.length < min) { close(); return; }
    timer = setTimeout(function () {
      if (ctrl) ctrl.abort(); ctrl = new AbortController();
      fetch("/search/suggest/?q=" + encodeURIComponent(q), { signal: ctrl.signal, credentials: "same-origin" })
        .then(function (r) { return r.json(); }).then(function (d) { if (input.value.trim() === q) render(d, q); }).catch(function () {});
    }, 180);
  });
  input.addEventListener("keydown", function (e) {
    var items = [].slice.call(list.querySelectorAll("li:not(.suggest__msg)"));
    if (list.hidden || !items.length) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault(); active = (active + (e.key === "ArrowDown" ? 1 : -1) + items.length) % items.length;
      items.forEach(function (li, i) { li.classList.toggle("is-active", i === active); });
    } else if (e.key === "Enter" && active > -1) { e.preventDefault(); items[active].querySelector("a").click(); }
    else if (e.key === "Escape") close();
  });
  document.addEventListener("click", function (e) { if (!form.contains(e.target)) close(); });
  input.addEventListener("focus", function () { if (list.innerHTML && input.value.trim().length >= min) list.hidden = false; });
})();
