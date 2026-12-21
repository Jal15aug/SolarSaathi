@echo off
title SolarSaathi 2.1 - Pre-Submission Validation
echo Running automated pre-submission validation...
.venv\Scripts\python.exe scripts\validate_presubmission.py
echo.
pause
