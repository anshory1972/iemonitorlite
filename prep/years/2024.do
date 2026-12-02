/* Susenas March 2024: inputs and variable codes.
   Raw files are read relative to $SUSENAS (set by prep/run_prep.ps1).
   Lookup tables (poverty lines, region names) ship with the repo in prep/lookup. */

global susblok43 "$SUSENAS/sus2024/ssn202403_kp_blok43.dta"
global suskorrt  "$SUSENAS/sus2024/ssn202403_kor_rt.dta"
global suskorind "$SUSENAS/sus2024/ssn202403_kor_ind_merged.dta"
global pl        "$PREP/lookup/plmar2024.dta"
global provname  "$PREP/lookup/provname2024.dta"
global kabname   "$PREP/lookup/kabname2024.dta"

global hhid URUT        /* UNIQUE HOUSEHOLD ID */
global prov R101        /* PROVINCE CODE */
global kab R102         /* DISTRICT CODE */
global urban R105       /* AREA URBAN OR RURAL */
global wh WERT          /* HH SAMPLING WEIGHT */
global wi WEIND         /* INDIVIDUAL SAMPLING WEIGHT */
global wii FWT          /* INDIVIDUAL SAMPLING WEIGHT IN INDIVIDUAL DATA */
global ycap KAPITA      /* HH EXPENDITURE PER CAPITA */
global pkh R2203        /* LAST YEAR, RECEIVED PKH PROGRAM [1/5] */
global bpnt1 R2207      /* EVER RECEIVED BPNT PROGRAM [1/5] */
global bpnt2 R2208A2    /* RECEIVED BPNT JANUARY THIS YEAR [1/5] */
global bpnt3 R2208A3    /* RECEIVED BPNT DECEMBER LAST YEAR [1/5] */
global bpnt4 R2208A4    /* RECEIVED BPNT NOVEMBER LAST YEAR [1/5] */
global bpnt5 R2208A5    /* RECEIVED BPNT OCTOBER LAST YEAR [1/5] */
global age R407         /* AGE OF RESPONDENT */
global atschool R610    /* AT SCHOOL? [1/2/3] */
global schlevel R612    /* HIGHEST SCHOOL LEVEL ATTENDED [1-25] */
global pbi R1101_A      /* RECEIVED PBI ["A"] */
global pip R616         /* RECEIVED PIP [1/5] */
