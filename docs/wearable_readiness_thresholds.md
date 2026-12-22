# Wearable Readiness and Session Modification Protocol

## Purpose
This protocol defines how performance staff translate daily wearable telemetry and movement screens into training adjustments. All rules align with the CortexSPI v1.0 readiness pipeline.

## Hard Safety Rules (Fail Closed)
Rule 1 (Pain Reported): Any reported pain immediately produces CLINICAL_REFERRAL_REQUIRED. Do not assign a readiness score or prescribe training.
Rule 2 (Zero Movement Score): A movement screen score of 0 out of 3 immediately produces CLINICAL_REFERRAL_REQUIRED. Route the athlete to a clinician before any load is applied.

## Modified Readiness Triggers
An athlete receives MODIFIED status when no safety rule fires, but any of the following is true:
- Sleep duration is under 6.0 hours.
- Movement screen score is 1 out of 3.
- Overall weighted readiness score is below 65 out of 100.

Action for MODIFIED: cap high-intensity work, reduce total session volume by 25 percent, and prioritize mobility, aerobic flush, or technical drills.

## Cleared Status
An athlete receives CLEARED status when no safety rule fires, sleep is at least 6.0 hours, movement screen score is 2 or 3, and readiness score is 65 or higher.
Action for CLEARED: proceed with the full planned training session.
