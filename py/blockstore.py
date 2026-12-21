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

import os
import oras.client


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

    def maybeCreateTable(self, cursor):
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

