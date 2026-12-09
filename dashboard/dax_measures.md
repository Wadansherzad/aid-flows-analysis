# DAX measures – Aid to fragile states dashboard

Data model (star schema, decision D11): `fact_aid` in the middle, linked many-to-one to
`dim_year[year]`, `dim_donor[donor_name]`, `dim_recipient[recipient_iso3]`, `dim_sector[sector_group]`.
Amounts are disbursements in USD millions, constant prices, 2010–2024.

Create all measures in a table called `_Measures` (Home → Enter data → name it `_Measures` → Load).
Copy each block exactly; the text before `=` is the measure name.

## Core
```DAX
Total Aid ($m) = SUM ( fact_aid[disbursement_usd_m] )
```
```DAX
Fragile Aid ($m) = CALCULATE ( [Total Aid ($m)], dim_recipient[is_fragile] = TRUE () )
```
```DAX
Fragile Share % =
DIVIDE ( [Fragile Aid ($m)], CALCULATE ( [Total Aid ($m)], REMOVEFILTERS ( dim_recipient ) ) )
```
```DAX
Afghanistan Aid ($m) = CALCULATE ( [Total Aid ($m)], dim_recipient[recipient_iso3] = "AFG" )
```

## Display in $bn (data is in $m, so divide by 1,000; Power BI's "Billions" unit would divide by 1e9)
```DAX
Total Aid ($bn) = DIVIDE ( [Total Aid ($m)], 1000 )
```
```DAX
Fragile Aid ($bn) = DIVIDE ( [Fragile Aid ($m)], 1000 )
```
```DAX
Afghanistan Aid ($bn) = DIVIDE ( [Afghanistan Aid ($m)], 1000 )
```

## Before vs after 2021 (periods from D8; divide by 3 = average per year)
`REMOVEFILTERS ( dim_year )` makes these ignore a year slicer, so the comparison is always the same two periods.
```DAX
Avg Yearly Before ($m) =
CALCULATE ( [Total Aid ($m)], REMOVEFILTERS ( dim_year ), dim_year[period] = "Before (2018-20)" ) / 3
```
```DAX
Avg Yearly After ($m) =
CALCULATE ( [Total Aid ($m)], REMOVEFILTERS ( dim_year ), dim_year[period] = "After (2022-24)" ) / 3
```
```DAX
Change After vs Before % =
DIVIDE ( [Avg Yearly After ($m)] - [Avg Yearly Before ($m)], [Avg Yearly Before ($m)] )
```
```DAX
Fragile Change After vs Before % =
CALCULATE ( [Change After vs Before %], dim_recipient[is_fragile] = TRUE () )
```

## Sector mix
```DAX
Sector Share % =
DIVIDE ( [Total Aid ($m)], CALCULATE ( [Total Aid ($m)], REMOVEFILTERS ( dim_sector ) ) )
```
```DAX
Sector Share Before % =
CALCULATE ( [Sector Share %], REMOVEFILTERS ( dim_year ), dim_year[period] = "Before (2018-20)" )
```
```DAX
Sector Share After % =
CALCULATE ( [Sector Share %], REMOVEFILTERS ( dim_year ), dim_year[period] = "After (2022-24)" )
```
```DAX
Sector Share Change (pp) = ( [Sector Share After %] - [Sector Share Before %] ) * 100
```

## Donors and trend
```DAX
Donor Rank = IF ( HASONEVALUE ( dim_donor[donor_name] ), RANKX ( ALLSELECTED ( dim_donor ), [Total Aid ($m)] ) )
```
```DAX
YoY Change % =
VAR CurrentYear = MAX ( dim_year[year] )
VAR PrevAid = CALCULATE ( [Total Aid ($m)], dim_year[year] = CurrentYear - 1 )
RETURN IF ( NOT ISBLANK ( PrevAid ), DIVIDE ( [Total Aid ($m)] - PrevAid, PrevAid ) )
```

## Check numbers (must match Step 6 results)
| Measure, filter | Expected |
|---|---|
| Total Aid ($m), no filter | ≈ 2,331,000 |
| Avg Yearly Before / After, scope = Afghanistan | ≈ 4,800 → 3,200 (−32%) |
| Sector Share Before / After, Humanitarian, Afghanistan | ≈ 12% → 48% |
| Change After vs Before %, scope = Non-fragile | ≈ +59% |
| Fragile Change After vs Before %, no filter | ≈ −1.0% (104,066 → 102,997) |
