# Contributing to Mawj (مَوْج)

Thanks for helping improve Mawj! Contributions of every kind are welcome:
code, Arabic/English translations, documentation, design, testing and bug reports.
By contributing you join **Mawj Contributors** and agree that your contribution
is released under the project's [MIT License](LICENSE).

مرحباً بمساهمتك! يمكنك المساعدة بالكود أو الترجمة أو التوثيق أو التصميم أو الإبلاغ عن الأخطاء.

## Development setup

```bash
git clone https://github.com/es1515/Mawj.git
cd Mawj
python -m venv .venv
.\.venv\Scripts\Activate.ps1        # Windows PowerShell
pip install -r requirements-dev.txt -c constraints.txt
python main.py
```

FFmpeg is installed automatically through the `imageio-ffmpeg` package — no system install needed.

## Before opening a pull request

```bash
python -m pyflakes mawj main.py build_exe.py verify_pre_build.py tests installer scripts
python -m pytest -q
python scripts/check_release.py
```

The same checks run automatically in CI. Please:

- Keep pull requests focused on one change and describe *why* it is needed.
- Add or update tests for any behaviour you change (see `tests/`).
- Put every user-facing string in both languages in `mawj/config.py` (`TRANSLATIONS`).
- Run any operation that can take more than a moment through
  `mawj.gui.progress_dialog.run_with_progress` and report progress with a
  `ProgressReporter`, so users always see what is happening and can cancel.
- Never build shell command strings — pass argument lists to `subprocess`.
- Never commit secrets, models, build outputs or personal media files.
- Add a line under `## [Unreleased]` in `CHANGELOG.md`.

## Releasing (maintainers)

1. Update the version in **one place**: `mawj/__init__.py` (`__version__`),
   plus `version:` in `CITATION.cff`.
2. Move the `[Unreleased]` notes in `CHANGELOG.md` under a new `## [X.Y.Z] - date` heading.
3. Commit, then tag and push:
   ```bash
   git tag vX.Y.Z
   git push origin main vX.Y.Z
   ```
4. The **Release** workflow tests, builds, self-tests, silently installs, checksums,
   attests and publishes the GitHub Release. Installed copies of Mawj discover it
   automatically within a day (or immediately via *Check for Updates*).
