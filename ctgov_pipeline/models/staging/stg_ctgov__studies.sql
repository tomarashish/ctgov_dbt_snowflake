{{
    config(
        materialized='view',
        persist_docs={'relation': true, 'columns': true}
    )
}}

with raw_studies as (
    select 
        "study_id",
        "raw_json",
        "nct_id",
        "first_submitted_date"
    from CTGOV_DB.CTGOV_SCHEMA."raw_ctgov__studies"
),

flattened as (
    select
        "study_id",
	PARSE_JSON("raw_json"):"protocolSection":"identificationModule":"nctId"::string AS nct_id,
       	PARSE_JSON("raw_json"):"protocolSection":"designModule":"studyType"::string AS study_type,
    	PARSE_JSON("raw_json"):"protocolSection":"designModule":"phases"::string AS phase,
        PARSE_JSON("raw_json"):"protocolSection":"statusModule":"overallStatus"::string as overall_status,
       	PARSE_JSON("raw_json"):"protocolSection":"statusModule":"studyFirstSubmitDate"::date as first_submitted_date,
	PARSE_JSON("raw_json"):"protocolSection":"designModule":"enrollmentInfo":"count"::int as enrollment_count,
        PARSE_JSON("raw_json"):"protocolSection":"sponsorCollaboratorsModule":"leadSponsor":"name"::string as lead_sponsor_name,
        PARSE_JSON("raw_json"):"protocolSection":"sponsorCollaboratorsModule":"leadSponsor":"class"::string as sponsor_class,
        PARSE_JSON("raw_json"):"protocolSection":"conditionsModule":conditions[0]::string as primary_condition,
        PARSE_JSON("raw_json"):"protocolSection":"armsInterventionsModule":interventions[0]:"name"::string as primary_intervention

	from raw_studies
)

select * from flattened
