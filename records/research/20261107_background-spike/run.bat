@echo off
cd /d C:\ArchipelagoLite\spike
"C:\ArchipelagoLite\new\ArchipelagoLite\python\python.exe" client.py %*
echo exit=%errorlevel%
