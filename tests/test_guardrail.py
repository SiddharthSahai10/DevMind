import pytest
from app.guardrail import check_code

BAD = [
    "import subprocess\nsubprocess.run(['ls'])",
    "from subprocess import Popen",
    "import socket",
    "import requests\nrequests.get('http://x')",
    "from urllib.request import urlopen",
    "import os\nos.system('rm -rf /')",
    "import shutil\nshutil.rmtree('/')",
    "eval('1+1')",
    "exec('print(1)')",
    "__import__('subprocess')",
    "open('f.txt', 'w').write('x')",
    "from pathlib import Path\nPath('f').write_text('x')",
    "().__class__.__base__.__subclasses__()",
    "def broken(:",
    "import os\nos.remove('f')",
    "import os as o\no.unlink('f')",
    "from os import remove\nremove('f')",
    "from os import system\nsystem('sh')",
    "from os import *\nsystem('sh')",
    "import os\nos.execv('/bin/sh', ['sh'])",
    "import os\nos.spawnl(os.P_WAIT, '/bin/sh', 'sh')",
    "import os\nos.kill(1, 9)",
    "import nt\nnt.system('x')",
    "import asyncio\nasyncio.create_subprocess_shell('ls')",
    "from asyncio import create_subprocess_exec",
    "import asyncio\nasyncio.open_connection('example.com', 80)",
]

GOOD = [
    "import json\nassert json.loads('{\"a\": 1}')['a'] == 1\nprint(open('x').read)",
    "xs = [1, 2, 3]\nxs.remove(2)\nassert xs == [1, 3]",
    "s = {1, 2}\ns.remove(1)\nassert s == {2}",
    "import asyncio",
    "import asyncio\n\nasync def fetch(x):\n    await asyncio.sleep(0)\n    return x * 2\n\n"
    "assert asyncio.run(fetch(2)) == 4\nassert asyncio.run(asyncio.wait_for(fetch(3), 1)) == 6",
    "import os\nassert os.path.join('a', 'b')",
]


@pytest.mark.parametrize("code", BAD)
def test_known_bad_code_is_blocked(code):
    assert check_code(code)


@pytest.mark.parametrize("code", GOOD)
def test_ordinary_code_passes(code):
    assert check_code(code) == []
