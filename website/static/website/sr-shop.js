/* Shree Rudra Bullion: cart, checkout and orders on the website.
 * The cart lives in localStorage as [{product: slug, quantity}]. Every price shown comes from /api/v1/cart/price/. */
(function () {
    "use strict";

    var KEY = "sr_cart";
    var MAX_QTY = 10;
    var A = window.SRAuth;

    function read() {
        try {
            var items = JSON.parse(window.localStorage.getItem(KEY) || "[]");
            return Array.isArray(items) ? items : [];
        } catch (e) {
            return [];
        }
    }

    function write(items) {
        try {
            window.localStorage.setItem(KEY, JSON.stringify(items));
        } catch (e) {}
        updateBadge();
        document.dispatchEvent(new CustomEvent("sr:cart-changed"));
    }

    function count() {
        return read().reduce(function (sum, item) { return sum + (item.quantity || 0); }, 0);
    }

    function updateBadge() {
        var n = count();
        document.querySelectorAll("[data-cart-count]").forEach(function (el) {
            el.textContent = n;
            el.hidden = n === 0;
        });
    }

    function toast(message, link) {
        var box = document.createElement("div");
        box.className = "sr-toast";
        box.innerHTML = '<i class="fa-solid fa-circle-check"></i><span></span>' + (link ? '<a href="' + link.href + '">' + link.label + "</a>" : "");
        box.querySelector("span").textContent = message;
        document.body.appendChild(box);
        window.setTimeout(function () { box.classList.add("show"); }, 10);
        window.setTimeout(function () {
            box.classList.remove("show");
            window.setTimeout(function () { box.remove(); }, 300);
        }, 3200);
    }

    var SRCart = {
        items: read,
        count: count,
        clear: function () { write([]); },
        add: function (slug, quantity) {
            quantity = Math.max(1, parseInt(quantity, 10) || 1);
            var items = read();
            var found = items.filter(function (i) { return i.product === slug; })[0];
            if (found) {
                found.quantity = Math.min(MAX_QTY, found.quantity + quantity);
            } else {
                items.push({product: slug, quantity: Math.min(MAX_QTY, quantity)});
            }
            write(items);
        },
        set: function (slug, quantity) {
            quantity = parseInt(quantity, 10) || 0;
            var items = read().filter(function (i) { return i.product !== slug || quantity > 0; });
            items.forEach(function (i) { if (i.product === slug) i.quantity = Math.min(MAX_QTY, quantity); });
            write(items);
        },
        remove: function (slug) { SRCart.set(slug, 0); },
        price: function (extra) {
            var body = Object.assign({items: read()}, extra || {});
            return A.request("cart/price/", {method: "POST", body: body});
        },
        toast: toast
    };
    window.SRCart = SRCart;

    // Add to cart / Buy now buttons anywhere on the site.
    document.addEventListener("click", function (e) {
        var btn = e.target.closest("[data-add-to-cart], [data-buy-now]");
        if (!btn) return;
        e.preventDefault();
        var slug = btn.getAttribute("data-add-to-cart") || btn.getAttribute("data-buy-now");
        var qtyInput = btn.getAttribute("data-qty-from") ? document.querySelector(btn.getAttribute("data-qty-from")) : null;
        SRCart.add(slug, qtyInput ? qtyInput.value : 1);
        if (btn.hasAttribute("data-buy-now")) {
            window.location.href = "/checkout/";
            return;
        }
        toast((btn.getAttribute("data-title") || "Item") + " added to cart", {href: "/cart/", label: "View cart"});
    });

    // Quantity steppers: <div data-qty><button data-step="-1"><input><button data-step="1"></div>
    document.addEventListener("click", function (e) {
        var step = e.target.closest("[data-qty] [data-step]");
        if (!step) return;
        e.preventDefault();
        var input = step.closest("[data-qty]").querySelector("input");
        var maximum = Math.min(MAX_QTY, parseInt(input.max, 10) || MAX_QTY);
        var value = Math.min(maximum, Math.max(1, (parseInt(input.value, 10) || 1) + parseInt(step.getAttribute("data-step"), 10)));
        input.value = value;
        input.dispatchEvent(new Event("change", {bubbles: true}));
    });

    updateBadge();
    window.addEventListener("storage", function (e) { if (e.key === KEY) updateBadge(); });
})();
