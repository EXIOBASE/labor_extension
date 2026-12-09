"""Write the labour handoff workbook onto a release tree as raw/Extensions/labour.

    <python> scripts/publish_release.py --axis e3 \
        --release-root <tree>/EXIOBASE_3_12_0_r2 \
        --workbook <data>/labor_extension/EXIOBASE_3_12_0_r2/final_table/final_labor_SUTs_3_12_0_r2.xlsx \
        --output-dir <tree>/EXIOBASE_3_12_0_r2/raw/Extensions/labour --overwrite

    <python> scripts/publish_release.py --axis rx2 \
        --release-root <tree>/EXIOBASE_3_12_0_r2_rx2 \
        --workbook <data>/labor_extension/EXIOBASE_3_12_0_r2_rx2/final_table/final_labor_SUTs_3_12_0_r2_rx2.xlsx \
        --output-dir <tree>/EXIOBASE_3_12_0_r2_rx2/raw/Extensions/labour --overwrite

Port of desire_upload_prepper's exiobase_labour_extensions_reformat.py
(2026-12), with the same method and the same files out; only the inputs are
explicit arguments instead of conf.py and environment variables. Per year
of the workbook (`--years` picks some) it writes `<output-dir>/ixi/<year>/`
and `<output-dir>/pxp/<year>/`, each with F.txt, F_Y.txt, unit.txt and
file_parameters.json (io_utils `extension_io.write_extension_folder`, which
refuses to replace existing files unless `--overwrite` is given).

- ixi: the workbook sheet on the release industry columns of the axis
  (io_utils `classification.sector_layout`), stressor labels made canonical
  (`canonical_stressor_index`). F_Y is the workbook on the final-demand
  columns (`final_demand_layout`): zero, as the workbook carries none.
- pxp: ixi times the industry-to-product mix of the year, with no share on
  a product whose released gross output is zero (io_utils
  `extension_convert.release_gross_output` and `mask_zero_output_columns`).
  e3 takes the mix from the MRSUT supply table
  `<release-root>/raw/MRSUT/MRSUT_<year>/supply.csv` (C = supply.T over
  industry output; an industry with no supply keeps a zero row, and its
  labour does not reach pxp: reported, not fixed, as before). rx2 has no
  MRSUT and takes it from the per-country supply tables
  `<release-root>/raw/sut/current/<region>_<year>_sup.csv` (io_utils
  `sut.per_country_supply.product_mix`, an unsupplied industry on the
  binary concordance). The two routes differ for unsupplied industries, so
  e3 stays on the MRSUT one.
- unit.txt: "hours" rows are M.hr, the rest 1000 p (`employment_unit`).

A year is skipped, and named, when the tree lacks its supply or its pxp
x.txt. A year whose ixi or pxp total exceeds the workbook total by more
than 1e-6 of it is an error (e3, as the original check), and on rx2 any
difference that size or a NaN or negative cell is. The e3 pxp shortfall
from unsupplied industries is printed, and refused above 1e-3 of the total
(scripts/nowcast_tail.py's limit).

rx2 needs scipy (06-SUT_balance's venv has io_utils, exiobase_meta and
scipy). e3 needs io_utils, exiobase_meta and openpyxl only.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from io_utils.classification import final_demand_layout, sector_layout
from io_utils.extension_convert import mask_zero_output_columns, release_gross_output
from io_utils.extension_io import write_extension_folder

EXTENSION = "labour"
#: The labour axis names and the io_utils.classification axis they are on.
IO_AXIS = {"e3": "exiobase3", "rx2": "rx2"}

# The workbook labels the people rows 'Employment: <skill> <sex>' and the
# hours rows 'Employment hours: <skill> <sex>'. The release carries the
# people rows as 'Employment people: ...': what unit.txt says, what
# exio_incubator's fix_employment_naming and exio_hatcher's
# get_employment_ext rename F and F_Y to, and what the shipped
# IOT_<year>_pxp/employment/F.txt carries. Renamed here, so the raw tree is
# right without the incubator's fix step.
EMPLOYMENT_NAMES = {
    "Employment: Low-skilled male": "Employment people: Low-skilled male",
    "Employment: Low-skilled female": "Employment people: Low-skilled female",
    "Employment: Medium-skilled male": "Employment people: Medium-skilled male",
    "Employment: Medium-skilled female": "Employment people: Medium-skilled female",
    "Employment: High-skilled male": "Employment people: High-skilled male",
    "Employment: High-skilled female": "Employment people: High-skilled female",
}

#: Relative tolerance of the workbook-total checks.
TOTAL_TOL = 1e-6
#: Share of the total the e3 MRSUT mix may drop (unsupplied industries).
MAX_E3_LOSS = 1e-3


def canonical_stressor_index(df: pd.DataFrame) -> pd.DataFrame:
    """Return `df` with the release stressor labels on its index.

    Surrounding whitespace is stripped, the workbook's 'Employment: ...'
    people rows become 'Employment people: ...', and the index is named
    'stressor'. Raises if two rows collapse onto one label or if an
    'Employment: ...' row is left that EMPLOYMENT_NAMES does not cover.
    """
    out = df.copy()
    out.index = pd.Index([str(s).strip() for s in out.index], name="stressor")
    out = out.rename(index=EMPLOYMENT_NAMES)
    if not out.index.is_unique:
        dup = out.index[out.index.duplicated()].tolist()
        raise ValueError(f"duplicate stressor labels after renaming: {dup}")
    legacy = [s for s in out.index if s.startswith("Employment: ")]
    if legacy:
        raise ValueError(f"stressor labels not covered by EMPLOYMENT_NAMES: {legacy}")
    return out


def employment_unit(index: pd.Index) -> pd.DataFrame:
    """unit table for the labour stressors: 'hours' rows are M.hr, the rest 1000 p.

    The rule exio_incubator's fix_employment_unit reconstructs the table
    with and exio_hatcher's get_employment_ext sets by hand.
    """
    unit = pd.DataFrame({"unit": "1000 p"}, index=index)
    unit.loc[unit.index.str.contains("hours", case=False), "unit"] = "M.hr"
    unit.index.name = "stressor"
    return unit


def workbook_years(book: pd.ExcelFile) -> list[int]:
    """The year sheets of the workbook, sorted."""
    return sorted(int(s) for s in book.sheet_names if str(s).isdigit())


def read_sheet(book: pd.ExcelFile, year: int, axis: str) -> pd.DataFrame:
    """One year of the workbook, stressors x (region, sector), canonical labels.

    e3 sheets are wide (two header rows, region and sector name); other axes
    are written long ((region, sector) rows, stressors as columns), since
    159 x 163 columns do not fit an Excel sheet.
    """
    if axis == "e3":
        exten = pd.read_excel(book, sheet_name=str(year), header=[0, 1], index_col=[0])
    else:
        exten = pd.read_excel(book, sheet_name=str(year), header=0, index_col=[0, 1]).T
    return canonical_stressor_index(exten)


def mrsut_product_mix(release_root: Path, year: int) -> pd.DataFrame:
    """(region, industry) x (region, product) product mix from the MRSUT supply.

    supply.csv is products x industries; C = supply.T over industry output.
    An industry with no supply gets a zero row (its output is replaced by
    1e-24 before the division, as in the original).
    """
    supply = pd.read_csv(release_root / "raw" / "MRSUT" / f"MRSUT_{year}" / "supply.csv",
                         header=[0, 1], index_col=[0, 1], sep="\t")
    make = supply.T
    ind_out = supply.sum(axis=0).replace(0, 0.000000000000000000000001)
    return make.div(ind_out, axis=0)


def _check_total(year: int, name: str, value: float, total: float, *, two_sided: bool) -> None:
    excess = value - total
    if (abs(excess) if two_sided else excess) > abs(total) * TOTAL_TOL:
        raise ValueError(f"{year} {name}: total {value} does not match the workbook total {total}")


def build_e3_year(exten: pd.DataFrame, release_root: Path, year: int
                  ) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """F ixi, F pxp and F_Y of one e3 year from its canonical workbook sheet."""
    ixi_cols = sector_layout(IO_AXIS["e3"], "ixi")
    pxp_cols = sector_layout(IO_AXIS["e3"], "pxp")
    fd_cols = final_demand_layout(IO_AXIS["e3"])

    F = exten.reindex(columns=ixi_cols).fillna(0)
    F.columns.names = ["region", "sector"]
    F.index.names = ["stressor"]
    F_Y = exten.reindex(columns=fd_cols).fillna(0)
    F_Y.columns.names = ["region", "category"]
    F_Y.index.names = ["stressor"]

    # No share for a product the released core snapped to x = 0: such
    # columns are zeroed and each touched industry's row renormalised; an
    # industry whose every product has x = 0 keeps its row as supplied.
    x = release_gross_output(release_root, year, "pxp")
    T, report = mask_zero_output_columns(mrsut_product_mix(release_root, year), x,
                                         label=f"labour {year}")
    F_pxp = F @ T
    F_pxp.columns.names = ["region", "sector"]
    F_pxp.index.names = ["stressor"]
    if not F_pxp.columns.equals(pxp_cols):
        raise ValueError(f"{year}: pxp columns are not the (region, product name) "
                         "classification in release order")

    on_zero, fallback = report.share_moved, report.rows_fallback
    moved = float((F.sum(axis=0).reindex(on_zero.index, fill_value=0) * on_zero).sum())
    print(f"  {year}: {moved:.6g} of {F.sum().sum():.6g} moved off zero-output products "
          f"({int((on_zero > 0).sum())} industries supplied one); "
          f"{len(fallback)} industries kept their row as supplied because every "
          f"product they supply has x = 0{': ' + str(fallback) if fallback else ''}")

    total = exten.sum().sum()
    fd_total = F_Y.sum().sum()
    _check_total(year, "pxp", F_pxp.sum().sum() + fd_total, total, two_sided=False)
    _check_total(year, "ixi", F.sum().sum() + fd_total, total, two_sided=False)
    lost = float(F.to_numpy(float).sum() - F_pxp.to_numpy(float).sum())
    if abs(lost) > 1e-9 * abs(float(total)):
        zero_rows = T.index[T.sum(axis=1) == 0]
        lost_cols = F.reindex(columns=zero_rows).sum(axis=0)
        lost_cols = lost_cols[lost_cols != 0]
        print(f"  {year}: the MRSUT mix drops {lost:.6g} of {float(total):.6g} "
              f"({lost / float(total):.2e}) over {len(lost_cols)} industries with no supply")
        if abs(lost) > MAX_E3_LOSS * abs(float(total)):
            raise ValueError(f"{year}: product mix loss {lost / float(total):.2e} is material")
    return F, F_pxp, F_Y


def build_country_axis_year(exten: pd.DataFrame, release_root: Path, year: int, axis: str
                            ) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """F ixi, F pxp and F_Y of one year on an axis without an MRSUT (rx2)."""
    from io_utils.sut.per_country_supply import product_mix as country_product_mix

    ixi_cols = sector_layout(IO_AXIS[axis], "ixi")
    pxp_cols = sector_layout(IO_AXIS[axis], "pxp")
    fd_cols = final_demand_layout(IO_AXIS[axis])
    unknown = exten.columns.difference(ixi_cols)
    if len(unknown):
        raise ValueError(f"{year}: {len(unknown)} workbook columns are not on the {axis} "
                         f"industry layout, e.g. {list(unknown[:3])}")
    F = exten.reindex(columns=ixi_cols).fillna(0).astype(float)
    F.columns.names = ["region", "sector"]
    F.index.name = "stressor"
    F_Y = pd.DataFrame(0.0, index=F.index, columns=fd_cols)
    F_Y.columns.names = ["region", "category"]

    x = release_gross_output(release_root, year, "pxp")
    reports: list = []
    C = country_product_mix(release_root / "raw" / "sut" / "current", year,
                            axis=IO_AXIS[axis], x=x, reports=reports)
    F_pxp = pd.DataFrame((C.T @ F.to_numpy().T).T, index=F.index, columns=pxp_cols)
    F_pxp.columns.names = ["region", "sector"]

    total = float(exten.to_numpy(float).sum())
    for name, frame in (("ixi", F), ("pxp", F_pxp)):
        arr = frame.to_numpy(float)
        if np.isnan(arr).any() or (arr < 0).any():
            raise ValueError(f"{year} {name}: NaN or negative cells")
        _check_total(year, name, float(arr.sum()), total, two_sided=True)
    print(f"  {year}: total {total:,.3f}; pxp - ixi {F_pxp.to_numpy().sum() - F.to_numpy().sum():.3e}; "
          f"zero-output mask touched {sum(len(r.rows_touched) for r in reports)} industries "
          f"in {len(reports)} regions")
    return F, F_pxp, F_Y


def buildable_years(axis: str, release_root: Path, years: list[int]) -> list[int]:
    """The years the tree has the product mix inputs and the pxp x.txt for."""
    regions = list(dict.fromkeys(sector_layout(IO_AXIS[axis], "ixi").get_level_values(0)))
    sut = release_root / "raw" / "sut" / "current"

    def has_inputs(yr: int) -> bool:
        if not (release_root / "raw" / "IOT_txt" / f"IOT_{yr}_pxp" / "x.txt").exists():
            return False
        if axis == "e3":
            return (release_root / "raw" / "MRSUT" / f"MRSUT_{yr}" / "supply.csv").exists()
        return all((sut / f"{r}_{yr}_sup.csv").exists() for r in regions)

    return [yr for yr in years if has_inputs(yr)]


def publish(axis: str, release_root: Path, workbook: Path, output_dir: Path,
            years: list[int] | None = None, overwrite: bool = False) -> list[int]:
    """Write ixi and pxp year folders for `axis`; returns the years written."""
    if axis not in IO_AXIS:
        raise ValueError(f"axis must be one of {sorted(IO_AXIS)}, got {axis!r}")
    if axis != "e3":
        # An rx2 run must not read an e3 tree or write into one.
        for label, path in (("release root", release_root), ("workbook", workbook),
                            ("output", output_dir)):
            if axis not in Path(path).as_posix():
                raise SystemExit(f"--axis {axis}: {label} {path} does not name the axis; refusing")
    print(f"axis {axis}: workbook {workbook}; release root {release_root}; output {output_dir}")
    book = pd.ExcelFile(workbook)
    in_book = workbook_years(book)
    if not in_book:
        raise SystemExit(f"{workbook}: no year sheets")
    print(f"labour years in {workbook.name}: {in_book[0]}-{in_book[-1]} ({len(in_book)})")
    if years:
        absent = sorted(set(years) - set(in_book))
        if absent:
            raise SystemExit(f"--years {absent} are not sheets of {workbook.name}")
        in_book = [yr for yr in in_book if yr in set(years)]
    todo = buildable_years(axis, release_root, in_book)
    if len(todo) < len(in_book):
        print(f"  skipping {sorted(set(in_book) - set(todo))}: no supply table or "
              f"IOT_txt x.txt for those years in this release")

    for yr in todo:
        exten = read_sheet(book, yr, axis)
        if axis == "e3":
            F, F_pxp, F_Y = build_e3_year(exten, release_root, yr)
        else:
            F, F_pxp, F_Y = build_country_axis_year(exten, release_root, yr, axis)
        unit = employment_unit(F.index)
        for system, frame in (("ixi", F), ("pxp", F_pxp)):
            write_extension_folder(output_dir / system / str(yr), EXTENSION, system,
                                   frame, F_Y, unit, axis=IO_AXIS[axis], overwrite=overwrite)
        print(f"  - wrote ixi and pxp for {yr}")
    return todo


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--axis", choices=sorted(IO_AXIS), required=True)
    ap.add_argument("--release-root", type=Path, required=True,
                    help="the release tree the product mix and x.txt are read from")
    ap.add_argument("--workbook", type=Path, required=True,
                    help="the handoff workbook final_labor_SUTs_<version>[_<axis>].xlsx")
    ap.add_argument("--output-dir", type=Path, required=True,
                    help="folder that gets ixi/<year>/ and pxp/<year>/ "
                         "(the release's raw/Extensions/labour)")
    ap.add_argument("--years", type=int, nargs="+", default=None,
                    help="only these years (default: every year sheet of the workbook)")
    ap.add_argument("--overwrite", action="store_true",
                    help="replace year folders that already hold labour files")
    args = ap.parse_args(argv)
    publish(args.axis, args.release_root, args.workbook, args.output_dir,
            years=args.years, overwrite=args.overwrite)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
