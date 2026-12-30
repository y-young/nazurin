import pytest

from . import api


@pytest.mark.parametrize(
    ("timestamp", "dimensions", "size_kib", "expected_bytes"),
    [
        ("1704067200", ("1200", "800"), "42", None),
        ("1704067200", ("1200", "800"), "1.5", 1536),
        (1704067200, (1200, 800), 2, 2048),
        (1704067200, (1200, 800), 1.1, None),
    ],
)
def test_get_images(
    monkeypatch: pytest.MonkeyPatch,
    timestamp: int | str,
    dimensions: tuple[int | str, int | str],
    size_kib: float | str,
    expected_bytes: int | None,
) -> None:
    monkeypatch.setattr(api, "DESTINATION", "Bilibili")
    monkeypatch.setattr(api, "FILENAME", "{timestamp:%Y%m%d}_{index}")
    width, height = dimensions
    pic = {
        "src": "https://images.example/sample.png",
        "width": width,
        "height": height,
        "size": size_kib,
    }
    item = {
        "id_str": "123",
        "modules": {
            "module_author": {"pub_ts": timestamp},
            "module_dynamic": {"major": {"draw": {"items": [pic]}}},
        },
    }

    (image,) = api.Bilibili.get_images(item)

    assert image.name == "20240101_0.png"
    assert (image.width, image.height) == (1200, 800)
    assert image._size == expected_bytes
