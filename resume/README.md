# Drop new resumes here

Put the newest CV in this folder as a `.pdf` (or `.docx`) and push.

The GitHub Action `.github/workflows/sync-resume.yml` picks up the most recently
modified PDF, extracts the summary, experience, education and certifications,
rebuilds `index.html`, and commits the result. GitHub Pages then redeploys.

Locally the same thing runs with:

```powershell
python agent\sync.py --resume "resume\Your Resume.pdf" --push
```

Keep the file name readable — it becomes the download file, renamed to
`assets/cv/Md-Kamrul-Islam-CV.pdf`.
