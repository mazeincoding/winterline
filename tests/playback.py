from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="msedge", headless=True)
        page = b.new_page(viewport={"width": 1366, "height": 768})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        css = (ROOT / "themes/winterline.css").read_text()

        def serve(route):
            file = route.request.url.split(".invalid/")[1]
            if file == "":
                route.fulfill(
                    content_type="text/html",
                    body=f'<!doctype html><html class="dark"><link rel="stylesheet" href="/winterline.css"><style>:root{{--theme-background-image:url(/poses.webp)}}body{{margin:0}}main{{height:100vh}}{css}</style><body><main data-workspace-area="conversation"></main><script src="/winterline.js"></script></body></html>',
                )
            elif file in ["winterline.js", "winterline.css"]:
                route.fulfill(path=ROOT / "frontend" / file)
            elif file == "poses.webp":
                route.fulfill(path=ROOT / "themes/winterline.webp")
            elif file.startswith("quarters/") and ".." not in file:
                route.fulfill(path=ROOT / "build" / file)
            else:
                route.abort()

        page.route("**/*", serve)
        page.goto("https://winterline.invalid/")
        page.wait_for_selector("html[data-winterline-playing]", timeout=18000)
        page.keyboard.press("Alt+Shift+w")
        field = page.locator("#wl-time")
        assert field.input_value() == "15"
        page.locator("#winterline-options select").select_option("1")
        field.fill("12")
        page.get_by_role("button", name="Save").click()
        assert page.locator("#winterline-options").is_visible()
        field.fill("10")
        page.get_by_role("button", name="Save").click()
        page.wait_for_selector("html[data-winterline-playing]")
        page.reload()
        page.wait_for_selector("html[data-winterline-playing]")
        page.keyboard.press("Alt+Shift+w")
        assert field.input_value() == "10"
        page.keyboard.press("Escape")
        page.wait_for_function('document.querySelector("video").buffered.end(0)>14')
        for t, col in [
            (1, "rgb(36, 84, 134)"),
            (10.1, "rgb(163, 37, 50)"),
            (20.1, "rgb(177, 38, 97)"),
            (30.1, "rgb(36, 84, 134)"),
        ]:
            page.wait_for_function(
                'document.querySelector("video").buffered.end(0)>' + str(t)
            )
            page.evaluate('t=>document.querySelector("video").currentTime=t', t)
            page.wait_for_timeout(500)
            assert (
                page.evaluate(
                    'getComputedStyle(document.documentElement).getPropertyValue("--winter-bubble")'
                )
                == col
            )
        assert not errors, errors
        print(
            "Playback, shortcut, validation, persistence and all 3 transitions passed"
        )
        b.close()


if __name__ == "__main__":
    main()
