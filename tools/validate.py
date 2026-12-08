#!/usr/bin/env python3

import json
import yaml
from yaml.composer import ComposerError
from jsonschema import validate, ValidationError
import sys


def main():
    # 1. Load the JSON Schema
    if len(sys.argv) == 3:
        target_arg = 2
        with open(sys.argv[1], "r") as schema_file:
            if sys.argv[1].lower().endswith(".yaml"):
                schema = yaml.safe_load(schema_file)
            else:
                schema = json.load(schema_file)
    else:
        target_arg = 1
        schema = meta_schema()

    # 2. Load and parse the YAML file
    with open(sys.argv[target_arg], "r") as yaml_file:
        try:
            yaml_data = yaml.safe_load(yaml_file)
        except ComposerError as e:
            print(f"Error: {e}")
            sys.exit(1)

    # 3. Validate
    try:
        validate(instance=yaml_data, schema=schema)
        print("Valid")
    except ValidationError as e:
        print(f"Validation failed: {e.message}")
        sys.exit(2)


def meta_schema():
    return {"$ref": "https://json-schema.org/draft/2020-12/schema"}


main()
