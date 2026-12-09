# Changelog

All notable changes to this project are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added (publishing to the release tree, 2026-12-09)

- **`scripts/publish_release.py` writes the handoff workbook onto the
  release tree**, replacing desire_upload_prepper's
  `exiobase_labour_extensions_reformat.py`, so the labour path no longer
  needs that repo. Same method, same files: ixi is the workbook on the
  release industry columns with the people rows renamed `Employment
  people: ...`; pxp is ixi times the industry-to-product mix of the year
  with no share on a product whose released `x` is zero (MRSUT supply on
  e3, per-country supply tables on rx2); F_Y is zero; unit.txt is M.hr for
  "hours" rows and 1000 p otherwise. Every input is an argument
  (`--axis`, `--release-root`, `--workbook`, `--output-dir`, `--years`,
  `--overwrite`); there are no environment defaults and no conf.py. The
  layout comes from `io_utils.classification` instead of the legacy
  meta.xlsx (identical labels and order on e3, checked), and the files are
  written by `io_utils.extension_io.write_extension_folder`, which checks
  the columns against the release layout and refuses to replace existing
  files without `--overwrite`. Differences from the old script, none of
  which changes a written number: the dead market-share branch and its
  MarketShare file requirement are gone; the e3 pxp shortfall from
  industries with no MRSUT supply is printed when above 1e-9 of the total
  and refused above 1e-3 (as `scripts/nowcast_tail.py` does; no year of
  3.12.0 release 2 drops more than 1e-9). Verified on 3.12.0 release 2,
  1995-2025 (the years the reformat writes; 2026-2028 are the tail), run
  with 06-SUT_balance's venv: rx2, all 31 years, ixi and pxp, every file
  byte-identical to the release 2 rx2 tree; e3, every file byte-identical
  to the old script rerun on the same inputs. The e3 tree itself differs
  from both by at most 5.0e-12 relative: exio_incubator rewrites its
  extensions with pymrio's `save` (`%.12g`), and every value of the new
  output rounded to 12 significant digits equals the tree's; labels,
  unit.txt and file_parameters.json are identical. With this repo's own
  venv (numpy 1.26) e3 pxp differs from the old script by up to 2e-13
  relative (matrix product summation order); ixi is identical. Tests:
  `tests/test_publish_release.py`.

### Changed (countries ILO stops reporting, 2026-11-17)

