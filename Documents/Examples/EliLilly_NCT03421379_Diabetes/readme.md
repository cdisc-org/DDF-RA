# Digitization of Eli Lilly Diabetes protocol NCT03421379

The USDM JSON file "EliLilly_NCT03421379_Diabetes.json" represents the content of the Eli Lilly Protocol with id I8R-JE-IGBJ Amendment a. The corresponding NCT number is NCT03421379.

## Disclaimer
The digitization is performed by automated mapping and manual updates and interpretation of the protocol content. Although the json file it is expected to reflect the content of the protocol accurately, the sample USDM file may still contain inconsistencies. The correctness of representation of the content of the protocol might be subjective to  interpretation. Specific interpretation details and or issues are discussed below.

## General Study Characteristics and amendments
-	The amendment is indicated as amendment ‘a’. Therefore, in this case ‘a’ was used as the versionIdentifier.
-	A short description of the amendment details is presented on Page 71. This includes the change descriptions. The corresponding paragraphs that are changed are expressed on Page 72. This information is stored in the StudyChange class.
-	Organizations that issue identifiers mentioned in the protocol, but are not mentioned specifically in the document, are added as organizations in the USDM file in order to set the scope correctly for the corresponding identifier. In this USDM file we have therefore added the organization: clinicalTrials.gov.
-	This study is indicated as only to be applicable to Japan. Therefore, the geographic scope of the date is set to “Country” with Japan as specific country code.
-	The study includes both patients with Diabetes Type 1 as well as patients with Diabetes Type 2. The acceptable age range for those two sub-groups are different. The two groups of patients are stored in the USDM as two separate cohorts, each referring to the corresponding diabetes indication.

## General Study Design
-	The interventional study design subtypes are selected based on goals described in the study title and objectives.
-	Although two cohorts are specified in the protocol, they both follow the same schedule and pattern. Therefore, in this case, it was chosen to only specify the 2 arms representing the order of treatments (test-reference / reference-test). Both arms refer to both cohorts to make clear that it applies to both cohorts.

