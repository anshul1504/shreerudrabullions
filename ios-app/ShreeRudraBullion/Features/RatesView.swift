import SwiftUI

/// Polls live rates every second while on screen and remembers which way each value moved.
@MainActor
@Observable
final class RatesState {
    var data: LiveRatesResponse?
    var error = ""
    var moves: [String: Int] = [:]
    private var last: [String: Double] = [:]
    private var polling: Task<Void, Never>?

    var isLive: Bool { data != nil && error.isEmpty }

    func start() {
        guard polling == nil else { return }
        polling = Task { [weak self] in
            while !Task.isCancelled {
                guard let self else { return }
                let started = Date()
                do {
                    update(try await API.liveRates())
                } catch is CancellationError {
                    return
                } catch {
                    self.error = ErrorMessage.api(error, fallback: "Live rates are unavailable right now.")
                }
                let interval = self.error.isEmpty ? 1.0 : 3.0
                let wait = max(0.1, interval - Date().timeIntervalSince(started))
                try? await Task.sleep(for: .seconds(wait))
            }
        }
    }

    func stop() {
        polling?.cancel()
        polling = nil
    }

    private func update(_ response: LiveRatesResponse) {
        for row in response.rows + response.futureRows {
            for (side, value) in [("buy", row.buy), ("sell", row.sell)] {
                let key = "\(row.key):\(side)"
                guard let now = Double(value.replacingOccurrences(of: ",", with: "")) else { continue }
                if let before = last[key], before != now { moves[key] = now > before ? 1 : -1 }
                last[key] = now
            }
        }
        data = response
        error = ""
    }
}

struct BookingTarget: Identifiable {
    let row: RateRow
    let side: String
    var id: String { row.key + side }
}

struct RatesView: View {
    @Environment(Router.self) private var router
    @State private var rates = RatesState()
    @State private var showContacts = false
    @State private var booking: BookingTarget?

    var body: some View {
        let data = rates.data
        VStack(spacing: 0) {
            VStack(alignment: .leading, spacing: 0) {
                HStack(spacing: 4) {
                    Text(T("Live Rates")).font(.sr(26, .semibold)).foregroundStyle(Sr.black)
                    Spacer()
                    LiveDot(active: rates.isLive)
                    Button { showContacts = true } label: {
                        Image(systemName: "phone.fill").foregroundStyle(Sr.goldDeep).frame(width: 40, height: 40)
                    }
                    .accessibilityLabel(T("Booking & Help"))
                }
                Text(T("Updated \((data?.rateUpdated.split(separator: " ").last.map(String.init) ?? "").ifBlank("-"))"))
                    .font(.sr(10)).foregroundStyle(Sr.text)
                HStack(spacing: 0) {
                    MarketTile(label: "USD / INR", value: data?.marketSummary?.usdInr ?? "")
                    Rectangle().fill(Sr.gridLine).frame(width: 1, height: 28)
                    MarketTile(label: "GOLD · USD", value: data?.marketSummary?.goldUsd ?? "")
                    Rectangle().fill(Sr.gridLine).frame(width: 1, height: 28)
                    MarketTile(label: "SILVER · USD", value: data?.marketSummary?.silverUsd ?? "")
                }
                .padding(.horizontal, 6)
                .padding(.vertical, 7)
                .background(Sr.surface, in: RoundedRectangle(cornerRadius: 6))
                .overlay(RoundedRectangle(cornerRadius: 6).stroke(Sr.gridLine, lineWidth: 1))
                .padding(.top, 8)
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 10)

            if let top = data?.marqueeTop, !top.isBlank { Marquee(text: top) }

            ScrollView {
                VStack(spacing: 10) {
                    RateTable(title: "PRODUCT / UNIT") {
                        if data == nil {
                            if rates.error.isEmpty { LoadingView() } else { ErrorBox(text: rates.error).padding(12) }
                        } else if data?.rows.isEmpty == true {
                            Text(T("No rates available right now")).font(.sr(12)).foregroundStyle(Sr.text)
                                .frame(maxWidth: .infinity, minHeight: 66)
                        }
                        ForEach(Array((data?.rows ?? []).enumerated()), id: \.element.id) { index, row in
                            RateRowView(row: row, rates: rates, striped: index % 2 == 1) { side in
                                router.requireLogin("Login or create a free account to book \(row.label).") {
                                    booking = BookingTarget(row: row, side: side)
                                }
                            }
                        }
                    }
                    let futures = data?.futureRows ?? []
                    if !futures.isEmpty {
                        RateTable(title: "FUTURES / UNIT") {
                            ForEach(Array(futures.enumerated()), id: \.element.id) { index, row in
                                RateRowView(row: row, rates: rates, striped: index % 2 == 1, bookable: false) { _ in }
                            }
                        }
                    }
                    Text(T((data?.bookingNotice).flatMap { $0.isBlank ? nil : $0 } ?? "Tap a Buy / Sell rate to book. Desk confirmation required."))
                        .font(.sr(11)).foregroundStyle(Sr.text).multilineTextAlignment(.center)
                        .padding(.horizontal, 10).padding(.bottom, 10)
                }
                .padding(.top, 8)
            }
            // Stays pinned above the bottom menu while the rates scroll.
            if let bottom = data?.marqueeBottom, !bottom.isBlank { Marquee(text: bottom) }
        }
        .background(Sr.surface)
        .onAppear { rates.start() }
        .onDisappear { rates.stop() }
        .sheet(item: $booking) { target in
            BookingSheet(row: target.row, initialSide: target.side, rates: rates)
                .presentationDetents([.large])
        }
        .sheet(isPresented: $showContacts) {
            VStack(alignment: .leading, spacing: 16) {
                Text(T("Booking & Help")).font(.sr(20, .semibold)).foregroundStyle(Sr.black)
                TradingContacts(booking: data?.bookingPhoneNumbers ?? [], help: data?.helpPhoneNumbers ?? [])
                Spacer()
            }
            .padding(20)
            .presentationDetents([.height(260)])
            .background(Sr.surface)
        }
    }
}

