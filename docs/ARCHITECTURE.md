# System Architecture

```mermaid
flowchart LR
    UI["Streamlit UI (pages/ + components/)"] --> SVC["Services Layer (services/)"]
    SVC --> ML["ML Pipeline (ml/)"]
    SVC --> DB["SQLAlchemy Repository (database/)"]
    DB --> SQL[("PostgreSQL / SQLite (9 Tables)")]
    ML --> ART["Joblib Model Artifacts"]
    UI --> MAP["OpenStreetMap / Folium"]
    SVC --> PDF["ReportLab PDF & CSV"]
```

## Database Schema (9 Tables)
1. `road_segments`: Corridor metadata, free-flow speed, coordinates, GeoJSON geometry.
2. `traffic_records`: Timestamped speed, volume, Congestion Index, category, dataset tag.
3. `weather_records`: Optional temperature, rainfall, and condition observations.
4. `model_versions`: Trained model metadata, chronological test metrics, artifact path, active status.
5. `congestion_predictions`: Saved forecasts with probabilities and local explanations.
6. `data_import_jobs`: CSV import audit trail and validation summaries.
7. `hotspot_records`: Computed recurring congestion hotspots.
8. `scenario_simulations`: Non-destructive what-if simulation results.
9. `audit_logs`: System-wide import, training, and activation events.
