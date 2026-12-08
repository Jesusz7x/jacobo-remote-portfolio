# Jacobo Digital Lab — Portfolio V3

Bilingual static portfolio and project demo catalog for Jacobo de Jesús Castillo Pacheco, Systems Engineering student at UES. Built with HTML, CSS and vanilla JavaScript.

## Portfolio and source repositories

[Open the portfolio](https://jesusz7x.github.io/jacobo-remote-portfolio/) for technical case studies and interactive demos.

| Repository | What to find there |
| --- | --- |
| [HealthOps Intelligence](https://github.com/Jesusz7x/healthops-intelligence) | Operations dashboard with a local Python API and SQLite |
| [StockPilot](https://github.com/Jesusz7x/stockpilot) | Standalone SQLite inventory ledger and Python CLI |
| [Python Office Tools](https://github.com/Jesusz7x/python-office-tools) | Standalone CSV and office automation utilities |
| [REMOTECAREER-LAB](https://github.com/Jesusz7x/REMOTECAREER-LAB) | Workspace with the original modules, dashboard, local task API and QA lab |

## Run locally

`python3 -m http.server 8000` then visit `http://127.0.0.1:8000/`. No app runtime environment variables or shared database are required.

## Project routes

The portfolio links to standalone product websites and workspaces:

| Product | Website | Application |
| --- | --- | --- |
| StockPilot | [Product website](sites/stockpilot/) | [Inventory ledger](apps/stockpilot/) |
| Sales Desk | [Product website](sites/business-sales-dashboard/) | [Sales analysis](apps/business-sales-dashboard/) |
| Data Office | [Product website](sites/python-office-tools/) | [Data reconciliation](apps/python-office-tools/) |

Each product website includes an actual application screenshot and fictional CSV samples. Browser workspaces use JavaScript and IndexedDB for local data. The optional Python/Django server with SQLite is documented in [team-server](team-server/README.md). Case studies and earlier demos remain available under `projects/` and `demo/`.

## Build and run the static site with Docker

```sh
docker build -t jacobo-portfolio .
docker run --rm -p 127.0.0.1:3000:80 jacobo-portfolio
```

Open `http://localhost:3000/`. The image serves the public static site and its downloadable packages.

## Deploy and test

GitHub Actions runs `bash tools/check-portfolio.sh` on Linux before it packages and deploys the site to GitHub Pages. The check runs the Python tests, dashboard tests and JavaScript syntax checks. Vercel has a separate workflow that requires its own project credentials.

## CV

Editable HTML/Markdown and downloadable PDF versions in `cv/`, in English and Spanish.
