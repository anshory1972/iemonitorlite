/* Susenas March 2026: inputs and variable codes.
   Raw files are read relative to $SUSENAS (set by prep/run_prep.ps1).
   Lookup tables (poverty lines, region names) ship with the repo in prep/lookup.
   The 2026 questionnaire (VSEN26.K) moved block VI down by one number:
   school participation R611 -> R610, school level R613 -> R612.
   R613 is now grade/class (1-8) and must not be used as school level.
   PIP stays R619. All other codes are the same as in 2025.
   All individual variables used here are in kor_ind1; kor_ind2 (blocks XIII
   and XIV) is not needed. */

global susblok43 "$SUSENAS/2026/ssn202603_kp_blok43.dta"
global suskorrt  "$SUSENAS/2026/KOR/ssn202603_kor_rt.dta"
global suskorind "$SUSENAS/2026/KOR/ssn202603_kor_ind1.dta"
global pl        "$PREP/lookup/plmar2026.dta"
global provname  "$PREP/lookup/provname2026.dta"
global kabname   "$PREP/lookup/kabname2026.dta"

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
global bpnt2 R2006A2    /* RECEIVED BPNT JANUARY 2026 [1/5] */
global bpnt3 R2006A3    /* RECEIVED BPNT DECEMBER 2025 [1/5] */
global bpnt4 R2006A4    /* RECEIVED BPNT NOVEMBER 2025 [1/5] */
global bpnt5 R2006A5    /* RECEIVED BPNT OCTOBER 2025 [1/5] */
global age R407         /* AGE OF RESPONDENT */
global atschool R610    /* AT SCHOOL? [1/2/3] (was R611 in 2025) */
global schlevel R612    /* HIGHEST SCHOOL LEVEL ATTENDED [1-24] (was R613 in 2025) */
global pbi R1101_A      /* RECEIVED PBI ["A"] */
global pip R619         /* RECEIVED PIP [1/5] */
