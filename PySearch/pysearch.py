#! /usr/bin/env python

import argparse
import asyncio
import logging
import os
import sys
import typing
from pathlib import Path

import aiofiles

search_extensions = [".py", ".txt", ".md", ".json", ".yaml", ".yml", ".ini", ".cfg", ".conf", ".env", ".html"]

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

import shlex


def handle_iter(i: typing.Any) -> str:
    if isinstance(i, (list, tuple)):
        return " ".join(map(handle_iter, i))
    if isinstance(i, dict):
        return handle_iter([f"{k}={v}" for k, v in i.items()])
    return str(i)

def CAMO(x:str):
    return f'\x1b[32m\x1b[1m{x}\x1b[102m\x1b[0m'


def parse_command(line: str):
    lexer = shlex.shlex(line, posix=True)
    lexer.whitespace_split = True
    lexer.commenters = '#'
    output = list(lexer)
    in_brackets = False
    for idx, char in enumerate(lexer):
        print(f"Processing character: {char}")
        if char == '{':
            in_brackets = True
            output[idx] = CAMO(char)
            continue
        if char == '}':
            in_brackets = False
            output[idx] = CAMO(char)
            continue
        if in_brackets and char.isalpha():
            newchar = output.pop(idx)
            output[idx] = CAMO(newchar)
    return " ".join(output)



def hunter(*msg):
    if len(msg) == 0:
        return "\n"
    msg = parse_command(handle_iter(msg))

    print(msg)
    return msg


logger = logging.getLogger("asyncio")
logger.setLevel(logging.INFO)

async def _search(search_term, search_path, verbose,search_extensions,system_files):
    counter = 0
    search_results = []
    search_path = Path(search_path).absolute()
    if not search_path.exists():
        raise FileNotFoundError(f"Search path {search_path} does not exist.")
    for root, dirs, files in await asyncio.to_thread(search_path.walk, top_down=True):
        for name in files:
            file_path = Path(root) / name
            if not system_files and (file_path.name.startswith(".") or any(i.startswith(".") for i in file_path.parts)):
                continue
            if not any(file_path.suffix == ext for ext in search_extensions):
                continue
            if not file_path.is_file():
                continue
            if verbose:
                hunter(f"Searching in {file_path}")
            try:
                async with aiofiles.open(file_path) as f:
                    search_lines = await f.readlines()
            except UnicodeDecodeError as e:
                if verbose:
                    logger.error(e)
                continue
            except IsADirectoryError as e:
                if verbose:
                    logger.error(e)
                continue
            except Exception as e:
                if verbose:
                    logger.error(e)
                continue
            for line in search_lines:
                if search_term in line:
                    if verbose:
                        hunter(f"{file_path=!s}")
                    counter += 1
                    search_results.append(file_path)
                    break
    if verbose:
        hunter(f"Found {CAMO(str(counter))}  {CAMO(search_term)} in {CAMO(str(len(search_results)))} files.")

    return search_results


async def _recursive_search(search_term, recursive_path, verbose,search_extensions,system_files):
    search_results = []
    counter = 0
    recursive_path = Path(recursive_path).absolute()
    for file_path in await asyncio.to_thread(
        recursive_path.glob,  "**/*"):
        if not file_path.is_file():
            continue
        if not system_files and (file_path.name.startswith(".") or any(i.startswith(".") for i in file_path.parts)):
            continue
        if not any(file_path.suffix == ext for ext in search_extensions):
                continue
        try:
            async with aiofiles.open(file_path) as f:
                search_lines = await f.readlines()
        except UnicodeDecodeError as e:
            if verbose:
                logger.error(e)
            continue
        except IsADirectoryError as e:
            if verbose:
                logger.error(e)
            continue
        except Exception as e:
            if verbose:
                logger.error(e)
            continue
        for line in search_lines:
            if search_term in line:
                if verbose:
                    hunter(f"{file_path=!s}")
                search_results.append(file_path)
                counter += 1
                break
    if verbose:
        hunter(
            f"Found {CAMO(str(counter))}  {CAMO(search_term)} in {CAMO(str(len(search_results)))} files."
        )
    return search_results


