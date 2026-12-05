
import pandas as pd
import zipfile
import json
import os

# Establish the input and output file paths.

selectedIncidentsPath = "data/processed/selectedIncidents.csv"
incidentArchivePath = "data/raw/incidents.zip"
incidentCodingPath = "coding/incidentCoding.csv"
incidentAnalysisPath = "data/processed/incidentAnalysis.csv"
incidentEvidencePath = "data/processed/incidentEvidence.csv"
impactSummaryPath = "results/tables/impactSummary.csv"
recoverySummaryPath = "results/tables/recoverySummary.csv"

yearStart = 2020
yearEnd = 2023
incidentsPerYear = 6
totalRequiredIncidents = 24

# Define the impact and recovery categories used in the analysis.

impactCategories = [
    "Manual Operation",
    "Production Halt",
    "Service Disruption",
    "Service Diversion",
    "Patient Care Disruption"
]

recoveryCategories = [
    "System Isolation",
    "Restoration from Backups",
    "System Rebuild"
]

timelineCategories = [
    "Ransomware Attack",
    "Attack Discovery",
    "Attack Disclosure",
    "Partial Recovery",
    "Full Recovery"
]

codingCategories = impactCategories + recoveryCategories + [
    "Technical Restoration",
    "Clinical Operations Resumed",
    "Continuing Limitations"
] + timelineCategories

# Confirm that the required input files are available.

if not os.path.exists(selectedIncidentsPath):
    print("Selected incidents file not found.")
    print("Incident selection must be completed first.")
    raise SystemExit(1)

if not os.path.exists(incidentArchivePath):
    print("Incident archive not found.")
    raise SystemExit(1)

# Load and validate the selected incident records.

selectedIncidents = pd.read_csv(
    selectedIncidentsPath, keep_default_na=False
)

requiredColumns = [
    "uuid",
    "victim",
    "incidentYear",
    "incident-date",
    "ransomwareConfirmed",
    "healthcareConfirmed",
    "duplicateIncident",
    "evidenceUrls",
    "supportingEvidence",
    "exclusionReason"
]

if not all(
    column in selectedIncidents.columns
    for column in requiredColumns
):
    print("Required columns are missing.")
    raise SystemExit(1)

if len(selectedIncidents) != totalRequiredIncidents:
    print("Incident selection is incomplete.")
    print("Required:", totalRequiredIncidents)
    print("Available:", len(selectedIncidents))
    raise SystemExit(1)

if selectedIncidents["uuid"].duplicated().any():
    print("Duplicate UUIDs detected.")
    raise SystemExit(1)

if not (
    (selectedIncidents["ransomwareConfirmed"] == "Y") &
    (selectedIncidents["healthcareConfirmed"] == "Y") &
    (selectedIncidents["duplicateIncident"] == "N") &
    (selectedIncidents["exclusionReason"] == "") &
    (selectedIncidents["evidenceUrls"].str.strip() != "") &
    (selectedIncidents["supportingEvidence"].str.strip() != "")
).all():
    print("Invalid incident verification records detected.")
    raise SystemExit(1)

for year in range(yearStart, yearEnd + 1):
    selectedCount = len(
        selectedIncidents[
            selectedIncidents["incidentYear"] == year
        ]
    )

    if selectedCount != incidentsPerYear:
        print("Incorrect number of incidents for", year)
        raise SystemExit(1)

print("Incident selection validation completed.")
print("Total selected incidents:", len(selectedIncidents))

# Prepare lists for the extracted information and evidence.

analysisRecords = []
evidenceRecords = []
codingRecords = []

# Retrieve and examine the detailed JSON records.

