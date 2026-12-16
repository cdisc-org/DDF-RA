# Digitization of Alexion study - Wilson's disease - NCT04573309

##Disclaimer
The digitization is performed by automated mapping and manual updates and interpretation of the protocol content. Although the json file it is expected to reflect the content of the protocol accurately, the sample USDM file may still contain inconsistencies. The correctness of representation of the content of the protocol might be subjective to interpretation. Specific interpretation details and or issues are discussed below.

##General Study Characteristics and Amendments
-	The general rationale of the study is copied from page 9 of the protocol. The study design rationale is copied from paragraph 4.2 on page 27 of the protocol.
-	Organizations that issue identifiers mentioned in the protocol, but are not mentioned specifically are added as organizations in the USDM file in order to set the scope for the corresponding identifier. In this USDM file we have therefore added the organizations: clinicalTrials.gov, EMA, and FDA.
-	This study version based on amendment 3.1 is specified only to be applicable to the US. Therefore, the geographic scope of the date is set to “Country” with the US as specified country.
-	Both the amendment details presented on Page 3 as well as the previous amendment details presented in paragraph 10.7 are covered by the USDM representation. 
-	The overall rationale for the amendment was stored in the summary attribute.
-	All amendments indicate that they have a substantial impact based on Article 10(a) of Directive 2001/20/EC of the European Parliament and the Council of the European Union. Therefore all 4 types of impacts are set to true for each of the amendments.
-	The primary and secondary reasons were not explicitly mentioned in the protocol according to the standard controlled terminology provided for USDM. In case it was not directly clear from the text why the study was amended, the reason for study amendment was set to Other. No secondary reasons were provided based on this.

## Study Design
-	Although not explicitly mentioned in the protocol, therapeutic area’s and the corresponding SNOMED codes are based on the study indication ‘Wilson’s disease’ and added to the USDM output.
-	Although two cohorts are specified in the protocol, they both follow the same schedule and pattern. Therefore, in this case, it was chosen to only specify 1 arm. In an actual use case, this decision should be aligned with the submission and requirements downstream.
-	The study subtypes in the example files are in general based on goals described in the study title and objectives.
-	It is indicated that the study follows an adaptive design. This is stored in the Study Design characteristics. 
-	The Alexion Protocol is atypical in the way it addresses study phases. Unless what is usually done, in this case the treatment phases indicated in Figure 1 are not reflected in the Schedule of activities. Instead, the periods of hospitalization are indicated in the header rows. The study phases presented in the study pathway package are however more likely to be included in the regulatory package. Therefore, these were used for the StudyEpoch class in USDM. 
As a consequence, a rendered SoA from the USDM json file will express the treatment phases and not the hospitalization phases shown in the pdf SoA table.
-	Each treatment phase is modelled as a separate Epoch distinguishing the 15 mg and 30 mg treatment phase. The corresponding element points to the corresponding treatment stored in the StudyIntervention class.
-	The following features are described in Table 4 of the protocol and are handled in the USDM json file as described below:

| Protocol Table 4 text | Handling in USDM json file	| Assumptions and notes |
|-----------------------|----------------------------|-----------------------|
| Outpatient Period (Day 9 to Day 23) may be extended up to an additional 14 days with Investigator approval with adequate supply of study intervention to support daily dosing can be provided, and with record of exact duration of Outpatient Period is recorded; participants will reinitiate the study on Day 23. | Added a repeat decision  instance to the main timeline for instances of day Day 10-22. See ConditionAssignment_1_4 |	Assumed that the minimum standard set of activities between day 11 and 22 have to be continued during those extra 14 days.|
| Participants may be checked in on Day 22 rather than Day 23 at the Investigator discretion.|Moved Admission to a separate timepoint in the main timeline and added a window of Day 22-23 to the corresponding timing.|Assumed that all other activities specified for Day 23 should still be planned for Day 23 if the admission is already on Day 22.|
|In this study, dosing for ALXN1840 will be initiated at 15 mg once daily for a minimum of 4 weeks, with an increase to 30 mg after 4 weeks, unless there are safety concerns that, in the opinion of the Investigator(s) and/or Alexion, may place participants at undue risk, in which case, patients may remain on the 15 mg/day dose for the duration of the study.|Added this information as an extra condition in the condition class including the relation with the corresponding 30 mg dose administration activity.|	
| The dose should be decreased or interrupted if any of the relevant Dose Modification criteria are met (Table 7).|Added as notes to the study drug administrations to keep the logical relationship of this information to with the corresponding intervention in the model.| |
