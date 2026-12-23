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
from typing import TYPE_CHECKING
import time
import humanize

if TYPE_CHECKING:
    from blockstore import Store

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


class SchemaType(Enum):
    STRING  = 'string'
    NUMBER  = 'number'
    BOOLEAN = 'boolean'


@dataclass
class Block:
    """This class represents a single BScript block"""
    type: BlockType
    spec: BlockSpec
    metadata: dict


@dataclass
class BlockSpec:
    configSchema: dict[str, ConfigSchemaItem] = field(default_factory=dict)
    interfaces: dict[str, BlockInterface] = field(default_factory=dict)
    body: list[BodyItem] | None = None
    composite: dict[str, CompositeSubBlock] | None = None
    extends: str | None = None


@dataclass
class ConfigSchemaItem:
    type: SchemaType
    enum: list[str] | None = None
    default: str | int | bool | None = None
    description: str | None = None


@dataclass
class BlockInterface:
    role : str
    polarity : PolarityType | None = None
    maxBindings : int | None = None
    configSchema : dict[str, ConfigSchemaItem] = field(default_factory=dict)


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
    store: Store
    log: BuildLog
    rootBlockName: str
    libraryBlocks: dict[str, Block] = field(default_factory=dict)
    rootBlock: Block | None = None
    imageBlocks: dict[str, ImageBlock] = field(default_factory=dict)
    config: dict = field(default_factory=dict)

    def loadLibraries(self) -> None:
        """
        Begin the recursive process of loading referenced library blocks from local storage
        """
        try:
            self.log("Loading referenced library blocks")
            self.addLibraryBlock(self.rootBlockName, isRoot=True)
        except Exception as e:
            self.log(f"Library error: {e}")
            raise Exception()

    def addLibraryBlock(self, name: str, isRoot: bool = False) -> None:
        """
        Recursively load this block and all child blocks
        """
        if name not in self.libraryBlocks:
            block = _getLibraryBlock(self.store, name)
            self.libraryBlocks[name] = block
            if isRoot:
                self.rootBlock = block
            self.log(f"Added library block{' as root' if isRoot else ''}: {name}")
            for subBlock in (block.spec.composite or {}).values():
                self.addLibraryBlock(subBlock.block)

    def instantiateSubBlocks(self, libraryBlock: Block, path: str = '/') -> None:
        """
        For every sub-block of a composite block, create an instance of the library.
        Recursively create and configure child blocks.
        """
        for name, subBlock in (libraryBlock.spec.composite or {}).items():
            blockPath = path + name
            subLibrary = self.libraryBlocks[subBlock.block]
            image = ImageBlock(self.log, blockPath, subLibrary)
            self.log(f"Created image block: {blockPath} ({subBlock.block})")
            image.initialize()
            image.configure(subBlock.config, subBlock.interfaceConfig)
            self.imageBlocks[blockPath] = image
            self.instantiateSubBlocks(subLibrary, blockPath + '/')

    def bindInterfaces(self) -> None:
        pass

@dataclass
class ImageBlock:
    log: BuildLog
    path: str
    libraryBlock: Block
    config: dict = field(default_factory=dict)
    labels: dict[str, str] = field(default_factory=dict)
    interfaces: dict[str, BoundInterface] = field(default_factory=dict)

    def initialize(self) -> None:
        """
        Pre-load the configuration from the schema defaults.
        Create and pre-configure the interfaces with empty BoundInterface records.
        """
        _preloadDefaults(self.libraryBlock.spec.configSchema, self.config)
        for ifname, ifitem in self.libraryBlock.spec.interfaces.items():
            iface = BoundInterface(self, ifname)
            _preloadDefaults(ifitem.configSchema, iface.config)
            self.interfaces[ifname] = iface

    def configure(self, blockConfig: dict | None, ifaceConfig: dict[str, dict] | None) -> None:
        """
        Populate the configuration of this instance block and its interfaces.
        """
        blockSchema = self.libraryBlock.spec.configSchema
        for k, v in (blockConfig or {}).items():
            if k in blockSchema:
                self.config[k] = v
            else:
                self.log(f"Warning: unknown config key '{k}' seen while configuring {self.path}")

        for ifname, ifconfig in (ifaceConfig or {}).items():
            if ifname in self.libraryBlock.spec.interfaces:
                for k, v in (ifconfig or {}).items():
                    if k in self.libraryBlock.spec.interfaces[ifname].configSchema:
                        self.interfaces[ifname].config[k] = v
                    else:
                        self.log(f"Warning: unknown config key '{k}' seen while configuring interface {self.path}.{ifname}")
            else:
                self.log(f"Warning: unknown interface name '{ifname}' seen in interfaceConfig for {self.path}")



