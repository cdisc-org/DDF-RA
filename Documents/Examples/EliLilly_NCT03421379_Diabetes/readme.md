## Digitization of Eli Lilly Diabetes protocol NCT03421379

The USDM JSON file "EliLilly_NCT03421379_Diabetes.json" represents the content of the Eli Lilly Protocol with id I8R-JE-IGBJ Amendment a. The corresponding NCT number is NCT03421379.

# Disclaimer
The digitization is performed by automated mapping and manual updates and interpretation of the protocol content. Although the json file it is expected to reflect the content of the protocol accurately, the sample USDM file may still contain inconsistencies. Furthermore, the correctness of representation of the content of the protocol might be subjective to the interpretation. Specific interpretation details and or issues are discussed below.

# General Study Characteristics
-	The amendment is indicated as amendment ‘a’. Therefore, in this case ‘a’ was used as the versionIdentifier.
-	Organizations that issue identifiers mentioned in the protocol, but are not mentioned specifically in the document, are added as organizations in the USDM file in order to set the scope correctly for the corresponding identifier. In this USDM file we have therefore added the organization: clinicalTrials.gov.
-	This study is indicated as only to be applicable to Japan. Therefore, the geographic scope of the date is set to “Country” with Japan as specific country code.
-	The study includes both patients with Diabetes Type 1 as well as patients with Diabetes Type 2. The acceptable age range for those two sub-groups are different. The two groups of patients are stored in the USDM as two separate cohorts, each referring to the corresponding diabetes indication.
