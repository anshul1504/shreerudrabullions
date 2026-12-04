# Shree Rudra Bullion: eCommerce + Booking Redesign Plan

Goal: give the website, the Android app and the iOS app one premium design based on the **Cignet** jewellery template (licensed copy), and add a full eCommerce shop and live-rate booking. All three are driven by the existing Django backend, so the admin controls content, products, prices, sections and app behaviour from the server.

Decisions already made:
- **Design:** buy the Cignet Regular License and build from the official files.
- **Trading:** live-rate **booking / order requests**. The customer books at the live rate and the admin confirms it. There is no wallet or holdings.
- **Payments:** **Razorpay** (UPI, cards, netbanking).
- **Delivery:** website, Android and iOS developed in parallel.

---

## 1. What we keep (already live)

- Django + DRF backend at `shreerudrabullion.com`, JWT auth, admin (Jazzmin)
- Live rates engine and admin rate controls
- Signup with admin approval, login, profile, account deletion
- Android (Compose) and iOS (SwiftUI) apps with live rates, products, about and profile
- Push notifications on Android (iOS once Firebase is set up)

Nothing that works today is removed. The new features are added around it.

---

## 2. Feature list

### 2.1 Shop (eCommerce)
- Catalogue: categories, collections, metal, purity, weight, stone type, tags
- Product page: gallery, specifications, price breakup (metal value at live rate + making charges + GST), stock, related products
- **Live-rate pricing:** a product price can be fixed or calculated from the current gold/silver rate × weight + making charges, so prices move with the market
- Search, filters, sorting, pagination, wishlist, recently viewed
- Cart: quantities, coupon codes, shipping options, totals with GST
- Checkout: saved addresses, delivery or store pickup, Razorpay payment, cash on delivery (toggle)
- Orders: order history, status tracking (placed → confirmed → packed → shipped → delivered), invoice PDF, cancel or return request
- Notifications: push, email and WhatsApp-link for order updates

### 2.2 Booking (bullion order requests)
- From the Live Rates screen: **Book** on any rate row → choose quantity (grams/kg) → see the locked rate and total → submit
- **Rate lock:** a booking holds the rate shown for a short window set by the admin (for example 2 minutes). After that the customer must refresh.
- Optional **advance payment** through Razorpay (percentage set by the admin), otherwise a pay-later booking
- Admin confirms, rejects or modifies the booking. The customer is notified.
- **Booking limits** per customer (maximum quantity and value per day), set from admin
- Market-hours control: booking opens and closes automatically or by an admin switch
- "My Bookings" screen with status and history
- Clear disclaimer: rates are indicative until the admin confirms

### 2.3 Server-driven app (admin controls everything)
- **App Config API** read at app start: maintenance mode, minimum supported app version (force update), feature switches (shop, booking, COD, coupons), support numbers, market open/closed message
- **Home layout builder:** the admin chooses which sections appear on the home screen, in what order, with their titles, banners and linked products or collections. The apps render whatever the server sends, so a new campaign needs no app update.
- Banners, announcement bar, popups and offers scheduled from admin
- Push campaigns from admin (all users or a segment)
- All text such as policies, FAQs, about and contact comes from the server

### 2.4 Website
- Rebuilt on Cignet: home, shop, product, cart, checkout, account (orders, bookings, wishlist, addresses), about, blog, FAQ, testimonials, contact, live rates
- Same backend and APIs as the apps; SEO-friendly pages, sitemap, fast loading

### 2.5 Admin (Django)
- Product, collection and inventory management, bulk import from Excel
- Orders and bookings dashboards with filters and export
- Coupons, shipping rules, GST settings, making-charge rules
- Home layout builder, banners, app config and feature switches
- Customer list with approval, KYC fields (PAN for high-value orders), blocking
- Reports: sales, bookings, top products

---

## 3. Architecture

```
            Django admin (owner + staff)
                       │
    ┌──────────────────┴──────────────────┐
    │  Django backend  (shreerudrabullion.com)
    │  ├─ catalogue, pricing (live-rate linked)
    │  ├─ cart, orders, coupons, shipping, GST
    │  ├─ bookings + rate lock + limits
    │  ├─ Razorpay orders, webhooks, refunds
    │  ├─ app config + home layout (server-driven UI)
    │  └─ notifications (FCM push, email)
    └──────┬──────────────┬───────────────┬──┘
           │ REST /api/v2  │               │
     Website (Cignet)   Android (Compose)   iOS (SwiftUI)
```

- New endpoints go under **`/api/v2/`** so the apps already in the stores (v1) keep working during the rollout.
- Payments are verified **only on the server** (Razorpay signature + webhook). The app never decides that an order is paid.
- Prices and booking totals are always recalculated on the server at checkout and booking time.

---

## 4. Phases and timeline (website + Android + iOS in parallel)

| Phase | Work | Estimate |
|---|---|---|
| **0. Setup** | Cignet licence files, design tokens (colours, fonts, spacing) shared by web and apps, staging server, Razorpay test keys, backend branch | 3–4 days |
| **1. Backend core** | Catalogue + live-rate pricing, cart, coupons, shipping/GST, orders, addresses, `/api/v2`, admin screens | 2 weeks |
| **2. Booking + payments** | Booking with rate lock and limits, Razorpay (orders, webhook, refunds), invoices, notifications | 1.5 weeks |
| **3. Server-driven UI** | App config, home layout builder, banners, force update, maintenance mode | 1 week |
| **4. Website** | All Cignet pages connected to the backend, account area, checkout | 2.5 weeks (parallel to 1–3) |
| **5. Android app** | New design system, home (server layout), shop, product, cart, checkout (Razorpay SDK), orders, bookings, account | 3 weeks (parallel) |
| **6. iOS app** | Same screens in SwiftUI with Razorpay iOS SDK | 3 weeks (parallel) |
| **7. Testing + launch** | Staging test with the client, payment tests, security checks, store submissions, data migration | 1.5 weeks |

**Total: about 8–10 weeks** with parallel work. Every phase ends with a demo build for the client.

---

## 5. Needed from the client / us before starting

| # | Item | Why |
|---|---|---|
| 1 | **Cignet licence + downloaded zip** (ThemeForest) | Design source files |
| 2 | **Razorpay account** with KYC done; test and live API keys | Online payments |
| 3 | **Product data**: names, photos, weight, purity, making charges, stock (Excel is fine) | Shop catalogue |
| 4 | **Business details**: GSTIN, invoice address, shipping/pickup policy, return policy, terms | Invoices, legal pages, checkout |
| 5 | **Booking rules**: rate-lock time, advance %, daily limits, market hours | Booking engine |
| 6 | **Logo/brand files** (high resolution) | Design |
| 7 | **Staging subdomain** (for example `staging.shreerudrabullion.com`) | Safe testing without touching the live site |

---

## 6. Risks and notes

- **Regulation:** online gold/silver sales above certain values need PAN/KYC, and GST invoices are mandatory. Booking stays a request until the admin confirms, which keeps the app out of online-trading rules. The client should confirm the setup with their CA.
- **App Store review:** Apple and Google allow physical-goods payments through Razorpay (no in-app purchase needed). The bigger change must be tested well before submission.
- **Server capacity:** the current server is a `t3.micro` (1 GB RAM). For a shop with payments it should move to at least a `t3.small`, with daily database backups, before launch.
- **Uncommitted local changes:** the backend and Android folders have local changes that are not in git yet. They must be committed or cleaned up before the new work starts, so nothing is lost or mixed up.