@dataclass
class BoundInterface:
    parentBlock: ImageBlock
    interfaceName: str
    config: dict = field(default_factory=dict)
    boundPeers: list[BoundInterface] = field(default_factory=list)


ImageAdaptor = TypeAdapter(Image)


@dataclass
class BuildLog:
    startTime: float
    duration: float
    lines: list[str]
    result: str

    def __init__(self):
        self.startTime = time.time()
        timetuple = time.localtime(self.startTime)
        self.lines = [f"Log started at: {time.asctime(timetuple)} ({time.tzname[timetuple.tm_isdst]})"]
        self.result = 'ok'

    def status(self, status: str) -> None:
        self.result = status

    def end(self) -> None:
        self(f"Completed: {self.result}")
        self.duration = time.time() - self.startTime
        self(f"Log duration: {humanize.naturaldelta(self.duration, minimum_unit='milliseconds')}")

    def print(self) -> None:
        for line in self.lines:
            print(line)

    def __call__(self, text: str) -> None:
        self.lines.append(text)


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
    - All bindings in the composite must have exactly one super in the sub-blocks
      Note that we cannot, at this time, validate the interface names for the contained blocks.
    """
    if block.spec.composite:
        subBlocks = block.spec.composite.keys()
        interfaces = block.spec.interfaces.keys()
        supers = []
        for subBlock, comp in block.spec.composite.items():
            if comp.bindings:
                for bref, binding in comp.bindings.items():
                    if binding.super:
                        if binding.super in supers:
                            raise ModelError(f"More than one 'super' interface for {binding.super}")
                        supers.append(binding.super)
                    if binding.super and binding.super not in interfaces:
                        raise ModelError(f"Binding '{bref}' in sub-block '{subBlock}' in block '{block.metadata['name']}' references non-existing super iterface '{binding.super}'")
                    if binding.block and binding.block not in subBlocks:
                        raise ModelError(f"Binding '{bref}' in sub-block '{subBlock}' in block '{block.metadata['name']}' references non-existing block '{binding.block}'")
        diff = [item for item in interfaces if item not in supers]
        if len(diff) > 0:
            raise ModelError(f"Interface(s) in a composite with no underlying supers: {diff}")


def _semanticCheck(block):
    """
    Perform semantic checks and transformations on a block.
    Raise ModelError exceptions if there are any discrepancies
    """
    _checkPolarities(block)
    _checkAffinities(block)
    _checkBindings(block)


def _getLibraryBlock(store: Store, blockName: str) -> Block:
    _, doc = store.getBlockByTag(blockName, returnObject=True)
    block = BlockAdaptor.validate_python(doc)
    _semanticCheck(block)
    return block


def _preloadDefaults(schema: dict[str, ConfigSchemaItem], config: dict) -> None:
    for name, schemaItem in schema.items():
        if name not in config and schemaItem.default:
            config[name] = schemaItem.default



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


def BuildImage(store: Store, rootBlockName: str) -> Image:
    """
    Flatten and build an application image using the provided root block (by name)
    """
    log = BuildLog()
    image = Image(store, log, rootBlockName)

    try:
        ##
        ## Recursively load all of the referenced library blocks
        ##
        image.loadLibraries()
        if isinstance(image.rootBlock, Block):
            image.instantiateSubBlocks(image.rootBlock)

        ##
        ## Bind all of the interfaces
        ##
        image.bindInterfaces()

    except Exception as e:
        pass

    log.end()
    return image
