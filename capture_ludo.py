"""Save PNGs of the Ludo game in its main states to screenshots/.

Run:  python capture_ludo.py
Needs: pip install playwright   then   python -m playwright install chromium

The setup, spins and spin paths are real play. The rare moments (crowded tile,
capture, token home, victory) are staged with the page's own drawing code.
"""
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "screenshots"
PORT = 5055
URL = f"http://127.0.0.1:{PORT}/ludo"
NAMES = ("Anuj", "Riya")
SIZE = {"width": 1600, "height": 850}
SERVER = ("from app import app, socketio; "
          f"socketio.run(app, port={PORT}, allow_unsafe_werkzeug=True)")

# Draw a chosen position without waiting for the dice to produce it.
STAGE = """([tokens, turn, movable, message]) =>
    render({...game, tokens, turn, movable, message, canRoll: movable.length === 0})"""


def wait_for_server(server):
    for _ in range(100):
        if server.poll() is not None:
            raise SystemExit("The app stopped while starting. Run: python app.py")
        try:
            urllib.request.urlopen(URL, timeout=1)
            return
        except OSError:
            time.sleep(0.2)
    raise SystemExit("The app did not start in time.")


def save(target, name):
    target.screenshot(path=str(OUT / f"{name}.png"))
    print("saved", name)


def start_game(page):
    page.goto(URL)
    page.locator("#setup").wait_for()
    for i, name in enumerate(NAMES):
        page.fill(f"#input-name-{i}", name)


def spin(page, shot=None):
    page.click("#spin")
    if shot:
        page.wait_for_timeout(1500)
        save(page, shot)
    page.wait_for_function("() => !spinning && $('message').textContent !== 'Spinning…'")
    page.wait_for_timeout(300)


def play(page):
    start_game(page)
    save(page, "01_player_setup")
    page.click("#setup button[type=submit]")
    page.wait_for_function("() => game && game.names[0] === $('input-name-0').value")
    page.wait_for_timeout(400)
    save(page, "02_new_board")

    spin(page, shot="03_wheel_spinning")
    # Keep playing until both players have a current and a previous spin path.
    for _ in range(60):
        if page.evaluate("() => paths.every((pair) => pair[0] && pair[1])"):
            break
        movable = page.locator(".token.movable")
        if movable.count():
            movable.last.dispatch_event("click")
            page.wait_for_timeout(400)
        else:
            spin(page)
    save(page, "04_after_several_spins")
    save(page.locator(".die-panel"), "05_waterwheel_die")
    save(page.locator(".why"), "06_spin_paths")


def staged(page):
    base = [-1, -1, -1, -1]
    first, second = NAMES

    page.evaluate(STAGE, [[[3, 20, -1, -1], [10, -1, -1, -1]], 0, [0, 1],
                          f"{first} spun 4. Pick a token."])
    page.wait_for_timeout(700)
    save(page, "07_pick_a_token")

    page.evaluate(STAGE, [[[8, 8, 8, 8], [34, 34, 34, 34]], 0, [],
                          f"{first} to spin."])
    page.wait_for_timeout(500)
    save(page.locator(".board-panel"), "08_eight_tokens_on_one_tile")

    page.evaluate(STAGE, [[[2, -1, -1, -1], [31, -1, -1, -1]], 0, [],
                          f"{first} to spin."])
    page.wait_for_timeout(500)
    page.evaluate("""(message) => {
        render({...game, tokens: [[5, -1, -1, -1], [-1, -1, -1, -1]], message});
        celebrate([{type: "capture", player: 1, token: 0, square: 5}]);
    }""", f"{first} captured {second}'s token. Spin again.")
    page.wait_for_timeout(300)
    save(page, "09_capture")
    page.wait_for_timeout(900)

    page.evaluate(STAGE, [[[56, 30, -1, -1], [40, -1, -1, -1]], 0, [],
                          f"{first} brought a token home. Spin again."])
    page.wait_for_timeout(500)
    page.evaluate("() => celebrate([{type: 'home', player: 0, token: 0}])")
    page.wait_for_timeout(300)
    save(page, "10_token_home")
    page.wait_for_timeout(1000)

    page.evaluate(STAGE, [[[56, 56, 56, 56], [40, 12, *base[:2]]], 0, [],
                          f"{first} wins!"])
    page.wait_for_timeout(500)
    page.evaluate("() => celebrate([{type: 'win', player: 0}])")
    page.wait_for_timeout(2500)
    save(page, "11_victory")


def main():
    OUT.mkdir(exist_ok=True)
    server = subprocess.Popen([sys.executable, "-c", SERVER], cwd=ROOT,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        wait_for_server(server)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport=SIZE, device_scale_factor=2)
            play(page)
            staged(page)
            phone = browser.new_page(viewport={"width": 390, "height": 844},
                                     device_scale_factor=2)
            start_game(phone)
            phone.click("#setup button[type=submit]")
            phone.wait_for_timeout(800)
            phone.screenshot(path=str(OUT / "12_phone_layout.png"), full_page=True)
            print("saved 12_phone_layout")
            browser.close()
    finally:
        server.terminate()
        server.wait()
    print(f"\nDone. Images are in {OUT}")


if __name__ == "__main__":
    main()
