import pytest

from mev import licences


@pytest.mark.parametrize(
    ("licence", "expected"),
    [
        ("cc-by-igo", "CC BY-IGO"),
        ("hdx-odc-odbl", "ODbL"),
        ("Creative Commons Attribution 4.0 International (CC BY 4.0)", "CC BY 4.0"),
        ("Open Data Commons Open Database License 1.0", "ODbL"),
        ("Public Domain", "CC0"),
        ("hdx-other", None),
        ("Creative Commons Attribution-NonCommercial 4.0 (CC BY-NC 4.0)", None),
        ("GADM: free for academic and non-commercial use, redistribution not allowed", None),
    ],
)
def test_normalise(licence, expected):
    assert licences.normalise(licence) == expected


def test_require_rejects_closed_licence():
    with pytest.raises(licences.LicenceError):
        licences.require("x", "hdx-other", "", "")
