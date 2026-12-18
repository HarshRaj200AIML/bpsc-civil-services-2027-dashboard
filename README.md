# BPSC 2027 Preparation Portal

This repository contains the existing static BPSC Civil Services 2027 preparation dashboard. It uses plain HTML, CSS, JavaScript and a generated inventory file; there is no framework or server-side application.

## Project structure

- `index.html` - dashboard markup and script/style entry points.
- `style.css` - desktop and mobile layout.
- `script.js` - categories, dashboard statistics, search, filters, sorting, pagination and file actions.
- `data.js` - embedded inventory used by the dashboard.
- `file_inventory.json` - JSON copy of the same inventory.
- Study and reference files - linked by relative paths from `data.js`.

The portal is designed to be opened directly or served by a static web host. All file links are relative to `index.html`.

## Local validation

From this directory, run:

```powershell
npx --yes serve . -l 8000
```

Then open `http://localhost:8000` in a browser. Use `Ctrl+C` to stop the server. `npx` downloads the lightweight local server only when needed; the dashboard itself has no runtime dependencies.

Before publishing, verify:

- the dashboard shows 874 files;
- all 21 navigation categories appear;
- search, type filter and sorting work;
- pagination appears for category lists larger than 50 files;
- representative PDF and download links return successfully;
- no browser console errors appear;
- the layout works at desktop and mobile widths.

## GitHub repository

Recommended repository setup:

```powershell
git init
git add --all
git status
git diff --cached --stat
git commit -m "Prepare BPSC 2027 portal for deployment"
```

Review the staged file list before committing. The `.gitignore` excludes local logs, caches, temporary files, private backups, internal audit records, files containing local absolute paths and the 293 MB `BPSC_CIVIL_SERVICES_2027_COMPLETE_FINAL.zip` that exceeds GitHub's file-size limit. Never stage secrets, `.env` files, personal information, private backups or internal audit files. If a private file appears, unstage it with `git restore --staged <file>` before committing.

Create a GitHub repository and add it as the remote:

```powershell
git remote add origin <YOUR_GITHUB_REPOSITORY_URL>
git branch -M main
git push -u origin main
```

Push only after you have approved the staged files.

## Vercel deployment

No framework migration, build command or `vercel.json` is required. This is a static HTML project.

1. In Vercel, choose **Add New -> Project**.
2. Import the approved GitHub repository.
3. Keep the project root as `./` when the repository was created from this directory.
4. Set **Framework Preset** to **Other**.
5. Leave **Build Command** empty.
6. Set **Output Directory** to `.` or leave it empty for a static project.
7. Deploy.

If the GitHub repository root is the parent workspace instead, set the Vercel **Root Directory** to `BPSC_CIVIL_SERVICES_2027_COMPLETE`.

After deployment, open the generated live URL and repeat the local validation checklist. A deployment is not complete until the live URL has been opened and tested.

## Content separation

The dashboard distinguishes official PYQs from generated practice material. AI-generated prediction and practice questions remain labeled as practice material and are not presented as official BPSC questions.
