# Digitization of LZZT study / CDISC Pilot Study (Provided by Eli Lilly) 

## Disclaimer
The digitization is performed by automated mapping and manual updates and interpretation of the protocol content. Although the json file it is expected to reflect the content of the protocol accurately, the sample USDM file may still contain inconsistencies. The correctness of representation of the content of the protocol might be subjective to interpretation. Specific interpretation details and or issues are discussed below.

## General Study Characteristics and Amendments
-	The general rationale was not available in the protocol and is therefore generated based on the descriptions in the protocol.
-	The study design rationale is copied from paragraph 3.2 on page 9 of the protocol.
-	The business therapeutic area is added as an example. This information is not derived from the pdf protocol.
-	Amendment information was not present in the protocol. So the corresponding part is empty in USDM.
-	An explicit protocol approval or signature date was not provided in the pdf document. Therefore, a global approval date of 01 June 2006 was assumed based on the year mentioned in the footnote.
-	Although not explicitly mentioned in the protocol, it was assumed that the protocol describes a phase 2 study.
-	The study design does not include a follow-up period. Instead, it refers to another extension design. Therefore, the only study periods included in the USDM representation are the Screening and Treatment period.

## Study Design
-	Although not explicitly mentioned in the protocol, therapeutic areas and the corresponding SNOMED codes are based on the study indication and added to the USDM output.
-	The study subtypes in the example files are in general based on goals described in the study title and objectives.
-	Although the extension is mentioned in the protocol. The design handled in the protocol does not include the extension itself. Therefore, it is not included as a characteristic of the study design.
-	Endpoints are not specifically mentioned in the protocol. Therefore, in this case they are inferred based on the objective description and further descriptions in the protocol.

## Study Interventions
-	The CDISC pilot study indicates the testing and validation of a Transdermal Therapeutic System (TTS). This is regarded as a device. The text describes 4 patches (2 doses * placebo or active). For blinding purposes every patient always needs to get 2 patches. So, a placebo patch will be added when the dose is not the maximum dose. The 4 patches are stored as 4 medical devices. 
-	There are 2 products that are included in the patches. The active product with 1.08 mg/cm of active ingredient or the placebo product. Therefore 2 administrable products are specified. The active patches point to the active product and the placebo patches point to the placebo product. 
-	Figure LZZT.1. on page 9 indicates that the intervention for the high dose group starts at 54 mg (50 cm active patch + 25 cm placebo patch), rises to 81 mg (50 cm active patch + 25 cm active patch) in week 2 and goes down again to the 54 mg dose in week 24. This means that the administration of the 25 cm patch varies throughout the study for this arm. To indicate the order of these administrations, an extension was added indicating the order of administrations. Note that this extension is added to exemplify the solution and it is NOT an official CDISC extension. The CDISC advanced extension training is giving more sight on how extensions should be handled in the USDM model. For this extension we specified the following:
  - Extension name: Administration Order
  - Related USDM class: Administration
  - Extension attribute name: afterAdministration
  - Extension Element type: valueId Reference
  - Description: Reference to an administration that is specified for the same study interventation and that has to be completed before the administration described in the instance.
  - extension url: //ExtensionLibrary/USDMv4_0/AdministrationOrder/v1/afterAdministration
-	It is assumed that the patches were centrally sourced.
-	An extra study intervention is specified for the placebo testing at visit 1. Although not specifically mentioned in the protocol, it is assumed the small placebo patch was used for the testing.

## Population and Cohorts
- Cohort specific details are specified in the cohort characteristics.
-	The cohorts in this USDM file do not refer to the indication. This is not required when the indication is equal for all cohorts.
-	A minimum and maximum value are required for age ranges in USDM v4.0. Therefore the maximum age is set to 120 years.
-	The sample size is stored as planned enrollment number. If not specifically indicated in the document the planned number of subjects is more likely to be an enrollment than a completion number. The protocol also refers to what they mean with enrolled which indicates that that is how the sample size must be interpreted.
-	The eligibility criteria numbers as presented in the protocol are stored as the criteria identifiers.
-	Sub categories of eligibility criteria indicated in the protocol like ‘Age’, ‘Type of Participants and Disease Characteristics’ and ‘Sex’, are not stored in this USDM file. Optionally, they can be stored in the notes of the ELigibilityCriterion class or as an extension indicating the subclass.

## Timelines
-	The encounters as presented in the Schedule of Activities are exactly stored as is in the USDM representation. The reason for this is:
  -	It enables the rendering of the SoA in the same format as shown in the pdf protocol.
  -	It directly aligns the visit labels with information to be stored in the encounter class. 
-	Timing windows are indicated in text and modelled as such in the USDM representation:
  -	Page 8: The screening process should occur within 2 weeks of randomization (Visit 3 of the study).
  -	Page 9: Visits 1 through 13 should be scheduled relative to Visit 3 (Week 0 - randomization). Visits 4, 5, 7, 8, and 13 should occur within 3 days of their scheduled date. Visits 9, 10, 11, and 12 should occur within 4 days of their scheduled date.
