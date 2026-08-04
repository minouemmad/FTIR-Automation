"""
xrta_run.py  -  XRTA stage wrapper
Called by run_xrta.bat which is called by OPUS ExternalProgram.

All paths are derived from this script's own location (SCRIPT_DIR),
so they automatically match wherever the script lives.
"""

import sys
import os
import traceback

# All paths relative to this script's directory - matches move_stage.py SCRIPT_DIR
SCRIPT_DIR  = os.path.dirname(os.path.abspath(__file__))
OUTPUT_LOG  = os.path.join(SCRIPT_DIR, "python_output.txt")
CMD_FILE    = os.path.join(SCRIPT_DIR, "angle_cmd.txt")
DONE_FILE   = os.path.join(SCRIPT_DIR, "angle_done.txt")


def main():
    # Append to log (bat file already wrote header lines to it)
    log = open(OUTPUT_LOG, "a", buffering=1)
    sys.stdout = log
    sys.stderr = log

    try:
        print(f"xrta_run.py started")
        print(f"SCRIPT_DIR : {SCRIPT_DIR}")
        print(f"CMD_FILE   : {CMD_FILE}")
        print(f"DONE_FILE  : {DONE_FILE}")

        if not os.path.exists(CMD_FILE):
            print(f"ERROR: angle_cmd.txt not found at {CMD_FILE}")
            write_done_file(999.0)
            return

        with open(CMD_FILE, "r") as f:
            raw = f.read().strip()
        print(f"angle_cmd.txt content: [{raw}]")

        # Run move_stage via runpy so __file__ and __name__ are set correctly
        import runpy
        print(f"Running move_stage.py via runpy from {SCRIPT_DIR}")
        runpy.run_path(
            os.path.join(SCRIPT_DIR, "move_stage.py"),
            run_name="__main__"
        )
        print("move_stage.py finished")

        if os.path.exists(DONE_FILE):
            with open(DONE_FILE, "r") as f:
                content = f.read().strip()
            print(f"angle_done.txt content: [{content}]")
        else:
            print("WARNING: move_stage.py did not write angle_done.txt - writing error sentinel")
            write_done_file(999.0)

    except Exception as e:
        print(f"EXCEPTION: {e}")
        traceback.print_exc()
        write_done_file(999.0)
    finally:
        print("xrta_run.py done")
        log.flush()
        log.close()
        sys.stdout = sys.__stdout__
        sys.stderr = sys.__stderr__


def write_done_file(val: float):
    try:
        with open(DONE_FILE, "w") as f:
            f.write(f"{val:.4f}\n")
    except Exception as e:
        pass  # Nothing we can do if this fails


if __name__ == "__main__":
    main()
