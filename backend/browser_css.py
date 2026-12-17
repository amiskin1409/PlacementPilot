"""Phase 14C checks on mounted views in the isolated browser smoke journey."""
import os
import re
from pathlib import Path

from playwright.sync_api import expect


LONG_PROJECT = "PlacementAnalyticsPipeline" * 4


def themes(page):
    page.emulate_media(reduced_motion="reduce")
    try:
        for theme in ("light", "dark"):
            page.get_by_role("button", name=f"{theme.title()} theme").click()
            expect(page.locator("html")).to_have_attribute("data-theme", theme)
            yield theme
    finally:
        page.emulate_media(reduced_motion="null")


def capture(element, name):
    if directory := os.getenv("PLACEMENT_CSS_SCREENSHOTS"):
        element.screenshot(path=Path(directory) / f"{name}.png")


def style(element, prop):
    return element.evaluate("(el, prop) => getComputedStyle(el)[prop]", prop)


def contrast(element):
    """Composite translucent surfaces from the text out to the first opaque ancestor."""
    layers = element.evaluate("""el => {
        const colors = [getComputedStyle(el).color];
        for (let node = el; node; node = node.parentElement) {
            const css = getComputedStyle(node);
            if (css.backgroundImage !== 'none') throw Error('Expected a solid surface');
            colors.push(css.backgroundColor);
            if (css.backgroundColor.startsWith('rgb(')) break;
        }
        return colors;
    }""")

    def composite(layer, background):
        channels = [float(n) for n in re.findall(r"[\d.]+", layer)]
        alpha = channels[3] if len(channels) == 4 else 1
        return [alpha * front + (1 - alpha) * back for front, back in zip(channels[:3], background)]

    def luminance(channels):
        unit = [c / 255 for c in channels]
        linear = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in unit]
        return sum(c * weight for c, weight in zip(linear, (.2126, .7152, .0722)))

    background = [255., 255., 255.]
    for layer in reversed(layers[1:]):
        background = composite(layer, background)
    low, high = sorted((luminance(composite(layers[0], background)), luminance(background)))
    ratio = (high + .05) / (low + .05)
    assert ratio >= 4.5, (element.inner_text(), layers, ratio)
    return round(ratio, 2)


def check_buttons_and_badges(page):
    page.get_by_role("button", name="Start drill").click()
    for theme in themes(page):
        button = page.get_by_role("button", name="Pause", exact=True)
        link = page.get_by_role("link", name="Open incruit.online")
        quiet = page.get_by_role("button", name="Reset", exact=True)
        assert style(button, "backgroundColor") == style(link, "backgroundColor")
        assert style(button, "backgroundColor") != style(quiet, "backgroundColor")
        assert style(page.locator(".nav-item:not(.active)").first, "backgroundColor") == "rgba(0, 0, 0, 0)"
        ratios = {name: contrast(locator) for name, locator in (
            ("primary", button), ("primary link", link), ("quiet", quiet),
            ("good", page.get_by_text("Running", exact=True)), ("info", page.locator(".tag.info").first),
            ("low", page.locator(".tag.low").first))}
        print(theme, "text contrast", ratios)
    page.get_by_role("button", name="Reset", exact=True).click()


def check_preparation(page):
    budget = page.locator(".preparation-plan fieldset").first
    mode = budget.get_by_label("Learning mode")
    for theme in themes(page):
        page.set_viewport_size({"width": 360, "height": 800})
        mode.select_option("practice")
        mode.select_option("mixed")
        budget.get_by_text("Adjust a task estimate", exact=True).click()
        budget.get_by_label("Custom hours").fill("3")
        budget.get_by_label("Custom hours").fill("")
        assert budget.evaluate("""el => {
            const panel = el.closest('.panel').getBoundingClientRect();
            return [...el.querySelectorAll('input, select, button')].every(control => {
                const rect = control.getBoundingClientRect();
                return rect.left >= panel.left && rect.right <= Math.min(panel.right, innerWidth);
            });
        }""")
        contrast(mode)
        capture(budget.locator("details[open]"), f"preparation-{theme}")
        budget.get_by_text("Adjust a task estimate", exact=True).click()
        page.set_viewport_size({"width": 1280, "height": 820})


def long_project_title(route):
    response = route.fetch()
    plan = response.json()
    plan["tasks"][0]["extension"]["project"] = LONG_PROJECT
    route.fulfill(response=response, json=plan)


