/* Shree Rudra Bullion: website login and live-rate booking.
 * Uses the same /api/v1 endpoints as the mobile apps. Tokens live in localStorage. */
(function () {
    "use strict";

    var API = "/api/v1/";
    var STORE_KEY = "sr_auth";

    function readAuth() {
        try {
            return JSON.parse(window.localStorage.getItem(STORE_KEY) || "null");
        } catch (e) {
            return null;
        }
    }

    function saveAuth(auth) {
        try {
            if (auth) {
                window.localStorage.setItem(STORE_KEY, JSON.stringify(auth));
            } else {
                window.localStorage.removeItem(STORE_KEY);
            }
        } catch (e) {}
    }

    function firstError(data, fallback) {
        if (!data) return fallback;
        if (typeof data === "string") return data;
        if (data.detail) return data.detail;
        for (var key in data) {
            var value = data[key];
            if (Array.isArray(value) && value.length) return value[0];
            if (typeof value === "string") return value;
        }
        return fallback;
    }

    function request(path, options) {
        options = options || {};
        var headers = {"Content-Type": "application/json", "Accept": "application/json"};
        var auth = readAuth();
        if (options.auth && auth && auth.access) {
            headers.Authorization = "Bearer " + auth.access;
        }
        return fetch(API + path, {
            method: options.method || "GET",
            headers: headers,
            body: options.body ? JSON.stringify(options.body) : undefined,
            cache: "no-store"
        }).then(function (response) {
            if (response.status === 401 && options.auth && auth && auth.refresh && !options.retried) {
                return refreshToken(auth).then(function (ok) {
                    if (!ok) {
                        saveAuth(null);
                        var err = new Error("Please login again.");
                        err.needsLogin = true;
                        throw err;
                    }
                    options.retried = true;
                    return request(path, options);
                });
            }
            return response.json().catch(function () { return {}; }).then(function (data) {
                if (!response.ok) {
                    var err = new Error(firstError(data, "Something went wrong. Please try again."));
                    err.status = response.status;
                    err.needsLogin = response.status === 401;
                    throw err;
                }
                return data;
            });
        });
    }

    function refreshToken(auth) {
        return fetch(API + "auth/refresh/", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({refresh: auth.refresh})
        }).then(function (response) {
            if (!response.ok) return false;
            return response.json().then(function (data) {
                auth.access = data.access;
                if (data.refresh) auth.refresh = data.refresh;
                saveAuth(auth);
                return true;
            });
        }).catch(function () { return false; });
    }

    function rupees(value) {
        var number = Number(String(value || "").replace(/,/g, ""));
        if (!isFinite(number)) return "-";
        return "₹ " + number.toLocaleString("en-IN", {minimumFractionDigits: 0, maximumFractionDigits: 2});
    }

    function grams(value) {
        var number = Number(value);
        if (!isFinite(number)) return value;
        return number >= 1000 && number % 1000 === 0 ? (number / 1000) + " kg" : number + " g";
    }

    var SRAuth = {
        get: readAuth,
        isLoggedIn: function () { var a = readAuth(); return !!(a && a.access); },
        logout: function () { saveAuth(null); },
        request: request,
        rupees: rupees,
        grams: grams,
        login: function (mobile, password) {
            return request("auth/login/", {method: "POST", body: {mobile: mobile, password: password}}).then(function (data) {
                saveAuth({access: data.access, refresh: data.refresh, user: data.user});
                return data;
            });
        },
        signup: function (fields) {
            return request("auth/signup-request/", {method: "POST", body: fields}).then(function (data) {
                if (data.access) {
                    saveAuth({access: data.access, refresh: data.refresh, user: data.user});
                }
                return data;
            });
        }
    };
    window.SRAuth = SRAuth;

    /* ---------- Login / signup popup ---------- */
    var authEl = document.getElementById("srAuthModal");
    var authModal = authEl && window.bootstrap ? window.bootstrap.Modal.getOrCreateInstance(authEl) : null;
    var pendingLogin = [];

    function authField(name) { return authEl.querySelector('[data-auth="' + name + '"]'); }

    function authError(message) {
        var box = authField("error");
        box.textContent = message || "";
        box.hidden = !message;
    }

    function showAuthTab(name) {
        authEl.querySelectorAll("[data-auth-tab]").forEach(function (t) {
            t.classList.toggle("active", t.getAttribute("data-auth-tab") === name);
        });
        authEl.querySelectorAll("[data-auth-form]").forEach(function (f) {
            f.hidden = f.getAttribute("data-auth-form") !== name;
        });
        authField("title").textContent = name === "signup" ? "Create Your Account" : "Welcome Back";
        authError("");
    }

    function loggedIn() {
        var waiting = pendingLogin;
        pendingLogin = [];
        authModal.hide();
        document.dispatchEvent(new CustomEvent("sr:auth-changed"));
        // Let the popup finish closing before the next one opens.
        window.setTimeout(function () {
            waiting.forEach(function (resolve) { resolve(); });
        }, 350);
    }

    SRAuth.openLogin = function (reason, tab) {
        if (!authModal) return Promise.reject(new Error("Login is unavailable."));
        authField("reason").textContent = reason || "Login to book at live rates and track your bookings.";
        showAuthTab(tab || "login");
        return new Promise(function (resolve) {
            pendingLogin.push(resolve);
            authModal.show();
        });
    };

    SRAuth.requireLogin = function (reason) {
        return SRAuth.isLoggedIn() ? Promise.resolve() : SRAuth.openLogin(reason);
    };

    if (authEl) {
        authEl.querySelectorAll("[data-auth-tab]").forEach(function (tab) {
            tab.addEventListener("click", function () { showAuthTab(tab.getAttribute("data-auth-tab")); });
        });
        authEl.querySelectorAll(".sr-pass-toggle").forEach(function (btn) {
            btn.addEventListener("click", function () {
                var input = btn.parentNode.querySelector("input");
                input.type = input.type === "password" ? "text" : "password";
                btn.querySelector("i").className = input.type === "password" ? "fa-regular fa-eye" : "fa-regular fa-eye-slash";
            });
        });
        authEl.addEventListener("hidden.bs.modal", function () { pendingLogin = []; });

        var busy = function (form, on) {
            var btn = form.querySelector("button[type=submit]");
            btn.disabled = on;
            btn.classList.toggle("is-busy", on);
        };

        authEl.querySelector('[data-auth-form="login"]').addEventListener("submit", function (e) {
            e.preventDefault();
            var form = e.target;
            busy(form, true);
            SRAuth.login(form.mobile.value.trim(), form.password.value).then(function () {
                form.reset();
                loggedIn();
            }).catch(function (err) { authError(err.message); }).finally(function () { busy(form, false); });
        });

        authEl.querySelector('[data-auth-form="signup"]').addEventListener("submit", function (e) {
            e.preventDefault();
            var form = e.target;
            busy(form, true);
            SRAuth.signup({
                name: form.name.value.trim(),
                mobile: form.mobile.value.trim(),
                password: form.password.value,
                confirm_password: form.confirm_password.value
            }).then(function () {
                form.reset();
                if (SRAuth.isLoggedIn()) {
                    loggedIn();
                } else {
                    showAuthTab("login");
                    authError("Account created. Please login.");
                }
            }).catch(function (err) { authError(err.message); }).finally(function () { busy(form, false); });
        });
    }

    // Header account icon: open the popup for guests, go to the account page when logged in.
    document.addEventListener("click", function (e) {
        var link = e.target.closest("[data-account-link]");
        if (!link || SRAuth.isLoggedIn()) return;
        e.preventDefault();
        SRAuth.openLogin().then(function () { window.location.href = link.href; });
    });
    document.addEventListener("click", function (e) {
        var btn = e.target.closest("[data-auth-open]");
        if (!btn) return;
        e.preventDefault();
        SRAuth.openLogin(null, btn.getAttribute("data-auth-open") || "login");
    });

    /* ---------- Booking modal ---------- */
    var modalEl = document.getElementById("srBookingModal");
    if (!modalEl || !window.bootstrap) return;

    var modal = window.bootstrap.Modal.getOrCreateInstance(modalEl);
    var state = {row: null, side: "buy", settings: null, quote: null, timer: null};

    function $(name) { return modalEl.querySelector('[data-bk="' + name + '"]'); }

    function showError(message) {
        var box = $("error");
        box.textContent = message || "";
        box.hidden = !message;
    }

    function showStep(name) {
        modalEl.querySelectorAll(".sr-step").forEach(function (step) {
            step.hidden = step.getAttribute("data-step") !== name;
        });
        $("side-switch").hidden = name === "done";
        if (name !== "quote") stopTimer();
    }

    function stopTimer() {
        if (state.timer) {
            window.clearInterval(state.timer);
            state.timer = null;
        }
    }

    function liveRate() {
        if (!state.row) return null;
        // Customer buys at the dealer's sell rate and sells at the dealer's buy rate.
        return state.side === "buy" ? state.row.sell : state.row.buy;
    }

    function unitGrams() {
        return state.row && /KG/i.test(state.row.unit) ? 1000 : 10;
    }

    function limits() {
        var s = state.settings;
        if (!s || !state.row) return null;
        return /silver/i.test(state.row.metal) ? s.silver : s.gold;
    }

    function refreshQtyView() {
        $("title").textContent = (state.side === "buy" ? "Buy " : "Sell ") + state.row.label;
        $("side-word").textContent = state.side;
        $("live-rate").textContent = liveRate() ? rupees(liveRate()) : "Closed";
        $("unit").textContent = "per " + state.row.unit;
        modalEl.querySelectorAll("[data-side]").forEach(function (b) {
            b.classList.toggle("active", b.getAttribute("data-side") === state.side);
            var allowed = !state.settings || (b.getAttribute("data-side") === "buy" ? state.settings.allow_buy : state.settings.allow_sell);
            b.disabled = !allowed;
        });
        var lim = limits();
        $("limits").textContent = lim ? "Min " + grams(lim.min_grams) + " • Max " + grams(lim.max_grams) : "";
        var presets = /KG/i.test(state.row.unit) ? [500, 1000, 5000] : [1, 10, 50, 100];
        $("presets").innerHTML = "";
        presets.forEach(function (g) {
            var b = document.createElement("button");
            b.type = "button";
            b.textContent = grams(g);
            b.addEventListener("click", function () {
                document.getElementById("srQty").value = g;
                updateEstimate();
            });
            $("presets").appendChild(b);
        });
        updateEstimate();
    }

    function updateEstimate() {
        var qty = Number(document.getElementById("srQty").value);
        var rate = Number(String(liveRate() || "").replace(/,/g, ""));
        $("estimate").textContent = qty > 0 && rate > 0 ? rupees((rate * qty / unitGrams()).toFixed(2)) : "-";
    }

    function loadSettings() {
        if (state.settings) return Promise.resolve(state.settings);
        return request("bookings/settings/").then(function (s) {
            state.settings = s;
            return s;
        });
    }

    function startQty() {
        showError("");
        loadSettings().then(function (s) {
            if (!s.is_enabled) {
                showStep("qty");
                refreshQtyView();
                showError(s.closed_message || "Bookings are closed right now.");
                return;
            }
            if (state.side === "buy" && !s.allow_buy && s.allow_sell) state.side = "sell";
            if (state.side === "sell" && !s.allow_sell && s.allow_buy) state.side = "buy";
            showStep("qty");
            refreshQtyView();
        }).catch(function () {
            showStep("qty");
            refreshQtyView();
        });
    }

    function open(row, side) {
        state.row = row;
        state.side = side || "buy";
        state.quote = null;
        document.getElementById("srQty").value = "";
        showError("");
        if (!SRAuth.isLoggedIn()) {
            SRAuth.openLogin("Login or create a free account to book " + row.label + ".").then(function () {
                open(row, side);
            });
            return;
        }
        $("title").textContent = (state.side === "buy" ? "Buy " : "Sell ") + row.label;
        startQty();
        modal.show();
    }

    function setBusy(form, busy) {
        var btn = form.querySelector("button[type=submit]");
        if (btn) {
            btn.disabled = busy;
            btn.classList.toggle("is-busy", busy);
        }
    }

    function handleAuthError(err) {
        if (err.needsLogin) {
            var row = state.row, side = state.side;
            modal.hide();
            window.setTimeout(function () { open(row, side); }, 350);
            return;
        }
        showError(err.message);
    }

    // Side switch
    modalEl.querySelectorAll("[data-side]").forEach(function (b) {
        b.addEventListener("click", function () {
            state.side = b.getAttribute("data-side");
            showError("");
            showStep("qty");
            refreshQtyView();
        });
    });

    document.getElementById("srQty").addEventListener("input", updateEstimate);

    $("qty-form").addEventListener("submit", function (e) {
        e.preventDefault();
        var form = e.target;
        var qty = document.getElementById("srQty").value;
        if (!(Number(qty) > 0)) {
            showError("Enter the quantity in grams.");
            return;
        }
        showError("");
        setBusy(form, true);
        request("bookings/quote/", {
            method: "POST",
            auth: true,
            body: {rate_key: state.row.key, side: state.side, quantity_grams: qty}
        }).then(function (quote) {
            state.quote = quote;
            $("q-label").textContent = quote.rate_label || state.row.label;
            $("q-side").textContent = state.side === "buy" ? "Buy" : "Sell";
            $("q-qty").textContent = grams(quote.quantity_grams || qty);
            $("q-rate").textContent = rupees(quote.rate) + " / " + (quote.unit || state.row.unit);
            $("q-amount").textContent = rupees(quote.amount);
            showStep("quote");
            var left = Number(quote.expires_in) || 120;
            $("countdown").textContent = left;
            stopTimer();
            state.timer = window.setInterval(function () {
                left -= 1;
                $("countdown").textContent = Math.max(left, 0);
                if (left <= 0) {
                    stopTimer();
                    state.quote = null;
                    showStep("qty");
                    refreshQtyView();
                    showError("The locked rate expired. Please lock the latest rate again.");
                }
            }, 1000);
        }).catch(handleAuthError).finally(function () { setBusy(form, false); });
    });

    $("confirm-form").addEventListener("submit", function (e) {
        e.preventDefault();
        if (!state.quote) return;
        var form = e.target;
        setBusy(form, true);
        request("bookings/", {
            method: "POST",
            auth: true,
            body: {quote_token: state.quote.quote_token, note: form.note.value.trim()}
        }).then(function (data) {
            form.reset();
            $("done-text").textContent = (data.message || "Your booking has been received.") + (data.booking ? " Booking #" + data.booking.id + "." : "");
            showStep("done");
            document.dispatchEvent(new CustomEvent("sr:booking-created", {detail: data.booking}));
        }).catch(handleAuthError).finally(function () { setBusy(form, false); });
    });

    $("back").addEventListener("click", function () {
        state.quote = null;
        showStep("qty");
        refreshQtyView();
    });

    modalEl.addEventListener("hidden.bs.modal", stopTimer);

    // Buttons on the page: <button data-book="buy" data-rate-key="gold_999">
    document.addEventListener("click", function (e) {
        var btn = e.target.closest("[data-book]");
        if (!btn) return;
        e.preventDefault();
        var key = btn.getAttribute("data-rate-key");
        var rowEl = document.querySelector('[data-our-rate-row="' + key + '"]');
        var read = function (field) {
            var el = rowEl && rowEl.querySelector('[data-rate-field="' + field + '"]');
            var text = el ? el.textContent.trim() : "";
            return text === "-" ? "" : text;
        };
        open({
            key: key,
            label: btn.getAttribute("data-label") || read("label"),
            metal: btn.getAttribute("data-metal") || "",
            unit: btn.getAttribute("data-unit") || read("unit"),
            buy: read("buy"),
            sell: read("sell")
        }, btn.getAttribute("data-book"));
    });

    window.SRBooking = {open: open};
})();
