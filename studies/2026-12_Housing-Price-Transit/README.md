# Transit access and housing prices

| Item | Value |
| --- | --- |
| Question | Does the price premium of walking distance to a metro station differ across districts of Taipei, Taichung and Kaohsiung? |
| Data | Actual price registration (building sales, arm's length), metro stations (TDX), village boundaries; sources in `data/` and `../../data/catalog.yaml` |
| Method | Hedonic price model (Rosen, 1974) with local coefficients by multiscale geographically weighted regression (Fotheringham, Yang & Kang, 2017) |
| Outputs | `notebook.ipynb` (analysis), `deck/` (slides), web page in `../../web/` |
| Status | Planned: data ingestion first |

The `data/` folder keeps every input of this study (or a pointer to its catalogue entry and download record), so the study can be rebuilt from scratch.
