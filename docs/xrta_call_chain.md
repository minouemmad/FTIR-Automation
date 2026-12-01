# XRTA call chain (how OPUS talks to Python)

A513List.mtx (the parent macro that runs your full measurement sequence) calls XRTA_Rotation.mtx and passes it a target angle.

XRTA_Rotation.mtx (the OPUS macro): 
writes the target angle to angle_cmd.txt, 
launches run_xrta.bat via ExternalProgram, then waits. It can't run Python directly, so it uses this file to communicate.

run_xrta.bat: python.exe lives in C:\Program Files\ which has a space in the path, and OPUS can't handle that space when launching executables. The bat file has no spaces in its own path, so OPUS can launch it cleanly. 
The bat then quotes the python path correctly and hands off to xrta_run.py.

xrta_run.py is a thin Python wrapper that sets up logging and then calls move_stage.py via runpy. It exists because we need stdout/stderr captured to a log file before the stage code runs, and to catch any crashes.

move_stage.py is the actual hardware control script. It reads angle_cmd.txt, talks to the Xeryon controller over COM10, moves the stage, and writes the final angular error to angle_done.txt.

Back up the chain, XRTA_Rotation.mtx sees angle_done.txt appear, reads the error value, and reports success or failure back to A513List.mtx which then continues the measurement sequence.
