/* Shree Rudra assistant widget. Talks to /api/v1/chat/. */
(function () {
    "use strict";
    var toggle = document.getElementById("srChatToggle");
    var panel = document.getElementById("srChat");
    if (!toggle || !panel) return;
    var body = document.getElementById("srChatBody");
    var suggest = document.getElementById("srChatSuggest");
    var form = document.getElementById("srChatForm");
    var busy = false;
    var started = false;

    function esc(t) { var d = document.createElement("div"); d.textContent = t == null ? "" : String(t); return d.innerHTML; }
    function scroll() { body.scrollTop = body.scrollHeight; }

    function bubble(text, mine) {
        var el = document.createElement("div");
        el.className = "sr-msg " + (mine ? "mine" : "bot");
        el.innerHTML = esc(text).replace(/\n/g, "<br>");
        body.appendChild(el);
        scroll();
        return el;
    }

    function renderReply(d) {
        bubble(d.reply, false);
        (d.products || []).forEach(function (p) {
            var a = document.createElement("a");
            a.className = "sr-msg-product";
            a.href = "/product/" + encodeURIComponent(p.slug) + "/";
            a.innerHTML = (p.image ? '<img src="' + esc(p.image) + '" alt="">' : "<span></span>") +
                "<div><b>" + esc(p.title) + "</b><small>" + (window.SRAuth ? window.SRAuth.rupees(p.price) : "Rs. " + esc(p.price)) + "</small></div>";
            body.appendChild(a);
        });
        if ((d.links || []).length) {
            var row = document.createElement("div");
            row.className = "sr-msg-links";
            d.links.forEach(function (l) {
                var a = document.createElement("a");
                a.href = l.url;
                a.textContent = l.label;
                if (/^https?:/.test(l.url)) { a.target = "_blank"; a.rel = "noopener"; }
                row.appendChild(a);
            });
            body.appendChild(row);
        }
        setSuggestions(d.suggestions || []);
        scroll();
    }

    function setSuggestions(list) {
        suggest.innerHTML = "";
        list.forEach(function (s) {
            var b = document.createElement("button");
            b.type = "button";
            b.textContent = s;
            b.addEventListener("click", function () { send(s); });
            suggest.appendChild(b);
        });
    }

    function send(text) {
        text = (text || "").trim();
        if (!text || busy) return;
        busy = true;
        bubble(text, true);
        var typing = bubble("Typing…", false);
        typing.classList.add("typing");
        var headers = {"Content-Type": "application/json"};
        var auth = window.SRAuth && window.SRAuth.get();
        if (auth && auth.access) headers.Authorization = "Bearer " + auth.access;
        fetch("/api/v1/chat/", {method: "POST", headers: headers, body: JSON.stringify({message: text})})
            .then(function (r) {
                if (r.status === 401 && headers.Authorization) {
                    delete headers.Authorization;
                    return fetch("/api/v1/chat/", {method: "POST", headers: headers, body: JSON.stringify({message: text})});
                }
                return r;
            })
            .then(function (r) {
                if (!r.ok) throw new Error("Chat request failed");
                return r.json();
            })
            .then(function (d) {
                if (!d || typeof d.reply !== "string") throw new Error("Invalid chat response");
                return d;
            })
            .then(function (d) { typing.remove(); renderReply(d); })
            .catch(function () { typing.remove(); bubble("Sorry, I could not connect. Please try again or call the desk.", false); })
            .finally(function () { busy = false; });
    }

    function open(state) {
        panel.hidden = !state;
        toggle.setAttribute("aria-expanded", String(state));
        toggle.classList.toggle("active", state);
        if (state && !started) {
            started = true;
            bubble("Namaste! I am the Shree Rudra assistant. Ask me about today's rates, booking, your orders, timings or products.", false);
            setSuggestions(["Gold rate today", "How to book?", "My order status", "Store timings"]);
        }
        if (state) form.message.focus();
        else toggle.focus();
    }

    panel.addEventListener("keydown", function (e) {
        if (e.key === "Escape") open(false);
    });

    toggle.addEventListener("click", function () { open(panel.hidden); });
    panel.querySelector(".sr-chat-close").addEventListener("click", function () { open(false); });
    form.addEventListener("submit", function (e) {
        e.preventDefault();
        var v = form.message.value;
        form.message.value = "";
        send(v);
    });
})();
