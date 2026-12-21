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

from utils import bscript


class TestCheck:
    def test_01_affinity(self):
        result = bscript(['check', 'test-blocks/invalid/affinity-error.yaml'])
        assert result.returncode == 1
        assert "Semantic error: Body item 'readme' in block 'textname' has affinity 'third' that is not an interface on the block" in result.stdout
