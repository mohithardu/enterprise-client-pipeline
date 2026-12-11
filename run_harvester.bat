@echo off
title Mohit Kumar - Tech Lead Discovery Engine
echo Starting Tech Lead Discovery Engine...
python "%~dp0lead_harvester.py"
echo Done! Opening generated dashboard...
start "" "%~dp0leads_dashboard.html"
pause
