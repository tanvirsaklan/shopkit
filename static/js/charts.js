/* Dashboard charts (Chart.js). Data comes from {{ data|json_script:"dash-data" }}. Colours follow main.css tokens. */
(function () {
  "use strict";
  if (!window.Chart) return;
  var data = JSON.parse(document.getElementById("dash-data").textContent);
  var page = document.currentScript ? document.currentScript.dataset.page : "";
  var css = getComputedStyle(document.documentElement);
  var pal = [1, 2, 3, 4, 5, 6].map(function (i) { return css.getPropertyValue("--chart-" + i).trim(); });
  var text = css.getPropertyValue("--muted").trim(), grid = css.getPropertyValue("--border").trim();
  Chart.defaults.font.family = css.getPropertyValue("--font-body").trim() || "system-ui";
  Chart.defaults.color = text; Chart.defaults.maintainAspectRatio = false;
  var cur = (window.SHOP_CFG && SHOP_CFG.currency) || "";

  function mk(id, cfg) { var el = document.getElementById(id); if (el) return new Chart(el, cfg); }
  function empty(d) { return !d || !d.length || d.every(function (v) { return !v; }); }
  var noGrid = { grid: { display: false } }, softGrid = { grid: { color: grid }, beginAtZero: true };
  var money = function (v) { return cur + Number(v).toLocaleString(); };

  function donut(id, d) {
    if (empty(d.values)) { note(id); return; }
    mk(id, { type: "doughnut", data: { labels: d.labels, datasets: [{ data: d.values, backgroundColor: pal, borderWidth: 0 }] },
      options: { cutout: "62%", plugins: { legend: { position: "bottom", labels: { boxWidth: 10 } } } } });
  }
  function bars(id, d, horizontal, fmt) {
    if (empty(d.values)) { note(id); return; }
    mk(id, { type: "bar", data: { labels: d.labels, datasets: [{ data: d.values, backgroundColor: pal[0], borderRadius: 6 }] },
      options: { indexAxis: horizontal ? "y" : "x", plugins: { legend: { display: false },
        tooltip: { callbacks: { label: function (c) { return fmt ? fmt(c.parsed[horizontal ? "x" : "y"]) : c.parsed[horizontal ? "x" : "y"]; } } } },
        scales: horizontal ? { x: softGrid, y: noGrid } : { x: noGrid, y: softGrid } } });
  }
  function note(id) {
    var box = document.getElementById(id).parentNode;
    box.innerHTML = '<p class="muted center" style="padding-top:5rem">No data for this period yet.</p>';
  }
  function lines(id, labels, sets) {
    mk(id, { type: "line", data: { labels: labels, datasets: sets.map(function (s, i) {
        return { label: s.label, data: s.data, borderColor: pal[i], backgroundColor: pal[i] + "22", fill: i === 0, tension: .35, pointRadius: 0, pointHoverRadius: 4, yAxisID: s.axis || "y" };
      }) },
      options: { interaction: { mode: "index", intersect: false }, plugins: { legend: { position: "bottom", labels: { boxWidth: 10 } } },
        scales: { x: Object.assign({ ticks: { maxTicksLimit: 10 } }, noGrid), y: softGrid,
          y1: { position: "right", beginAtZero: true, grid: { display: false }, display: sets.some(function (s) { return s.axis === "y1"; }) } } } });
  }

  if (page === "overview") {
    lines("c-revenue", data.revenue.labels, [{ label: "Revenue", data: data.revenue.values }, { label: "Orders", data: data.revenue.orders, axis: "y1" }]);
    donut("c-status", data.status);
    bars("c-top", data.top_products, true, money);
    donut("c-sources", data.sources);
    bars("c-cats", data.categories, false, money);
  } else {
    lines("c-traffic", data.traffic.labels, [{ label: "Page views", data: data.traffic.pageviews }, { label: "Visitors", data: data.traffic.visitors }]);
    bars("c-funnel", data.funnel, true);
    donut("c-src", data.sources);
    donut("c-chat", data.chat);
    donut("c-inbound", data.inbound);
  }
})();
