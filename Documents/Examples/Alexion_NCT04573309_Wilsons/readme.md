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

## Population and Cohorts
-	Cohort specific details are specified in the cohort characteristics.
-	The cohorts in this USDM file do not refer to the indication. This is not required when the indication is equal for all cohorts.
- A minimum and maximum value are required for age ranges in USDM v4.0. Therefore the maximum age is set to 120 years.
- The sample size is stored as planned enrollment number. If not specifically indicated in the document the planned number of subjects is more likely to be an enrollment than a completion number. The protocol also refers to what they mean with enrolled which indicates that that is how the sample size must be interpreted.
- The eligibility criteria numbers as presented in the protocol are stored as eligibility identifiers.
-	Sub categories of eligibility criteria indicated in the protocol like ‘Age’, ‘Type of Participants and Disease Characteristics’ and ‘Sex’, are not stored in this version of USDM. They can be stored in the notes of the ELigibilityCriterion class or as an extension indicating the subclass.

## Study Interventions
-	For this study the 15 mg and 30 mg dosage were modelled as two different interventions. The corresponding study periods refer to these interventions via the StudyElement class.
-	Only one product is specified in the trial. So both interventions point via their administration to the same Administrable Product.
-	The Ingredient of the ALXN1840 drug was specified as tetrathiomolybdic acid. This is specified in the substance label. The strength of this active ingredient was specified as 7.8 mg which is specified in the strength class. A second strength for the same substance indicates the amount per mg in the total tablet. 

## Timelines
-	The encounters as presented in the Schedule of Activities are exactly stored as is in the USDM representation. The reason for this is:
    -	It enables the rendering of the SoA in the same format as shown in the pdf protocol.
    -	It can cater for use cases where the number of repeats is not exactly defined. 
- The implicit repeats of study days are modelled using scheduledDecisionInstances which indicate the repeat and number of repeats. Alternatively, a solution might decide to store each visit day as a separate encounter and combine the ones with equal activities in the rendition. Also for the creation of the SDTM TV domain, these repetitions need to be taken into account. If the number of repeats is not exactly defined, this can not be done before the study is finalized.
-	The urine collection was digitized as a sub-timeline. 
-	Note that the time indications in the header like ‘-6 through -5’ and ’10-22’ are indicating repeats of the activities for each of the days included and not a window. Therefore, the scheduledDecisionInstance was added to indicate these repeats.
-	In case that in the footnotes it is indicated that the referenced assessment only needs to be done in a subset of the study days then a separate scheduledActivityInstance is added for the subset to indicate the applicable timing for that specific activity. This implies that more instances may refer to the same encounter. The referred encounter binds it together but also allows for more granular presentations if needed.
-	The end of study (EOT) and early termination (ET) visit is often combined in a SoA. This is also exemplified in this study. The EOT should be added as an instance in the main timeline but, as the early termination can be started at any time during the study, it can better be stored as a separate timeline. In this case, the early termination visit still refers to the same visit and encounter as the end of study visit. 
-	The unscheduled visit is added to the SoA in the protocol but does not include any references to activities. Instead, a footnote indicates that any assessment deemed necessary may be performed. The unscheduled visit can happen at any time during the study and is therefore added as a separate timeline.

## Footnotes
-	All footnotes indicated below the Schedule of Activities tables are included in the conditions class including the ones that are now handled in a more digitized way.
-	Original SoA indicators for the footnotes are stored as label in the condition class. If there was no SoA indicator in the table, then the label is left empty.
-	Footnotes (stored in the conditions class) are not HTML formatted. Both options are ok in USDM. However, if HTML like symbols are used then the CORE rules might give an error, also it is advised for a solution to use HTML formatting in order to enable complex formatting like special characters and bulleting and numbering. 
-	If multiple instances are created for the same encounter then the footnote addresses the applicable instance(s).
-	If the footnote indicator is referencing a single assessment or group of assessments (height, chemistry), then the appliesToIds is referencing a the particular item.
-	contextIds: 
    - Set to the activities if it applies to the whole line
    - Set to the instances if it applies to 1 or more encounters for a specific (set of) activities
    - Left empty if it does not apply to a specific visit or activity (see footnote d related to an unscheduled visit for which we did not include  an encounter).
