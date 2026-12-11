


from pydantic import ValidationError

from app.schemas.investigation import InvestigationResult


# Sample AI investigation response.
sample_result = {
    "probable_root_cause": "Database connection pool exhaustion",

    "supporting_evidence": [
        "[Source 1]",
        "[Source 2]"
    ],

    "impact": "Intermittent HTTP 500 errors",

    "recommended_checks": [
        "Check active database connections",
        "Review connection pool configuration"
    ],

    "confidence": "medium",

    "requires_human_review": True
}


# Validate the response using Pydantic.
try:
    investigation = InvestigationResult.model_validate(sample_result)

    print("\nVALIDATION SUCCESSFUL")
    print(investigation)

    print("\nProbable root cause:")
    print(investigation.probable_root_cause)

    print("\nConfidence:")
    print(investigation.confidence)

    print("\nJSON output:")
    print(investigation.model_dump_json(indent=2))

except ValidationError as error:
    print("VALIDATION FAILED")
    print(error)


# Test invalid confidence.
print("\n========== INVALID DATA TEST ==========")

invalid_result = sample_result.copy()
invalid_result["confidence"] = "very_high"

try:
    InvestigationResult.model_validate(invalid_result)
    print("Unexpected: invalid data was accepted.")

except ValidationError as error:
    print("Expected validation error:")
    print(error)