with zipfile.ZipFile(incidentArchivePath, "r") as incidentArchive:
    for incident in selectedIncidents.to_dict("records"):
        uuid = incident["uuid"]
        jsonFilePath = f"incidents/{uuid}.json"

        if jsonFilePath not in incidentArchive.namelist():
            print("JSON record not found:", uuid)
            raise SystemExit(1)

        incidentDetails = json.loads(
            incidentArchive.read(jsonFilePath)
        )

        if incidentDetails.get("uuid") != uuid:
            print("Incident UUID mismatch:", uuid)
            raise SystemExit(1)

        print("Processing:", incident["victim"])

        analysisRecord = {
            "uuid": uuid,
            "victim": incident["victim"],
            "incidentYear": incident["incidentYear"],
            "incidentDate": incident["incident-date"],
            "attacker": incidentDetails.get("attacker", ""),
            "sourceCount": len(
                incidentDetails.get("sources", [])
            )
        }

        # Extract dataset impact and victim-action categories.

        for field, categoryList in [
            ("impact", impactCategories),
            ("victim-action", recoveryCategories)
        ]:
            categories = incidentDetails.get(
                field, {}
            ).get("categories", [])

            reportedCategories = []

            for category in categories:
                reportedCategories.extend(
                    category.get("subcategories", [])
                )

                # Preserve supporting evidence and validation status.

                for evidence in category.get("evidence", []):
                    evidenceRecords.append({
                        "uuid": uuid,
                        "victim": incident["victim"],
                        "incidentYear": incident["incidentYear"],
                        "field": field,
                        "category": category.get("name", ""),
                        "subcategories": json.dumps(
                            evidence.get("subcategories", []),
                            ensure_ascii=False
                        ),
                        "sourceUrl": evidence.get("url", ""),
                        "isMatch": evidence.get("is-match", ""),
                        "validated": evidence.get("validated", ""),
                        "reason": evidence.get("reason", ""),
                        "supportingEvidence": evidence.get(
                            "marked-context", ""
                        )
                    })

            for categoryName in categoryList:
                if categoryName in reportedCategories:
                    analysisRecord[categoryName] = "Dataset reported"
                else:
                    analysisRecord[categoryName] = "Not recorded"

        # Extract timeline dates and their supporting evidence.

        timeline = incidentDetails.get("timeline", [])

        for eventName in timelineCategories:
            analysisRecord[eventName] = ""

        for event in timeline:
            eventName = event.get("name", "")

            if eventName in timelineCategories:
                analysisRecord[eventName] = event.get("value", "")

                for evidence in event.get("evidence", []):
                    evidenceRecords.append({
                        "uuid": uuid,
                        "victim": incident["victim"],
                        "incidentYear": incident["incidentYear"],
                        "field": "timeline",
                        "category": eventName,
                        "subcategories": "",
                        "sourceUrl": evidence.get("url", ""),
                        "isMatch": evidence.get("is-match", ""),
                        "validated": evidence.get("validated", ""),
                        "reason": "",
                        "supportingEvidence": evidence.get(
                            "marked-context", ""
                        ),
                        "evidenceDate": evidence.get("value", "")
                    })

        # Record the available source references.

        for source in incidentDetails.get("sources", []):
            evidenceRecords.append({
                "uuid": uuid,
                "victim": incident["victim"],
                "incidentYear": incident["incidentYear"],
                "field": "sources",
                "category": "Source Article",
                "subcategories": "",
                "sourceUrl": source.get("url", ""),
                "isMatch": "",
                "validated": "",
                "reason": "",
                "supportingEvidence": "",
                "publicationDate": source.get("date-published", "")
            })

        analysisRecords.append(analysisRecord)

        # Prepare the manual evidence classification records.

        for categoryName in codingCategories:
            codingRecords.append({
                "uuid": uuid,
                "victim": incident["victim"],
                "incidentYear": incident["incidentYear"],
                "category": categoryName,
                "status": "",
                "eventDate": "",
                "sourceUrl": "",
                "supportingEvidence": "",
                "reviewer": "",
                "notes": ""
            })

# Save the extracted dataset information and supporting evidence.

os.makedirs("data/processed", exist_ok=True)
os.makedirs("coding", exist_ok=True)
os.makedirs("results/tables", exist_ok=True)

incidentAnalysis = pd.DataFrame(analysisRecords)
incidentEvidence = pd.DataFrame(evidenceRecords)

incidentAnalysis.to_csv(
    incidentAnalysisPath, index=False
)

incidentEvidence.to_csv(
    incidentEvidencePath, index=False
)

print("\nDataset information extracted successfully.")
print("Incidents analyzed:", len(incidentAnalysis))
print("Evidence records:", len(incidentEvidence))

# Create the coding file without replacing existing research.

if not os.path.exists(incidentCodingPath):
    pd.DataFrame(codingRecords).to_csv(
        incidentCodingPath, index=False
    )

    print("Manual evidence classification file created.")
    print("Location:", incidentCodingPath)
    print("Final summaries require completed manual classification.")
    raise SystemExit(0)

# Load and validate the manually classified evidence.

incidentCoding = pd.read_csv(
    incidentCodingPath, keep_default_na=False
)

requiredCodingColumns = [
    "uuid",
    "category",
    "status",
    "eventDate",
    "sourceUrl",
    "supportingEvidence",
    "reviewer",
    "notes"
]

if not all(
    column in incidentCoding.columns
    for column in requiredCodingColumns
):
    print("Required coding columns are missing.")
    raise SystemExit(1)

expectedCoding = {
    (record["uuid"], record["category"])
    for record in codingRecords
}

actualCoding = set(
    zip(incidentCoding["uuid"], incidentCoding["category"])
)

if (
    expectedCoding != actualCoding or
    len(incidentCoding) != len(expectedCoding)
):
    print("Missing, unexpected or duplicate coding records.")
    raise SystemExit(1)

validStatuses = [
    "Reported",
    "Reported Absent",
    "Not Reported"
]

if not incidentCoding["status"].isin(validStatuses).all():
    print("Manual evidence classification is incomplete or invalid.")
    raise SystemExit(0)

if (incidentCoding["reviewer"].str.strip() == "").any():
    print("Reviewer information is missing.")
    raise SystemExit(1)

