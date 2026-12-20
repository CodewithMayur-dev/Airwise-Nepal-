# MVP product definition

## Recommendation

Pilot a staff review and communication workspace with one consenting school that already has access to suitable local measurements. The product hypothesis is that recording evidence and preparing consistent notices can reduce repeated work. [The British School](https://www.tbskathmandu.org/wp-content/uploads/2025/01/37.-Air-Quality-Policy-.pdf) already describes scheduled reviews and staff communications. [Lincoln School](https://www.lsnepal.com/services/air-quality/) describes campus monitoring and a committee. These examples show a real task and existing alternatives. They do not prove unmet demand.

## User and job

The primary user is the staff member responsible for reviewing evidence under the school's policy. The job is to identify what information is available, record the responsible person's decision and prepare a notice for review. Teachers and parents receive approved communications through existing channels.

## Smallest useful workflow

1. Select a school and a verified source with its location, units, averaging period, observed time and quality flags. Show retrieval time separately. Clearly label regional model context.
2. Review the latest valid reading and a trend with missing intervals visible. Block interpretation when location, quality, freshness or units are unsuitable.
3. Display the school's approved policy and its version alongside matching evidence. If no policy or verified data exists, show the limitation and refer the decision to the designated staff member. WHO guideline levels alone do not prescribe school activities.
4. Let staff record their own decision, rationale, evidence reference, review time and policy version. Generate an editable notice from that record. Require human review before sharing through existing channels.
5. Keep a local pilot record only if the school approves storage and retention. Avoid student names and health details. Provide a simple export if permitted. A durable multiuser record is outside the first pilot.

## Acceptance and validation

Staff should be able to identify a reading's origin and age, explain why evidence is unavailable, and reproduce the basis of a reviewed decision. Compare the workflow with their existing process on the same scenarios. Record task completion, time, errors and staff preference. Proceed only if staff report a recurring problem and the workflow improves it without increasing errors.

## Boundaries

No automatic school closures, medical advice, parent messaging or school safety scores. No school decision from CAMS grid estimates. Do not build a national station directory or trained AI alerts before data access and user value are established. A school without a verified local feed can use the interface for regional context and a blank review template.

## AI opportunity

Historical sufficiency is unverified. The [school project](https://aqinepal.gdlabs.org.np/about/) describes minute sampling, but accessible continuous history, quality flags and labels have not been established. The [2024 national report](https://doenv.gov.np/progressfiles/AQMS-Report-2024-1767241449.pdf) demonstrates historical analysis, not a ready school training set.

For a pilot, target several months of consistent hourly data per site, ideally a full year to cover seasonal variation. This is a planning target, not a proven minimum. Assess completeness by hour and season, changes in equipment, calibration, units and station location. Preserve missingness and distinguish faults from pollution events.

Start with a rolling median and robust deviation or an hour of day baseline using only prior data. Compare [Isolation Forest](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html) only if the baseline is inadequate. Split chronologically using [TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) where sampling permits. Have reviewers label a sample of flagged and unflagged periods. Report false alerts per week, precision where labels exist, missed events where measurable and reviewer workload. Without labels, report alert frequency and uncertainty, not accuracy.

An anomaly score can flag unusual patterns for review. It cannot establish a pollution cause, exposure or safety. No model is trained or deployed in the current app.
