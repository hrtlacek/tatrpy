import logging
import os
import glob
import datetime
import argparse
import sys

# import tatrlib as tl
from tatrpy import tatrlib as tl
import subprocess
import time


def main():
    parser = argparse.ArgumentParser(
        prog="tatrpy", description="tasktracker in python", epilog="Based on tatr."
    )

    subparsers = parser.add_subparsers(dest="mode", required=True)

    parser_new = subparsers.add_parser("new")
    parser_new.add_argument(
        "-t", "--tag", action="append", help="Add a tag", dest="tags"
    )
    parser_new.add_argument("-p", "--prio", help="Set priority", dest="prio", type=int)
    parser_new.add_argument("-e", "--eff", help="Set effort", dest="effort", type=int)
    parser_new.add_argument("name")

    parser_ls = subparsers.add_parser("ls")
    parser_plt = subparsers.add_parser("plt")
    parser_init = subparsers.add_parser("init")
    parser_close = subparsers.add_parser("close")
    parser_search = subparsers.add_parser("search")

    parser_search.add_argument("term", help="search term to look for.")
    parser_close.add_argument("id", help="exact id of task to close.")

    parser_ls.add_argument(
        "-a",
        "--all",
        help="show all tasks, also closed ones.",
        dest="all",
        action="store_true",
    )

    args = parser.parse_args()

    mode = args.mode
    cwd = os.getcwd()

    isTatrDir, tasksdir = tl.checkIfTatrFolder(cwd)

    if isTatrDir:
        logging.debug("Is tatr dir.")
        tasksdir = os.path.join(cwd, tasksdir)

    if mode in ["ls", "plt", "search", "close"]:
        if not isTatrDir:
            logging.fatal("not a tatr directory.")
            sys.exit()
        TM = tl.TaskManager(tasksdir)

    if mode == "ls":
        TM.prettyPrint(filterClosed=not args.all)

    elif mode == "new":
        print(args.tags)
        T = tl.Task(tasksdir)
        T.newTask(args.name, args.prio, args.effort, args.tags)
        time.sleep(0.1)
        subprocess.run(["/usr/bin/nvim", T.mdPath])
        print(T)

    elif mode == "plt":
        TM.plotScatter()

    elif mode == "init":
        try:
            os.mkdir("TASKS")
            print("Initialized empty TASKS directory.")
        except FileExistsError:
            print("TASKS directory seems to exist already. Exiting.")

        sys.exit()

    elif mode == "close":
        taskId = args.id
        T = tl.Task(tasksdir, id=taskId)
        T.close()
    elif mode == "search":
        result = TM.search(args.term)
        print(result)


if __name__ == "__main__":
    main()