for codingRecord in incidentCoding.to_dict("records"):
    if codingRecord["status"] in ["Reported", "Reported Absent"]:
        if not codingRecord["sourceUrl"].startswith(
            ("https://", "http://")
        ):
            print("Missing or invalid supporting source URL.")
            raise SystemExit(1)

        if not codingRecord["supportingEvidence"].strip():
            print("Supporting evidence is missing.")
            raise SystemExit(1)

    if codingRecord["status"] == "Not Reported":
        if not codingRecord["notes"].strip():
            print("Research notes are missing.")
            raise SystemExit(1)

# Generate annual summaries using manually reviewed classifications.

incidentCoding = incidentCoding[
    requiredCodingColumns
].merge(
    selectedIncidents[["uuid", "victim", "incidentYear"]],
    on="uuid",
    how="left"
)

impactSummaryRecords = []

for year in range(yearStart, yearEnd + 1):
    for categoryName in codingCategories:
        if categoryName in timelineCategories:
            continue

        yearlyCoding = incidentCoding[
            (incidentCoding["incidentYear"] == year) &
            (incidentCoding["category"] == categoryName)
        ]

        reportedCount = (
            yearlyCoding["status"] == "Reported"
        ).sum()

        absentCount = (
            yearlyCoding["status"] == "Reported Absent"
        ).sum()

        notReportedCount = (
            yearlyCoding["status"] == "Not Reported"
        ).sum()

        impactSummaryRecords.append({
            "incidentYear": year,
            "category": categoryName,
            "totalIncidents": len(yearlyCoding),
            "reported": reportedCount,
            "reportedAbsent": absentCount,
            "notReported": notReportedCount,
            "reportedPercentage": round(
                reportedCount / len(yearlyCoding) * 100, 2
            )
        })

# Calculate recovery durations using manually reviewed dates.

recoverySummaryRecords = []

for incident in selectedIncidents.to_dict("records"):
    uuid = incident["uuid"]

    reviewedTimeline = incidentCoding[
        (incidentCoding["uuid"] == uuid) &
        (incidentCoding["category"].isin(timelineCategories)) &
        (incidentCoding["status"] == "Reported")
    ]

    timelineDates = dict(
        zip(
            reviewedTimeline["category"],
            reviewedTimeline["eventDate"]
        )
    )

    attackDate = pd.to_datetime(
        timelineDates.get("Ransomware Attack", ""),
        format="%Y-%m-%d",
        errors="coerce"
    )

    partialRecoveryDate = pd.to_datetime(
        timelineDates.get("Partial Recovery", ""),
        format="%Y-%m-%d",
        errors="coerce"
    )

    fullRecoveryDate = pd.to_datetime(
        timelineDates.get("Full Recovery", ""),
        format="%Y-%m-%d",
        errors="coerce"
    )

    partialRecoveryDays = None
    fullRecoveryDays = None
    recoveryNotes = []

    if pd.notna(attackDate) and pd.notna(partialRecoveryDate):
        if partialRecoveryDate >= attackDate:
            partialRecoveryDays = (
                partialRecoveryDate - attackDate
            ).days
        else:
            recoveryNotes.append("Invalid partial recovery date")

    if pd.notna(attackDate) and pd.notna(fullRecoveryDate):
        if fullRecoveryDate >= attackDate:
            fullRecoveryDays = (
                fullRecoveryDate - attackDate
            ).days
        else:
            recoveryNotes.append("Invalid full recovery date")

    if (
        pd.notna(partialRecoveryDate) and
        pd.notna(fullRecoveryDate) and
        fullRecoveryDate < partialRecoveryDate
    ):
        partialRecoveryDays = None
        fullRecoveryDays = None
        recoveryNotes.append("Conflicting recovery dates")

    if partialRecoveryDays is None:
        recoveryNotes.append("Partial recovery duration unavailable")

    if fullRecoveryDays is None:
        recoveryNotes.append("Full recovery duration unavailable")

    recoverySummaryRecords.append({
        "uuid": uuid,
        "victim": incident["victim"],
        "incidentYear": incident["incidentYear"],
        "attackDate": attackDate,
        "partialRecoveryDate": partialRecoveryDate,
        "fullRecoveryDate": fullRecoveryDate,
        "partialRecoveryDays": partialRecoveryDays,
        "fullRecoveryDays": fullRecoveryDays,
        "notes": "; ".join(recoveryNotes)
    })

# Save the final analysis summaries.

impactSummary = pd.DataFrame(impactSummaryRecords)
recoverySummary = pd.DataFrame(recoverySummaryRecords)

impactSummary.to_csv(
    impactSummaryPath, index=False
)

recoverySummary.to_csv(
    recoverySummaryPath, index=False
)

print("\n========================================")
print("Incident Analysis Summary")
print("========================================")
print("Total incidents analyzed:", len(incidentAnalysis))
print("Evidence records extracted:", len(incidentEvidence))
print("Manual coding records:", len(incidentCoding))
print("Partial recovery durations available:",
      recoverySummary["partialRecoveryDays"].notna().sum())
print("Full recovery durations available:",
      recoverySummary["fullRecoveryDays"].notna().sum())
print("\nAnalysis completed successfully.")
print("Results saved in results/tables/")
print("========================================")