## Timelines
-	This study is described in the USDM Implementation Guide complex design section [https://github.com/cdisc-org/DDF-RA/blob/main/Deliverables/IG/USDM-IG.pdf]. It is a crossover study with two treatment periods. Each treatment period includes a challenge treatment to obtain hypoglycemia, followed by the actual study treatment. Timings may be related to the challenge treatment or the study treatment. To make that logically clear, both the challenge and the actual study treatment phase are modelled as separate timelines which could be reused for both crossover periods. 
-	The encounters as presented in the Schedule of Activities are exactly stored as is in the USDM representation. The reason for this is:
	-	It enables the rendering of the SoA in the same format as shown in the pdf protocol.
	-	It can cater for use cases where the number of repeats is not exactly defined. 
-	The SoA in this protocol includes complex textual timing instructions. They are handled as follows:
	-	The hypoglycemia induction and the treatment administration and corresponding assessments are repeated for both treatment periods of the study. The timings of the hypoglycemia induction (challenged by insulin treatment) and of the study treatment are specified in corresponding sub-timelines which are reused for both treatment periods.
	-	If the schedule of activities indicates a specific order of activities then this is modelled by including separate timepoints for those activities. Although they are planned with a timing different of 0, the 'Start to End' relative timing type indicates that the activities need to be done in that specific order. In this case, the following instances were added for Period 1, Day 1
		-	DAY_1_RANDOM – referring to Randomization
    	-	P1_PRE_INFUSION – referring to all other activities that need to take place before infusion but after randomization
    	-	P1_INFUSION – the actual infusion and monitoring start
	-	The start and stop of insulin infusion are stored as separate timepoints in the corresponding sub-timeline. Although the exact duration is not known (as this is depending on the patients responsiveness) we indicate with the start to end reference that the stop happens when it is finished. The text on Page 36 of the protocol indicates that the insulin infusion cannot take more than 4 hours which is indicated in the corresponding time window for stopping the infusion.
	-	Although not indicated in the SoA itself, Paragraph 9.2.2 on Page 37 indicates that the Study treatment will be given approximately 5 minutes after the insulin infusion has stopped. This is represented in the corresponding timing.
  
## Interventions
-	The challenge agent Insulin is added as an intervention (StudyIntervention_3) for the study and referred to from the corresponding procedure.  
-	Sourcing information was described in the protocol for the investigational products but not for the challenge agent insulin. This is handled correspondingly in USDM.
-	The organization supplying and manufacturing the investigational products were mentioned in the protocol and are correspondingly covered in the ProductOrganizationRole class.

## Footnotes
-	Most footnotes indicated next to the SoA are included in the Condition class. In some cases an extra footnote or changed text was included based on the other digitization efforts.
-	Footnotes (stored in the conditions class) are not HTML formatted. Both options are ok in USDM. However, if HTML like symbols are used then the CORE rules might give an error.  
-	In case the text of multiple footnote was equal in the protocol text, then they were combined to 1 and pointing to the both activities (See Vital Signs and triplicate ECG measurement notes).

## Activities
-	All activities point either to Child activities, Biomedical Concepts, Biomedical Concept Categories, an activity timeline, or a procedure. 
-	For questionnaires that are not (yet) covered in the CDISC BC library, it was chosen to add a procedure instead pointing to a questionnaire procedure code. Alternatively, a system can choose to construct a custom BC based on available NCI terminology, or to create a BC surrogate.
-	No standard codelist is available for procedure type. The following standard terms are used in this digitization (Note that these types are added as an example and are not representing an official codelist or recommended approach):
	- ADMINISTRATIVE
	- SAMPLE COLLECTION
	- TREATMENT
	- HOSPITALIZATION
	- MONITORING
	- SURVEY
	- FOOD & BEVERAGES
-	Blood samples for PK and PD are not defined as biomedical concepts in the CDISC BC library. Therefore, the sampling was only added as a sampling procedure in this sample USDM file.

## Biomedical Concepts
-	Unless otherwise specified lab measurements are expected in serum or plasma.
-	Most BCs are available in the SDTM BC specializations. The information in this specialization dataset is very helpful for downstream automation like for EDC set-up, DTA creation, and SDTM automation. If applicable, the __TEST and __TESTCD properties were added to the example json file. For each of them only one response code was specified and enabled, which can be used for the downstream SDTM automation.
-	In case no Biomedical Concept is available from the CDISC BC library it can be constructed as a custom BC based on the term found in the NCIT thesaurus. An example of this is the BC for the FSH measurement. The code from the NCIT thesaurus C74783 is the most likely candidate for a future BC as it indicates ‘measurement’ in the term. See https://evsexplore.semantics.cancer.gov/evsexplore/concept/ncit/C74783. This code is combined with standard data elements for laboratory biomedical concepts that are likely applicable to the BC. A similar excercise has been done for Alcohol breath test: https://evsexplore.semantics.cancer.gov/evsexplore/concept/ncit/C74693. Note that these are not official Biomedical Concepts but the content is likely included when a corresponding Biomedical Concept is added to the library.
-	In other cases when no Biomedical Concept was available from the CDISC BC library Surrogates were stored in the bCSurrogate class. This was only applicable to the Clinical Serology Tests.
-	All datatypes specified for BCs are aligned to the datatypes as expressed in the SDTM BC specializations (if specified there). The following datatypes were included
	- text
	- integer
	- datetime
	- float

## CORE validation
-	When running the USDM v4.0 Core rules on the json output, the following error and warnings are still produced. These issues are implicit of covering the full study design.
	- WARNING: There is not a one-to-one relationship between code and decode within a codeSytem and corresponding codeSystemVersion. 
		- The preferred term and submission term might be different. This may cause inconsistencies when they are used for different purposes in the USDM. An example is that the same code is used for the __Test variable and the __TESTCD variable but the decode/submission value is different for both properties.
	- WARNING: More than one code system version is used for the code system.
		- The Biomedical Concepts have their own version date and also different coding system versions might be applicable to different areas in the USDM.
	- WARNING: The biomedical concept category does not have any members or children. 
		- The Biomedical Concepts of 1 categories is not yet covered. As the corresponding tests are not detailed in the protocol, this example does not yet include the expected biomedical concepts for Drug Screen
	- ERROR: A planned completion number has been specified for both the study population and one or more cohorts, or it has been specified for only a subset of the cohorts.
		- The planned enrollment numbers are both specified in the protocol for the total number of patients and as a minimum per cohort. These do not necessarily add up. A request is posted to adapt this rule in future USDM versions as it is too restrictive for this use case.
	- WARNING: The duration quantity is specified while the duration is indicated to vary or vice versa.
		- The maximum duration is indicated in the protocol for the challenge agent but also indicated that it can vary. 
	- WARNING: The planned duration is not specified for the main timeline
		- The planned duration of the study was not indicated in the protocol pdf document.

