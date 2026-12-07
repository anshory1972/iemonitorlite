/* Build the household and individual analysis files for one Susenas March year.

   Called by prep/run_prep.ps1 (through the generated rawdata/_run.do) as:
       do "$PREP/iemonitor_prep.do" 2025
   with globals $SUSENAS (raw Susenas root), $PREP (this folder) and $OUT
   (output folder, normally <repo>/rawdata) already set.

   Reads:  prep/years/<year>.do for file paths and variable codes
   Writes: $OUT/susmar<year>.csv     household file (PKH, BPNT)
           $OUT/susmar<year>ind.csv  individual file (PBI, PIP)
           $OUT/bansos<year>mar.dta, $OUT/bansos<year>ind.dta  (same, as Stata files)

   The computation is the one in the original per-year do-files
   (C:\WORK\ieeedash\iemonitor<year>.do, June 2026); only the inputs moved into
   prep/years and the intermediate files became tempfiles. */

args year
if "`year'" == "" {
    di as error "usage: do iemonitor_prep.do <year>"
    exit 198
}
do "$PREP/years/`year'.do"

tempfile rawrt rawind

/* Household file: expenditure, weights, program receipt, welfare decile */
use "$susblok43", clear
keep $hhid $prov $kab $urban $ycap $wh $wi
merge 1:1 $hhid using "$suskorrt", keepusing($pkh $bpnt1 $bpnt2 $bpnt3 $bpnt4 $bpnt5) generate(merge01)
merge m:1 $prov $urban using "$pl", generate(merge_02)
sum povline [fw=int($wi)]
generate rpcexp = $ycap * `r(mean)'/povline
xtile decile=rpcexp [fw=int($wi)], nq(10)
save `rawrt'

/* Individual file */
use "$suskorind", clear
keep $hhid $prov $kab $age $atschool $schlevel $pbi $wii $pip
save `rawind'

/* PKH eligibility: household has a child under 5, a school-age pupil, or an elderly member */
use `rawind', clear
generate under_5= ($age<=5)
/* PKH school component: pupil at SD-SMA level, aged 21 or under (PKH rule) */
generate sd_sma= ($atschool==2 & inrange($schlevel,1,17) & $age<=21)
generate lansia=($age>60 & $age!=. )
egen tot_under_5=total(under_5), by($hhid)
egen tot_sd_sma=total(sd_sma), by($hhid)
egen tot_lansia=total(lansia), by($hhid)
duplicates drop $hhid, force
generate comp_pkh= (tot_under_5>0 & tot_under_5 !=.) | (tot_sd_sma> 0 & tot_sd_sma!=.) | (tot_lansia>0 & tot_lansia !=.)
keep $hhid tot* comp_pkh
merge 1:1 $hhid using `rawrt', generate(merge_03)
generate receive_pkh=($pkh==1)
generate receive_bpnt= ($bpnt2==1 | $bpnt3==1 | $bpnt4==1 | $bpnt5==1)
gen kabu = $prov*100+$kab
merge m:1 $prov using "$provname", generate(merge_04)
merge m:1 kabu using "$kabname", generate(merge_05)

ren $hhid hhid
ren $prov prov
ren $kab kab
ren $wh wh
ren $wi wi

keep hhid prov kab wi wh decile comp_pkh receive_pkh receive_bpnt provname kabname

save "$OUT/bansos`year'mar.dta", replace
export delimited using "$OUT/susmar`year'.csv", replace

/* Individual analysis file: PBI and PIP */
use `rawind', clear
merge m:1 $hhid using `rawrt', keepusing(decile) generate(merge06)
merge m:1 $prov using "$provname", generate(merge_04)
gen kabu = $prov*100+$kab
merge m:1 kabu using "$kabname", generate(merge_05)

gen receive_pbi = $pbi == "A"
generate receive_pip = $pip==1
gen pip_age = inrange($age,6,27)

ren $hhid hhid
ren $prov prov
ren $kab kab
ren $wii wi
keep hhid prov kab wi decile receive_pbi receive_pip pip_age provname kabname
save "$OUT/bansos`year'ind.dta", replace
export delimited using "$OUT/susmar`year'ind.csv", replace

di as result "iemonitor_prep `year': done"
