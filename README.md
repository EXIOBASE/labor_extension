# labor_extension
The accuracy of social satellite data is crucial in assessing the social and economic impacts of geographic locations and stakeholder categories along the life cycle of products. Our primary source of information was the [International Labour Organization (ILO)](https://www.ilo.org/), a United Nations agency that developed the [ILO Modelled Estimates (ILOEST)](https://ilostat.ilo.org/methods/concepts-and-definitions/ilo-modelled-estimates/). This model provides accurate employment data at a country and sector level and ensures the reliability and robustness of our findings. 

# Sources
* Employment by sex and economic activity -- ILO modelled estimates, Nov. 2024 - Annual : [Here](https://rshiny.ilo.org/dataexplorer22/?lang=en&segment=indicator&id=EMP_2EMP_SEX_ECO_NB_A)
* Mean weekly hours actually worked per employed person by sex and ecoomic activity - Annual : [Here](https://rshiny.ilo.org/dataexplorer22/?lang=en&segment=indicator&id=HOW_TEMP_SEX_ECO_NB_A)
* Average number of usual weekly hours of work in main job, by sex, age, professional status, full-time/part-time and economic activity (1998-2008, NACE Rev. 1.1) : [Here](https://ec.europa.eu/eurostat/databrowser/view/lfsa_ewhuna/default/table?lang=en)
* ILOSTAT, through the rplumber API (`run_windows.py` `SOURCES`), since 2026-11: employment by sex and occupation, modelled (`EMP_2EMP_SEX_OCU_NB_A`) and survey (`EMP_TEMP_SEX_OCU_NB_A`); employment by sex and status in employment, modelled (`EMP_2EMP_SEX_STE_NB_A`) and survey by economic activity (`EMP_TEMP_SEX_STE_ECO_NB_A`)
# Running

`run_windows.py` runs the whole labour account from the repo root: download, workforce (stage 1, `workforce_salary/workforce.py`, which calls the salary split and the skill split), then hours (stage 2, `working_hours/average_working_hours.py`), ending with the handoff workbook `final_labor_SUTs_<version>.xlsx` in the final_table folder. `method.md` describes each step. The labour-risk account is built afterwards by `scripts/build_labour_risk.py`, and the 2026-2028 tail on the release tree by `scripts/nowcast_tail.py`. Paths come from `config.yaml` (override per machine in `config.local.yaml`).

`scripts/publish_release.py` writes the handoff workbook onto a release tree as `raw/Extensions/labour/{ixi,pxp}/<year>/` (F.txt, F_Y.txt, unit.txt, file_parameters.json), after the core has written the tree's product mix inputs and `x.txt`. It replaces desire_upload_prepper's `exiobase_labour_extensions_reformat.py` (same method, same files) and takes every input as an argument:

```
<python> scripts/publish_release.py --axis e3 --release-root <tree> --workbook <final_table>/final_labor_SUTs_<version>.xlsx --output-dir <tree>/raw/Extensions/labour --overwrite
<python> scripts/publish_release.py --axis rx2 --release-root <rx2 tree> --workbook <rx2 final_table>/final_labor_SUTs_<version>_rx2.xlsx --output-dir <rx2 tree>/raw/Extensions/labour --overwrite
```

`--years` picks years; without `--overwrite` it refuses to replace a year folder that already holds labour files. pxp is ixi times the industry-to-product mix of the year, with no share on a product whose released `x` is zero: from the MRSUT supply on e3, from the per-country supply tables on rx2. rx2 needs scipy; 06-SUT_balance's venv has everything both axes need, and with it the e3 output is byte-identical to the old script's.

Environment variables the code reads:

| Variable | Effect |
| --- | --- |
| `--axis e3\|rx2` or `LABOR_AXIS` | country axis: `e3` (49 regions, default) or `rx2` (159 regions, needs `SKIP_DOWNLOAD=1`); see `docs/rx2_axis_plan_2026-11-06.md` |
| `SKIP_DOWNLOAD=1` | do not download the ILO and Eurostat sources; reuse the files in the data folder |
| `REUSE_WORKFORCE=1` | load `final_table/workforce.csv` instead of rebuilding stage 1 (debugging stage 2 only) |
| `SKIP_SALARY_SPLIT=1` | build the workforce table but skip the salary split (and with it the skill split) |
| `SKIP_HOURS=1` | stop after stage 1 |
| `LABOR_WORKERS=n` | worker count for the salary split's process pool (and for ray when it is on); default CPU count minus 4 |
| `LABOR_PARALLEL=serial` | run the salary split's years one after another instead of on a process pool (default `process`) |
| `LABOR_RAY=1` | use ray for the salary split and the hours stage, as before 2026-11; without it the hours stage runs its ray calls through the serial stand-in `working_hours/serial_ray.py`. `LABOR_NO_RAY` is no longer read |
| `LABOR_YEARS=2020` or `LABOR_YEARS=1995-2010` | salary split years, overriding `config.yaml` `years` (smoke tests) |
| `LABOR_REGIONS=WA,AT` | limit the salary split to these regions (profiling and smoke tests only) |
| `LABOR_FINAL_TABLE_DIR`, `LABOR_WORK_DIR` | send the final_table outputs and the debug CSVs elsewhere (check runs) |
| `LABOR_SKILL_FROM_WAGES=1` | people by skill from the wage bill, the split used until 2026-11 |
| `LABOR_TERRITORY_PARTICIPATION=0` | book the hand-compiled territory totals as population, as in 3.12.0 (default scales them to workforce) |

For EXIOBASE 3.12.0 release 2 the account is not built from this checkout. The hub drivers (`00-workflow/scripts/run_clean_rebuild.py` for e3, `run_rx2_chain.py` for rx2) call `00-workflow/scripts/labour_lane.py`, which checks out the commit named by its `LABOUR_REF` into a detached worktree under `D:/data/labor_extension/EXIOBASE_3_12_0_r2[_rx2]/src`, writes a `config.local.yaml` there that points `config.yaml`'s release 1 values (`sut_version_folder`, `paths.sut_csv_root`, `final_labor_filename` and the `axes.rx2` block) at release 2, and runs `run_windows.py` in it with `SKIP_DOWNLOAD=1`, `LABOR_FINAL_TABLE_DIR` and `LABOR_WORK_DIR` on that data folder. The workbook is `final_labor_SUTs_3_12_0_r2.xlsx` (rx2 `final_labor_SUTs_3_12_0_r2_rx2.xlsx`). `config.yaml` itself still names release 1 on every branch, so a plain `run_windows.py` from this checkout reads the release 1 SUT export and writes the unversioned `d:/indecol/data/labour/final_table`: do not run it that way while release 1 is frozen.

# Overview
We used the same definition than ILOEST for employed persons: all persons of working age who, during a specified brief period, were in the following categories: Paid employment (whether at work or with a job but not at work), or self-employment (whether at work or with an enterprise but not at work). For the missing data, ILOEST includes nationally reported observations and imputed data for countries with missing data. The imputations are not based on proxies but on a series of econometric models developed by ILO (ILO, 2023). In summary, the construction of the ILOEST database employs a dual-method approach to achieve global consistency and reliability. Nearly half of its dataset is curated from authoritative figures like national labour force surveys and government statistics, which are renowned for their cross-national comparability. To complete the database, an estimation procedure is performed directly by ILO via ILOEST. This involves logistic transformations to normalize labour force participation rates, interpolation techniques to fill data gaps, remedies for non-response biases, and the utilization of weighted least squares models for definitive country-level estimates. 
It is important to note that the ILOEST database, while comprehensive, covers only 186 countries or regions, despite the inclusion of estimated data. In contrast, the United Nations' "Standard Country or Area Codes for Statistical Use1", which serves as the primary classification system for UN publications and databases, identifies 249 unique ISO-alpha3 coded areas. Given the ILO's affiliation with the UN and its use of the M49 standard, adopting this framework helps mitigate risks of double-counting or omissions. Consequently, data for the 63 areas or countries not currently included in the ILOEST database have been supplemented by aggregating information from the [CIA World Factbook](https://www.cia.gov/the-world-factbook/) (Central Intelligence Agency, 2021), additional ILO datasets, and [Eurostat](https://github.com/EXIOBASE/labor_extension/blob/main/auxdata/countries_en.csv) data. 

# Preparing and completing ILOEST data
The overarching aim of this computational process is to enhance the specificity and longitudinal scope of workforce data, with particular emphasis on economic activity, gender distinctions, and the 1995-2022 timeframe to facilitate updates to Multi-Region Input-Output (MRIO) models.The replicable steps include:
1. Data Frame Initialization: A data frame is constructed incorporating extant data from the ILOEST database.
2. ISO-EXIOBASE Conversion: Country codes, in ISO-alpha3 format, are mapped to their EXIOBASE classifications, expedited by the ["coco converter"](https://github.com/IndEcol/country_converter) module.
3. CIA World Factbook Integration: Workforce data for 259 countries or areas are drawn from the CIA World Factbook. A [json file](https://raw.githubusercontent.com/EXIOBASE/labor_extension/refs/heads/main/auxdata/CIA.json) is available in the **auxdata** folder. Cross-validation against the ILOEST database and the M49 standard yields 43 previously unaccounted-for entities.
4. Entity Tagging: These 43 entities are then categorized for a given year based on their ILO region, subregion, and World Bank income group. This can be done with this [file](https://github.com/EXIOBASE/labor_extension/blob/main/auxdata/countries_en.csv), also available in the **auxdata** directory :
   
| ISO3 Code |   Country   |        ILO Region       |         ILO Subregion - Broad         | ILO Subregion - Detailed | World Bank Income Group | Is ILO member? | Included in ILO estimates? |
|:---------:|:-----------:|:-----------------------:|:-------------------------------------:|:------------------------:|:-----------------------:|:--------------:|:--------------------------:|
| AFG       | Afghanistan | Asia and the Pacific    | Southern Asia                         | Southern Asia            | Low income              | Yes            | Yes                        |
| ALB       | Albania     | Europe and Central Asia | Northern, Southern and Western Europe | Southern Europe          | Upper-middle income     | Yes            | Yes                        |
| DZA       | Algeria     | Africa                  | Northern Africa                       | Northern Africa          | Lower-middle income     | Yes            | Yes                        |

6. Workforce Segmentation: Workforce data for the aforementioned 43 entities are further disaggregated by economic activity and gender, employing ILOEST-derived average ratios.
To illustrate, consider Aruba (ISO-alpha3 code: ABW), one of the 43 identified entities. It had a total workforce of 51,610 in 2007. Its classifications were as follows: ILO Region: Americas, ILO Subregion: Latin America and the Caribbean, World Bank Income Group: High Income. Based on these parameters, we extracted corresponding workforce distribution ratios for gender and economic activity sectors from ILOEST and applied them to Aruba's 2007 workforce data.
7. Addressing Temporal Gaps: In cases where annual data were missing from the CIA World Factbook, the corresponding ILO subregion and World Bank income group trends were employed to fill the gaps.

As an example, if Aruba's 2008 data was missing but a 2% increase in men working in a specific sector was observed between 2007 and 2008 in the ILOEST database, this rate was applied to Aruba's 2007 data.
Note: For the remaining 20 countries or areas absent from both the ILOEST database and the CIA World Factbook, we compiled workforce data from diverse sources and employed the same segmentation methodology delineated above. The detailed results classified by ISO alpha-3 code, EXIOBASE geographical code, gender, economic sector (as per ISIC Rev.4), and year.

# Splitting the workforce into the different EXIOBASE economic sectors
Following the comprehensive workforce table obtained in the preceding steps -classified by ISO alpha-3 code, EXIOBASE geographical code, gender, economic sector (as per ISIC Rev.4), and year- the subsequent imperative is to realign these data according to EXIOBASE's distinct economic sector classifications.
Operating under the assumption that wages within a given economic sector and qualification level exhibit marginal variation, we utilized EXIOBASE's economic wage data as a scaling factor for translating ISIC Rev.4 classifications to their EXIOBASE counterparts. This approach is particularly viable given that EXIOBASE wage data are derived directly from international monetary flows and offer yearly granularity, further differentiated by gender and three levels of qualifications, namely:
* Low-skilled Qualification
* Middle-skilled Qualification
* High-skilled Qualification
  
By leveraging these EXIOBASE wage metrics as a conversion mechanism, we successfully transpose our dataset from ISIC Rev.4 classifications into the EXIOBASE framework.
The conversion from ISIC sector to EXIOBASE subsector is done accordingly to this [table](https://github.com/EXIOBASE/labor_extension/blob/main/auxdata/Exiobase_ISIC_Rev-4.xlsx).

Then for each EXIOBASE subsector j of its ISIC sector i, country k, gender g and year h we calculated the EXIOBASE subsector employment by: 

![image](https://github.com/user-attachments/assets/4d7548f8-c7e5-47cf-bde4-b0547d73fa7d)



Where:

* ![image](https://github.com/user-attachments/assets/439ffe85-c28b-44cd-a69d-0f7ca7ab1ccb)
   : the previously calculated ISIC workforce for sector i, country k, gender g and year h

* ![image](https://github.com/user-attachments/assets/af2bfb04-2ad4-498b-806c-9c9c5950e1a0)
   : The EXIOBASE salary vector of the sub-sector j, country k, gender g and year h
 
Then the workforce results are available for each EXIOBASE area/region, gender, year, level of qualification and EXIOBASE sector. 

## People by skill level (since 2026-11)

The wage split above gives each industry its people by sex. The number of people at each skill level is not taken from the wage bill (that would count as many high-skilled people as their share of pay, which is too many). It is taken from ILO's modelled employment by sex and occupation (`EMP_2EMP_SEX_OCU_NB_A`), on the ISCO-08 skill levels: managers, professionals and technicians (major groups 1-3) are high-skilled, groups 4-8 medium-skilled, elementary occupations (group 9) low-skilled. ILO's model merges groups 6 (skilled agricultural workers, medium) and 9 (elementary, low) into one category, 96, which is split in three steps, by sex:

1. A country with ISCO-08 survey rows for both groups (`EMP_TEMP_SEX_OCU_NB_A`) uses its own ratio 9 / (6 + 9), pooled over the survey years that report both groups.
2. Otherwise group 6 = alpha x the country's agricultural employment (ILO section A), with alpha the median, over survey country-years, of group 6 over agricultural employment for that sex; the rest of group 96 is elementary. This is used only where alpha x agricultural employment is below group 96. China, whose only survey is its 2000 census, is the largest country split this way.
3. Where step 2 would take all of group 96 (Oman's and Syria's women in the 1990s), the world's pooled survey ratio 9 / (6 + 9).

Three country cases depart from these steps (`workforce_salary/skill_from_occupation.py`, 2026-11-17):

- Taiwan reports craft workers, operators and elementary labourers as one group, filed under group 8, so its group 96 is farmers only. A country whose survey has groups 6 and 8 and never 7 or 9 takes its elementary workers out of groups 7 + 8 by the survey ratio 9 / (7 + 8 + 9) pooled over its UN region.
- Portugal's survey breaks in 2021 (group 6 halves, group 9 does not): its ratio 9 / (6 + 9) is pooled separately before and from 2021 (`RATIO_BREAKS`).
- India's survey changes from ISCO-88 to ISCO-08 between 2020 and 2023 and its high-skilled share drops with it: the shares of the years to 2020 are scaled to the 2023 level, and 2021 and 2022 take the 2023 shares (`LEVEL_BREAKS`).

A country with no modelled occupation row (the hand-compiled supplementary entities) takes its UN region's employment-weighted skill mix, then the world's.

For each region, year and sex the people of each industry (from the wage split) and the people at each skill level (from occupation) are both fixed, and the wage bill by skill of each industry (`w03.a/b/c` in the SUT) gives the structure inside the industry; the table is balanced to both totals by RAS. Men and women therefore have their own skill mix. Code: `workforce_salary/skill_from_occupation.py`. `LABOR_SKILL_FROM_WAGES=1` reproduces the earlier wage-share split.

## Vulnerable employment (since 2026-11)

`Vulnerable employment: people` (1000 p) and `Vulnerable employment: hours` (M.hr) count own-account workers and contributing family workers (ILO status in employment, ICSE-93 groups 3 and 5). They are a subset of the six skill and sex rows, not a seventh class: do not add them to the other rows. (3.8.2 named them `Employment people: Vulnerable employment` and `Employment hours: Vulnerable employment`; they were renamed so that totals summing every `Employment people` / `Employment hours` row do not count them twice.) The national share by sex comes from ILO's modelled employment by status (`EMP_2EMP_SEX_STE_NB_A`); it is spread over the 14 ILO activity groups by the country's survey profile (`EMP_TEMP_SEX_STE_ECO_NB_A`, pooled over years; UN region, then world, where the country has no survey), shifted on the logit scale so the national share is ILO's. The share of an activity group then applies to the people and hours of each EXIOBASE industry in it. Code: `working_hours/vulnerable_employment.py`.

# Converting number of employees into number of working hours
In the final step, it is crucial to shift from looking at the number of employees to the total hours worked. This adjustment is important for a better understanding of the social risks that workers may face. If two countries have the same production levels, social risks, and number of workers we might think the risk of social issues would be the same in both countries. However, if workers in the first country are twice as productive, they would spend half as much time at work compared to the second country. This means they would have a lower chance of facing social issues, simply because they are exposed to the risk for less time. 
To perform this conversion from the workforce to the number of working hours, we used some external data: Eurostat data, which indicates the average working hour per gender, age, economic activity (NACE classification) and year for European countries and ILO data, which lists the mean weekly hours worked per employed person, detailed per gender and economic activity. For ILO, the dataset was maintained in its entirety except for null values, which were excluded to ensure data quality. By their nature, the Eurostat data was subject to a more targeted selection process:
* Age and Gender: Data was filtered to include only individuals aged 15 to 64, with a gender breakdown into male (M) and female (F).
* Level of Aggregation: Aggregated values were eliminated in favor of individual country-level data.
* Time Commitment: Both full-time and part-time employment statuses were retained.
* Employment Status: The dataset was limited to those who are employed and self-employed.
* Economic Activity: Data was refined to encompass only NACE activities A and B (i.e., Agriculture and Forestry, sectors where the ISIC classification matches with the NACE classification). 
* Time Span: The temporal range was set to include years from 1992 through 2008.
This meticulous data curation enables a more accurate and nuanced evaluation of workforce-related social risks, particularly by focusing on variables that significantly contribute to the risk exposure time.

![image](https://github.com/user-attachments/assets/525faacd-12f8-40fe-8812-bdbdf92a2a9b)

As we can see (Figure above), some data was missing. To estimate the missing data, we proceed to an interpolation followed by an extrapolation. Linear interpolation has been done when one year is missing data for two years with known values. For the extrapolation, different situations have been considered:
• If only one value is available, this value is kept for all years (the productivity is not changing dramatically from one year to another, and it would induce more uncertainty to try to extrapolate this number),  
• If there are two known values, we calculate the average and allocate this value to the years where the value is unknown.
• If there are three or more known values, we look at the number of consecutive values. To get the unknown value before the first known value, we average the known values and allocate the result to the unknown value. We then carry on with the same method by averaging over the same number of known values.

As a last point, it's crucial to address the transition in the International Standard Industrial Classification of All Economic Activities (ISIC) that took place between 2008 and 2009, shifting from ISIC Revision 3 to Revision 4. To maintain data continuity spanning from 1995 to 2020, we translated the ISIC rev.3 values into their ISIC rev.4 equivalents for the period of 1995-2008 using this [table](https://github.com/EXIOBASE/labor_extension/blob/main/auxdata/correspondance_ISIC3_ISIC4.xls):
| ISIC 3 sector                                                                                          | Part of the ISIC 3 sector split into ISIC 4 | ISIC 4 sector receiving the part of the  ISIC 3 calculated |
|--------------------------------------------------------------------------------------------------------|---------------------------------------------|------------------------------------------------------------|
|  A. Agriculture, hunting and forestry                                                                  | 1.000                                       |  A. Agriculture; forestry and fishing                      |
|  B. Fishing                                                                                            | 1.000                                       |  A. Agriculture; forestry and fishing                      |
|  C. Mining and quarrying                                                                               | 1.000                                       |  B. Mining and quarrying                                   |
|  D. Manufacturing                                                                                      | 1.000                                       |  C. Manufacturing                                          |
|  F. Construction                                                                                       | 0.050                                       |  C. Manufacturing                                          |
|  G. Wholesale and retail trade; repair of motor vehicles, motorcycles and personal and household goods | 0.018                                       |  C. Manufacturing                                          |
|  I. Transport, storage and communications                                                              | 0.029                                       |  C. Manufacturing                                          |
|  K. Real estate, renting and business activities                                                       | 0.014                                       |  C. Manufacturing                                          |


This translation introduced a degree of data scatter, most notably within the ISIC rev.3 Sector A, which encompasses Agriculture, Forestry, and Fishing activities (corresponding to NACE sectors A and B), with the effect particularly pronounced in European data. 

To mitigate this data scatter, we opted to replace ISIC rev.3 Sector A values from 1995-2008 with the corresponding NACE sector A data derived from Eurostat, as depicted in the next Figure. This refinement allows for a more coherent longitudinal analysis of economic sectors, particularly in evaluating social risks associated with these sectors. 

ISIC values                |  Values with Eurostat
:-------------------------:|:-------------------------:
![](pictures_readme/outliers1.png)   |  ![](pictures_readme/outliers2.png)


Finally, the average working hour per EXIOBASE region, economic activity, gender, and year is calculated using the abovementioned ratios. The calculation is detailed at the ISO alpha-3 country level. Then for the EXIOBASE area aggregating several countries, the average working hour for one EXIOBASE region is an average of the different countries of this area weighted by the workforce of this EXIOBASE area.
This above methode gives us the average working hours per week. 
In order to get the annual average working hours, we need information on total paid vacation days per yers and per EXIOBASE region.
We achieve this by combining data from national government websites, OECD and ILO in a [table](https://github.com/EXIOBASE/labor_extension/blob/main/auxdata/whole_vacation.csv).
Finally, we obtain the yearly employment hours by doing : 

**Employment hours per skill and sex = weekly employment hours per skill and sex * Employment per skill and sex * (260 - total paid vacation days) / 5**

260 is the number of weekdays in a year, so `(260 - vacation) / 5` is the number of working weeks. The vacation days of an EXIOBASE region are the unweighted mean of its countries; a region with no country in the table takes the mean of its EXIOBASE 3 bucket. Until 2026-11 the code used weekly hours * 52, which counts leave and public holidays as worked weeks: against OECD annual hours actually worked per worker for 38 countries in 2019, that was a median 15% high and the formula above is a median 2% high (range -13% to +19%). An earlier version of this README gave `(weekly / 5) * (365 - vacation)`, which counts weekends as working days.

Finaly, we combine all results in one table, employment hours being in M.hr and employment being in 1000p.

| region                                  | AT                        | AT                   | AT                               |
|-----------------------------------------|---------------------------|----------------------|----------------------------------|
| sector                                  | Cultivation of paddy rice | Cultivation of wheat | Cultivation of cereal grains nec |
| stressor                                |                           |                      |                                  |
| Employment hours: High-skilled female   | 0                         | 2.119188             | 4.125609                         |
| Employment hours: High-skilled male     | 0                         | 2.556621             | 4.9772                           |
| Employment hours: Low-skilled female    | 0                         | 0.569007             | 1.107735                         |
| Employment hours: Low-skilled male      | 0                         | 0.686457             | 1.33639                          |
| Employment hours: Medium-skilled female | 0                         | 13.379848            | 26.047733                        |
| Employment hours: Medium-skilled male   | 0                         | 16.14166             | 31.424389                        |
| Employment people: High-skilled female       | 0                         | 0.690906             | 1.345047                         |
| Employment people: High-skilled male         | 0                         | 0.737586             | 1.435924                         |
| Employment people: Low-skilled female        | 0                         | 0.18551              | 0.361148                         |
| Employment people: Low-skilled male          | 0                         | 0.198043             | 0.385549                         |
| Employment people: Medium-skilled female     | 0                         | 4.36215              | 8.492183                         |
| Employment people: Medium-skilled male       | 0                         | 4.656875             | 9.065948                         |


# Labour-risk account (since 2026-11, separate from the labour account)

`scripts/build_labour_risk.py` builds a second extension from the labour account: the stressors below by region and industry, per year, written in the release labour extension's format (`<out>/ixi/<year>/F.txt` with the release (region, sector) column order of the axis, a zero `F_Y.txt` with the release final-demand columns, `unit.txt` and `file_parameters.json` named `labour_risk`; `--axis e3|rx2`). Each is a subset of, or an attribute of, the labour account's people; none is to be added to the employment rows, and no stressor name starts with `Employment people` or `Employment hours`, the prefixes downstream composites sum into the employment totals. Every indicator is computed over 1995-2025 whatever `--years` says, so a year's values do not depend on which other years are built. Sources are in `d:/indecol/data/labour/data/risk/` (one folder per source, with a SOURCE.md); the method of each is in the docstrings of `labour_risk/indicators.py` and `labour_risk/child_forced.py`.

| Stressor | Unit | Source | Country and sector detail |
| --- | --- | --- | --- |
| Informal employment: people; Informal employment: hours | 1000 p, M.hr | ILOSTAT SDG 8.3.1 informal employment share by sex and economic activity aggregate (national data, 2000-2025) | country rate by sex and activity aggregate, interpolated over years and held outside them, spread over sections by the vulnerable profile keeping the aggregate's rate; countries without data (China, the US, Japan, Canada, Australia, small territories) predicted from their vulnerable share by the informal/vulnerable ratio of their UN region, else income group, else world, bounded to [vulnerable, 1] |
| Working poverty (below US$3 a day): people | 1000 p | ILOSTAT SDG 1.1.1, ILO modelled, 2000-2025 | national rate by sex, spread over sections by the vulnerable profile; high-income countries 0 |
| Long hours (49 hours a week or more): people | 1000 p | ILOSTAT employment by weekly hours actually worked (not usual hours), unclassified hours left out of the denominator | national by sex, uniform over sections |
| Child labour; Child labour: hazardous work | 1000 p (children 5-17) | ILOSTAT national surveys (68 countries); ILO-UNICEF 2024 and ILO 2017 global estimates | scaled to ILO's world totals (2000-2016) and SDG-region totals (2020, 2024); broad sector from surveys or the reports; industries by low-skilled people |
| Forced labour | 1000 p | ILO, Walk Free and IOM 2021 global estimates, five ILO regions; Walk Free Global Slavery Index 2023 | regional total spread over countries by the Global Slavery Index, world sector composition; industries by low-skilled people |
| Long working hours: attributable deaths; attributable DALYs | 1000 p, 1000 DALY | WHO/ILO joint estimates (183 countries; 2000, 2010, 2016) | per employed person, interpolated and held outside those years; industries by long-hours workers |

Child and forced labour are modelled: the totals are ILO's, the country and industry detail is allocation. Occupational injuries and the other occupational risk factors are not yet included: the WHO/ILO export in hand covers long working hours only, and IHME GBD needs a login.
