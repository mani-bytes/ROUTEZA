MADURAI TRANSIT ROUTE RECOMMENDER - NEXT STAGE

Pipeline:
User Input -> Transit graph node resolution -> Candidate paths
-> Travel/Fare/Waiting/Transfer/Walking criteria -> Normalization
-> Preference weights -> Weighted score -> Ranked routes.

Missing data policy:
Fare is currently NOT_VERIFIED and waiting time is currently NOT_DEFINED.
The algorithm never fabricates these values. When a preferred criterion is
unavailable, available criteria are renormalized and the result is labelled
as a fallback. Existing travel-time values may be prototype estimates.