- **Carried countries follow their population instead of being held flat
  (Richard's decision of 2026-11-17).** Ukraine (ILO rows to 2021), Sudan
  and Palestine (to 2022), Lebanon and South Sudan (to 2023) kept their last
  reported workforce in every later year. Each cell is now that value times
  the country's total population of the year over that of its last reported
  year (`POP_2POP_SEX_NB_A`, ILO modelled estimates, the file the territory
  totals use, read by country code in `load_population_by_area`): a constant
  employment-to-population ratio, one factor for every sex and activity of
  a year. Ukraine: 0.927 (2022), 0.852 (2023), 0.855 (2024), 0.880 (2025),
  so 18,518.9 thousand workers in 2021 become 17,160, 15,774, 15,827 and
  16,296. By 2025 Lebanon is at 1.013 of its last year, Palestine 1.054,
  Sudan 1.046 and South Sudan 1.061. These are the factors applied to the
  ILO export's country totals; no build has been run with them. The factor
  follows the people who left, not the employment rate of those who stayed,
  so for Ukraine it is a floor on the fall and not an estimate of wartime
  employment. With `LABOR_TERRITORY_PARTICIPATION=0` (no population table)
  the carry is flat as before. Tests: `tests/test_dropout_carry.py`.
- **Ukraine's 2022 weight in the hours average is the carried workforce.**
  `UKRAINE_WAR_FACTOR = 0.845`, a number with no recorded source, is gone
  from `average_working_hours.py`: Ukraine's 2022 row is weighted by its
  2021 workforce times `ukraine_carry_factor(workforce)`, the ratio of its
  2022 to its 2021 workforce in the employment account (0.927). This closes
  R-LAB-07 below. Not changed: the same 0.845 in the ISIC3 conversion
  (`isic3_to_isic4_vectorised._UKR_FACTOR`, and the original module its
  equivalence test compares against), which that module's own comment calls
  dead, since Ukraine reports ISIC3 hours for 2009-2012 only.

### Fixed (people by skill: Taiwan, Portugal, India; 2026-11-17)

The three source-data items left open by the check of 2026-11-14 below.
Measured with `country_skill_shares` and `region_skill_shares` on the
workforce tables of the validation builds of 2026-11-10 (e3 and rx2), old
code against new; no full rebuild has been run with them. Only Taiwan,
Portugal and India change at country level; on e3 the regions TW, PT, IN and
WE (territories that take a UN region's mix), on rx2 also XKX. World people
by skill, 2019, million: low 656.6 to 658.6, medium 1,994.5 to 2,019.3, high
680.8 to 654.0 (India); 2025 changes by Taiwan and Portugal only (low 699.9
to 701.2). Tests: `tests/test_skill_from_occupation.py`.

- **Taiwan: elementary workers taken out of group 8, not group 96.**
  Taiwan's survey rows (`EMP_TEMP_SEX_OCU_NB_A`, 2001-2020, ISCO-88) have
  groups 1-6 and 8 and never 7 or 9: craft workers, operators and elementary
  labourers come as one group, filed under 8. The modelled group 96 is
  therefore the farmers alone (509 thousand in 2019, survey group 6: 507)
  and ILO extrapolates it down to 210 thousand by 2025, so splitting it left
  2.4% low-skilled in 2019 and 0.6% in 2025. A country whose survey has
  groups 6 and 8, at least five major groups and never 7 or 9 (Taiwan is the
  only one) now counts all of group 96 as medium and takes its elementary
  workers out of the modelled groups 7 + 8 by the survey ratio 9 / (7 + 8 +
  9) pooled over its UN region (Eastern Asia: Japan, Korea, Hong Kong and
  Mongolia; men 0.318, women 0.593). Taiwan's low-skilled share: 14.4%
  (1995), 11.6% (2019), 11.5% (2025); the high-skilled share is unchanged.
  Not checked against a national figure: a search for the DGBAS share of
  elementary labourers found none.
- **Portugal: the 9 / (6 + 9) ratio is pooled each side of the 2021 survey
  break.** In the survey, group 6 falls from 254 to 113 thousand at
  2020-2021 while group 9 goes from 392 to 363, and the modelled group 96
  follows (649 to 478). One ratio pooled over all years passed the farmers'
  break on to the elementary workers: low-skilled share 8.5% to 6.4%. With
  the ratio pooled over the years before 2021 and from 2021 separately
  (`RATIO_BREAKS`; men 0.391 and 0.619, women 0.749 and 0.910) it goes 7.9%
  to 7.8%. A ratio taken year by year for every country was measured and
  rejected: 51 one-year moves of the low-skilled share above 5 points over
  1995-2025, against none with the pooled ratio.
- **India: the level of ISCO-08 carried back over the ISCO-88 years.**
  India's survey rows are ISCO-88 to 2020 and ISCO-08 from 2022: group 1
  goes from 35.2 million (2020) to 17.1 million (2023), group 5 from 33.5 to
  59.0 million, and the modelled series bridges the two (high-skilled share
  17.8% in 2019, 17.0% in 2020, 11.7% in 2023). For the years to 2020 the
  shares are now scaled, skill by skill, by the 2023 share over the 2020
  share and renormalised, and 2021 and 2022 take the 2023 shares
  (`LEVEL_BREAKS`, `splice_levels`), which assumes no real change between
  2020 and 2023. High-skilled share: 4.6% (1995, was 6.8%), 12.4% (2019,
  was 17.8%), 11.8% (2020), 11.7% (2023). That the fall is the
  classification and not the labour market is read from the survey table's
  change of classification in the same years; no ILO or NSO note on it was
  read. The shares are computed over every modelled year and cut to the
  build's years afterwards, so the splice does not depend on `LABOR_YEARS`.

### Checked (branch improve-labour-account, validation rebuilds of 2026-11-10 at 8a1521f, read on 2026-11-14)

- **e3 and rx2 validation builds against release 1 of 3.12.0** (the frozen
  trees' `raw/Extensions/labour/ixi`, 1995-2025; the workbooks are the
  earlier session's `final_e3` and `final_rx2`). No negative and no missing
  cell in either build; 14 stressors; no cell with people and no hours;
  vulnerable people and hours never above the cell's totals.
  - World people (e3): -0.07% (1995) to -0.04% (2025), the territory fixes;
    only WE (-4.0% to -3.3%), WL (-0.6% to -0.4%) and WF (+0.05% to +0.12%)
    move by more than 0.01%. 2019: 3,333,357 to 3,331,859 thousand.
  - World hours (e3): -8.8% (1995) to -9.05% (2025); hours per worker 2,210
    to 2,013 in 2019. By region the change is the same in every year (the
    vacation factor): -3.85% (US) to -16.15% (RU), WE -16.7% to -17.4% with
    the territory fixes. 00-qa's symmetric move of the world total is
    -0.092 to -0.095 against its warn threshold of 0.10; no region-year
    exceeds 0.10 under its regional rule.
  - People by skill, world 2019, million: low 436.3 to 656.6, medium
    1,996.8 to 1,994.5, high 900.3 to 680.8. The regional skill shares no
    longer step at the coe-shares break years (CN, IN, ID, WA 2007, WF 2008,
    US 2001, IT 2000, and the unspliced WM 1996: high-skilled share 29.8%
    to 35.1% in release 1, 23.3% to 23.4% now), because ILO occupation sets
    the regional totals; the wage bill only shapes the split inside
    industries, where the unspliced WM 1996 break still moves the
    industry-level shares by 2.8 points (people-weighted, 6.1 in release 1;
    0.45 in a median year).
  - Vulnerable employment, world: 48.6% of people in 1995, 42.3% in 2019,
    42.2% in 2025.
  - rx2 summed to the e3 regions against the e3 build: the 44 countries
    agree; world people -0.09% to -0.12% before 2008 and -0.01% from 2010
    (the known rest-of-world gaps), world hours within 0.12% (years read:
    1995, 2000, 2005, 2007, 2010, 2015, 2019, 2022, 2025); by bucket,
    people differ by up to 1.0% (WF) and hours by up to 2.2% (WM).
  - rx2 against release 1 rx2 (1995, 2000, 2007, 2010, 2019, 2020, 2022,
    2025): world people -0.07% to -0.04%, hours -8.7% to -8.9%; Kosovo -64% to -68% and the rx2 WL bucket -17% to -20% (the
    population-to-workforce fix on territories that are their own rx2
    regions or dominate the bucket).
  - Against the superseded rebuild of 5e60983: low-skilled people -7.3%
    (1995) to +9.9% (2025), from the later change of the no-survey fallback
    (de5856d, 84cd2c1); people and hours within 0.07%.
- **Source data (open on 2026-11-14, fixed on 2026-11-17, see above).**
  Taiwan's low-skilled share falls from 2.4% (2019)
  to 0.6% (2025): ILO's modelled group 96 for Taiwan drops from 277 to 115
  thousand men and 232 to 95 thousand women over 2019-2025 (below
  agricultural employment for men in every year read and for women by
  2025), so almost nothing is left as elementary workers. India's high-skilled share falls from 17.8% (2019) to 11.7%
  (2023) and Portugal's low-skilled people drop 25.6% in 2021, both in
  ILO's modelled occupation series. The occupation, status and population
  downloads are of 2026-11-10, the employment, hours and Eurostat ones of
  2026-06-17.

### Build route for 3.12.0 release 2 (2026-11-14)

- Built by the hub: `00-workflow/scripts/labour_lane.py` (worktree of the
  ref in its `LABOUR_REF`, release 2 folders through a generated
  `config.local.yaml`, `SKIP_DOWNLOAD=1`), called by both drivers; see
  README, Running. The branch `release-2-small-fixes` (local) is main plus
  only the four release 2 fixes (Channel Islands, territory participation,
  missing territories, hours floor and regional infill), 12 stressors, for
  a release 2 without the method changes.

### Fixed (labour-risk account, branch improve-labour-account)

- **Results no longer depend on `--years`.** `scripts/build_labour_risk.py`
  cut the vulnerable table to the requested years before the informal ratio
  was pooled over survey years in range (a 2000-only build had no survey
  data, so the ratio was 1 everywhere), and child labour cut the child
  population to the requested years, losing benchmark years outside them
  (2010 alone: 128,542 thousand; within 1995-2025: 192,524). Every
  indicator is now computed over 1995-2025 plus the benchmark years and
  `--years` only picks the years written. Tests:
  `tests/test_labour_risk.py` (child labour and informal, single year equals
  the same year of a multi-year build).
- **Informal employment rebuilt on ILO's SDG 8.3.1 shares.** The old ratio
  k = pooled survey informal share / mean vulnerable share exploded where
  the vulnerable share was near zero (up to about 442,745; 571 of 6,664
  cells capped at 1 in 2016), and the informal and total survey counts were
  summed without matching the survey source (469 of 1,094 country-years,
  informal above total in 469 cells). The country rate is now
  `SDG_0831_SEX_ECO_RT_A` (national data) by sex and activity aggregate,
  interpolated and held over years, spread over the activity groups of an
  aggregate by the vulnerable profile with a logit shift that keeps the
  aggregate's rate; countries never observed are predicted from their
  vulnerable share (ratio of sums over observed countries of the UN region,
  else income group, else world, bounded to [vulnerable, 1]). World
  informal employment in the 3.12 e3 build, thousand: 1,621,142 (2005),
  1,865,490 (2019), 2,035,530 (2024), against ILO's modelled world total
  (`EMP_2IFL_SEX_NB_A`, X01) of 1,689,106, 1,891,662 and 2,058,108 (96.0%,
  98.6%, 98.9%); no cell exceeds its people or hours total (e3 and rx2,
  2016).
- **Output in the release labour extension format, stressors renamed.**
  `F.txt` columns follow the release (region, sector) order of the axis
  (`--axis e3|rx2`, io_utils `sector_layout`), with a zero `F_Y.txt` on the
  release final-demand columns and `file_parameters.json` (name
  `labour_risk`). The stressors no longer start with `Employment people` or
  `Employment hours`, which downstream composites (exio_incubator bridges,
  characterization_builder) sum into the employment totals: now
  `Informal employment: people` / `hours`, `Working poverty (below US$3 a
  day): people`, `Long hours (49 hours a week or more): people`.
- **Forced labour for XKX, CHI, BES, SJM, CXR, CCK, VAT.**
  `auxdata/countries_en.csv` has no ILO region for these codes, so they got
  none; `child_forced.ILO_REGION_EXTRA` assigns them. Regional totals are
  unchanged.
- **Long hours:** workers with unclassified hours (`HOW_BANDS_X`) are left
  out of the denominator; the docstring now says hours actually worked, not
  usual hours. A year a source lacks gives zeros instead of a KeyError.

### Fixed (3.12.0 release 2, branch improve-labour-account)

- **Carried countries keep their own vulnerable share and skill mix
  (2026-11-14).** ILO's modelled status and occupation tables stop early for
  five countries whose workforce the account carries flat (Ukraine after
  2021; Lebanon, Palestine, Sudan and South Sudan in the last years). For the
  years after the stop, `vulnerable_employment.country_shares` and
  `skill_from_occupation.region_skill_shares` took the UN region's value,
  so the country jumped in the year its series ended: in the validation
  builds of 2026-11-10 (8a1521f) Ukraine's vulnerable share went 19.0% to
  9.3% at 2021-2022 and its male high-skilled share 30.8% to 34.3%;
  rest-of-world Europe on e3 went 20.65% to 15.14% vulnerable (vulnerable
  people -26% with total people flat). A country now keeps its own nearest
  observed year (earlier first, then later); a country with no modelled row
  at all still takes the regional value. Recomputed on the validation
  workforce tables: rest-of-world Europe 2022 vulnerable share 20.65%,
  Ukraine 19.02% in 2022-2025; 10 of 1,519 e3 region-years and 16 of 4,898
  rx2 region-years change (WE, WF, WM; UKR, LBN, PSE, SDN, SSD, WF). Tests:
  `tests/test_vulnerable_employment.py`, `tests/test_skill_from_occupation.py`.
- **Channel Islands counted once (3.12.0 release 2).** ILO reports the
  islands as one entity (CHI), and Jersey (JEY) and Guernsey (GGY) were also
  rebuilt from the Factbook as "missing", so rest-of-world Europe held the
  islands twice (2020: CHI 79.4 thousand, plus JEY 60.7 and GGY 33.5). JEY
  and GGY are now built only when ILO lacks CHI
  (`from_cia_to_ilo.DOUBLE_COUNTED`). Test:
  `tests/test_supplementary_countries.py`.
- **Territory totals scaled from population to workforce (3.12.0 release 2,
  register R-LAB-04).** The 11 non-zero entities that come from the
  hand-compiled `auxdata/Exiobase_Population_Data_not_found.xlsx` (BES, CCK,
  CXR, XKX, SJM, VAT, MYT, GUF, MTQ, GLP, NRU) are total population
  (worldometers, World Bank SP.POP.TOTL, statisticstimes), and were booked as
  if every inhabitant were employed. Each total is now multiplied by the
  employment-to-population ratio of the entity's own ILO aggregate (ILO
  employment over ILO total population `POP_2POP_SEX_NB_A`, same aggregate and
  year), which `run_windows.py` now downloads. The Factbook-anchored
  entities (JEY, GGY and the rest) are labour-force figures already and are
  unchanged. `LABOR_TERRITORY_PARTICIPATION=0` restores the 3.12.0 behaviour;
  the default is on, and a missing population file stops the run rather than
  falling back silently. Effect on 2020 workforce (thousand, stage 1 only,
  scratch build): Kosovo 1,790.1 -> 606.0, Guadeloupe 407.4 -> 165.7,
  Martinique 356.6 -> 163.6, French Guiana 289.1 -> 132.6, Mayotte 284.4 ->
  103.4; rest-of-world Latin America 126,587.5 -> 125,982.2 (-0.48%),
  Europe 33,855.8 -> 32,620.0 (-3.65%, of which Kosovo -1,184.1, the
  Channel Islands fix -94.2, Isle of Man +44.5).
- **Territories ILO has no aggregate for are no longer skipped (3.12.0
  release 2).** Seychelles (Factbook), Reunion and the British Indian Ocean
  Territory (hand-compiled) are labelled "Africa: High income" or sit in a
  region with no high-income group, and were dropped silently because ILO
  has no such aggregate. They now scale against "World: <income group>"
  (`obs_status = ILO_World_income`). The Isle of Man was dropped because the
  country_converter regex does not resolve the Factbook name `isle_of_man`;
  `CIA_ISO3_OVERRIDES` resolves it. 2020 workforce, thousand: Seychelles
  50.1, Reunion 405.9, British Indian Ocean Territory 1.4, Isle of Man 44.5.
- **Two-value hours mean no longer floored; main countries with no hours
  take a regional average (3.12.0 release 2, register R-LAB-06).** With
  exactly two observed years the extrapolation filled the rest with
  `valeur // 2`, a mean floored to a whole hour (41.0 and 42.0 gave 41, not
  41.5); now `/ 2`, in both `regression_ILO_region_with_minimum*.py`. A main
  country with no hours for either sex in a (category, year) was left at zero
  hours with its people in place; it now takes the weighted average of the
  rest-of-world bucket of its ILO region (`ILO_REGION_BUCKET`: Africa WF,
  Americas WL, Arab States WM, Asia and the Pacific WA, Europe and Central
  Asia WE; the Americas bucket is the nearest there is for Canada and the
  United States), and `hours_fallbacks.csv` records it as "no hours, took
  <bucket> average". Counts of "no hours" cells: the frozen 3.12.0 log
  (`hours_fallbacks.csv`, 30 October 2026, 1995-2025) holds 0. A scratch run
  of 2015-2022 (production split, new code) logged 8 such cells (Luxembourg,
  ISIC B, every year 2015-2022; 120 sector-cells), all now infilled, 0 left;
  that gap is probably a product of the short 2015-2022 extrapolation window
  and not in the production window. Tests: `tests/test_hours_two_value_mean.py`.
- **Ukraine's weight in the 2022 hours average (measured, not changed;
  3.12.0 release 2, register R-LAB-07).** The hours average gives Ukraine
  0.845 of its 2021 workforce in 2022 (`UKRAINE_WAR_FACTOR`), while the
  employment account holds it flat at 18,518.87 thousand (factor 1.0). In
  the rest-of-world Europe average over the 10 countries with reported hours
  (scratch run 2015-2022, 2022): Ukraine's share of the weight 53.2% against
  57.4% at factor 1.0; average weekly hours (all categories and both sexes,
  population-weighted) 39.684 against 39.637 (+0.047 hours a week, 0.12%);
  by sex and category the change runs from -0.168 to +0.007 hours a week.
  The weight is left as it is, pending the decision on Ukraine from 2022
  (decided 2026-11-17: both sides use the population ratio, see above).

### Changed (branch improve-labour-account, docs/improvement_plan_2026-11-06.md)

- **Hours per year: weekly hours * (260 - paid vacation and public holiday
  days) / 5, not * 52 (2026-11-10).** 52 weeks counts leave and holidays
  as worked. Against OECD annual hours actually worked per worker
  (`DSD_HW@DF_AVG_ANN_HRS_WKD`, 38 countries, 2019) the old formula was a
  median 15% high (0% to 33%), the new one a median 2% high (-13% to +19%),
  so it applies to the ILO and the Eurostat hours alike. Hours fall by the
  region's vacation share, 4% (US, 10 days) to 16% (RU, 42 days). Checked
  on an e3 hours-stage run from the production split (2026-11-10): people
  unchanged, world hours per worker 2,210 -> 2,012 in 2019 (-8.9%; -8.8% in
  1995, -9.0% in 2025), regions -3.8% (US) to -16.2% (RU). The
  README formula, `(weekly / 5) * (365 - vacation)`, counted weekends and
  was never the code's; corrected.
- **People by skill from ILO occupation (2026-11-10).** The number of
  people at each skill level was the industry's people times each level's
  share of the wage bill; it is now set by ILO's modelled employment by
  ISCO-08 major group (1-3 high, 4-8 medium, 9 low, the merged group 96
  split by survey ratio), by sex, with the wage-bill mix kept as the
  structure inside industries (RAS). Industry totals by sex are unchanged.
  2019 world, measured on the production split: low 13.1% -> 19.7%,
  medium 59.9% -> 59.8%, high 27.0% -> 20.4%; men and women now differ
  in skill mix (high 18.6% and 23.2%). A country without ISCO-08 survey
  rows for groups 6 and 9 gets group 6 = 0.73 (survey median ratio to
  agricultural employment) x its agricultural employment (de5856d). That
  decides China: 34.7% low-skilled, against 0.5% on its 2000 census, 27.8%
  with the world 9/(6+9) ratio and 41% with Eastern Asia's; its group 96
  (394 million, 2019) is twice its agricultural employment (185 million),
  so the world ratio was a floor. Since 84cd2c1 the agriculture route is
  used only where it leaves elementary workers (alpha x agricultural
  employment below group 96); otherwise (Taiwan's men every year, Oman's
  and Syria's women in the 1990s) the world pooled 9/(6+9) ratio applies,
  and a country's survey ratio pools only the years that report both
  groups (New Caledonia had no low-skilled workers before). The 19.7% and
  34.7% above were measured at de5856d, before that change.
  `LABOR_SKILL_FROM_WAGES=1` restores the old split.
- **Full e3 rebuild (2026-11-10, scratchpad, SUTs and downloads of the
  production run). Superseded: this run predates de5856d (the China and
  agriculture rule for the skill split) and every later fix on this
  branch (84cd2c1, the vulnerable and hours fixes f87f7c5 to 854bebc), so
  its skill figures do not match the entry above and none of its figures
  describes the current code. A new full rebuild is running; its numbers
  will replace these.** World people unchanged
  (2,390,683 thousand in 1995, 3,333,357 in 2019, 3,605,271 in 2025); 14
  stressors; no negative or NaN cell; vulnerable people and hours at or
  below the six-row total in every cell (1995, 2019). 2019 people by skill
  (thousand): low 436,331 -> 604,261, medium 1,996,768 -> 2,047,760, high
  900,258 -> 681,337. 1995 low-skilled share 11.8% -> 23.5%. World hours
  per worker 2,210 -> 2,012 (2019). Vulnerable share 48.6% (1995), 42.2%
  (2019), 42.2% (2025).
- **Process pool by default, ray only with `LABOR_RAY=1`; e3 debug CSVs go
  to `d:/indecol/data/labour/work`, not the repo root (2026-11-10).** The
  salary split runs its years on a process pool (`LABOR_WORKERS` workers;
  `LABOR_PARALLEL=serial` runs them in turn) and the hours stage runs its
  ray calls through the serial stand-in `working_hours/serial_ray.py`.
  `LABOR_RAY=1` restores ray for both. `LABOR_NO_RAY` is no longer read:
  the `LABOR_NO_RAY=1 ...` recipes in the 2026-11-06 entries below and in
  `docs/rx2_axis_plan_2026-11-06.md` describe the code of that date.

### Removed

- Twelve modules nothing imported (2026-11-10): `labor.py`, the root
  `from_cia_to_ilo.py`, `ilo_download.py`, `workforce_salary/{salary_split,
  hours_split, fix_hours, download}.py`, `working_hours/{aggregate_isic,
  average_working_hours_modified, combine_isic_3_4_ray, complete_hours_3,
  isic3_to_isic4_old}.py`. `combine_isic_3_4.py` and `isic3_to_isic4.py`
  stay as the originals the equivalence tests compare against.

### Added

- **Labour-risk account (2026-11-10, f9547df, cd122e3, 0b93e87; fixes
  above).** `scripts/build_labour_risk.py` builds a second extension,
  `labour_risk`, from the labour handoff workbook, separate from the
  labour account and never to be added to it: `Informal employment:
  people` / `hours`, `Working poverty (below US$3 a day): people`, `Long
  hours (49 hours a week or more): people`, `Child labour`, `Child labour:
  hazardous work`, `Forced labour`, `Long working hours: attributable
  deaths` and `Long working hours: attributable DALYs`. Child and forced
  labour are a modelled layer (ILO global and regional totals, country and
  industry detail by allocation). Occupational injuries are not yet
  included. Sources and method: README, `labour_risk/*.py` docstrings,
  COVERAGE.md.

- **Vulnerable employment, two stressors (2026-11-10).** `Vulnerable
  employment: people` (1000 p) and `Vulnerable employment: hours` (M.hr):
  own-account plus contributing family workers, a subset of the six
  skill-sex rows, as 3.8.2 shipped them and 3.9-3.12 did not. 3.8.2 named
  them `Employment: Vulnerable employment` and `Employment hours:
  Vulnerable employment`, and this entry first gave them `Employment
  people:` / `Employment hours:` names; they were renamed (4b91417), as the
  labour-risk rows were (3b47348), because downstream totals sum every row
  matching `Employment people.*` / `Employment hours.*` and would count
  these subsets twice. National share by sex from ILO's modelled status table, spread over
  the 14 activity groups by the country's pooled survey profile with a
  logit shift that keeps ILO's national share. World share against ILO's
  world aggregate (X01): within 0.002 in 1995, 2010, 2019 and 2025 (2019:
  42.2% of men, 42.3% of women). `vulnerable_shares.csv` in final_table.
  00-qa footprints leaves the rows out of its people and hours totals.

- **Country axis: the same code builds the rx2 (159-region) account
  (2026-11-06).** `run_windows.py --axis rx2` (environment `LABOR_AXIS`);
  `--axis e3` is the default and resolves to exactly the previous settings.
  `config.yaml` `axes.rx2` sets the rx2 SUT root, the output folders
  (`D:/data/labor_extension/EXIOBASE_3_12_0_rx2/{final_table,work}`, refused
  unless they name the axis), the workbook name
  (`final_labor_SUTs_3_12_0_rx2.xlsx`) and `skill_split_splice: inherit`
  (each rx2 region takes its e3 parent's splice year; 69 regions). ISO3 to
  region goes through `config.convert_to_region` (e3: the same
  country_converter EXIO3 call; rx2: io_utils `iso3_to_region("rx2")`).
  Hours stage: the Taiwan rule is generalised (a single-country region whose
  country reports no hours takes its e3 bucket's average; on rx2 22
  countries), the Ukraine 2022 carry runs only where UKR is in a bucket, the
  vacation table and the final region list follow the axis. The debug CSVs
  the e3 run writes into the repo root go to the axis work folder on rx2.
  `scripts/nowcast_tail.py --axis rx2` builds the pxp product mix from the
  per-country supply tables (io_utils `per_country_supply.product_mix`).
  `tests/test_axis.py` pins the e3 settings. Plan and results:
  `docs/rx2_axis_plan_2026-11-06.md`.

- **The salary split and the hours split work one region at a time
  (2026-11-06).** Both looked every value up in the all-region table, so a
  region-year cost about a minute and grew with the region count. They now
  slice the region's rows, compute, and put them back; the statements are
  unchanged (bit-identical on e3, see the plan). The salary-split year
  function moved to module level (`calcul_year_impl`) so
  `LABOR_NO_RAY=1 LABOR_PARALLEL=process LABOR_WORKERS=4` can run it on a
  process pool, since ray's raylet would not start on 2026-11-06.
  `LABOR_FINAL_TABLE_DIR` / `LABOR_WORK_DIR` redirect a check run.

- **`scripts/nowcast_tail.py`: the 2026-2028 projection as a committed
  command (2026-10-15).** Until now the tail nowcast that COVERAGE.md
  describes had no script: it was run by hand on 2026-09-18 and 09-23.
  The script projects ixi from the observed 1995-2025 years with
  `io_utils` `level_trend` (median-robust slope from 2009, capped 5%/yr,
  every target year from the observed history alone), derives pxp from
  the projected ixi through the MRSUT product mix of the target year (the
  route the observed years take in `desire_upload_prepper`), carries F_Y
  flat and copies `unit.txt`. `--check` compares with the files on the
  tree without writing: run on 2026-10-15 against the 09-23 staging it
  reproduced all three ixi years to 1.3e-7 (max abs cell difference).
  pxp could not be compared, because the MRSUT the product mix comes from
  was rewritten by the 08 core build the same morning. It also reports
  the labour that the product mix drops for industries with no output in
  the target year's MRSUT (44 industries, 4e-6 of the total on the 10-15
  MRSUT, led by PL water transport); the reformat script loses the same
  mass silently for the observed years, since its check is one-sided.
  Run it with a venv that imports `io_utils` and `exiobase_meta`
  (06-SUT_balance's does).

  **Stressor-label guard (2026-10-22).** The tail carries the last
  observed year's labels into 2026-2028 (F through the projection, F_Y
  flat, `unit.txt` verbatim), so a 2025 whose `F.txt` still has the
  workbook's `Employment: ...` rows while its `unit.txt` has the release
  `Employment people: ...` rows (the 2026-10-22 staging, where the
  incubator's fix step did not run) was projected as it was. The script
  now refuses a source year whose F, F_Y and unit.txt indices differ,
  whose F carries `Employment: ...` labels, or whose index is not named
  `stressor`, and prints the stressors it carries. `--check` on the
  current tree stops with that error until
  `desire_upload_prepper/exiobase_labour_extensions_reformat.py` (which
  now writes the release names itself) has been rerun.

  **Zero-output product mask (2026-10-22).** The pxp side was derived
  through the raw MRSUT product mix, which can hand a product the core
  snapped to x = 0 (output under 1 EUR) a sliver of its industry's labour,
  the defect 00-qa found in the energy and nutrient converters. The mix
  now goes through io_utils' `extension_convert.mask_zero_output_columns`
  with the release `raw/IOT_txt/IOT_<year>_pxp/x.txt` of the target year
  (`release_gross_output`), the one implementation the other converters
  call: products with x = 0 get no share and each touched industry's row
  is renormalised, so the pxp total still equals the ixi total. A missing
  `x.txt` raises; there is no unmasked fallback. The labour moved is
  printed per year. On the current tree for 2026 it finds nothing to do:
  the MRSUT_2026 supplies none of the 2,035 products with x = 0, so
  before and after have 0 cells on zero-output products and the same
  total, 11,594,332.268615 (checked by driving `project_year` directly,
  since the CLI stops at the label guard above until the reformat has
  been rerun). `--out-root` writes the projected years under another
  root with the same `raw/Extensions/labour` layout, for a run that must
  not touch the tree.

### Changed

- **Repointed at EXIOBASE 3.12 and rebuilt (2026-09-17/18).**
  `sut_version_folder` is now `EXIOBASE_3_12`, `sut_csv_root` follows it
  (note the folder case: 3.11.2 spells it `raw/SUT/current`, 3.12 spells it
  `raw/sut/current`), and the handoff workbook is
  `final_labor_SUTs_3_12.xlsx`.

  **The block was never in this repo.** The 3.12 SUT export had dropped the
  12 value-added rows (`w01`..`w04.d`) that `usebpdom.csv` has always
  carried below its 200 product rows, so the `w03.a/b/c` wage vectors the
  salary split reads did not exist on the 3.12 tree at all. Fixed in
  `06-SUT_balance` (`scripts/export_sut_legacy_csv.py`, commits `1c54301`
  and `d2705e8`) and retrofitted onto all 1,666 files.

  Build result, 2019 against the 3.11.2 run: world employment **3.333 bn
  people** and **2,210 hours per person**, both identical, which is the
  expected shape since ILO sets the control totals and the SUTs only decide
  how they are spread over EXIOBASE industries and skill levels. The skill
  mix moves a little, -1.1% to -1.4% for low and medium and +1.1% to +6.5%
  for high, and that traces to the input: the 3.12 wage bill is 42.23% high
  skilled against 3.11.2's 41.29%, and 50.11% medium against 51.08%.
  31 sheets (1995-2025), 12 stressors x 7,987 columns, no NaN and no
  negative cells.

  Checked before trusting the split: **no (region, ILO mapping group) cell
  has a zero wage bill** in 1995, 2005, 2019, 2025 or 2028, across all 49
  regions and all 14 groups, so the split's division by the group wage bill
  is not degenerate on this vintage. 3.12 is cleaner here than 3.11.2, where
  CN, RU and JP each had one zero group in 2019.

  Two caveats worth carrying forward. The series still ends at **2025**, the
  ILO end year, so 2026-2028 have no labour against a monetary spine that
  reaches 2028. And this build reads the **2026-09-15** SUT vintage: a full
  04 to 06 to 08 chain rerun was started on 2026-09-17, so it will need a
  rerun on the reconciled chain, the same as the energy account. The wage
  vectors actually consumed are fingerprinted in
  `indecol/data/labour/final_table/sut_wage_provenance_3_12.json` (world
  wage bill by skill and year, plus a hash), recorded because that rerun
  will overwrite the files. The SUT tree did not change during the run.

### Fixed

- **The 2006-2007 skill seam (to-do C7-3, 2026-10-27).** World low-skilled
  people and hours jumped +42% to +50% between 2006 and 2007 (4 of the 12
  stressors) while total employment moved +1.6%, and 00-qa
  `cells.breaks.extension_jump` counted 408 pxp cells over 10x at
  2006-2007. The source is not ILO, which only sets the totals: it is the
  SUT skill split of compensation of employees (`w03.a/b/c`) that the
  salary split uses to divide each industry's employment over skill levels.
  06-SUT_balance fills those rows from the legacy `coe-shares.mat`, and that
  file changes structure in one year for CN, IN, ID and WA (WA carries ID's
  shares) between 2006 and 2007: CN agriculture goes from 0.4% low skilled
  and 99.4% medium to 12.1% and 84.9%, public administration from 93% high
  skilled to 44%. WF (which carries ZA's shares) has the same kind of break
  between 2007 and 2008 (agriculture 31% to 47% low skilled), which made
  world low-skilled people rise a further 11% at 2007-2008. The same seam is
  in 3.11.3 (+41% and +46% for low-skilled male and female people).

  New `workforce_salary/skill_splice.py`, called by the salary split right
  after it reads a SUT: for each region in `config.yaml`
  `skill_split_splice` (CN, IN, ID, WA at 2007; WF at 2008) and each year
  before its break year, every industry keeps its own wage bill of the year
  and takes its low/medium/high shares from the break year's SUT, the
  structure the SUT carries for every later year. Industry totals and every
  ILO control total are unchanged; only the skill split before the break
  moves. Industries with no wage in the break year keep their own split.

  Verified without the full build: the salary split rerun for CN, IN, ID
  and WA in scratch with the splice off reproduces the production 2006
  split to 1.4e-12; with it on, it gives the regional skill totals that the
  splice predicts when applied to the staged 3.12 ixi account (people and
  hours are split over skills within region x industry x sex by the same
  shares, and hours per person do not depend on skill). World low-skilled
  people, before and after, 2005 / 2006 / 2007 / 2008, in 1000 p:
  224,281 / 232,126 / 333,678 / 370,804 before, 349,500 / 358,350 /
  366,643 / 370,804 after. Low-skilled hours 501,498 to 727,542 M.hr at
  2006-2007 before, 764,171 to 784,007 after. Cells over 10x at 2006-2007
  on ixi: 402 before, 0 after. World totals by year unchanged. WF was
  checked by the analytic route only.

  This is a fix in the labour account only. The SUT `w03.a/b/c` rows
  themselves still carry the break; the root fix belongs in
  06-SUT_balance's `coe-shares.mat` input. The US 2000-2001 and IT
  1999-2000 breaks in the same file are spliced too (next entry).

- **US and IT skill breaks spliced (to-do C7-3 follow-up, 2026-10-27).**
  Measured on the 3.12 SUT for all 49 regions, 1995-2025: for each
  region-year, the largest one-year move in the economy-wide low, medium or
  high share, with industry skill shares weighted by the staged ixi people
  (which do not depend on the split). Over the 1,470 region-years the
  median move is 0.28 points, the 95th percentile 1.68, the 99th 4.83 and
  the maximum 12.84. Fifteen region-years move more than 5 points. Seven are
  isolated steps (the region's next largest move is under 2 points): WF
  2008 (12.8), US 2001 (12.6), IT 2000 (12.0), CN 2007 (6.9), ID 2007
  (5.6), IN 2007 (5.4), WA 2007 (5.0), plus WM 1996 (5.3, next 1.6), which
  is the 1995-1996 step and is left for review. The other seven (LU 2004,
  RO 2004 and 2008, AT 2004, BE 2001 and 2004, ZA 2004, 5.5-6.5 points)
  sit in series that move in several steps and are not spliced.

  `config.yaml` `skill_split_splice` gains `US: 2001` and `IT: 2000`. US
  economy-wide people-weighted medium / high shares go from 38.3 / 58.0% in
  2000 to 50.9 / 45.4% in 2001 (US fishing medium-skilled people 36.3 to
  16.3 thousand, high 7.3 to 25.2); IT from 57.9 / 34.6% in 1999 to 47.2 /
  46.6% in 2000. Checked by the analytic route on the staged 3.12 ixi
  account (no build): US people medium / high, 1000 p, 1998 / 1999 / 2000 /
  2001: 52,403 / 53,336 / 54,014 / 71,751 and 78,957 / 80,458 / 81,787 /
  64,010 before; 69,702 / 70,743 / 71,843 / 71,751 and 62,117 / 63,067 /
  63,975 / 64,010 after. IT medium / high, 1998 / 1999 / 2000: 12,005 /
  11,986 / 9,880 and 6,903 / 7,158 / 9,747 before; 9,622 / 9,730 / 9,880
  and 9,441 / 9,541 / 9,747 after. US fishing 2000 after: 17.1 medium,
  26.4 high. Every industry's people and hours totals are unchanged (largest
  column difference 6e-11). Needs the labour rebuild with the CN-WF splice.

- **The workbook writes the release stressor names.** The handoff workbook
  labelled the people rows `Employment: <skill> <sex>` while every release
  `unit.txt`, `exio_hatcher` and the shipped `employment` account use
  `Employment people: <skill> <sex>`; `desire_upload_prepper` renamed them
  on the way in (since 2026-10-22). `working_hours/average_working_hours.py`
  (and the legacy `hours_split.py` and `average_working_hours_modified.py`)
  now write `Employment people: ...` directly. The reformat's rename map
  passes these through unchanged.

- **`read_sut_csv` accepts both spellings of the SUT row axis.** The salary
  split selects rows with `df['Row']`, which assumes the SUT CSV names its
  row axis `Row`, as 3.11.2 does in all three files. The 3.12 export left it
  unnamed, so pandas called that column `Unnamed: 0` and every wage lookup
  raised `KeyError`. Reads now normalise the first column to `Row` and raise
  if it is neither, which is what the exporter's own fix (`d2705e8`) will
  make unnecessary at source on the next full export. Verified reading both
  trees.

- **The hours stage recursively forked itself and exhausted memory.**
  `run_windows.py` ran the pipeline at module level with no
  `if __name__ == "__main__":` guard. The hours stage used
  `concurrent.futures.ProcessPoolExecutor`, which on Windows spawns children
  that re-import `__main__`, so every worker re-ran the whole driver: another
  937k-row workforce build and another 22-worker pool, recursively. One
  invocation entered stage 1a thirteen times before dying with
  `BrokenProcessPool`. The pipeline now lives in `main()` behind a guard with
  `multiprocessing.freeze_support()`.
- **The hours stage now runs end to end for the first time.** It had never
  reached its own output: `labor.py` could not call it, and once called it died
  at the first of a long chain of defects in code that had never executed. The
  handoff workbook `final_labor_SUTs_3_11_2.xlsx` is now produced: 31 sheets
  (1995-2025), 12 stressors x 7,987 columns (49 regions x 163 sectors). Global
  hours run 5.18 bn M.hr (1995) to 7.79 bn (2025) with hours per person between
  2,167 and 2,204 in every year, and no region carries employment with zero
  hours. Beyond the items below, the fixes were: the population weights, the
  RoW and Taiwan infills and the Ukraine carry-forward rewritten as merges with
  their unguarded `float(...to_string(...))` lookups made to skip rather than
  raise; four lines inside the Ukraine loop deleted, being a stale copy of the
  Taiwan block that read `a` and `t` from a loop that no longer preceded it and
  appended rows for an arbitrary country and year; `hourSplit` reading the ILO
  category from the concordance's `ISIC REV 4_ILO_Alteryx` column, as the RoW
  branch already did, instead of cutting `Summary` at the first dot to get bare
  ISIC letters that aggregation had already collapsed; and the final-table row
  build guarded on both sides, since it is fed by two different region lists.
- **The tail of `working_hour()` was nested one level too deep.** The second
  year loop, the whole final-table build and the handoff workbook write all sat
  inside the first year loop, so after computing 1995 it tried to write all 31
  sheets and raised `KeyError: 1996`; had it got past that it would have
  rebuilt everything 31 times over.
- **The hours workbook was written and read under different names**
  (`hours_split_newSUTS.xlsx` versus `hours_split.xlsx`), so the read could only
  ever have found a file left by an earlier run. One constant now.
- **Hours were never extrapolated past 2023, so a third of the world published
  zero hours.** `regression_r(..., 1995, 2023)` was hardcoded. It is the step
  that extends each country's series across the build range, and the raw ILO
  hours thin sharply at the end (3,019 series in 2023 against 1,739 in 2025, of
  5,394 rows). Past 2023 nothing was filled, so any region without a raw
  observation got nothing: six regions carrying 28% of global employment
  published zero hours for 2024 (AU, CA, CN, ID, JP, ZA) and eight carrying 32%
  for 2025 (plus LU, WM). Employment was unaffected because the workforce build
  nowcasts independently, so the two sides disagreed. Now the config range.
  Measured effect: global hours +41.9% in 2024 and +47.8% in 2025, with implied
  hours per person moving from 1,529 and 1,469 to 2,169 and 2,171.
- **`time != 2023` was dropped unconditionally from the hours series.** It
  dated from when 2023 was the ragged end of the data; 2023 is now a complete
  year (5,243 rows, as every year from 1995) in a range running to 2025, so the
  drop punched a hole through the middle and left every 2023 sector cell at
  zero. Now the `DROP_YEARS` constant, empty; set it to `{2023}` to restore.
- **Countries reporting hours only at aggregate level were discarded.** The
  first filter keeps `ISIC3|ISIC4`, so a country publishing only the ILO
  aggregate breakdown was dropped and reached the extension as a workforce with
  zero hours. Canada is the case that matters: 1,800 rows of hours, both sexes,
  1976-2025, none of it by ISIC (96 countries report ISIC4 hours; Canada is not
  one). The original carries the author's note about it, untranslated:
  `VERIFIER SI CANADA EST DANS LA NOUVELLE LISTE`. `add_isic4_from_aggregates`
  now copies each aggregate's hours onto the ISIC sections it covers, using the
  mapping read off the export's own `classif1.label` text. Coarse - the eight
  market-service sections share one value - but it is the country's own data.
  Written generically, it also picks up Paraguay. Canada comes out at 1,829
  hours per person for 2024, between Germany (1,726) and the United States
  (1,955).
- **`combine` stopped stripping the ISIC revision digit, which silently killed
  the whole aggregation stage.** `combine` is where `ECO_ISIC4_A` becomes
  `ECO_ISIC_A`, the namespace everything downstream uses:
  `aggregate_isic.py` looks up `ECO_ISIC_D`, `ECO_ISIC_E` and 42 more names,
  and those strings appear nowhere else in the repo. The rename was lost when
  the row append was rewritten: the original
  `...append(pd.Series([code, sex, classi.translate({ord(k): None for k in
  digits}), ...]))` became `new_table_150222.loc[len(...)] = new_line` carrying
  a plain `classi`, and `from string import digits` was commented out to match.
  Every lookup in `aggregate` therefore missed, every year hit its `continue`,
  and `aggregate` returned its input untouched. Restored in
  `combine_isic_3_4_vectorised`. It cannot create duplicate keys: only
  `ECO_ISIC4_*` rows are ever emitted, so there is nothing to collide with.
- **`aggregate` would have crashed the moment it did anything.** It builds its
  output with `DataFrame.append`, removed in pandas 2.0; this environment runs
  2.3.3. Only the defect above kept it from being reached. Replaced by
  `aggregate_isic_vectorised`.
- **`task_S` weighted two of its four sources by the wrong population.** Its
  normal-year branch reads `ECO_DETAILS_LMN` for both `pop_G` and `pop_J`,
  where every analogous task (and `task_S`'s own Ukraine-2022 branch) reads
  `ECO_DETAILS_G` and `ECO_DETAILS_HJ` - the only one of the 22 conversions
  where a task disagrees with itself, checked mechanically. **Corrected**
  (2026-08-03) after quantifying: 1,372 values, 4.8% of converted rows, mean
  absolute change 2.7%, median 1.6%, `ECO_ISIC4_S` mean 39.52 -> 40.45 h/week.
  Only pre-2009 years reach the accounts, as combine takes native ISIC4 from
  2009 on.
- **Kosovo contributed no converted hours at all.** The code rewrote `KOS` to
  `XKX` *before* looking up its ISIC3 rows, which are filed under `KOS`, so
  nothing matched. The relabel belongs after the lookup, and only `XKX` maps to
  an EXIOBASE region (WE). **Corrected in the converter**, which now yields 10
  rows for the year 2000. **They do not reach the accounts**: `combine`
  restricts to keys present in `hour_list`, and the hours export labels Kosovo
  `KOS`, so the newly-emitted `XKX` rows are dropped immediately after. The net
  effect on published numbers is nil. Finishing it means relabelling Kosovo at
  ingestion so every stage agrees; left undone deliberately, being 10 rows in
  one year for a region that aggregates into RoW Europe. Kosovo's post-2009
  hours were never affected, coming from native ISIC4.
  `REPRODUCE_ORIGINAL_DEFECTS` in `isic3_to_isic4_vectorised` restores both,
  and the equivalence test sets it so it still compares like for like.

- **The workforce build produced empty tables.** The retired ILO bulk
  download labelled the ISIC-Rev.4 employment breakdown `ECO_DETAILS_*`; the
  current ILOSTAT rplumber API labels the identical breakdown `ECO_ISIC4_*`
  (same suffixes: A, B, C, DE, F, G, HJ, I, K, LMN, O, P, Q, RSTU, TOTAL).
  Nothing downstream was updated, so on the new export every
  `ECO_DETAILS_*` filter matched zero rows:
  `classif_detail` came out empty, the salary split ran over an empty frame,
  and `workforce_total_iso3.csv` / `workforce_total_exio3.csv` were written
  as header-only files. `workforce_salary/workforce.py` now normalises
  `classif1` on ingestion (`normalise_classif1`) and raises if the expected
  14 detail codes plus TOTAL are not present afterwards, so a further source
  rename fails loudly instead of silently emptying the outputs. Only the
  ISIC4 family is renamed; `ECO_SECTOR_*` (used by `from_cia_to_ilo.py`) and
  `ECO_AGGREGATE_*` are untouched, and an export already using
  `ECO_DETAILS_*` passes through unchanged. Verified on the downloaded
  export: `ECO_DETAILS_TOTAL` 0 -> 28,938 rows, `classif_detail` 0 -> 14
  codes, all 14 concordance codes matched.
- **The salary split read the wrong EXIOBASE version.**
  `workforce_salary/salary_split_ray.py` had `EXIOBASE_3_10_1` hardcoded for
  both SUT inputs, and `config.py`/`config.yaml` (added earlier) were not
  actually wired to anything. The path now comes from
  `paths.sut_csv_root` and points at `EXIOBASE_3_11_2/raw/SUT/current/`
  (same `{REG}_{year}_usebpdom.csv` / `_sup.csv` naming and same `w03.a/b/c`
  wage rows, verified against 3.10.1).

### Changed

- **`aux/` renamed to `auxdata/`: Git on Windows could not see it.** `AUX` is a
  reserved DOS device name, so Git for Windows rejects any path under a
  directory called `aux` in `verify_path()` (gated on `core.protectNTFS`).
  Every `git status` on Windows reported the nine tracked files there as
  deleted while they sat intact on disk, and GitHub Desktop showed the same,
  one stray `commit -a` away from deleting them for real on the remote. Python
  was never affected (a reserved name is only rejected as the final path
  component), so the pipeline always read them fine and no output is affected.
  Reproduced in a clean repo: `git hash-object aux/f.txt` fails, `auxx/f.txt`
  with identical content succeeds. All eleven files moved as pure renames,
  blobs byte-identical, and the 34 path references across the scripts, config
  and docs were repointed.
- **Two workarounds that had accumulated around this are gone.** A
  sparse-checkout rule (`/*`, `!/aux/`) had been added to hide the phantom
  deletions; it only ever applied to two of the eleven files, because Git
  could not stat the other nine to set their skip-worktree bits, so it
  silenced nothing and blocked `git add` on those paths. Sparse checkout is
  now disabled (it was excluding nothing else). `aux/region_EXIO3.ods` was one
  of the two files it did flag, and it had gone missing from disk entirely at
  some point, invisible because Git could not look; it has been restored from
  the object database into `auxdata/`.
- **ISIC3 -> ISIC4 conversion rewritten from 3,476 lines to a lookup table.**
  `working_hours/isic3_to_isic4.py` gave each of the 22 ISIC4 targets its own
  function, and within each, every combination of "which ISIC3 sources are
  non-zero this year" was written out as a separate branch (`task_C` has five
  sources and 31 branches). All of it is one formula: the population-weighted
  mean of the target's ISIC3 sources over those that are non-zero, since a
  zero source drops out of both sums and a lone source makes the weights
  cancel. `working_hours/isic3_to_isic4_vectorised.py` holds that formula plus
  a 22-entry concordance table.

  It was also quadratic. The value lookup sat five loops deep and rescanned
  all 24,599 ISIC3 rows each pass; the population lookups rescanned the
  937,251-row workforce frame, at 89 ms each. Measured on this machine:
  236,544 population lookups (5.9 h) and 2,059,904 hours lookups (1.7 h),
  7.5 h of serial lookup cost, which is what the 22-way fan-out was there to
  hide. Each worker was handed its own pickled copy of the workforce frame,
  766 MB deep, so 16.8 GB across the pool before the recursion multiplied it.

  The replacement runs the full 88-country conversion in **0.42 s** in a
  single process. `tests/test_isic3_to_isic4_equivalence.py` runs the original
  task functions and the rewrite over the same subset and compares every
  value: 3,122 values across all 22 targets agree to 1.6e-16, i.e. floating
  point noise. The old module is kept as the reference implementation the test
  compares against.

  Two behaviours of the original are preserved deliberately and flagged rather
  than fixed: `task_S` above, and Kosovo, whose code was rewritten `KOS` ->
  `XKX` *before* its ISIC3 rows were looked up, so they never matched and
  Kosovo contributed no converted hours at all.

- **`combine` and `aggregate` vectorised.** `combine` ran four nested loops over
  `hour_list`'s unique ref_area x sex x classif1 x time (roughly 180 x 2 x 38 x
  30), doing a four-condition full-frame scan per cell and appending one row at
  a time with `.loc[len(df)] = ...`, which reallocates on every append, fanned
  out over ray to hide the cost. About half those cells could never match: the
  `classif1` loop covers the `ECO_ISIC3_*` codes, which neither input frame
  carries. It is one priority merge (ISIC3-derived before 2009; native ISIC4
  from 2009, falling back to ISIC3-derived), now in
  `combine_isic_3_4_vectorised`: **3,674 rows in 0.01 s against 31 s, on 3 of
  178 countries.** `aggregate` had the same shape, 44 full-frame scans per
  (country, sex, year); now in `aggregate_isic_vectorised`.

  `tests/test_combine_equivalence.py` compares against the real ray
  implementation: identical row set, identical `source` tags, values identical
  to the original's 6-decimal read-back (`float(df.to_string(...))` is exactly
  `round(v, 6)`, verified against the formatter). `tests/`
  `test_aggregate_equivalence.py` compares against a line-by-line transcription
  of the original loop, since the original cannot execute on pandas 2: 2,371
  rows, sources identical, carried-through rows exact, built rows within
  4.2e-07 of the 5.01e-07 bound that truncation allows.

  Two defects in `aggregate` were **corrected for this build** on the owner's
  decision (2026-08-01). Both are switchable at the top of
  `aggregate_isic_vectorised`; set them back to `ORIGINAL_YEARS` / `True` to
  reproduce 3.10 semantics:
  - `AGGREGATE_CASCADE_SKIP`, now `False`. The blocks were chained with
    `continue`, not `pass`, so if D and E were both absent for a (country, sex,
    year) then HJ, RSTU and LMN were skipped too, however complete their own
    components were.
  - `AGGREGATE_YEARS`, now the config range. It looped `range(1995, 2020)`
    while dropping the component rows for *all* years, so from 2020 on eleven
    ISIC letters vanished and no aggregate replaced them: a six-year hole in D,
    E, H, J, L, M, N, R, S, T and U against data reaching 2025.

  Measured on the three-country test input, the two corrections together add
  136 rows and lose none, and **no value that the original produced changes**.

- The salary-split year range comes from `config.yaml` (`years.start` /
  `years.end`, both inclusive) instead of three separate hardcoded
  `range(1995, 2023)` literals. Default stays 1995-2022: the ILO estimates
  now reach 2025 and the 3.11.2 SUTs reach 2028, but the CIA / hand-compiled
  supplementary countries stop at 2022 (`from_cia_to_ilo.py` loops
  `range(1991, 2023)`, and `auxdata/Exiobase_Population_Data_not_found.xlsx` has
  year columns 1990-2022 for its 21 entities). Extending past 2022 needs
  those inputs extended first. `LABOR_YEARS=2020` or `LABOR_YEARS=1995-2010`
  overrides the range for a smoke test.
- `ray` is imported lazily in `salary_split_ray.py` and the year loop falls
  back to a sequential run with `LABOR_NO_RAY=1`. The remote function body is
  unchanged (`ray.remote(calcul_year)` wraps the same function), so the ray
  and no-ray paths compute identically. This makes single-year testing
  possible without a ray install.
- Moved the hardcoded absolute SUT source path out of
  `workforce_salary/salary_split.py` into a repo-root `config.yaml`
  (`paths.salary_sut_root`). The script now imports the value from a new
  repo-root `config.py`, which loads `config.yaml` via the shared
  `io_utils.config` loader. The default resolves to exactly the path used
  before. Override per machine with a gitignored `config.local.yaml`.

### Added

- Repo-root `config.py` and `config.yaml` for path configuration.
- `.gitignore` (ignores `config.local.yaml`, caches, and generated data).