def check_drag(page, card):
    for theme, stage in zip(themes(page), ("Applied", "Saved")):
        header = page.locator("header strong").filter(has_text=re.compile(f"^{stage}$"))
        target = page.locator(".kanban-column").filter(has=header)
        handle = card.locator(".drag-handle")
        before = style(target, "backgroundColor")
        handle.scroll_into_view_if_needed()
        handle.hover()
        page.mouse.down()
        bounds = target.locator("header").bounding_box()
        page.mouse.move(bounds["x"] + bounds["width"] / 2, bounds["y"] + bounds["height"] / 2, steps=10)
        target.locator("header").hover()
        expect(target).to_have_class(re.compile("drop-target"))
        assert style(target, "backgroundColor") != before
        assert style(card, "borderTopStyle") == "dashed"
        # A locator screenshot can scroll the board out from under the pointer.
        capture(page, f"drag-{theme}")
        page.mouse.up()
        expect(target.locator(".app-card")).to_contain_text("Synthetic Lab")
        expect(page.locator(".dragging, .drop-target")).to_have_count(0)
        assert card.get_by_label("Status for Synthetic Lab").input_value() == stage.lower()


def unavailable_section(route):
    response = route.fetch()
    meta = response.json()
    meta["counts"]["debugging"] = meta["unseen"]["debugging"] = 0
    route.fulfill(response=response, json=meta)


def check_picker(page):
    picker = page.locator(".section-picker")
    enabled = picker.locator("label").filter(has_text="aptitude")
    disabled = picker.locator("label").filter(has_text="debugging")
    expect(disabled.get_by_role("checkbox")).to_be_disabled()
    expect(disabled.get_by_role("checkbox")).not_to_be_checked()
    for theme in themes(page):
        quiet_link = page.locator("a.button.quiet").first
        start = page.get_by_role("button", name="Start timed test")
        assert style(quiet_link, "backgroundColor") != style(start, "backgroundColor")
        contrast(quiet_link)
        enabled.get_by_role("checkbox").uncheck()
        expect(enabled).not_to_have_class(re.compile(r"\bon\b"))
        off = style(enabled, "backgroundColor")
        enabled.get_by_role("checkbox").check()
        expect(enabled).to_have_class(re.compile(r"\bon\b"))
        expect(enabled).not_to_have_css("background-color", off)
        assert style(disabled, "borderTopStyle") == "dashed"
        contrast(enabled)
        capture(picker, f"picker-{theme}")


def check_active_test(page):
    from .routes.practice import BANK
    radios = page.get_by_role("radio")
    question = radios.first.get_attribute("name")
    # Exercise the incorrect-choice review even when the server shuffles questions.
    answer = next(q["answer"] for q in BANK if q["id"] == question)
    wrong = (answer + 1) % radios.count()
    first, second = page.locator(".nav-dot").all()
    for theme in themes(page):
        first.click()
        for index in (answer, wrong):
            with page.expect_response(lambda r: r.url.endswith("/answers")) as saved:
                radios.nth(index).check()
            assert saved.value.ok
        selected = page.locator(".option.selected")
        expect(selected.get_by_role("radio")).to_be_checked()
        unselected = page.locator(".option:not(.selected)").first
        assert style(selected, "backgroundColor") != style(unselected, "backgroundColor")
        expect(first).to_have_attribute("aria-current", "step")
        assert style(first, "backgroundColor") != style(second, "backgroundColor")
        assert style(first, "boxShadow") != style(second, "boxShadow")
        contrast(first)
        capture(page.locator(".practice-layout"), f"answers-{theme}")
        second.click()
        expect(second).to_have_attribute("aria-current", "step")
        expect(first).to_have_accessible_name("Question 1, answered")
        assert style(first, "textDecorationLine") == "underline"
        first.click()
        expect(radios.nth(wrong)).to_be_checked()


def check_results(page):
    page.get_by_role("button", name="Review answers").click()
    grid = page.locator(".result-hero .hero-grid")
    for theme in themes(page):
        review = page.locator(".review").filter(has=page.locator(".option.chosen"))
        backgrounds = {style(review.locator(selector).first, "backgroundColor")
                       for selector in (".option.correct", ".option.chosen", ".option:not(.correct, .chosen)")}
        assert len(backgrounds) == 3
        capture(review, f"review-{theme}")
        print(theme, "mid badge contrast", contrast(page.locator(".pill.mid").first))
        for width, columns in ((1280, 2), (961, 2), (960, 1), (390, 1)):
            page.set_viewport_size({"width": width, "height": 820})
            assert len(style(grid, "gridTemplateColumns").split()) == columns, (theme, width)
            ring, bars = [child.bounding_box() for child in grid.locator(":scope > *").all()]
            if columns == 1:
                assert bars["y"] >= ring["y"] + ring["height"]
                assert grid.evaluate("el => el.scrollWidth <= el.clientWidth")
        capture(grid, f"result-mobile-{theme}")
        page.set_viewport_size({"width": 1280, "height": 820})
