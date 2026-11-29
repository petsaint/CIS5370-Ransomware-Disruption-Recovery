import pandas as pd
import hashlib
import ast
import os

csvColumns = [
    "uuid",
    "victim",
    "incidentYear",
    "incident-date",
    "sha256_hash",
    "ransomwareConfirmed",
    "healthcareConfirmed",
    "duplicateIncident",
    "evidenceUrls",
    "supportingEvidence",
    "exclusionReason"
]


def saveCsvSafely(records, filePath):
    temporaryFilePath = filePath + ".tmp"

    pd.DataFrame(records, columns=csvColumns).to_csv(
        temporaryFilePath, index=False
    )

    os.replace(temporaryFilePath, filePath)

dataSet_file_path = "data/raw/incidents.csv"
selectedIncidentsPath = "data/processed/selectedIncidents.csv"
exclusionLogPath = "data/processed/exclusionLog.csv"
verificationLogPath = "data/processed/verificationLog.csv"

yearStart = 2020
yearEnd = 2023
sector = "Healthcare"

original_dataset = pd.read_csv(dataSet_file_path)

original_dataset["incident-date"] = pd.to_datetime(
    original_dataset["incident-date"], errors="coerce"
)

healthcare_dataset = original_dataset[
    (original_dataset["sector"] == sector) &
    (original_dataset["incident-date"].dt.year.between(yearStart, yearEnd))
].copy()

print("Original dataset:", len(original_dataset))
print("Healthcare candidates:", len(healthcare_dataset))

print(healthcare_dataset["incident-date"].dt.year.value_counts().sort_index())
healthcare_dataset["incidentYear"] = healthcare_dataset["incident-date"].dt.year




healthcare_dataset["sha256_hash"] = healthcare_dataset["uuid"].apply(
    lambda uuid: hashlib.sha256(uuid.encode("utf-8")).hexdigest()
)

sortedDataset = healthcare_dataset.sort_values(
    by=["incidentYear", "sha256_hash", "uuid"]
)

print("\nSorted healthcare candidates:")
print(sortedDataset[["incidentYear", "victim", "uuid", "sha256_hash"]].head(10).to_string(index=False))




selectedIncidents = []
excludedIncidents = []
verificationLog = []
incidentsPerYear = 6
if os.path.exists(verificationLogPath):

    verificationLog = pd.read_csv(
        verificationLogPath, keep_default_na=False
    ).to_dict("records")

    selectedIncidents = [
        candidate for candidate in verificationLog
        if candidate["exclusionReason"] == ""
    ]

    excludedIncidents = [
        candidate for candidate in verificationLog
        if candidate["exclusionReason"] != ""
    ]

    saveCsvSafely(selectedIncidents, selectedIncidentsPath)
    saveCsvSafely(excludedIncidents, exclusionLogPath)
    print("\nPrevious verification records loaded.")
    print("Previously selected:", len(selectedIncidents))
    print("Previously excluded:", len(excludedIncidents))
    

