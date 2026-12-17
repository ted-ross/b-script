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

from enum import Enum
from dataclasses import dataclass
from pydantic import TypeAdapter


class BlockType(Enum):
    COMPONENT = 'component'
    CONNECTOR = 'connector'
    TOPLEVEL  = 'toplevel'


class PolarityType(Enum):
    NORTH = 'north'
    SOUTH = 'south'


class PhaseType(Enum):
    BUILD    = 'build'
    ALLOCATE = 'allocate'
    UPGRADE  = 'upgrade'
    DOCUMENT = 'document'


@dataclass
class Block:
    """This class represents a single BScript block"""
    type: BlockType
    spec: BlockSpec
    metadata: dict[str, str] | None = None


@dataclass
class BlockSpec:
    configSchema: dict | None = None
    interfaces: dict[str, BlockInterface] | None = None
    body: list[BodyItem] | None = None
    composite: dict[str, CompositeItem] | None = None
    extends: str | None = None


@dataclass
class BlockInterface:
    role : str
    polarity : PolarityType | None = None
    maxBindings : int | None = None
    configSchema : dict | None = None


@dataclass
class BodyItem:
    name : str
    phase : PhaseType
    affinity : list[str] | None = None
    condition: str | None = None
    description: str | None = None
    template: str | None = None
    document: str | None = None


@dataclass
class CompositeItem:
    block: str
    config: dict | None = None
    interfaceConfig: dict[str, dict] | None = None
    labels: dict[str, str] | None = None
    bindings: dict[str, Binding] | None = None


@dataclass
class Binding:
    block: str | None = None
    interface: str | None = None
    super: str | None = None


BlockAdaptor = TypeAdapter(Block)