-	The notes below the subtimeline which were not indicated with a footnote indicator are added as well to the list of conditions as this would be helpful for downstream interpretation.

## Activities
-	All activities point either to Child activities, Biomedical Concepts, Biomedical Concept Categories, an activity timeline, or a procedure. 
-	No standard codelist is available for procedure type. Note that these types are added as an example and are not representing an official codelist or recommended approach. The following standard terms are used in this digitization:
    -	ADMINISTRATIVE
    -	SAMPLE COLLECTION
    -	TREATMENT
    -	HOSPITALIZATION
    -	VISIT
    -	EDUCATION
    -	FOOD & BEVERAGES
    -	EXERCISE
    -	POSITION
- Blood samples for PK and PD are not defined as biomedical concepts in the CDISC BC library. Therefore, the sampling was only added as a sampling procedure in the sample USDM json file.

## Biomedical Concepts
-	Assumptions: unless otherwise specified lab measurements are expected in serum or plasma.
-	The Test, Test code, and Category properties represented by there corresponding __TEST, __TESTCD, and __CAT variables are not included in the conceptual Biomedical Concept representation in the CDISC library. However, they are present in the SDTM specializations. They are very helpful for downstream automation like for EDC set-up, DTA creation, and SDTM automation. If applicable, they are added to the example json file. For each of them only one response code is specified and enabled, which can be used for the downstream automation and indication of what information should be included.
-	In case no Biomedical Concept is available from the CDISC BC library it can be constructed as a custom BC based on the term found in the NCIT thesaurus. An example of this is the BC for the FSH measurement. The code from the NCIT thesaurus C74783 is the most likely candidate for a future BC as it indicates ‘measurement’ in the term. See https://evsexplore.semantics.cancer.gov/evsexplore/concept/ncit/C74783. This code is combined with standard data elements for laboratory biomedical concepts that are likely applicable to the BC. Note that these are not official Biomedical Concepts but the content is likely included when a corresponding Biomedical Concept is added to the library.
    -	Similar has been done for Alcohol breath test: https://evsexplore.semantics.cancer.gov/evsexplore/concept/ncit/C74693
    -	Also for chemistry tests: Urea, Iron, and Zinc
-	Biomedical concepts can be instantiated specifically for the requirements in a study.
    -	For example, the specimen can be pre-defined (like the serum specimen for the FSH measurement) by enabling the corresponding response code while the other standard response codes are disabled.
    -	Another example is when the medical history of a specific disease is requested. For this, a special instantiation of the Medical History BC was created in which the Wilson’s disease is already pre-specified (See BiomedicalConcept_18). The corresponding MedDra code can then already be pre-filled in the MHDECOD variable, and the pre-specified indicator is set to Yes by enabling only the Y response for the corresponding property (See "BiomedicalConceptProperty_95").
    -	For the prior therapy for Wilson’s disease BC (BiomedicalConcept_19), the concomitant therapy BC is used (BC: C53630). The indication is pre-specified with the Wilson’s disease MedDra code and by pre-specifying the content for the data elements of ‘Start Relative to Reference Period’=Before ("BiomedicalConceptProperty_108") and ‘Reference Start Time Point’=SCREENING ("BiomedicalConceptProperty_109"), we indicate that this is about medication started prior to the screening visit at which this assessment was done.
-	When a property is a standard in the BC library but is not mentioned in the protocol, it is assumed that the property is irrelevant for the study and/or does not need to be collected. An example of this is the anatomic site for the heart rate (See name=VSLOC_HR). Therefore, we set required and enabled to false in this instantiation of the USDM.
-	All datatypes specified for BCs are aligned to the datatypes as expressed in the SDTM BC specializations (if specified there). The following datatypes were included
     -	text
     -	integer
     -	datetime
     -	float
-	In a few cases, like Magnesium, the BC was only included in the conceptual BC library but not in the BC SDTM specializations. In those cases the test code and test were derived directly from the SDTM terminology.
-	Specific BC Mapping notes:
     -	Expected weight units set to kilogram
     -	Expected height units set to cm
     -	FSH is measured in serum: page 65
     -	Vital Signs method for BP and HR mentioned in the Protocol (page 46) but not included in this version of USDM. The requirement could be added as a property though.

