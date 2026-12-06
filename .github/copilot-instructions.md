# Project instructions

## Repository overview

- This is a small FastAPI application for the Mergington High School extracurricular activities website.
- Run the API with `uvicorn src.app:app --reload` from the repository root.
- The launch configuration also runs this module from VS Code using the **Launch Mergington WebApp** configuration.
- Dependencies are listed in `requirements.txt`; install them with `pip install -r requirements.txt`.
- The application is an exercise project, with no database or persistent storage. Data in `src/app.py` is reset whenever the server restarts.

## Code layout

- Keep API routes, the in-memory activity data, and application setup in `src/app.py`.
- Keep the browser application under `src/static/`:
  - `index.html` for markup
  - `styles.css` for presentation
  - `app.js` for API calls and DOM behavior
- Preserve the existing root redirect to `/static/index.html`.
- Static assets are mounted at `/static`.

## Backend conventions

- Use FastAPI route handlers and raise `HTTPException` for request errors.
- Use the activity name as the identifier and participant email addresses as list entries.
- Validate activity existence and participant state consistently:
  - Unknown activities return HTTP 404.
  - Duplicate or missing participant operations return HTTP 400.
- Keep signup and unregister behavior synchronized with the `participants` list.
- Prefer small, focused changes in `src/app.py`; do not introduce a database or authentication unless the request explicitly requires it.
- If API behavior changes, keep the response messages and endpoint paths compatible unless a change is explicitly requested.

## Frontend conventions

- Use the existing vanilla JavaScript style in `src/static/app.js`; do not add a framework or build step.
- Encode activity names and email addresses with `encodeURIComponent` in fetch URLs.
- Refresh the activity list after successful signup or unregister operations.
- Preserve the existing success and error message behavior, including the five-second hidden-state timeout.
- Use the existing element IDs and classes unless the requested change requires a coordinated update.
- Keep markup in `index.html`, layout and visual styles in `styles.css`, and interaction logic in `app.js`.
- Avoid inserting unescaped activity or participant values into `innerHTML`; use DOM APIs or safely escaped values.

## Working from issues

- Read the issue description and linked comments before changing code.
- Make the smallest complete change that addresses the requested behavior.
- Keep changes scoped to application code and directly related documentation.
- Do not commit or push unless the user explicitly asks.
- For GitHub MCP tasks, verify repository owner and name, issue or pull-request number, and proposed write operation before requesting approval.

## Validation

- There is currently no automated test suite or test configuration in the repository.
- For Python changes, compile the source and start the FastAPI app before considering the task complete:
  - `python -m compileall src`
  - `uvicorn src.app:app --reload`
- With the server running, verify `/`, `/activities`, and `/docs` return successfully.
- For signup or unregister changes, also verify success and the relevant 404/400 responses with an HTTP client or FastAPI docs.
- For frontend changes, use the VS Code launch configuration and check the page on the forwarded port, including console errors and the affected interaction.