def display_results(search_results, verbose):
    results = {}
    file_number = None
    results = dict(enumerate(search_results, 1))
    for k, v in results.items():
        hunter(k,". ", v)
    if verbose:
        hunter(f"Total files found: {len(results)!s}")
    if len(results) == 0:
        hunter("No files found.")
        sys.exit(0)
    while True:
        hunter("Enter file number:\nPress q to quit\n")
        file_number = input()
        if file_number == "q":
            sys.exit("Exiting the program.")
        if (
            file_number == ""
            or file_number.isalpha()
            or int(file_number) > len(results)
        ):
            hunter("Enter the number of the file you want to open:")
            file_number = input()
        hunter(results[int(file_number)] if file_number.isdigit() and int(file_number) in results else "Invalid file number.")
        return os.system(CAMO(shlex.quote(f"open {results[int(file_number)]}")))


async def search(
    search_term: str,
    search_path: str | Path = None,
    search_extensions: list = None,
    *,
    recursive: bool = False,
    verbose: bool = False,
    system_files: bool = False,
):
    search_path = Path(search_path).absolute() if search_path else Path.cwd()
    if any(f.startswith(".") for f in search_path.parts):
        system_files = True
    if not recursive:
        if verbose:
            hunter(f"Searching for {search_term} in path: {search_path}")
        search_results = await _search(search_term, search_path, verbose,search_extensions,system_files)
    else:
        if verbose:
            hunter(f"Recursively searching for {search_term} in path: {search_path}")
        search_results = await _recursive_search(search_term, search_path, verbose, search_extensions,system_files)
    return display_results(search_results, verbose)

"""
hunt <search_term> \n\n**recursive search:\npython search.py <search_term> -r \n\n**search different directory:\npython search.py -d <search_term> <directory>\n\n**recursive search in different directory:\npython hunt.py -rd <search_term> <directory>\n\n
"""


def parse_arguments():
    parser = argparse.ArgumentParser(
        prog="searchfor",
        usage="%(prog)s  <search_term> |  <search_term> [options: -r | -d | -rd] <directory> \n\n**recursive search:\n%(prog)s <search_term> -r \n\n**search different directory:\n%(prog)s <search_term> -d <directory>\n\n**recursive search in different directory:\n%(prog)s <search_term> -rd <directory> \n\n**search with different file extensions:\n%(prog)s <search_term> -e <extensions>\n\n",
        description="Search for a term in Python & other files.",
        # add_help=True,
        allow_abbrev=True,
    )
    parser.add_argument(
        "search_term",
        type=str,
        help="Term to search for.",
        metavar="<search_term>",
    )
    parser.add_argument(
        "-d",
        "--directory",
        type=str,
        default=Path.cwd(),
        help="Directory to search in. Defaults to the current directory.",
        dest="directory",
        metavar="</DIRECTORY/>",
    )
    parser.add_argument(
        "-e",
        "--extensions",
        type=str,
        default=",".join(search_extensions),
        help="comma separated list of file extensions to search within.",
        dest="extensions",
        metavar="</extensions/>",
    )
    parser.add_argument(
        "-r",
        "--recursive",
        action="store_true",
        default=False,
        help="Search recursively in all subdirectories.",
        dest="recursive",
    )
    parser.add_argument(
        "-a",
        "--all",
        action="store_true",
        default=False,
        help="Search system files / dotfiles and directories as well.",
        dest="system_files",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        default=False,
        help="Prints the files being searched.",
        dest="verbose",
    )
    parser.add_argument(
        "-rd",
        "-dr",
        type=str,
        default=".",
        dest="directory",
        metavar="</DIRECTORY/>",
        help="Search recursively in all subdirectories.",
    )
    return parser.parse_args()

async def main():
    args = parse_arguments()

    if "-rd" in sys.argv or "-dr" in sys.argv:
        args.recursive = True
    if not args.extensions:
        args.extensions = ",".join(search_extensions)
    args.extensions = [ext.strip() for ext in args.extensions.split(",")]
    if args.verbose:
        hunter(f"Using extensions: {search_extensions}")
        hunter(f"Recursive search: {args.recursive}")
        hunter("System files included:", args.system_files)
    hunter(f"Searching for {args.search_term} in path: {args.directory}")
    search_results = await search(
        search_term=args.search_term, search_path=args.directory, recursive=args.recursive, verbose=args.verbose, search_extensions=args.extensions,system_files=args.system_files
    )
    hunter(search_results)

if __name__ == "__main__":
    #try:
    #    asyncio.run(main())
    #except KeyboardInterrupt:
    #    sys.exit("Exiting the program.")
    #except FileNotFoundError as e:
    #    sys.exit(f"Error: {e}")

    pass
