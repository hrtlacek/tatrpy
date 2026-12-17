import datetime
import os
import logging
from typing import override
import pandas as pd
import plotext as plt
import numpy as np
from pathlib import Path

from rich.console import Console
from rich.table import Table
from rich.text import Text
from rich.markdown import Markdown

# logging.basicConfig(level=logging.DEBUG)


def huuid():
    utcnow = datetime.datetime.now(datetime.UTC)
    id = (
        str(utcnow.year)
        + f"{utcnow.month:02d}"
        + f"{utcnow.day:02d}"
        + "-"
        + f"{utcnow.hour:02d}"
        + "_"
        + f"{utcnow.minute:02d}"
        + "_"
        + f"{utcnow.second:02d}"
    )
    return id


def checkIfTatrFolder(folder):
    """
    Checks if a folder contains a TASKS directory
    """
    ls = os.listdir(folder)
    tfolder = ""
    if "TASKS" in ls:
        return True, "TASKS"
    elif "tasks" in ls:
        return True, "tasks"
    else:
        return False, ""


def getLastDir(path):
    p = Path(path.rstrip("/"))

    if p.suffix:
        p = p.parent

    return p.name


def searchTask():
    return


def recentlyClosed():
    return


def recentTasks():
    return


def editTask():
    return


class TaskManager:
    def __init__(self, rootDir) -> None:
        self.rootDir = rootDir
        self.taskList = []
        self.df = pd.DataFrame(
            columns=["id", "name", "status", "prio", "effort", "tags", "description"],
        )
        self.collectTasks()

    def collectTasks(self):
        taskDirs = os.listdir(self.rootDir)
        for i, t in enumerate(taskDirs):
            T = Task(self.rootDir)
            success = T.parseTask(t)
            if success:
                self.taskList.append(T)
                self.df.loc[len(self.df)] = [
                    T.id,
                    T.name,
                    T.status,
                    T.prio,
                    T.effort,
                    T.tags,
                    T.description,
                ]
        return

    def printList(self):
        print(self.df.sort_values(["prio", "id"], ascending=[False, True]))
        return

    def printAllTags(self) -> None:
        tags = self.getAllTags()
        for t in tags:
            print(t)
        return

    def getAllTags(self) -> list:
        allTags = []

        for _, r in self.df.iterrows():
            tags = r.tags
            for t in tags:
                allTags.append(t)
        return list(set(allTags))

    def printAllTaskIDs(self) -> None:
        allIDs = list(self.df["id"])
        for id in allIDs:
            print(id)
        return

    def printAllTags(self) -> None:
        tags = self.getAllTags()
        for t in tags:
            print(t)
        return

    def search(self, term, open=None, closed=None):
        mask = (
            self.df.astype(str)
            .apply(lambda col: col.str.contains(term, case=False, na=False))
            .any(axis=1)
        )
        result = self.df[mask]
        if open:
            openMask = result.status == "OPEN"
            result = result[openMask]
        if closed:
            closedMask = result.status == "CLOSED"
            result = result[closedMask]

        #        self.prettyPrint(df=result, filterClosed=False)
        return result

    def fuzzyGetTask(self, term):
        isDir = os.path.isdir(term)
        if isDir:
            id = getLastDir(term)
            T = Task(self.rootDir, id)
            unique = True
            return T, unique
        else:
            result = self.search(term)
            if len(result) > 1:
                print("More than 1 search result!")
                print(result)
                unique = False
            else:
                unique = True
            id = result.iloc[0]["id"]
            T = Task(self.rootDir, id)
            return T, unique

    def prettyPrint(
        self, filterClosed=True, N=None, sortBy=None, filterTag=None, df=None
    ):
        console = Console()
        maxChars = 30
        if df is None:
            df = self.df

        table = Table(
            show_header=True,
            header_style="bold cyan",
            show_lines=True,
            border_style="dim",
            expand=False,
        )

        if sortBy is not None:
            sortedDf = df.sort_values([sortBy], ascending=[False])
        else:
            sortedDf = df.sort_values(["prio", "id"], ascending=[False, True])

        # if N is not None:
        #    sortedDf = sortedDf.iloc[0:N]

        for col in sortedDf.columns:
            table.add_column(str(col), overflow="ellipsis")

        numRows = 0
        for _, row in sortedDf.iterrows():
            cells = []

            for col, value in row.items():
                if col == "tags":
                    text = ", ".join(list(value))
                    tags = text
                else:
                    text = str(value)

                # Truncate long text
                if len(text) > maxChars:
                    text = text[: maxChars - 3] + "..."

                # Conditional coloring
                if col == "status":
                    if value == "CLOSED":
                        style = "green"
                    elif value == "OPEN":
                        style = "bold red"
                    else:
                        style = "yellow"
                    thisStatus = value
                if col == "prio":
                    if int(value) > 70:
                        style = "red"
                else:
                    style = "white"
                cells.append(Text(text, style=style))

            if (N is None) or numRows < N:
                if filterTag is None or filterTag in tags:
                    if filterClosed:
                        if thisStatus.strip().lower() == "open":
                            table.add_row(*cells)
                            numRows += 1
                    else:
                        table.add_row(*cells)
                        numRows += 1

        console.print(table)
        return

    def plotScatter(self):
        fig = plt.figure
        fig.theme("dark")
        fig.plot_size(80, 25)
        yArr = np.array(self.df.prio)
        xArr = np.array(self.df.effort)

        marker = plt.marker("hd", pixel="red")

        sig = fig.signal(xArr, yArr, marker=marker)

        fig.draw(sig)
        nRows = len(self.df)
        for i in range(nRows):
            thisText = plt.colorize(str(self.df.loc[i]["name"]), "red")
            textsignal = fig.text(
                float(xArr[i]), float(yArr[i]) - 1, thisText, alignment="left"
            )
            fig.draw(textsignal)
        fig.label("effort", axis="x")
        fig.label("priority", axis="y")

        fig.ruler("x").lim(0, 110)
        fig.ruler("y").lim(0, 110)
        fig.show()

        return


