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
from dataclasses import dataclass, field
from pydantic import TypeAdapter
import time

#============================================================================================================
# Library Block Datatypes
#============================================================================================================
class BlockType(Enum):
    COMPONENT = 'component'
    CONNECTOR = 'connector'
    TOPLEVEL  = 'toplevel'
    GENERAL   = 'general'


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
    metadata: dict


@dataclass
class BlockSpec:
    configSchema: dict | None = None
    interfaces: dict[str, BlockInterface] = field(default_factory=dict)
    body: list[BodyItem] | None = None
    composite: dict[str, CompositeSubBlock] | None = None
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
class CompositeSubBlock:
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


class ModelError(Exception):
    pass

BlockAdaptor = TypeAdapter(Block)


#============================================================================================================
# Image Block Datatypes
#============================================================================================================
@dataclass
class Image:
    rootBlock: Block
    imageBlocks: list[ImageBlock]
    config: dict


@dataclass
class ImageBlock:
    name: str
    libraryBlock: Block
    config: dict
    labels: dict[str, str]
    interfaces: dict[str, BoundInterface]


@dataclass
class BoundInterface:
    parentBlock: ImageBlock
    interfaceName: str
    config: dict
    boundPeers: list[BoundInterface]


ImageAdaptor = TypeAdapter(Image)


@dataclass
class BuildLog:
    startTime: float
    duration: float
    lines: list[str]

    def __init__(self):
        self.startTime = time.time()
        timetuple = time.localtime(self.startTime)
        self.lines.append(f"Log started at: {time.asctime(timetuple)} ({time.tzname[timetuple.tm_isdst]})")

    def end(self):
        self.duration = time.time() - self.startTime


#============================================================================================================
# Private Functions
#============================================================================================================
def _checkPolarities(block: Block):
    """
    Validate and set interface polarities based on block type.

    For component blocks, all polarities must be NORTH.
    For connector blocks, all polarities must be SOUTH.
    For toplevel blocks, there must be no interfaces.
    For general blocks, all polarities must be explicit.
    """
    for name, iface in block.spec.interfaces.items():
        match block.type:
            case BlockType.COMPONENT:
                if iface.polarity == PolarityType.SOUTH:
                    raise ModelError(f"Interface '{name}' in COMPONENT block '{block.metadata['name']}' has SOUTH polarity")
                iface.polarity = PolarityType.NORTH
            case BlockType.CONNECTOR:
                if iface.polarity == PolarityType.NORTH:
                    raise ModelError(f"Interface '{name}' in CONNECTOR block '{block.metadata['name']}' has NORTH polarity")
                iface.polarity = PolarityType.SOUTH
            case BlockType.GENERAL:
                if iface.polarity == None:
                    raise ModelError(f"Interface '{name}' in GENERAL block '{block.metadata['name']}' has unspecified polarity")
            case BlockType.TOPLEVEL:
                raise ModelError(f"TOPLEVEL block '{block.metadata['name']}' has more than zero interfaces")


def _checkAffinities(block: Block):
    """
    For simple blocks, look for affinity directives in body items.  Affinities must reference interfaces on the block.
    """
    if block.spec.body:
        iface_list = block.spec.interfaces.keys()
        for item in block.spec.body:
            for aff in item.affinity or []:
                if aff not in iface_list:
                    raise ModelError(f"Body item '{item.name}' in block '{block.metadata['name']}' has affinity '{aff}' that is not an interface on the block")


def _checkBindings(block: Block):
    """
    For composite blocks, check what we can in the bindings given that we are only looking at a single block.
    - 'super' bindings must match an interface on the block.
    - Interface bindings must reference blocks in the composite.
      Note that we cannot, at this time, validate the interface names for the contained blocks.
    """
    if block.spec.composite:
        subBlocks = block.spec.composite.keys()
        interfaces = block.spec.interfaces.keys()
        for subBlock, comp in block.spec.composite.items():
            if comp.bindings:
                for bref, binding in comp.bindings.items():
                    if binding.super and binding.super not in interfaces:
                        raise ModelError(f"Binding '{bref}' in sub-block '{subBlock}' in block '{block.metadata['name']}' references non-existing super iterface '{binding.super}'")
                    if binding.block and binding.block not in subBlocks:
                        raise ModelError(f"Binding '{bref}' in sub-block '{subBlock}' in block '{block.metadata['name']}' references non-existing block '{binding.block}'")


def _semanticCheck(block):
    """
    Perform semantic checks and transformations on a block.
    """
    _checkPolarities(block)
    _checkAffinities(block)
    _checkBindings(block)



#============================================================================================================
# Public Functions
#============================================================================================================
def SemanticCheck(doc: dict):
    """
    Do semantic checks on a block beyond simple schema validation
    Precondition: The supplied document has been validated against the block schema
    """
    block = BlockAdaptor.validate_python(doc)
    _semanticCheck(block)


def BuildImage(rootBlockName: str) -> tuple[Image | None, BuildLog]:
    """
    Flatten and build an application image using the provided root block (by name)
    """
    log = BuildLog()

    log.end()
    return None, log
