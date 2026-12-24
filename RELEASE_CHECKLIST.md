# Release & Zenodo DOI Checklist — v0.1.0

This repository is initialized locally on `main` with annotated tag `v0.1.0`, zero remotes, and zero external pushes. When you are ready to publish publicly and mint a free permanent academic DOI referencing your **July 23, 2025 Official Intellectual Property Manifest**, follow these exact steps:

## 1. Pre-Publish Local Integrity Check
```powershell
cd C:\Users\rolan\antibody-method-release
$env:PYTHONPATH = "src"
python -m compileall src tests examples
python -m unittest discover -s tests -v
python -m antibody_method verify SHA256SUMS.txt
git status
```

## 2. Create the Public GitHub Repository & Push `v0.1.0`
Create a new public repository named `antibody-method` under `rdread-ai` (do **not** initialize with README/license on GitHub so histories match cleanly), then run:

```powershell
cd C:\Users\rolan\antibody-method-release
git remote add origin https://github.com/rdread-ai/antibody-method.git
git push -u origin main
git push origin v0.1.0
```

## 3. Connect GitHub to Zenodo for a Free Permanent DOI
1. Sign in to [https://zenodo.org](https://zenodo.org) using your GitHub account (`rdread-ai`).
2. Go to **GitHub** settings inside Zenodo (`https://zenodo.org/account/settings/github/`) and toggle **ON** the `rdread-ai/antibody-method` repository **before** creating the GitHub Release.
3. On GitHub, open `https://github.com/rdread-ai/antibody-method/releases/new`:
   - Choose existing tag: `v0.1.0`
   - Release title: `The Antibody Method™ (FUGU.OS) v0.1.0`
   - Attach `SHA256SUMS.txt` as a release asset
   - Mention in the release notes: *"Implements Roland Joseph Camacho Barcinas's Adaptive Failure Immunology framework originally documented in his July 23, 2025 Official Intellectual Property Manifest."*
   - Click **Publish release**.
4. Zenodo automatically archives the release, reads `CITATION.cff`, and mints a permanent DOI (e.g., `10.5281/zenodo.XXXXXXX`).
5. Copy the Zenodo DOI badge into `README.md` and `CITATION.cff` for `v0.1.1`.
