import matplotlib.pyplot as plt
import pandas as pd
import pytest

import chart_style as cs


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("tv-android-0.0", "Android TV"),
        ("APP-IOS-0.0", "iOS App"),
        ("  web-mobile ", "Mobile Web"),
        ("tv-webos-1.2.3", "LG TV (webOS)"),
        ("empty", "No referrer / direct"),
        ("Netflix", "Netflix"),  # unknown strings pass through unchanged
    ],
)
def test_label(raw, expected):
    assert cs.label(raw) == expected


def test_focal_colors_accepts_raw_or_display_focal():
    cats = ["app-android-0.0", "web-mobile"]
    assert cs.focal_colors(cats, "Android App") == [cs.ACCENT, cs.SLATE]
    assert cs.focal_colors(cats, "app-android") == [cs.ACCENT, cs.SLATE]


def test_top_n_tail_groups_the_tail_into_a_note():
    s = pd.Series(range(1, 16), index=list("abcdefghijklmno"))
    top, tail_n, tail_sum, note = cs.top_n_tail(s, n=10)
    assert len(top) == 10 and top.iloc[0] == 15
    assert (tail_n, tail_sum) == (5, 15)
    assert "n=5" in note and "12.5% of total" in note  # 15 / 120


def test_top_n_tail_no_tail_gives_empty_note():
    top, tail_n, tail_sum, note = cs.top_n_tail(pd.Series([3, 1]), n=10)
    assert (len(top), tail_n, tail_sum, note) == (2, 0, 0, "")


def test_bar_labels_horizontal_and_vertical():
    fig, ax = plt.subplots()
    cs.bar_labels(ax, ax.barh(["a", "b"], [3, 5]), horizontal=True)
    assert [t.get_text() for t in ax.texts] == ["3", "5"]
    fig2, ax2 = plt.subplots()
    cs.bar_labels(ax2, ax2.bar(["a"], [1234]), fmt="{:,.0f}")
    assert [t.get_text() for t in ax2.texts] == ["1,234"]
    plt.close(fig)
    plt.close(fig2)


def test_save_writes_exact_slot_pixels(tmp_path):
    from PIL import Image

    fig, _ = cs.new_fig("q4_autoplay_reliance")
    w, h = cs.SLOTS["q4_autoplay_reliance"]
    assert Image.open(cs.save(fig, "q4_autoplay_reliance", tmp_path)).size == (round(w * cs.DPI), round(h * cs.DPI))


def test_save_rejects_wrong_figsize(tmp_path):
    fig = plt.figure(figsize=(1, 1))
    with pytest.raises(AssertionError):
        cs.save(fig, "q4_autoplay_reliance", tmp_path)
    plt.close(fig)
