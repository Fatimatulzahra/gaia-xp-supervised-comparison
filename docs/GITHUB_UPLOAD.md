# Publish this project to GitHub

## Recommended: VS Code terminal or GitHub Desktop

Create a new empty repository on GitHub, for example `gaia-xp-supervised-comparison`. Do not initialize it with a README if you will push this existing folder. Keep the original unsupervised research repository separate.

Open the extracted package folder in VS Code. In the terminal, run:

```
git init
git add .
git status
git commit -m "Add Gaia XP class project, evidence, and reports"
git branch -M main
```

Copy the HTTPS URL displayed by GitHub for YOUR new repository and use it below; replace the placeholder first:

```
git remote add origin YOUR_REPOSITORY_HTTPS_URL
git push -u origin main
```

Authentication is handled by Git/GitHub on your laptop. Do not paste passwords or tokens into the project files. If Git asks for your name/email on the first commit, set your own Git identity.

The `.gitignore` excludes `data/raw/`, the prior-research notebook snapshots, Python environments, and temporary caches. The full original XML files are in this downloadable package for local use; you do not have to upload them to GitHub. Tracked `results/coefficients.csv` preserves the audited original features, and `results/sampled_benchmark/features_and_labels.csv` preserves the benchmark inputs. The raw data can also be stored in a GitHub Release later.

## What should appear on GitHub

README.md, scripts/, tests/, requirements files, notebooks/, reports/, docs/, evidence/, cached catalogue responses, and the processed results. This includes actual figures, code excerpts inside the reports, score tables, held-out predictions, and the source manifest.

Check that `data/raw/` and `.venv/` are NOT staged. Do not copy the `.git` directory from your earlier research repository into this folder.

## Browser upload alternative

Use Add file → Upload files in the new repository. Upload the project files/folders but omit `data/raw/` and any Python environment. Browser uploads have per-file/count limits, so GitHub Desktop or `git push` is easier for this package.

## Add the evidence link to the reports

After the push succeeds, copy your repository URL into an Evidence of Progress paragraph in each Word report. You can add a screenshot of the new repository to A6/A7 if desired. The reports already contain actual numerical tables, figures and code excerpts, so they do not depend on a screenshot to establish the main evidence.
