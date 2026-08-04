@echo off
REM run_xrta.bat
REM Launcher for XRTA rotation stage Python script.
REM Called by OPUS macro via ExternalProgram:
REM   XPR='C:\Users\Public\Documents\Bruker\OPUS_8.7.10\Macro\XRTA_Control\run_xrta.bat'
REM
REM This .bat file handles quoting of "C:\Program Files\Python311\python.exe"
REM which cannot be passed directly in OPUS ExternalProgram XPR= because
REM OPUS does not quote paths with spaces when calling CreateProcess.
REM
REM All output (stdout + stderr) is appended to python_output.txt for
REM the OPUS macro to read as diagnostics.

SET SCRIPT_DIR=%~dp0
SET PYTHON="C:\Program Files\Python311\python.exe"
SET SCRIPT=%SCRIPT_DIR%xrta_run.py
SET LOG=%SCRIPT_DIR%python_output.txt

REM Write bat header to log, then close the file handle before launching Python.
REM Python's xrta_run.py opens the same log file - if bat holds it open,
REM Python gets PermissionError on Windows.
(
  echo run_xrta.bat started
  echo SCRIPT_DIR=%SCRIPT_DIR%
  echo PYTHON=%PYTHON%
  echo SCRIPT=%SCRIPT%
) > "%LOG%"

REM File handle is now closed. Python can open it freely.
%PYTHON% "%SCRIPT%"
SET RC=%ERRORLEVEL%

REM Append exit code after Python has closed its handle
echo run_xrta.bat finished, exit code=%RC% >> "%LOG%"
