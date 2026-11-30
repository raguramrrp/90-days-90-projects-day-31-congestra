# Troubleshooting

1. **Streamlit shows default multipage sidebar**: Ensure `.streamlit/config.toml` is present with `showSidebarNavigation = false`.
2. **PostgreSQL connection error**: Verify `DATABASE_URL` in `.env` or remove it to fall back to local SQLite (`congestra.db`).
3. **Map tiles blank**: Check internet connectivity for OpenStreetMap / CartoDB Positron base tiles; all analytics and ML features still work offline.
4. **Slow first startup**: First launch seeds 20,160 demo rows and trains 3 baseline ML models (~10–20 seconds). Subsequent launches load directly from SQLite and `models_artifacts/`.
