#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#

from typing import Any
import os
import io
import oras.client
import sqlite3
import hashlib
import yaml
import json
from jsonschema import validate, ValidationError
from yaml.composer import ComposerError
from model import SemanticCheck, ModelError


class BlockConflict(Exception):
    pass


class BlockNotFound(Exception):
    pass


class BlockDescriptor:
    def __init__(self, block: sqlite3.Row | dict[str, Any] | str):
        doc = {}
        if isinstance(block, str):
            doc: dict = yaml.safe_load(block)
        elif isinstance(block, dict):
            doc: dict = block

        if isinstance(block, sqlite3.Row):
            """ This is an object returned by the a database query """
            self.id    = block['id']
            self.name  = block['name']
            self.tag   = block['tag']
            self.type  = block['type']
            self.style = block['style']
        else:
            """ This is the object of a block """
            hash = hashlib.sha256()
            hash.update(yaml.dump(doc).encode(encoding="utf-8", errors="strict"))
            self.id    = hash.digest().hex()[0:12]
            self.name  = doc['metadata']['name']
            self.type  = doc['type']
            self.style = 'composite' if 'composite' in doc['spec'] else 'simple'


class Store:
    def __init__(self, home: str):
        self.home = home
        self.storePath = os.path.join(home, ".local", "share", "bscript")
        self.blockPath = os.path.join(self.storePath, "blocks")
        self.imagePath = os.path.join(self.storePath, "images")
        self.dbfile    = os.path.join(self.storePath, 'blocks.db')
        os.makedirs(self.blockPath, 0o700, exist_ok=True)
        os.makedirs(self.imagePath, 0o700, exist_ok=True)
        self.orasClient = oras.client.OrasClient()

    def maybeCreateTable(self, cursor) -> None:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS blocks (
                key INTEGER PRIMARY KEY AUTOINCREMENT,
                id TEXT NOT NULL,
                name TEXT,
                tag TEXT,
                type TEXT,
                style TEXT
            )
        """)

    def repoLogin(self, prefix: str) -> None:
        try:
            path = os.path.join(os.getenv('XDG_RUNTIME_DIR', './'), 'containers', 'auth.json')
            with open(path, 'r') as f:
                doc = json.load(f)
                auths = doc['auths']
                a = auths[prefix]
                pair = a['auth'].decode('base64')
                elements = pair.split(':')
                self.orasClient.login(password=elements[1], username=elements[0])
        except Exception:
            pass

    def getFirstBlockById(self, id: str) -> tuple[BlockDescriptor, str]:
        dbfile = os.path.join(self.storePath, 'blocks.db')
        with sqlite3.connect(dbfile) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            self.maybeCreateTable(cursor)
            cursor.execute("SELECT id, name, tag, type, style FROM blocks where id = ?", (id,))
            rows = cursor.fetchall()
            if len(rows) == 0:
                raise BlockNotFound(f"No block found with ID {id}")
            else:
                desc = BlockDescriptor(rows[0])
                with open(os.path.join(self.blockPath, "%s.yaml" % desc.id), "r") as infile:
                    return (desc, infile.read())

    def getBlocks(self) -> list[BlockDescriptor]:
        dbfile = os.path.join(self.storePath, 'blocks.db')
        with sqlite3.connect(dbfile) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            self.maybeCreateTable(cursor)
            cursor.execute("SELECT id, name, tag, type, style FROM blocks")
            rows = cursor.fetchall()
            blocks = []
            for row in rows:
                blocks.append(BlockDescriptor(row))
            return blocks

    def getBlockByTag(self, nametag: str, returnObject: bool = False) -> tuple[BlockDescriptor, str]:
        elements = nametag.split(':')
        if len(elements) != 2:
            raise BlockNotFound(f"Name and tag must be in the form of NAME:TAG ({nametag})")
        name = elements[0]
        tag  = elements[1]
        dbfile = os.path.join(self.storePath, 'blocks.db')
        with sqlite3.connect(dbfile) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            self.maybeCreateTable(cursor)
            cursor.execute("SELECT id, name, tag, type, style FROM blocks where name = ? and tag = ?", (name, tag))
            rows = cursor.fetchall()
            if len(rows) == 0:
                raise BlockNotFound(f"No block found with NAME:TAG {name}:{tag}")
            else:
                desc = BlockDescriptor(rows[0])
                with open(os.path.join(self.blockPath, "%s.yaml" % desc.id), "r") as infile:
                    text = infile.read()
                    if returnObject:
                        return (desc, yaml.safe_load(text))
                    else:
                        return (desc, text)

    def addNewTag(self, blockId: str, nametag: str):
        elements = nametag.split(':')
        if len(elements) != 2:
            raise Exception(f"New tag must be in the form of NAME:TAG ({nametag})")
        name = elements[0]
        tag  = elements[1]
        desc, text = self.getFirstBlockById(blockId)
        dbfile  = os.path.join(self.storePath, 'blocks.db')
        with sqlite3.connect(dbfile) as conn:
            cursor = conn.cursor()
            self.maybeCreateTable(cursor)
            cursor.execute("SELECT id FROM blocks WHERE name = ? AND tag = ?", (name, tag))
            rows = cursor.fetchall()
            if len(rows) > 0:
                raise Exception(f"NAME:TAG already exists: {name}:{tag}")
            cursor.execute("INSERT INTO blocks (id, name, tag, type, style) VALUES (?, ?, ?, ?, ?)",
                        (blockId, name, tag, desc.type, desc.style))

    def importValidatedBlock(self, originalText: str, tag: str, force: bool):
        dbfile = os.path.join(self.storePath, 'blocks.db')
        desc = BlockDescriptor(originalText)

        with sqlite3.connect(dbfile) as conn:
            cursor = conn.cursor()
            self.maybeCreateTable(cursor)
            if not force:
                cursor.execute("SELECT id, name, tag FROM blocks")
                rows = cursor.fetchall()
                for row in rows:
                    if row[0] == desc.id or (row[1] == desc.name and row[2] == tag):
                        raise BlockConflict(f'{desc.name}:{tag} ({desc.id}) conflicts with existing block {row[1]}:{row[2]}')
            with open(os.path.join(self.blockPath, "%s.yaml" % desc.id), "w") as outfile:
                outfile.write(originalText)
            cursor.execute("DELETE FROM blocks WHERE name = ? AND tag = ?", (desc.name, tag))
            cursor.execute("INSERT INTO blocks (id, name, tag, type, style) VALUES (?,?,?,?,?)",
                        (desc.id, desc.name, tag, desc.type, desc.style))

    def pushToRepo(self, nametag):
        desc, text = self.getBlockByTag(nametag)
        segments = desc.name.split('/')
        self.repoLogin(segments[0])
        tempfile = '.tmp-%s' % desc.id
        with open(tempfile, 'w') as f:
            f.write(text)
        self.orasClient.push(files=[tempfile], target='%s:%s' % (desc.name, desc.tag))
        os.remove(tempfile)

    def pullFromRepo(self, nametag):
        segments = nametag.split('/')
        colonsplit = nametag.split(':')
        tag = colonsplit[1] if len(colonsplit) > 1 else 'latest'
        self.repoLogin(segments[0])
        res = self.orasClient.pull(target=nametag)
        with open(res[0], 'r') as f:
            text = f.read()
        ValidateBlock(text)
        self.importValidatedBlock(text, tag, force=False)


def ValidateBlock(block: io.TextIOWrapper | str):
    dir = os.path.dirname(os.path.realpath(__file__))
    schemafile = os.path.join(dir, 'block-schema.yaml')
    with open(schemafile, "r") as sfile:
        schema = yaml.safe_load(sfile)

    try:
        doc = yaml.safe_load(block)
        validate(instance=doc, schema=schema)
        SemanticCheck(doc)
    except ComposerError as e:
        raise Exception(f"Yaml error: {e}")
    except ValidationError as e:
        raise Exception(f"Validation error: {e.message}")
    except ModelError as e:
        raise Exception(f"Semantic error: {e}")
    except Exception as e:
        raise Exception(e)

