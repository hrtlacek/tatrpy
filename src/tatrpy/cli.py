import logging
import os
import glob
import datetime
import argparse
import sys
from pathlib import Path

from tatrpy import tatrlib as tl
import subprocess
import time


EDITOR_PATH = "/usr/bin/nvim"


def main():
    parser = argparse.ArgumentParser(
        prog="tatrpy", description="tasktracker in python", epilog="Based on tatr."
    )

    subparsers = parser.add_subparsers(
        dest="mode", required=True, help="Mode to choose from"
    )

    parser_new = subparsers.add_parser("new", help="Creates a new Task")
    parser_new.add_argument(
        "-t", "--tag", action="append", help="Add a tag", dest="tags"
    )
    parser_new.add_argument(
        "-p", "--prio", help="Set priority", dest="prio", type=int, default=99
    )
    parser_new.add_argument(
        "-e", "--eff", help="Set effort", dest="effort", type=int, default=99
    )
    parser_new.add_argument(
        "-d",
        "--desc",
        help="Directly provide description instead of opening editor.",
        dest="description",
        type=str,
    )

    parser_new.add_argument("name")

    parser_ls = subparsers.add_parser("ls", help="List Tasks")
    parser_plt = subparsers.add_parser(
        "plt", help="plot priority and effort for tasks in terminal"
    )
    parser_init = subparsers.add_parser("init", help="Initialize TASKS directory")

    parser_close = subparsers.add_parser(
        "close", help="Close a task by searchterm (can be id) or folder"
    )
    parser_search = subparsers.add_parser(
        "search", help="Search for a task by keyword."
    )

    parser_edit = subparsers.add_parser(
        "edit", help="Edit a task by searchterm (can be id) or folder"
    )

    parser_show = subparsers.add_parser(
        "show",
        help="Show a task's markdown rendered in terminal. Use keyword, id or folder to pick.",
    )

    parser_hist = subparsers.add_parser("hist", help="inspect recent changes")
    parser_mach = subparsers.add_parser(
        "mach", help="more machine friendly output listings"
    )
    parser_mach.add_argument(
        "-t",
        "--tags",
        action="store_true",
        dest="machTags",
        help="list available tags in machine readable form",
    )
    parser_mach.add_argument(
        "-i",
        "--ids",
        action="store_true",
        dest="machIds",
        help="list available task IDs in machine readable form",
    )
    parser_show.add_argument("term", help="search term to look for.")

    parser_search.add_argument("term", help="search term to look for.")
    parser_search.add_argument(
        "-o",
        "--open",
        help="show only open tasks",
        dest="searchOpen",
        action="store_true",
    )
    parser_search.add_argument(
        "-c",
        "--closed",
        help="show only closed tasks",
        dest="searchClosed",
        action="store_true",
    )

    parser_close.add_argument(
        "term", help="folder of task or search term of task to close."
    )
    parser_edit.add_argument(
        "term", help="folder of task or search term of task to edit."
    )

    parser_ls.add_argument(
        "-a",
        "--all",
        help="show all tasks, also closed ones.",
        dest="all",
        action="store_true",
    )

    parser_ls.add_argument(
        "-t",
        "--time",
        help="sort by time",
        action="store_true",
        dest="timeSort",
    )

    parser_ls.add_argument(
        "-n",
        "--num",
        help="limit the number of rows",
        type=int,
        dest="numRows",
    )

    parser_ls.add_argument("-f", "--filter", help="filter by tag", dest="filterTag")

    args = parser.parse_args()

    mode = args.mode
    cwd = os.getcwd()

    isTatrDir, tasksdir = tl.checkIfTatrFolder(cwd)

    if isTatrDir:
        logging.debug("Is tatr dir.")
        tasksdir = os.path.join(cwd, tasksdir)

    if mode in ["new", "ls", "plt", "search", "close", "show", "edit", "mach", "hist"]:
        if not isTatrDir:
            logging.fatal("not a tatr directory.")
            sys.exit()
        TM = tl.TaskManager(tasksdir)

    if mode == "ls":
        sortBy = None
        if args.timeSort:
            sortBy = "id"
        TM.prettyPrint(
            filterClosed=not args.all,
            N=args.numRows,
            sortBy=sortBy,
            filterTag=args.filterTag,
        )
        allTags = TM.getAllTags()
        print("Tags Present:", allTags)

    elif mode == "new":
        T = tl.Task(tasksdir)
        if args.description is None:
            T.newTask(args.name, args.prio, args.effort, args.tags)
            subprocess.run([EDITOR_PATH, T.mdPath])
            print(T)
        else:
            T.newTask(
                args.name, args.prio, args.effort, args.tags, desc=args.description
            )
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
        T, unique = TM.fuzzyGetTask(args.term)
        if unique:
            T.close()
        else:
            print("Not a unique search.")

    elif mode == "edit":
        T, unique = TM.fuzzyGetTask(args.term)
        subprocess.run([EDITOR_PATH, T.mdPath])

    elif mode == "search":
        result = TM.search(args.term, open=args.searchOpen, closed=args.searchClosed)
        TM.prettyPrint(df=result, filterClosed=False)
        # print(result)

    elif mode == "show":
        T, _ = TM.fuzzyGetTask(args.term)
        T.show()

    elif mode == "mach":
        if args.machTags:
            TM.printAllTags()
        elif args.machIds:
            TM.printAllTaskIDs()


if __name__ == "__main__":
    main()
