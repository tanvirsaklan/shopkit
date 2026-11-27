/* Dashboard: sidebar, rich-text editor (Quill), media formset rows, confirmations */
(function () {
  "use strict";
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var csrf = function () { return $('meta[name="csrf-token"]').content; };

  var side = $("[data-side]"), tg = $("[data-side-toggle]");
  if (tg) tg.addEventListener("click", function () { side.classList.toggle("is-open"); });
  document.addEventListener("submit", function (e) { var m = e.target.getAttribute("data-confirm"); if (m && !confirm(m)) e.preventDefault(); });

  /* ---- Quill rich text for product description ---- */
  var editorEl = $("#editor"), form = $("[data-product-form]");
  if (editorEl && form && window.Quill) {
    var ta = $("textarea[name=description]", form);
    var quill = new Quill(editorEl, {
      theme: "snow", placeholder: "Describe the product: materials, sizes, care, what's in the box...",
      modules: { toolbar: { container: [
        [{ header: [2, 3, 4, false] }], ["bold", "italic", "underline", "strike"], [{ color: [] }, { background: [] }],
        [{ list: "ordered" }, { list: "bullet" }], [{ align: [] }], ["blockquote", "link", "image"], ["clean"]
      ], handlers: { image: imageHandler } } }
    });
    if (ta.value) quill.clipboard.dangerouslyPasteHTML(ta.value);
    form.addEventListener("submit", function () { ta.value = quill.getText().trim() ? quill.root.innerHTML : ""; });

    function imageHandler() {
      var inp = document.createElement("input"); inp.type = "file"; inp.accept = "image/*";
      inp.onchange = function () {
        var f = inp.files[0]; if (!f) return;
        var fd = new FormData(); fd.append("image", f);
        fetch(editorEl.dataset.uploadUrl, { method: "POST", body: fd, headers: { "X-CSRFToken": csrf() }, credentials: "same-origin" })
          .then(function (r) { return r.json(); })
          .then(function (d) {
            if (d.url) { var r = quill.getSelection(true); quill.insertEmbed(r.index, "image", d.url); quill.setSelection(r.index + 1); }
            else alert(d.error || "Upload failed");
          }).catch(function () { alert("Upload failed"); });
      };
      inp.click();
    }
  }

  /* ---- add / remove media rows (Django inline formset) ---- */
  var rows = $("#media-rows"), tpl = $("#media-empty"), add = $("[data-add-row]");
  if (rows && tpl && add) {
    var prefix = rows.dataset.prefix, total = $("#id_" + prefix + "-TOTAL_FORMS");
    add.addEventListener("click", function () {
      var n = parseInt(total.value, 10), html = tpl.innerHTML.replace(/__prefix__/g, n);
      var wrap = document.createElement("div"); wrap.innerHTML = html.trim();
      rows.appendChild(wrap.firstElementChild); total.value = n + 1;
    });
    rows.addEventListener("click", function (e) {
      var b = e.target.closest("[data-remove-row]"); if (!b) return;
      b.closest("[data-row]").remove();   /* only new (unsaved) rows have this button; saved rows use the Remove checkbox */
    });
  }
})();