private struct MarketTile: View {
    let label: String
    let value: String

    var body: some View {
        VStack(spacing: 3) {
            Text(label).font(.sr(9, .medium)).foregroundStyle(Sr.text).lineLimit(1)
            Text(value.replacingOccurrences(of: ",", with: "").ifBlank("-"))
                .font(.sr(16, .semibold)).foregroundStyle(Sr.goldDeep).lineLimit(1).minimumScaleFactor(0.7)
        }
        .frame(maxWidth: .infinity)
        .accessibilityElement(children: .combine)
    }
}

private struct RateTable<Content: View>: View {
    let title: String
    @ViewBuilder let content: Content

    var body: some View {
        VStack(spacing: 0) {
            RateColumns {
                Text(T(title)).font(.sr(10, .semibold)).foregroundStyle(Sr.gold)
                    .padding(.leading, 9).frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .leading)
                gridLine
                Text(T("BUY")).font(.sr(11, .semibold)).foregroundStyle(Sr.gold).frame(maxWidth: .infinity, maxHeight: .infinity)
                gridLine
                Text(T("SELL")).font(.sr(11, .semibold)).foregroundStyle(Sr.gold).frame(maxWidth: .infinity, maxHeight: .infinity)
            }
            .frame(height: 34)
            .background(Sr.night)
            content
        }
        .clipShape(RoundedRectangle(cornerRadius: 6))
        .overlay(RoundedRectangle(cornerRadius: 6).stroke(Sr.gridLine, lineWidth: 1))
        .padding(.horizontal, 10)
    }

    private var gridLine: some View { Rectangle().fill(Sr.gridLine).frame(width: 1) }
}

/// Product 46% | Buy 27% | Sell 27%, with 1pt grid lines between, the same grid as Android.
private struct RateColumns: Layout {
    func sizeThatFits(proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) -> CGSize {
        let width = proposal.width ?? 360
        let height = proposal.height ?? subviews.map { $0.sizeThatFits(.unspecified).height }.max() ?? 0
        return CGSize(width: width, height: height)
    }