class Task:
    def __init__(self, rootDir, id=None):
        """
        The root dir is the 'TASKS' directory.
        """
        self.rootDir = os.path.abspath(rootDir)
        self.id = id
        self.status = "OPEN"
        self.direxists = False
        self.rootOK = os.path.exists(self.rootDir) and os.path.isdir(self.rootDir)

        if id is not None:
            self.dirPath = os.path.join(self.rootDir, self.id)
            self.direxists = os.path.exists(self.dirPath)
            logging.debug("Path exists: " + str(self.direxists))
            self.parseTask(id)
            # if not self.direxists:
            #    self.createDir()
        return

    def stringRep(self) -> str:
        s = f"{self.name},[{self.status}] \t ID: {self.id}, \t P: {self.prio}"
        return s

    @override
    def __str__(self) -> str:
        return self.stringRep()

    @override
    def __repr__(self) -> str:
        return self.stringRep()

    def updatePath(self):
        self.dirPath = os.path.join(self.rootDir, self.id)
        self.direxists = os.path.exists(self.dirPath)
        return

    def createDir(self):
        os.mkdir(self.dirPath)
        self.direxists = True
        return

    def newTask(self, name, prio, effort, tags, desc=None):
        self.name = name
        self.prio = prio
        self.effort = effort
        self.tags = tags
        self.status = "OPEN"
        self.description = desc

        self.createTemplate()
        self.id = huuid()
        self.updatePath()
        self.createDir()
        self.makeMarkdown()

    def show(self):
        console = Console()
        with open(self.mdPath) as f:
            renderable_markup = Markdown(f.read())
            console.print(renderable_markup)
        return

    def close(self):

        file_path = Path(self.mdPath)

        old_line = "- STATUS:\t OPEN"
        new_line = "- STATUS:\t CLOSED"

        content = file_path.read_text(encoding="utf-8")

        # Ensure the line exists exactly once
        if content.count(old_line) != 1:
            raise ValueError("Expected exactly one occurrence of the old line.")

        # Replace only the specified text
        updated_content = content.replace(old_line, new_line, 1)

        # Write the updated content
        file_path.write_text(updated_content, encoding="utf-8")
        self.status = "CLOSED"
        return

    def createTemplate(self):
        tagsLine = " ".join(self.tags)
        self.template = f"""# {self.name}

- STATUS:\t OPEN
- PRIORITY:\t{self.prio} 
- TAGS:\t{tagsLine}
- EFFORT:\t{self.effort}

"""
        if self.description is not None:
            self.template = self.template + str(self.description)
        return

    def makeMarkdown(self):
        self.mdPath = os.path.join(self.dirPath, "TASK.md")
        with open(self.mdPath, "w") as f:
            f.write(self.template)
        return

    def parseTask(self, id):
        taskDir = os.path.join(self.rootDir, id)
        if os.path.exists(taskDir) and os.path.isdir(taskDir):
            self.dirPath = taskDir
            self.direxists = True
            self.id = id
            self.mdPath = os.path.join(self.dirPath, "TASK.md")

            if os.path.exists(self.mdPath):
                logging.debug("Markdown found.")
                self.parseMarkdown(self.mdPath)

            else:
                logging.fatal(f"No markdown file found at {self.mdPath}")
                return False

            return True
        else:
            logging.fatal(f"Task Dir does not exist or is not a directory: {taskDir}.")
            return False

    def parseMarkdown(self, mdPath):
        with open(mdPath) as f:
            lines = f.readlines()

        try:
            self.status = lines[2].split()[-1].strip()
        except:
            self.status = "OPEN"
            logging.fatal("Error parsing status")

        try:
            self.prio = int(lines[3].split()[-1])
            logging.debug(f"Parsed Prio: {self.prio}")
        except:
            logging.fatal(f"Error parsing priority: {lines}")
            self.prio = 99

        try:
            self.effort = int(lines[5].split()[-1])
            logging.debug(f"Parsed Effort: {self.effort}")
        except:
            logging.debug(f"Error parsing effort: {lines}")
            self.effort = 99

        try:
            self.tags = []

            tagLine = lines[4]

            if "," in tagLine:  # support for original tatr
                self.tags = tagLine.split()[2].split(",")
            else:  # support for current space divided tags.
                self.tags = tagLine.split()[2:]

            self.tags = [x.lower() for x in self.tags]
            logging.debug(f"Parsed Tags: {self.tags}")
        except:
            logging.fatal(f"Error parsing tags: {lines}")
            self.tags = []

        try:
            self.name = str(lines[0]).rstrip().strip().strip("# ")
        except:
            logging.fatal(f"Error parsing Name: {lines[0]}")
            self.name = None
        try:
            self.description = "\r".join(lines[6:]).rstrip().strip()
        except:
            logging.fatal("Error Parsing Description.")
            self.description = None
        return


if __name__ == "__main__":
    # T = Task(".", id="jp")
    # T = Task("./TASKS")
    # T.newTask("new task", 60, 30, ["bug", "feature"])
    # T.parseTask("20261213-16_8_47")
    tm = TaskManager("../../TASKS")
