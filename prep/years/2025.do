/* Susenas March 2025: inputs and variable codes.
   Raw files are read relative to $SUSENAS (set by prep/run_prep.ps1).
   Lookup tables (poverty lines, region names) ship with the repo in prep/lookup.
   The 2025 questionnaire renumbered the social-protection block (R22xx -> R20xx)
   and the education block (R610/R612 -> R611/R613, R616 -> R619). */

global susblok43 "$SUSENAS/2025/blok43_appendall.dta"
global suskorrt  "$SUSENAS/2025/KOR25RT.dta"
global suskorind "$SUSENAS/2025/KOR25IND_merge.dta"
global pl        "$PREP/lookup/plmar2025.dta"
global provname  "$PREP/lookup/provname2025.dta"
global kabname   "$PREP/lookup/kabname2025.dta"

global hhid URUT        /* UNIQUE HOUSEHOLD ID */
global prov R101        /* PROVINCE CODE */
global kab R102         /* DISTRICT CODE */
global urban R105       /* AREA URBAN OR RURAL */
global wh WERT          /* HH SAMPLING WEIGHT */
global wi WEIND         /* INDIVIDUAL SAMPLING WEIGHT */
global wii FWT          /* INDIVIDUAL SAMPLING WEIGHT IN INDIVIDUAL DATA */
global ycap KAPITA      /* HH EXPENDITURE PER CAPITA */
global pkh R2002        /* LAST YEAR, RECEIVED PKH PROGRAM [1/5] */
global bpnt1 R2005      /* EVER RECEIVED BPNT PROGRAM [1/5] */
global bpnt2 R2006A2    /* RECEIVED BPNT JANUARY THIS YEAR [1/5] */
global bpnt3 R2006A3    /* RECEIVED BPNT DECEMBER LAST YEAR [1/5] */
global bpnt4 R2006A4    /* RECEIVED BPNT NOVEMBER LAST YEAR [1/5] */
global bpnt5 R2006A5    /* RECEIVED BPNT OCTOBER LAST YEAR [1/5] */
global age R407         /* AGE OF RESPONDENT */
global atschool R611    /* AT SCHOOL? [1/2/3] */
global schlevel R613    /* HIGHEST SCHOOL LEVEL ATTENDED [1-25] */
global pbi R1101_A      /* RECEIVED PBI ["A"] */
global pip R619         /* RECEIVED PIP [1/5] */
