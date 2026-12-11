/*
Copyright © 2026 Ted Ross

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

	http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
*/
package blockstore

import (
	"database/sql"
	"log"
	"os"
	"path/filepath"

	_ "modernc.org/sqlite"
)

var storePath string
var blocksPath string
var db *sql.DB

type BlockDescriptor struct {
	Id    string
	Name  string
	Tag   string
	Type  string
	Style string
}

func OpenDatabase() error {
	var err error
	db, err = sql.Open("sqlite", filepath.Join(storePath, "blocks.db"))
	if err != nil {
		return err
	}

	_, err = db.Exec(`CREATE TABLE IF NOT EXISTS blocks (
		id INTEGER PRIMARY KEY AUTOINCREMENT,
		name TEXT NOT NULL,
		tag TEXT NOT NULL,
		type TEXT,
		style TEXT
	);`)
	if err != nil {
		return err
	}

	return nil
}

func SetStorePath(prefix string) {
	storePath = filepath.Join(prefix, ".local", "share", "bscript")
	blocksPath = filepath.Join(storePath, "blocks")

	err := os.MkdirAll(blocksPath, 0700)
	if err != nil {
		log.Fatal(err)
	}
}

func Cleanup() {
	db.Close()
}

func GetDescriptors(filter string) ([]BlockDescriptor, error) {
	return nil, nil
}
