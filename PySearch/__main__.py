
from __future__ import annotations
import os,sys,ujson as json
from pathlib import Path
from typing import TYPE_CHECKING
sys.path.append(str(Path(__file__).absolute().parent))
if TYPE_CHECKING:
    import typing

import asyncio

from pysearch import main


if __name__ == "__main__":
    asyncio.run(main())