reviewedUuids = {
    candidate["uuid"] for candidate in verificationLog
}
for year in range(yearStart, yearEnd + 1):

    yearlyCandidates = sortedDataset[
    sortedDataset["incidentYear"] == year
    ] 

    selectedCount = sum(
        1 for candidate in selectedIncidents
        if candidate["incidentYear"] == year
    )

    print("\nReviewing incidents for:", year)
    print("Available candidates:", len(yearlyCandidates))

    for candidate in yearlyCandidates.to_dict("records"):

        if selectedCount == incidentsPerYear:
            break

        if candidate["uuid"] in reviewedUuids:
            continue

        sourceUrls = ast.literal_eval(candidate["sources"])

        print("\nVictim:", candidate["victim"])
        print("UUID:", candidate["uuid"])
        print("Incident date:", candidate["incident-date"])
        print("\nAvailable sources:")

        for sourceNumber, sourceUrl in enumerate(sourceUrls, start=1):
            print(f"\nSource {sourceNumber}:")
            print(sourceUrl)

        while True:
            ransomwareConfirmed = input(
                "Ransomware confirmed? (Y/N/U): "
            ).strip().upper()

            healthcareConfirmed = input(
                "Healthcare delivery organization? (Y/N/U): "
            ).strip().upper()

            duplicateIncident = input(
                "Duplicate incident? (Y/N/U): "
            ).strip().upper()

            if (
                ransomwareConfirmed in ["Y", "N"] and
                healthcareConfirmed in ["Y", "N"] and
                duplicateIncident in ["Y", "N"]
            ):
                break

            print("Please resolve uncertain or invalid responses before continuing.")

        
        while True:
            evidenceUrls = input("Enter supporting source URLs: ").strip()

            if evidenceUrls.startswith(("https://", "http://")):
                break

            print("Please enter a valid source URL.")

        while True:
            supportingEvidence = input("Enter supporting evidence: ").strip()

            if supportingEvidence:
                break

            print("Supporting evidence cannot be empty.")
        
        print("\nVerification responses:")
        print("Ransomware confirmed:", ransomwareConfirmed)
        print("Healthcare delivery confirmed:", healthcareConfirmed)
        print("Duplicate incident:", duplicateIncident)
        print("Evidence URLs:", evidenceUrls)
        print("Supporting evidence:", supportingEvidence)

        exclusionReason = ""

        if ransomwareConfirmed == "N":
            exclusionReason += "Ransomware not confirmed; "

        if healthcareConfirmed == "N":
            exclusionReason += "Not a healthcare delivery organization; "

        if duplicateIncident == "Y":
            exclusionReason += "Duplicate incident; "

        verificationRecord = {
            "uuid": candidate["uuid"],
            "victim": candidate["victim"],
            "incidentYear": year,
            "incident-date": candidate["incident-date"],
            "sha256_hash": candidate["sha256_hash"],
            "ransomwareConfirmed": ransomwareConfirmed,
            "healthcareConfirmed": healthcareConfirmed,
            "duplicateIncident": duplicateIncident,
            "evidenceUrls": evidenceUrls,
            "supportingEvidence": supportingEvidence,
            "exclusionReason": exclusionReason
        }

        verificationLog.append(verificationRecord)
        reviewedUuids.add(candidate["uuid"])

        if exclusionReason == "":
            selectedIncidents.append(verificationRecord)
            selectedCount += 1

            print("\nIncident selected.")
            print("Selected incidents:", selectedCount, "of", incidentsPerYear)

        else:
            excludedIncidents.append(verificationRecord)

            print("\nIncident excluded.")
            print("Reason:", exclusionReason)
        saveCsvSafely(verificationLog, verificationLogPath)

        saveCsvSafely(selectedIncidents, selectedIncidentsPath)

        saveCsvSafely(excludedIncidents, exclusionLogPath)

        print("\nVerification results saved successfully.")
totalRequiredIncidents = (yearEnd - yearStart + 1) * incidentsPerYear
totalSelectedIncidents = len(selectedIncidents)

print("\n========================================")
print("Final Incident Selection Summary")
print("========================================")

for year in range(yearStart, yearEnd + 1):
    selectedCount = sum(
        1 for candidate in selectedIncidents
        if candidate["incidentYear"] == year
    )

    print(f"{year}: {selectedCount} of {incidentsPerYear} incidents selected")

print("\nTotal required incidents:", totalRequiredIncidents)
print("Total selected incidents:", totalSelectedIncidents)

if totalSelectedIncidents == totalRequiredIncidents and all(
    sum(1 for candidate in selectedIncidents
        if candidate["incidentYear"] == year) == incidentsPerYear
    for year in range(yearStart, yearEnd + 1)
):
    print("\nIncident selection completed successfully.")
else:
    print("\nWarning: Required incident selection is incomplete or incorrect.")

print("========================================")