    func placeSubviews(in bounds: CGRect, proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) {
        let content = bounds.width - 2
        // Every cell gets the full row height so text sits in the vertical centre.
        let widths = [content * 0.46, 1, content * 0.27, 1, content * 0.27]
        var x = bounds.minX
        for (index, subview) in subviews.enumerated() where index < widths.count {
            subview.place(at: CGPoint(x: x, y: bounds.minY), proposal: ProposedViewSize(width: widths[index], height: bounds.height))
            x += widths[index]
        }
    }
}

private struct RateRowView: View {
    let row: RateRow
    let rates: RatesState
    let striped: Bool
    var bookable = true
    let onBook: (String) -> Void

    var body: some View {
        RateColumns {
            VStack(alignment: .leading, spacing: 1) {
                Text(row.label).font(.sr(12, .semibold)).foregroundStyle(Sr.black).lineLimit(2)
                Text(row.unit).font(.sr(10)).foregroundStyle(Sr.text).lineLimit(1)
            }
            .padding(.horizontal, 8)
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .leading)
            Rectangle().fill(Sr.gridLine).frame(width: 1)
            cell("buy", row.buy)
            Rectangle().fill(Sr.gridLine).frame(width: 1)
            cell("sell", row.sell)
        }
        .frame(height: 66)
        .background(striped ? Sr.cream : Sr.surface)
        .overlay(alignment: .bottom) { Rectangle().fill(Sr.gridLine).frame(height: 1) }
    }

    private func cell(_ side: String, _ value: String) -> some View {
        let move = rates.moves["\(row.key):\(side)"] ?? 0
        let open = bookable && ((side == "buy" ? rates.data?.buyBookingOpen : rates.data?.sellBookingOpen) ?? false)
        let moveColor: Color = move == 1 ? Sr.up : (move == -1 ? Sr.down : .clear)
        return Button { onBook(side) } label: {
            VStack(spacing: 1) {
                Text(value.replacingOccurrences(of: ",", with: "").ifBlank("-"))
                    .font(.sr(17, .semibold))
                    .foregroundStyle(move == 0 ? Sr.black : .white)
                    .lineLimit(1).minimumScaleFactor(0.7)
                    .padding(.horizontal, 4).padding(.vertical, 2)
                    .background(moveColor, in: RoundedRectangle(cornerRadius: 3))
                Text(T(bookable && !open ? "CLOSED" : (move == 1 ? "▲ UP" : (move == -1 ? "▼ DOWN" : "—"))))
                    .font(.sr(9, .medium))
                    .foregroundStyle(move == 1 ? Sr.up : (move == -1 ? Sr.down : Sr.text))
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .disabled(!open)
        .accessibilityLabel("\(side.capitalizedFirst) \(row.label), \(value.ifBlank("unavailable"))")
        .accessibilityHint(open ? T("Book") : "")
    }
}

struct TradingContacts: View {
    let booking: [String]
    let help: [String]

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            ForEach([("Booking", booking), ("Help", help)], id: \.0) { label, numbers in
                if !numbers.isEmpty {
                    Text(T(label)).font(.sr(12, .medium)).foregroundStyle(Sr.text)
                    HStack(spacing: 12) {
                        ForEach(numbers, id: \.self) { number in
                            Button { ExternalLinks.dial(number) } label: {
                                HStack(spacing: 6) {
                                    Image(systemName: "phone.fill").font(.system(size: 13)).foregroundStyle(Sr.goldDeep)
                                    Text(number).font(.sr(14, .semibold)).foregroundStyle(Sr.black).lineLimit(1)
                                }
                                .frame(maxWidth: .infinity, minHeight: 40, alignment: .leading)
                            }
                            .buttonStyle(.plain)
                            .accessibilityLabel("\(T("Call")) \(number)")
                        }
                    }
                }
            }
        }
    }
}

struct BookingSheet: View {
    let row: RateRow
    let initialSide: String
    let rates: RatesState

    @Environment(\.dismiss) private var dismiss
    @Environment(Router.self) private var router
    @State private var side = "buy"
    @State private var quantity = ""
    @State private var note = ""
    @State private var settings: BookingSettings?
    @State private var quote: BookingQuote?
    @State private var secondsLeft = 0
    @State private var loading = false
    @State private var error = ""
    @State private var done = ""

