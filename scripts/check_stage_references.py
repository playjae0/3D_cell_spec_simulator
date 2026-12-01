"""Run the pouch stage-reference regression against the live app or a recorded preview."""
import argparse
import os
from playwright.sync_api import expect, sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument("url", help="App URL serving the representative pouch project")
args = parser.parse_args()
expect.set_options(timeout=120000)
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("POUCH_CHROMIUM", "/usr/bin/chromium"),
                                 args=["--enable-unsafe-swiftshader"])
    page = browser.new_page(viewport={"width": 1480, "height": 960})
    page.set_default_timeout(120000)
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto(args.url.rstrip("/") + "/#pouch")
    page.locator("#page-product").click()
    page.locator("#page-overview").click()
    page.locator('.process-card[data-stage="assembly"][data-state="ready"]').click()
    expect(page.locator("#stage")).to_have_value("assembly")
    page.locator("#stage-dims-all").click()
    page.locator("#measure-tab").click()
    page.locator("#other-stage-dims").uncheck()
    page.locator("#filter").fill("양극 테이프")
    first = page.locator(".dim-card").filter(has=page.locator("summary strong", has_text="mm")).first
    name = first.locator("summary span").inner_text()
    value = first.locator("summary strong").inner_text()

    page.locator('[data-process="stacked"]').click()
    expect(page.locator("#stage")).to_have_value("stacked")
    page.locator("#stage-dims-all").click()
    count = page.locator("#measure-count").inner_text()
    page.locator("#stage-dims-all").click()
    expect(page.locator("#measure-count")).to_have_text(count)
    page.locator("#other-stage-dims").check()
    page.locator("#filter").fill(name)
    card = page.locator(".dim-card").filter(has=page.get_by_role("button", name="해당 공정 열기", include_hidden=True)).filter(has_text="S4").first
    expect(card.locator("summary strong")).to_have_text("다른 공정 · 펼쳐서 조회")
    card.locator("summary").click()
    expect(card.locator("summary strong")).to_have_text(value)
    expect(card.locator(".ref-text")).to_contain_text("CAD 기준값")
    expect(card.locator("input")).to_have_count(0)
    expect(page.locator("#stage")).to_have_value("stacked")
    labels = page.locator("#viewport svg text").all_text_contents()
    assert any("조립체 길이" in label for label in labels)
    assert not any(name in label for label in labels)
    card.get_by_role("button", name="해당 공정 열기").click()
    expect(page.locator("#stage")).to_have_value("assembly")
    page.locator("#other-stage-dims").uncheck()
    own = page.locator(".dim-card").filter(has=page.get_by_text(name, exact=True)).first
    expect(own.locator("summary strong")).to_have_text(value)
    assert not errors, errors
    print(f"PASS  S4 → S0 → S4: {name} = {value}; registered {count}; no page errors")
    browser.close()
