# Deploying to GitHub Pages

Target repository: `Mdkamrulislam54/Mdkamrulislam54.github.io`
Live URL: <https://mdkamrulislam54.github.io/>

The new site replaces the old Colorlib template. The old files will be deleted
from the branch (they stay in Git history, so nothing is lost).

---

## Before you push

1. **CV is in place** — `assets/cv/Md-Kamrul-Islam-CV.pdf` (checked, links resolve).
   Re-copy it here whenever you update the file, keeping the same name.
2. **Check the copy** — open `index.html` and skim the About/Experience text.
   The experience bullets carry numbers from your CV (~30% prep time, ~40%
   reporting effort, 10+ dashboards); keep them consistent if the CV changes.
3. **Preview locally**

   ```powershell
   python -m http.server 8765 --directory F:\AKIJ\portfolio
   ```

---

## Option A — replace the repo contents (keeps history) ✅ recommended

```powershell
# 1. clone the existing repo somewhere else
cd F:\AKIJ
git clone https://github.com/Mdkamrulislam54/Mdkamrulislam54.github.io.git repo-portfolio

# 2. remove the old template from the working tree (keep .git)
cd F:\AKIJ\repo-portfolio
git rm -r --quiet .
Remove-Item -Recurse -Force css, fonts, images, js, lib, scss -ErrorAction SilentlyContinue
Remove-Item -Force index.html, prepros-6.config, .DS_Store -ErrorAction SilentlyContinue

# 3. copy the new site in
Copy-Item -Path F:\AKIJ\portfolio\* -Destination . -Recurse -Force

# 4. commit and push
git add -A
git commit -m "Rebuild portfolio: refreshed projects, new design, dark mode"
git push origin main
```

## Option B — push the folder as a fresh repo (history reset)

```powershell
cd F:\AKIJ\portfolio
git init
git branch -M main
git remote add origin https://github.com/Mdkamrulislam54/Mdkamrulislam54.github.io.git
git add -A
git commit -m "Rebuild portfolio: refreshed projects, new design, dark mode"
git push --force origin main
```

`--force` is required because the local history is unrelated to the remote.

## Option C — GitHub CLI

```powershell
cd F:\AKIJ\portfolio
gh repo clone Mdkamrulislam54/Mdkamrulislam54.github.io F:\AKIJ\repo-portfolio
# then repeat steps 2–4 from Option A, or:
gh api repos/Mdkamrulislam54/Mdkamrulislam54.github.io/pages
```

---

## After pushing

1. **Verify Pages settings** — repo → Settings → Pages:
   - Source: *Deploy from a branch*
   - Branch: `main`, folder: `/ (root)`
2. **Wait 1–2 minutes**, then hard-refresh <https://mdkamrulislam54.github.io/>
   (Ctrl+F5) — GitHub Pages and browsers both cache aggressively.
3. **Check the share card** — paste the URL into
   <https://www.linkedin.com/post-inspector/> to confirm the OG image and title
   render. LinkedIn caches aggressively; the inspector forces a refresh.
4. **Re-check a few repo links** from the Work section.

## Rollback

The old template is still in history. To restore it:

```powershell
git log --oneline           # find the commit before the rebuild
git revert <commit>         # or: git reset --hard <commit> && git push --force
```
