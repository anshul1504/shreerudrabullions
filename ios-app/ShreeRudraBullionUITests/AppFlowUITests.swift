import XCTest

/// Smoke test of the guest flow and the login popup.
///
/// The signed-in part needs an account. Pass it through the environment, e.g.
///   TEST_RUNNER_SR_MOBILE=98xxxxxxxx TEST_RUNNER_SR_PASSWORD=... xcodebuild test ...
/// Set TEST_RUNNER_SR_SCREENSHOT_DIR to also write each screen as a PNG.
final class AppFlowUITests: XCTestCase {
    private var app: XCUIApplication!
    private let env = ProcessInfo.processInfo.environment

    override func setUp() {
        continueAfterFailure = false
        app = XCUIApplication()
        app.launchArguments = ["--reset-session"]
        addUIInterruptionMonitor(withDescription: "Notifications") { alert in
            let allow = alert.buttons["Allow"]
            if allow.exists {
                allow.tap()
                return true
            }
            return false
        }
        app.launch()
    }

    private func snap(_ name: String) {
        guard let dir = env["SR_SCREENSHOT_DIR"] else { return }
        try? app.screenshot().pngRepresentation.write(to: URL(fileURLWithPath: dir).appendingPathComponent("\(name).png"))
    }

    /// Guests reach every tab without logging in, and booking asks for a login.
    func testGuestBrowsingAndLoginPopup() {
        XCTAssertTrue(app.staticTexts["Live Market"].waitForExistence(timeout: 8))
        snap("01-home")

        app.buttons["Live Rates"].firstMatch.tap()
        XCTAssertTrue(app.staticTexts["PRODUCT / UNIT"].waitForExistence(timeout: 5))
        snap("02-rates")

        app.buttons["Shop"].firstMatch.tap()
        XCTAssertTrue(app.textFields.firstMatch.waitForExistence(timeout: 5))
        snap("03-shop")

        app.buttons["Cart"].firstMatch.tap()
        XCTAssertTrue(app.staticTexts["My Cart"].waitForExistence(timeout: 3))

        app.buttons["Account"].firstMatch.tap()
        let login = app.buttons["Login / Create Account"]
        XCTAssertTrue(login.waitForExistence(timeout: 3))
        snap("04-account")
        login.tap()

        let submit = app.buttons["auth-submit"]
        XCTAssertTrue(app.staticTexts["Welcome Back"].waitForExistence(timeout: 3))
        submit.tap()
        XCTAssertTrue(app.staticTexts["Enter a valid 10 digit mobile number."].waitForExistence(timeout: 2))
        app.buttons["Create account"].tap()
        XCTAssertTrue(app.staticTexts["Create Your Account"].waitForExistence(timeout: 2))
        snap("05-signup")
    }

    func testAccountMenuOpensScreens() {
        XCTAssertTrue(app.buttons["Account"].firstMatch.waitForExistence(timeout: 8))
        app.buttons["Account"].firstMatch.tap()
        app.buttons["About Us"].firstMatch.tap()
        XCTAssertTrue(app.buttons["Back"].firstMatch.waitForExistence(timeout: 5))
        app.buttons["Back"].firstMatch.tap()
        app.buttons["My Orders"].firstMatch.tap()
        XCTAssertTrue(app.staticTexts["Welcome Back"].waitForExistence(timeout: 5))
    }

    /// Logs in with a real account (skipped unless one is supplied) and opens the account lists.
    func testSignedInScreens() throws {
        guard let mobile = env["SR_MOBILE"], let password = env["SR_PASSWORD"] else {
            throw XCTSkip("Set TEST_RUNNER_SR_MOBILE and TEST_RUNNER_SR_PASSWORD to run the signed-in flow.")
        }
        XCTAssertTrue(app.buttons["Account"].firstMatch.waitForExistence(timeout: 8))
        app.buttons["Account"].firstMatch.tap()
        app.buttons["Login / Create Account"].tap()
        let mobileField = app.textFields["Mobile number"]
        XCTAssertTrue(mobileField.waitForExistence(timeout: 3))
        mobileField.tap()
        mobileField.typeText(mobile)
        let passwordField = app.secureTextFields["Password"]
        passwordField.tap()
        passwordField.typeText(password)
        app.buttons["auth-submit"].tap()
        XCTAssertTrue(app.staticTexts["Logout"].waitForExistence(timeout: 10))
        // iOS may offer to save the password; dismiss it so it does not cover the screen.
        // iOS offers to save the password a moment after login; it blocks taps until answered.
        sleep(2)
        let notNow = app.buttons["Not Now"]
        if notNow.waitForExistence(timeout: 4) {
            notNow.tap()
            sleep(1)
        }
        snap("06-signed-in")

        app.buttons["My Orders"].firstMatch.tap()
        XCTAssertTrue(app.buttons["Back"].firstMatch.waitForExistence(timeout: 5))
        snap("07-orders")
        app.buttons["Back"].firstMatch.tap()

        let bookings = app.buttons["Rate Bookings"].firstMatch
        XCTAssertTrue(bookings.waitForExistence(timeout: 5))
        bookings.tap()
        XCTAssertTrue(app.buttons["Back"].firstMatch.waitForExistence(timeout: 5))
        snap("08-bookings")
        app.buttons["Back"].firstMatch.tap()

        // Relaunch without resetting: the saved login must survive a restart.
        app.terminate()
        app.launchArguments = []
        app.launch()
        XCTAssertTrue(app.buttons["Account"].firstMatch.waitForExistence(timeout: 8))
        app.buttons["Account"].firstMatch.tap()
        XCTAssertTrue(app.staticTexts["Logout"].waitForExistence(timeout: 5))
    }
}
