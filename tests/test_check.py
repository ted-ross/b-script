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

import subprocess

def bscript(args):
    line = ['../py/bscript']
    line.extend(args)
    return subprocess.run(line, capture_output=True, text=True, check=False)

class TestCheck:
    def check(self, block):
        return bscript(['check', block])

    def test_01_affinity(self):
        result = self.check('test-blocks/affinity-error.yaml')
        assert result.returncode == 1
        assert "Semantic error: Body item 'readme' in block 'textname' has affinity 'third' that is not an interface on the block" in result.stdout

    def test_02_binding_block(self):
        result = self.check('test-blocks/binding-block-error.yaml')
        assert result.returncode == 1
        assert "Semantic error: Binding 'connector' in sub-block 'deployment-manager-webhook' in block 'block-name' references non-existing block 'wrong-server'" in result.stdout

    def test_03_binding_super(self):
        result = self.check('test-blocks/binding-super-error.yaml')
        assert result.returncode == 1
        assert "Semantic error: Binding 'user' in sub-block 'api-server' in block 'block-name' references non-existing super iterface 'wrong-api'" in result.stdout

    def test_04_component_iface(self):
        result = self.check('test-blocks/component-iface-errors.yaml')
        assert result.returncode == 1
        assert "Semantic error: Interface 'second' in COMPONENT block 'textname' has SOUTH polarity" in result.stdout

    def test_05_connector_iface(self):
        result = self.check('test-blocks/connector-iface-errors.yaml')
        assert result.returncode == 1
        assert "Semantic error: Interface 'second' in CONNECTOR block 'textname' has NORTH polarity" in result.stdout

    def test_06_general_iface(self):
        result = self.check('test-blocks/general-iface-errors.yaml')
        assert result.returncode == 1
        assert "Semantic error: Interface 'third' in GENERAL block 'textname' has unspecified polarity" in result.stdout

    def test_07_missing_metadata(self):
        result = self.check('test-blocks/missing-metadata.yaml')
        assert result.returncode == 1
        assert "Validation error: 'metadata' is a required property" in result.stdout

    def test_08_missing_name(self):
        result = self.check('test-blocks/missing-name.yaml')
        assert result.returncode == 1
        assert "Validation error: 'name' is a required property" in result.stdout

    def test_09_toplevel_iface(self):
        result = self.check('test-blocks/toplevel-iface-errors.yaml')
        assert result.returncode == 1
        assert "Semantic error: TOPLEVEL block 'textname' has more than zero interfaces" in result.stdout