-	The timing of Visit 2 is not univocal in the protocol. It is planned at week -0.3 which would resolve to Day -2. However, they are supposed to start a 24-hour Ambulatory ECG that needs to be removed at Visit 3 (Week/Day 0). We have modelled the study according to the Day -2 indication.
-	The ET and RT visit are both related to patients that terminate early. The Early termination timeline is modelled in the timeline with id "ScheduleTimeline_2". As the RT visit relates to the anchor visit of Week 0, week 0 is included in the Early Termination timeline including the corresponding Randomization activity.
-	As indicated in the footnotes of the SoA, there will be an extra assessments 2 weeks after the visits of Week 8 to Week 20. These are added to the timeline as extra instances pointing to the previous visits which resembles the SoA representation. However, alternatively an extra corresponding encounter can be added to the Encounter class resembling the virtual encounter which may inform the creation of the corresponding SDTM TV domain. 
-	The footnotes are stored in the Condition class. As Footnote b is handled by adding timepoints to the timeline, this footnote was removed from the list in the condition class. For digitization and representation efforts it might be helpful to keep the original footnote stored in the condition class. 
-	Instead of crosses, a P was used in the schedule of activities in case it was ‘practice only’. Using an extension that indicates the type of symbol might help. In this case we added an instance to the conditions class to explain.

## Activities and activity timelines
-	All activities point either to Child activities, Biomedical Concepts, Biomedical Concept Categories, an activity timeline, or a procedure. 
-	Surrogates and procedures are added if no Biomedical Concepts were available
-	No standard codelist is available for procedure type. The following standard terms are used in this digitization:
  -	ADMINISTRATIVE
  -	SAMPLE COLLECTION
  -	TREATMENT
  -	POSITION
  -	SCAN
  -	DEVICE
  -	MONITORING
  -	SURVEY
  Note that these types are added as an example and are not representing an official codelist or recommended approach.
-	Vital Signs position and condition for repetitions are described on page 34 in the protocol. This is further modelled in a timeline (ScheduledTimeline_3) and referred to that out of the corresponding Activity. The actual assessment is therefore referred to from the activity Sub-timeline and added as a separate activity row as well to prevent infinite looping.

## Biomedical Concepts
-	The laboratory biomedical concept labels are adjusted to exactly match the term in Table LZZT.1. In combination with the category, the table can be reconstructed using the category decode and biomedical concept label.
-	The Test, Test code, and Category properties represented by their corresponding __TEST, __TESTCD, and __CAT variables are not included in the conceptual Biomedical Concept representation in the CDISC library. However, they are present in the SDTM specializations. They are very helpful for downstream automation like for EDC set-up, DTA creation, and SDTM automation. If applicable, they are added to the example JSON file. For each of them, only one response code is specified and enabled, which can be used for the downstream automation and indication of what information should be included.
-	In case no Biomedical Concept is available from the CDISC BC library Surrogates were stored in the bCSurrogate class.
-	Biomedical concepts can be instantiated specifically for the requirements in a study. In this case the information in the protocol is limited so a number of the instantiation details are assumed. Table LZZT.1. indicates however that glucose must be measured in nonfasting state and creatinine should be measured in serum. This is reflected in the instantiated Biomedical Concepts.
-	All datatypes specified for BCs are aligned to the datatypes as expressed in the SDTM BC specializations (if specified there). The following datatypes were included
  - text
  - integer
  - datetime
  - float
-	Weight and Height measurements are not specifically mentioned in the protocol. However, it is assumed that they will be part of the physical examination and therefore they are added to the set of biomedical concepts.
-	Table LZZT.1 mentions thyroid function and other tests which are not noted in the schedule of activities. They are not included in the USDM file.
-	Biomedical Concepts are available for the ADAS-Cog score in the library. Only the total Word Recognition Summary score was assumed for this study.

## Core Validation
The USDM v 4.0 CORE rules are run and provided no errors. The following warnings are produced:
- WARNING: There is not a one-to-one relationship between code and decode within a codeSytem and corresponding codeSystemVersion.
  - The preferred term and submission term might be different. This may cause inconsistencies when they are used for different purposes in the USDM. An example is that the same code is used for the __TEST variable and the __TESTCD variable while the decode/submission value is different for both properties.
- WARNING: More than one code system version is used for the code system.
  - The Biomedical Concepts have their own version date and also different coding system versions might be applicable to different areas in the USDM.
- WARNING: The biomedical concept category does not have any members or children. The Biomedical Concepts of 4 categories are not yet covered. As the corresponding tests are not detailed in the protocol, this example does not yet include the expected biomedical concepts for:
  - Urine sediment
- WARNING: There is not exactly one objective with a level of 'Primary Objective' within the study design.
  - The protocol pdf includes multiple primary objectives
- WARNING: The order of the encounters in the study design (as defined by the next attribute) does not match the order of encounters as referenced from scheduled activity instances in the main timeline that are ordered by default condition.
  - The order is correct but to align with the SoA representation, we added encounters for the ET and RT visit. They are not handled in the main timeline which results in the error.

