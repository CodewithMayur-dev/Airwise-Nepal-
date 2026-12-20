# Development roadmap

This sequence is a proposal. Implementation requires explicit approval after documentation.

## 1. Establish evidence and access

Confirm the intended users and interview a small local sample. Inventory Nepal stations, history, units, update cadence, licenses and permitted storage. Record coverage gaps and select a source. If no suitable observations are available, narrow the scope to a labeled model demonstration or approved sample.

## 2. Build the data foundation

After authorization, implement one source adapter and normalization contract. Preserve timestamps and provenance, detect missing records and document comparable periods. Confirm the resulting records against source documentation before adding another provider.

## 3. Deliver the three MVP features

Implement source and freshness labels first. Add PM trends and comparable location views where coverage permits. Add reviewed explanations of units and categories. Use Streamlit, Pandas and Plotly.

## 4. Evaluate the pilot

Ask users to interpret readings and reproduce comparisons. Review accessibility, local language needs, data gaps and freshness. Resolve misunderstandings before expanding coverage.

## 5. Assess optional analysis

If sufficient consistent history and review capacity exist, compare a simple rolling or seasonal baseline with an [Isolation Forest](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html). Review false alerts and explain scores. Proceed only if the model adds demonstrated value.

## Decision gates

Data rights and usable coverage precede integration. Comparable observations precede location ranking. User comprehension precedes wider release. Model evaluation precedes any anomaly feature.
