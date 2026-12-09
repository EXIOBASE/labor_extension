"""scripts/publish_release.py: the workbook onto raw/Extensions/labour.

Small synthetic trees: two regions, two industries, three products and one
final-demand category stand in for the release layout (the layout functions
are patched in the script and in io_utils.extension_io, whose writer checks
the columns against them). Runs under pytest or directly::

    <python> -m pytest tests/test_publish_release.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import publish_release as pr  # noqa: E402
import io_utils.extension_io as eio  # noqa: E402

REGIONS = ["AA", "BB"]
INDUSTRIES = ["Farming", "Steel"]
PRODUCTS = ["Crops", "Iron", "Scrap"]
CATEGORIES = ["Households"]
STRESSORS = ["Employment: Low-skilled male", "Employment hours: Low-skilled male"]


def _layout(axis="exiobase3", system="pxp"):
    names = PRODUCTS if system == "pxp" else INDUSTRIES
    return pd.MultiIndex.from_product([REGIONS, names], names=["region", "sector"])


def _fd_layout(axis="exiobase3"):
    return pd.MultiIndex.from_product([REGIONS, CATEGORIES], names=["region", "category"])


@pytest.fixture
def small_layout(monkeypatch):
    for module in (pr, eio):
        monkeypatch.setattr(module, "sector_layout", _layout)
        monkeypatch.setattr(module, "final_demand_layout", _fd_layout)


def _supply() -> pd.DataFrame:
    """Products x industries, block diagonal; BB Steel supplies nothing."""
    rows = pd.MultiIndex.from_product([REGIONS, PRODUCTS])
    cols = pd.MultiIndex.from_product([REGIONS, INDUSTRIES])
    V = pd.DataFrame(0.0, index=rows, columns=cols)
    V.loc[("AA", "Crops"), ("AA", "Farming")] = 90.0
    V.loc[("AA", "Iron"), ("AA", "Farming")] = 10.0
    V.loc[("AA", "Iron"), ("AA", "Steel")] = 60.0
    V.loc[("AA", "Scrap"), ("AA", "Steel")] = 0.5     # x of AA Scrap is 0 below
    V.loc[("BB", "Crops"), ("BB", "Farming")] = 50.0
    return V


def _x() -> pd.DataFrame:
    x = pd.DataFrame([(r, p) for r in REGIONS for p in PRODUCTS], columns=["region", "sector"])
    x["indout"] = [100.0, 70.0, 0.0, 50.0, 0.0, 0.0]
    return x


def _workbook_sheet(scale: float = 1.0) -> pd.DataFrame:
    """Wide e3 sheet: stressors x (region, industry name), no FD columns."""
    cols = pd.MultiIndex.from_product([REGIONS, INDUSTRIES])
    data = np.array([[10.0, 6.0, 5.0, 0.0], [20.0, 12.0, 10.0, 0.0]]) * scale
    return pd.DataFrame(data, index=[" " + s for s in STRESSORS], columns=cols)


def _e3_tree(tmp_path: Path, years=(2011,)) -> tuple[Path, Path]:
    root = tmp_path / "tree"
    for yr in years:
        mrsut = root / "raw" / "MRSUT" / f"MRSUT_{yr}"
        mrsut.mkdir(parents=True)
        _supply().to_csv(mrsut / "supply.csv", sep="\t")
        iot = root / "raw" / "IOT_txt" / f"IOT_{yr}_pxp"
        iot.mkdir(parents=True)
        _x().to_csv(iot / "x.txt", sep="\t", index=False)
    book = tmp_path / "final_labor_SUTs_test.xlsx"
    with pd.ExcelWriter(book) as writer:
        for yr in (*years, 2030):           # 2030 has no supply: skipped
            _workbook_sheet().to_excel(writer, sheet_name=str(yr))
    return root, book


def test_canonical_stressor_index_renames_people_rows():
    df = pd.DataFrame({"a": [1.0, 2.0]}, index=[" Employment: High-skilled female",
                                                "Employment hours: High-skilled female "])
    out = pr.canonical_stressor_index(df)
    assert list(out.index) == ["Employment people: High-skilled female",
                               "Employment hours: High-skilled female"]
    assert out.index.name == "stressor"


def test_canonical_stressor_index_refuses_unmapped_and_duplicates():
    with pytest.raises(ValueError, match="not covered"):
        pr.canonical_stressor_index(pd.DataFrame({"a": [1.0]}, index=["Employment: Other"]))
    with pytest.raises(ValueError, match="duplicate"):
        pr.canonical_stressor_index(pd.DataFrame(
            {"a": [1.0, 2.0]}, index=["Employment: Low-skilled male",
                                      "Employment people: Low-skilled male"]))


def test_employment_unit():
    idx = pd.Index(["Employment people: Low-skilled male", "Employment hours: Low-skilled male",
                    "Vulnerable employment: hours"], name="stressor")
    assert pr.employment_unit(idx)["unit"].tolist() == ["1000 p", "M.hr", "M.hr"]


def test_e3_publish_writes_ixi_and_masked_pxp(tmp_path, small_layout):
    root, book = _e3_tree(tmp_path)
    out = tmp_path / "out"
    assert pr.publish("e3", root, book, out) == [2011]
    assert not (out / "ixi" / "2030").exists()

    read = lambda p: pd.read_csv(p, sep="\t", header=[0, 1], index_col=0)  # noqa: E731
    F = read(out / "ixi" / "2011" / "F.txt")
    assert list(F.index) == ["Employment people: Low-skilled male",
                             "Employment hours: Low-skilled male"]
    assert list(F.columns) == list(_layout(system="ixi"))
    np.testing.assert_array_equal(F.to_numpy(), _workbook_sheet().to_numpy())

    P = read(out / "pxp" / "2011" / "F.txt")
    assert list(P.columns) == list(_layout(system="pxp"))
    row = P.iloc[0]
    # AA Farming 10 over Crops 0.9 / Iron 0.1; AA Steel 6 all on Iron, since
    # AA Scrap has x = 0; BB Farming 5 on BB Crops; nothing on a zero x.
    assert row[("AA", "Crops")] == pytest.approx(9.0)
    assert row[("AA", "Iron")] == pytest.approx(1.0 + 6.0)
    assert row[("AA", "Scrap")] == 0.0
    assert row[("BB", "Crops")] == pytest.approx(5.0)
    assert P.to_numpy().sum() == pytest.approx(F.to_numpy().sum())

    FY = read(out / "pxp" / "2011" / "F_Y.txt")
    assert list(FY.columns) == list(_fd_layout()) and (FY.to_numpy() == 0).all()
    unit = pd.read_csv(out / "pxp" / "2011" / "unit.txt", sep="\t", index_col=0)
    assert unit["unit"].tolist() == ["1000 p", "M.hr"]
    params = json.loads((out / "ixi" / "2011" / "file_parameters.json").read_text())
    assert params["name"] == "labour" and params["systemtype"] == "Extension"
    raw = (out / "ixi" / "2011" / "F.txt").read_bytes()
    assert raw.count(b"\r\n") == raw.count(b"\n") == 5      # CRLF, as on the tree


def test_e3_publish_refuses_to_overwrite_without_flag(tmp_path, small_layout):
    root, book = _e3_tree(tmp_path)
    out = tmp_path / "out"
    pr.publish("e3", root, book, out)
    with pytest.raises(FileExistsError):
        pr.publish("e3", root, book, out)
    assert pr.publish("e3", root, book, out, overwrite=True) == [2011]


def test_e3_years_must_be_workbook_sheets(tmp_path, small_layout):
    root, book = _e3_tree(tmp_path)
    with pytest.raises(SystemExit, match="2012"):
        pr.publish("e3", root, book, tmp_path / "out", years=[2012])
    assert pr.publish("e3", root, book, tmp_path / "out", years=[2011]) == [2011]


def test_e3_total_gain_is_refused(tmp_path, small_layout, monkeypatch):
    root, book = _e3_tree(tmp_path)
    original = pr.mrsut_product_mix
    monkeypatch.setattr(pr, "mrsut_product_mix", lambda root, yr: original(root, yr) * 2)
    with pytest.raises(ValueError, match="does not match the workbook total"):
        pr.publish("e3", root, book, tmp_path / "out")


def test_axis_guard_refuses_paths_without_the_axis_name(tmp_path):
    with pytest.raises(SystemExit, match="does not name the axis"):
        pr.publish("rx2", tmp_path / "tree_rx2", tmp_path / "book_rx2.xlsx", tmp_path / "out")


def test_rx2_reads_long_sheets_and_uses_the_per_country_mix(tmp_path, small_layout, monkeypatch):
    pytest.importorskip("scipy")
    from scipy import sparse
    import io_utils.sut.per_country_supply as pcs

    root = tmp_path / "tree_rx2"
    sut = root / "raw" / "sut" / "current"
    sut.mkdir(parents=True)
    for r in REGIONS:
        (sut / f"{r}_2011_sup.csv").write_text("")
    iot = root / "raw" / "IOT_txt" / "IOT_2011_pxp"
    iot.mkdir(parents=True)
    _x().to_csv(iot / "x.txt", sep="\t", index=False)
    book = tmp_path / "final_labor_SUTs_test_rx2.xlsx"
    with pd.ExcelWriter(book) as writer:
        _workbook_sheet().T.to_excel(writer, sheet_name="2011")

    C = np.array([[0.9, 0.1, 0, 0, 0, 0], [0, 1.0, 0, 0, 0, 0],
                  [0, 0, 0, 1.0, 0, 0], [0, 0, 0, 0, 0.5, 0.5]])
    seen = {}

    def fake_mix(sut_root, year, axis, x, reports):
        seen.update(sut_root=Path(sut_root), year=year, axis=axis)
        return sparse.csr_matrix(C)

    monkeypatch.setattr(pcs, "product_mix", fake_mix)
    out = tmp_path / "out_rx2"
    assert pr.publish("rx2", root, book, out) == [2011]
    assert seen == dict(sut_root=sut, year=2011, axis="rx2")
    F = pd.read_csv(out / "ixi" / "2011" / "F.txt", sep="\t", header=[0, 1], index_col=0)
    np.testing.assert_array_equal(F.to_numpy(), _workbook_sheet().to_numpy())
    P = pd.read_csv(out / "pxp" / "2011" / "F.txt", sep="\t", header=[0, 1], index_col=0)
    np.testing.assert_allclose(P.to_numpy(), _workbook_sheet().to_numpy() @ C)


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