    private var live: RateRow { rates.data?.rows.first { $0.key == row.key } ?? row }
    private var liveRate: String { side == "buy" ? live.sell : live.buy }
    private var unitGrams: Double { row.unit.localizedCaseInsensitiveContains("KG") ? 1000 : 10 }
    private var isSilver: Bool { row.label.localizedCaseInsensitiveContains("SILVER") }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 0) {
                if !done.isEmpty {
                    VStack(spacing: 0) {
                        IconCircle(systemName: "checkmark.circle.fill", dark: false, size: 72)
                        Text(T("Booking received")).font(.sr(26, .semibold)).foregroundStyle(Sr.black).padding(.top, 14)
                        Text(done).font(.sr(14)).foregroundStyle(Sr.text).multilineTextAlignment(.center).padding(.top, 6)
                        GoldButton(title: "Done") { dismiss() }.padding(.top, 18)
                    }
                    .frame(maxWidth: .infinity)
                } else {
                    form
                }
            }
            .padding(.horizontal, 22)
            .padding(.top, 24)
            .padding(.bottom, 28)
        }
        .background(Sr.surface)
        .scrollDismissesKeyboard(.interactively)
        .task {
            side = initialSide
            settings = try? await API.bookingSettings()
        }
        .task(id: quote?.quoteToken) { await runCountdown() }
    }

    @ViewBuilder private var form: some View {
        Eyebrow(text: "Book at live rate")
        Text("\(T(side == "buy" ? "Buy" : "Sell")) \(row.label)").font(.sr(26, .semibold)).foregroundStyle(Sr.black)
        HStack(spacing: 0) {
            sideButton("buy", Sr.buy)
            sideButton("sell", Sr.sell)
        }
        .padding(4)
        .background(Sr.cream, in: Capsule())
        .padding(.top, 14)

        VStack(alignment: .leading, spacing: 10) {
            if !error.isEmpty { ErrorBox(text: error) }
            if let settings, !settings.isEnabled { ErrorBox(text: settings.closedMessage) }
        }
        .padding(.top, 14)

        if let quote {
            VStack(spacing: 0) {
                HStack(spacing: 8) {
                    Image(systemName: "timer").foregroundStyle(Sr.gold)
                    Text(T("Rate locked for ")).font(.sr(13)).foregroundStyle(.white)
                    + Text("\(secondsLeft)s").font(.sr(13, .bold)).foregroundStyle(Sr.gold)
                    Spacer()
                }
                .padding(12)
                .background(Sr.night)
                VStack(spacing: 8) {
                    SummaryLine(label: "Product", value: quote.rateLabel)
                    SummaryLine(label: "Type", value: T(quote.side == "buy" ? "Buy" : "Sell"))
                    SummaryLine(label: "Quantity", value: Money.grams(quote.quantityGrams))
                    SummaryLine(label: "Rate", value: "\(Money.rate(quote.rate)) / \(quote.unit)")
                    SummaryLine(label: "Total", value: Money.rupees(quote.amount).replacingOccurrences(of: ",", with: ""), bold: true)
                }
                .padding(14)
            }
            .clipShape(RoundedRectangle(cornerRadius: 16))
            .overlay(RoundedRectangle(cornerRadius: 16).stroke(Sr.line, lineWidth: 1))
            SrField(label: "Note for the desk (optional)", text: $note, multiline: true).padding(.top, 12)
            GoldButton(title: "Confirm Booking", loading: loading) { confirm(quote) }.padding(.top, 16)
            Button(T("Change quantity")) { self.quote = nil }
                .font(.sr(13)).foregroundStyle(Sr.text).frame(maxWidth: .infinity).padding(12)
            Text(T("Your booking is a request. The desk confirms it and you will be notified."))
                .font(.sr(12)).foregroundStyle(Sr.text)
        } else {
            VStack(alignment: .leading, spacing: 2) {
                Text(T("LIVE \(side.uppercased()) RATE")).font(.sr(11, .bold)).foregroundStyle(Sr.text)
                HStack(alignment: .lastTextBaseline, spacing: 8) {
                    Text(liveRate.isBlank ? T("Closed") : Money.rate(liveRate)).font(.sr(28, .semibold)).foregroundStyle(Sr.black)
                    Text("\(T("per")) \(row.unit)").font(.sr(13)).foregroundStyle(Sr.text)
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(16)
            .background(Sr.goldSoft, in: RoundedRectangle(cornerRadius: 16))
            SrField(label: "Quantity (grams)", text: $quantity, keyboard: .decimalPad)
                .padding(.top, 14)
                .onChange(of: quantity) { _, value in
                    let clean = String(value.filter { $0.isNumber || $0 == "." }.prefix(9))
                    if clean != value { quantity = clean }
                }
            ScrollView(.horizontal, showsIndicators: false) {
                HStack(spacing: 8) {
                    ForEach(isSilver ? [500, 1000, 5000] : [1, 10, 50, 100], id: \.self) { grams in
                        Chip(title: Money.grams("\(grams)"), selected: quantity == "\(grams)") { quantity = "\(grams)" }
                    }
                }
            }
            .padding(.top, 8)
            if let limits = isSilver ? settings?.silver : settings?.gold, !limits.minGrams.isBlank {
                Text("Min \(Money.grams(Money.trimmed(limits.minGrams))) · Max \(Money.grams(Money.trimmed(limits.maxGrams)))")
                    .font(.sr(12)).foregroundStyle(Sr.text).padding(.top, 6)
            }
            let estimate = Money.double(quantity) * Money.double(liveRate) / unitGrams
            HStack {
                Text(T("Estimated amount")).font(.sr(14)).foregroundStyle(Sr.text)
                Spacer()
                Text(estimate > 0 ? Money.rupees(String(format: "%.2f", estimate)).replacingOccurrences(of: ",", with: "") : "-")
                    .font(.sr(16, .bold)).foregroundStyle(Sr.black)
            }
            .padding(.top, 12)
            GoldButton(title: "Lock Rate", icon: "lock.fill", loading: loading) { lockRate() }.padding(.top, 16)
        }
    }

    private func sideButton(_ value: String, _ color: Color) -> some View {
        let allowed = settings.map { value == "buy" ? $0.allowBuy : $0.allowSell } ?? true
        return Button {
            side = value
            error = ""
        } label: {
            Text(T(value.capitalizedFirst))
                .font(.sr(14, .bold))
                .foregroundStyle(side == value ? .white : (allowed ? Sr.text : Sr.line))
                .frame(maxWidth: .infinity, minHeight: 40)
                .background(side == value ? color : .clear, in: Capsule())
        }
        .buttonStyle(.plain)
        .disabled(!allowed || quote != nil)
    }

    private func lockRate() {
        guard Money.double(quantity) > 0 else { error = "Enter the quantity in grams."; return }
        error = ""
        loading = true
        hideKeyboard()
        Task {
            defer { loading = false }
            do {
                quote = try await API.quote(QuoteRequest(rateKey: row.key, side: side, quantityGrams: quantity))
            } catch {
                if (error as? APIError)?.isUnauthorized == true {
                    dismiss()
                    router.requireLogin("Please login again to book.") {}
                } else {
                    self.error = ErrorMessage.api(error, fallback: "Could not lock the rate.")
                }
            }
        }
    }

    private func confirm(_ quote: BookingQuote) {
        loading = true
        Task {
            defer { loading = false }
            do {
                let result = try await API.book(BookRequest(quoteToken: quote.quoteToken, note: note.trimmingCharacters(in: .whitespacesAndNewlines)))
                done = result.message + (result.booking.map { " Booking #\($0.id)." } ?? "")
                self.quote = nil
            } catch {
                self.error = ErrorMessage.api(error, fallback: "Could not place the booking.")
            }
        }
    }

    private func runCountdown() async {
        guard let current = quote else { return }
        secondsLeft = current.expiresIn
        while secondsLeft > 0 {
            try? await Task.sleep(for: .seconds(1))
            if Task.isCancelled { return }
            secondsLeft -= 1
        }
        if quote == current {
            quote = nil
            error = "The locked rate expired. Please lock the latest rate again."
        }
    }
}