## Activity timelines
-	Vital Signs position and condition for repetitions are described on page 46 in the protocol. This is further modelled in a timeline (ScheduledTimeline_6) and referred to that out of the corresponding Activity. The actual assessment is therefore referred to from the activity Sub-timeline and added as a separate activity row as well to prevent infinite looping.
-	Similarly, ECG repeated measurements are described on Page 46 and the corresponding ECG repeats are modelled as an activity timeline (scheduledTimeline_7). The actual set of ECG measurements is grouped in a BC category and referred to from the additional single ECG measurement activity.
-	The activities of ‘24-hour urine for Cu and Mo’ and ‘feces for Cu and Mo’ seem to overlap with the activity before: ‘Urine and bowel movement monitoring …’. As it is not completely clear if this is the same, all three have been independently mapped which also provides good examples of different approaches:
     -	‘Urination and bowel movement monitoring, menstruation check’ is modelled with an activity timeline defining variations in overall collection periods.
     -	’24-hour urine for Cu and Mo’ is modelled with an activity timeline for exactly the 24 hour period.
     -	‘Feces for Cu and Mo’ is only specified with a corresponding procedure.
-	Paragraph 8.2.4.1 describes that bowel movements and urination will be monitored between Day -4 through Day -1, Day 1 through Day 8, and Day 25 through Day 39. A schedule of activities is often not very well covering the collection interval part resulting in confusion about the start and end of an interval. By modelled it in a sub-timeline and thereby including the start and end time points, allows for detailed automation of the information to be collected and for exact monitoring time frames. The timeline with id scheduleTimeline_8 is modelled according to the text in paragraph 8.2.4.1 and includes:
     -	A start collection timepoint ("ScheduledActivityInstance_115")
     -	A decision instance directly after to decide the length of the collection interval (4 days, 8 days or 15 days) (ScheduledDecisionInstance_116)
     -	3 end collection timepoints all referring to the timeline exit for the 4 day, 8 day and 15 day end of collection.

The information in this timeline can be rendered by a solution as follows:
| Start	Decision|Start|4 Days|8 Days|15 Days|
|---------------|-----|------|------|-------|
| Start Collection||X||||
| End Collection|4 days ->||X|||		
||8 days ->|||X||	
||15 days ->||||X|

This information can be linked to the visit in the main timeline when each interval is started. To allow for a more precise relationship between main timeline and sub-timeline, an extension reference from the end collection instances to the corresponding instances in the main timeline is added with url “//ExtensionLibrary/USDMv4_0/InstanceReferences/v1/EqualsTimingOf”. 
Note that this is an example extension and not part of the official USDM v4.0 release. Instead of putting crosses at the applicable days, the main SoA may represent it as intervals overarching multiple visits like:

| Start|Day -4 Through -1|1|2-3|4-7|8|9|
|------|-----------------|-|---|---|-|-|
| Light exercise regimen|X|X|X|X|X|X|
| Urination and bowel movement monitoring, menstruation check|X|<--|---|---|-->|| 	
| 24-hour urine for Cu and Mow|X|X|X|X|X||	

## CORE validation
Some errors and warnings are produced when running the full set of USDM rules on the sample files which are due to the full coverage of the study design
-	WARNING: There is not a one-to-one relationship between code and decode within a codeSytem and corresponding codeSystemVersion.
    -	The preferred term and submission term might be different. This may cause inconsistencies when they are used for different purposes in the USDM. An example is that the same code is used for the __Test variable and the __TESTCD variable but the decode/submission value is different for both properties.
-	WARNING: More than one code system version is used for the code system.
    -	The Biomedical Concepts have their own version date and also different coding system versions might be applicable to different areas in the USDM.
-	WARNING: The biomedical concept category does not have any members or children. The Biomedical Concepts of 4 categories are not yet covered. As the corresponding tests are not detailed in the protocol, this example does not yet include the expected biomedical concepts for:
    -	Drug Screen
    -	Virology
    -	Urine Microscopy
    -	Urine Bacteria

