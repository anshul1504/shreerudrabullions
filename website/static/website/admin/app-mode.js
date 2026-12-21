/* SRB Admin Android app: small DOM tweaks that CSS alone cannot do. Runs only in the app. */
(function () {
  if (!document.documentElement.classList.contains("sr-app")) return;

  function text(el) { return (el && el.textContent || "").replace(/\s+/g, " ").trim(); }

  // List pages: every row becomes a card. Each cell gets its column name as a label,
  // the first link becomes the card title, and tapping the card opens the record.
  function cardRows() {
    var table = document.getElementById("result_list");
    if (!table) return;
    var labels = [].map.call(table.querySelectorAll("thead th"), function (th) {
      return th.classList.contains("action-checkbox-column") ? "" : text(th);
    });
    [].forEach.call(table.querySelectorAll("tbody tr"), function (tr) {
      var cells = tr.children, titled = false;
      for (var i = 0; i < cells.length; i++) {
        var c = cells[i];
        c.setAttribute("data-label", labels[i] || "");
        if (!titled && !c.classList.contains("action-checkbox") && c.querySelector("a")) {
          c.classList.add("sr-title"); titled = true;
        }
      }
      tr.addEventListener("click", function (e) {
        if (e.target.closest("a, input, select, button, label")) return;
        var link = tr.querySelector(".sr-title a") || tr.querySelector("th a, td a");
        if (link) window.location.href = link.href;
      });
    });
  }

  // Filters fold away behind one button so the list starts at the top of the screen.
  function foldFilters() {
    var form = document.getElementById("changelist-search");
    if (!form) return;
    var groups = [].filter.call(form.querySelectorAll(":scope > .form-group"), function (g) {
      return g.id !== "search_group" && !g.querySelector("#searchbar");
    });
    var searchInput = form.querySelector("#searchbar");
    var searchGroup = document.getElementById("search_group");
    if (!groups.length && !searchInput) return;

    var row = document.createElement("div");
    row.className = "sr-search-row";
    if (searchInput) {
      searchInput.placeholder = "Search";
      row.appendChild(searchInput.closest(".form-group"));
    }
    if (searchGroup) {
      var go = searchGroup.querySelector("button[type=submit]");
      if (go) { go.innerHTML = '<i class="fas fa-search"></i>'; go.setAttribute("aria-label", "Search"); }
      row.appendChild(searchGroup);
    }

    if (groups.length) {
      var panel = document.createElement("div");
      panel.className = "sr-filters";
      var active = 0;
      groups.forEach(function (g) {
        var sel = g.querySelector("select");
        if (sel && sel.selectedIndex > 0) active++;
        panel.appendChild(g);
      });
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "sr-filter-btn";
      btn.innerHTML = '<i class="fas fa-sliders-h"></i> Filters' + (active ? " <b>" + active + "</b>" : "");
      btn.addEventListener("click", function () { panel.classList.toggle("open"); });
      if (!searchInput && searchGroup) searchGroup.style.display = "none";
      row.insertBefore(btn, row.firstChild ? row.firstChild.nextSibling : null);
      form.insertBefore(row, form.firstChild);
      row.parentNode.insertBefore(panel, row.nextSibling);
      if (active) panel.classList.add("open");
    } else {
      form.insertBefore(row, form.firstChild);
    }
  }

  // Bulk actions show as a floating bar only while at least one row is ticked.
  function selectionBar() {
    var form = document.getElementById("changelist-form");
    if (!form) return;
    function update() {
      var any = form.querySelector("input.action-select:checked");
      document.body.classList.toggle("sr-selecting", !!any);
    }
    form.addEventListener("change", update);
    update();
  }

  // Plain checkboxes on forms become labelled switch rows.
  function switches() {
    [].forEach.call(document.querySelectorAll("form .form-group input[type=checkbox]"), function (box) {
      if (box.closest("#result_list, .tabular, .sr-switch, .actions") || box.name === "_selected_action") return;
      var label = box.id && document.querySelector('label[for="' + box.id + '"]');
      var row = document.createElement("label");
      row.className = "sr-switch";
      row.setAttribute("for", box.id || "");
      var span = document.createElement("span");
      span.textContent = label ? text(label).replace(/\*$/, "").trim() : "";
      var holder = box.parentNode;
      row.appendChild(span);
      holder.insertBefore(row, box);
      row.appendChild(box);
      box.classList.add("sr-toggle");
      if (label) label.style.display = "none";
    });
  }

  // The app hides Django's title strip (it draws its own top bar), and that strip holds the
  // page buttons such as "Add ...". Move them into the page so they stay reachable.
  function pageActions() {
    var strip = document.querySelector(".content-wrapper > .content.border-bottom");
    var actions = strip && strip.querySelector(".page-actions");
    var content = document.getElementById("content");
    if (!actions || !content || !actions.querySelector("a, button")) return;
    actions.classList.add("sr-page-actions");
    content.insertBefore(actions, content.firstChild);
  }

  function run() {
    try { pageActions(); } catch (e) {}
    try { cardRows(); } catch (e) {}
    try { foldFilters(); } catch (e) {}
    try { selectionBar(); } catch (e) {}
    try { switches(); } catch (e) {}
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", run); else run();
})();
