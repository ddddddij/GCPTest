"""
测试生成Agent - 负责生成和优化测试用例
"""

from .base_agent import BaseAgent
from workflow.state import TestGenerationState
from config import AgenticConfig


class TestGeneratorAgent(BaseAgent):
    """测试生成Agent"""

    def __init__(self, glm_service):
        super().__init__(glm_service, "TestGenerator")

    def execute(self, state: TestGenerationState) -> TestGenerationState:
        """
        生成测试用例

        Args:
            state: 当前状态

        Returns:
            更新后的状态
        """
        if state.iteration == 0:
            # 初始生成
            return self._generate_initial_tests(state)
        else:
            # 补充生成
            return self._generate_gap_filling_tests(state)

    def _generate_initial_tests(self, state: TestGenerationState) -> TestGenerationState:
        """
        生成初始测试用例

        Args:
            state: 当前状态

        Returns:
            更新后的状态
        """
        self.log(state, "生成初始测试用例")

        if not state.code_analysis:
            error_msg = "缺少代码分析结果，无法生成测试"
            self.logger.error(error_msg)
            state.error_messages.append(error_msg)
            return state

        # 构建Prompt
        prompt = self._build_initial_prompt(state)

        try:
            # 调用LLM
            response = self._call_llm(
                prompt,
                temperature=AgenticConfig.GENERATION_TEMPERATURE,
                max_tokens=AgenticConfig.MAX_TOKENS
            )

            # 清理代码
            test_code = self._clean_generated_code(response, state.module_name)

            state.test_code = test_code

            # 统计生成的测试函数数量
            test_count = test_code.count('def test_')

            self.log(state, f"初始测试用例生成完成，共{test_count}个测试函数", {
                'test_count': test_count,
                'code_lines': len(test_code.split('\n'))
            })

        except Exception as e:
            self.log_error(state, e)

        return state

    def _generate_gap_filling_tests(self, state: TestGenerationState) -> TestGenerationState:
        """
        生成补充测试用例（填补覆盖率缺口）

        Args:
            state: 当前状态

        Returns:
            更新后的状态
        """
        self.log(state, f"生成补充测试用例 (迭代 {state.iteration})")

        if not state.coverage_gaps:
            self.log(state, "无覆盖率缺口信息，跳过补充生成")
            return state

        # 如果没有实际的缺口，跳过
        if (not state.coverage_gaps.uncovered_lines and
            not state.coverage_gaps.uncovered_functions and
            not state.coverage_gaps.uncovered_branches):
            self.log(state, "无实际覆盖率缺口，跳过补充生成")
            return state

        # 构建Prompt
        prompt = self._build_gap_filling_prompt(state)

        try:
            # 调用LLM
            response = self._call_llm(
                prompt,
                temperature=AgenticConfig.GENERATION_TEMPERATURE,
                max_tokens=AgenticConfig.MAX_TOKENS
            )

            # 清理代码
            additional_tests = self._clean_generated_code(response, state.module_name)

            # 智能合并代码
            state.test_code = self._merge_test_code(state.test_code, additional_tests)

            # 统计新增的测试函数
            new_test_count = additional_tests.count('def test_')

            self.log(state, f"补充测试用例生成完成，新增{new_test_count}个测试函数", {
                'new_test_count': new_test_count,
                'total_tests': state.test_code.count('def test_')
            })

        except Exception as e:
            self.log_error(state, e)

        return state

    def _build_initial_prompt(self, state: TestGenerationState) -> str:
        """
        构建初始测试Prompt

        Args:
            state: 当前状态

        Returns:
            Prompt字符串
        """
        analysis = state.code_analysis

        # 格式化函数列表（只保留关键信息）
        functions_list = [f['name'] for f in analysis.functions[:10]]
        classes_list = [c['name'] for c in analysis.classes[:5]]

        # 简化prompt，减少token消耗
        # 如果源代码太长，只包含前3000字符
        source_code_snippet = state.source_code if len(state.source_code) <= 3000 else (state.source_code[:3000] + '\n# ... (代码已截断，仅显示前3000字符)')

        prompt = f"""生成pytest测试代码。

## 代码信息
- 模块: {state.module_name}
- 函数: {', '.join(functions_list)}
- 类: {', '.join(classes_list)}
- 分支数: {len(analysis.branches)}
- 边界条件: {', '.join(analysis.edge_cases[:3])}
- 异常: {', '.join(analysis.exceptions[:3])}

## 源代码
```python
{source_code_snippet}
```

## 关键要求（非常重要！）

### 1. 分支覆盖要点
- **数值比较边界**：对于 `if total >= 99`，测试total=98（不满足）和total=99/100（满足）
- **字典键检查**：区分"键不存在"、"键存在但值为None"、"键存在但值为空容器"
  * 示例：`items`键缺失 vs `{{'items': None}}` vs `{{'items': []}}`
- **else分支**：确保if-else的两个分支都测试到
  * 示例：折扣码在字典中 vs 折扣码不在字典中（无效码）

### 2. 必需字段验证（关键！避免常见错误）

**理解验证层次：**
代码通常有两层验证：
1. 第一层：检查字段是否存在（`if 'items' not in data`）
2. 第二层：检查字段值是否有效（`if not data['items']` 或 `if len(data['items']) == 0`）

**测试设计原则：**
- **测试"字段缺失"**：专门的测试用例，测试第一层验证
  - 示例：`data = {{'order_id': '123', 'customer_id': '456'}}`（不包含items）
  - 期望：返回 "缺少字段: items" 或类似错误

- **测试"字段值无效"**：必须包含所有必需字段，只是值为空/None/[]
  - 示例：`data = {{'order_id': '123', 'items': [], 'customer_id': '456'}}`（包含items但为空）
  - 期望：返回 "无商品" 或类似业务错误

**常见错误（必须避免！）：**
❌ 错误：想测试"无商品"错误，但缺少items字段
   → `data = {{'order_id': '123', 'customer_id': '456'}}`（缺少items）
   → 实际会在第一层验证失败，返回"缺少字段"而不是"无商品"

✓ 正确：想测试"无商品"错误，应该包含items但值为空
   → `data = {{'order_id': '123', 'items': [], 'customer_id': '456'}}`（items存在但为空）
   → 会通过第一层验证，在第二层返回"无商品"错误

**测试顺序建议：**
1. 先测试字段缺失（每个必需字段一个测试）
2. 再测试字段值无效（空值、None、空列表等）
3. 最后测试正常业务逻辑

### 3. 条件优先级
- 注意代码中条件的执行顺序
- 示例：`if is_vip or total >= 99` - 两个条件都要分别测试

## 输出格式要求（极其重要！）

**代码格式规范：**
1. **缩进**: 使用4个空格缩进（不要使用Tab）
2. **顶层代码**: import语句和函数定义必须从行首开始（0缩进）
3. **函数体**: 函数内代码缩进4个空格
4. **嵌套代码**: 每层嵌套增加4个空格
5. **不要添加额外的整体缩进**: 确保所有代码可以直接作为Python文件运行

**必需内容：**
- import pytest
- from {state.module_name} import 需要的类/函数
- 测试函数 (def test_xxx)

**示例格式：**
```python
import pytest
from {state.module_name} import calculate

def test_calculate_positive():
    result = calculate(5)
    assert result == 10
```

立即生成符合格式规范的测试代码：
"""
        return prompt

    def _build_gap_filling_prompt(self, state: TestGenerationState) -> str:
        """
        构建补充测试Prompt

        Args:
            state: 当前状态

        Returns:
            Prompt字符串
        """
        gaps = state.coverage_gaps
        current_coverage = state.get_current_coverage()

        # 格式化缺口信息
        uncovered_lines_str = ', '.join(map(str, gaps.uncovered_lines[:10])) if gaps.uncovered_lines else "无"
        uncovered_funcs_str = ', '.join(gaps.uncovered_functions[:5]) if gaps.uncovered_functions else "无"
        uncovered_branches_str = '\n'.join([f"  - {b}" for b in gaps.uncovered_branches[:5]]) if gaps.uncovered_branches else "  - 无"
        suggestions_str = '\n'.join([f"  - {s}" for s in gaps.suggestions[:5]]) if gaps.suggestions else "  - 无"

        prompt = f"""你是Python测试专家。当前测试覆盖率为 {current_coverage:.1f}%，需要生成补充测试来提高覆盖率。

## 当前覆盖率缺口

**未覆盖的代码行**：{uncovered_lines_str}

**未覆盖的分支**：
{uncovered_branches_str}

**未覆盖的函数**：{uncovered_funcs_str}

**优化建议**：
{suggestions_str}

## 源代码

```python
{state.source_code}
```

## 已有测试代码

```python
{state.test_code}
```

## 任务

请生成**补充测试用例**来覆盖上述缺口。

### 关键要求（非常重要！）

1. **仔细检查未覆盖的代码行**：
   - 查看源代码中未覆盖行的**上下文**
   - 理解这些行在什么条件下执行
   - 确保测试数据能**真正触发这些行**

2. **数值边界问题**：
   - 如果未覆盖行在 `if total >= 99:` 之后的else分支
   - 测试数据的total必须 **< 99**（如50、80、98）
   - 不要使用 >= 99的值

3. **字段验证问题（常见错误源！）**：

   **理解两层验证：**
   - 第一层：检查字段是否存在 → 返回"缺少字段"错误
   - 第二层：检查字段值是否有效 → 返回业务错误（如"无商品"）

   **关键规则：**
   - 如果未覆盖的代码行是**业务逻辑**（如检查items是否为空）
     → 测试数据必须包含所有必需字段，只是值为空：`{{'items': []}}`
   - 如果未覆盖的代码行是**字段存在性检查**（如`if 'items' not in data`）
     → 测试数据应该缺少该字段：不包含`items`键

   **示例：**
   - 如果未覆盖行是：`if not data.get('items') or len(data['items']) == 0`
   - 这是第二层验证，测试数据应该：
     → ✓ `data = {{'order_id': '123', 'items': [], 'customer_id': '456'}}`（包含items但为空）
   - 而不是：
     → ✗ `data = {{'order_id': '123', 'customer_id': '456'}}`（缺少items，会在第一层就失败）

4. **else分支问题**：
   - 如果未覆盖 `if code in discounts` 的else分支
   - 需要测试**不在字典中的无效码**（如'INVALID'）

5. **不要重复现有测试**

## 输出格式要求（极其重要！）

**代码格式规范：**
1. **缩进**: 使用4个空格缩进（不要使用Tab）
2. **顶层代码**: def语句必须从行首开始（0缩进）
3. **函数体**: 函数内代码缩进4个空格
4. **嵌套代码**: 每层嵌套增加4个空格
5. **不要添加额外的整体缩进**: 确保代码可以直接插入Python文件

**示例格式：**
```python
def test_new_scenario():
    '''测试新场景的说明'''
    result = some_function(test_data)
    assert result == expected
```

请生成补充测试代码：
"""
        return prompt

    def _clean_generated_code(self, response: str, module_name: str) -> str:
        """
        清理生成的代码

        Args:
            response: LLM响应
            module_name: 模块名

        Returns:
            清理后的代码
        """
        # 移除markdown标记
        code = response.replace('```python', '').replace('```', '').strip()

        # 如果响应为空或太短，返回基础导入
        if len(code.strip()) < 10:
            self.logger.warning(f"LLM响应太短或为空，长度: {len(code)}")
            return f"import pytest\nfrom {module_name} import *\n"

        # 移除开头的解释性文字（如果有）
        lines = code.split('\n')
        clean_lines = []
        code_started = False

        for line in lines:
            # 跳过纯文本说明
            if not code_started:
                if line.strip().startswith(('import', 'from', '@', 'def', 'class')):
                    code_started = True
                else:
                    continue

            if code_started:
                clean_lines.append(line)

        code = '\n'.join(clean_lines)

        # 规范化缩进（核心改进）
        code = self._normalize_indentation(code)

        # 确保有pytest导入
        if 'import pytest' not in code:
            code = 'import pytest\n' + code

        # 确保有模块导入（如果代码中没有）
        if f'from {module_name} import' not in code and f'import {module_name}' not in code:
            # 自动添加导入语句
            self.logger.warning(f"生成的代码缺少模块导入，自动添加 'from {module_name} import *'")

            # 在pytest导入后添加模块导入
            lines = code.split('\n')
            import_added = False
            new_lines = []

            for line in lines:
                new_lines.append(line)
                if 'import pytest' in line and not import_added:
                    new_lines.append(f'from {module_name} import *')
                    import_added = True

            code = '\n'.join(new_lines)

        # 验证语法
        code = self._validate_and_fix_syntax(code, module_name)

        return code

    def _merge_test_code(self, existing: str, additional: str) -> str:
        """
        合并测试代码，避免重复导入

        Args:
            existing: 现有测试代码
            additional: 补充测试代码

        Returns:
            合并后的代码
        """
        existing_lines = existing.split('\n')
        additional_lines = additional.split('\n')

        # 提取现有的导入语句
        existing_imports = set()
        existing_fixtures = set()
        existing_tests_start = 0

        for i, line in enumerate(existing_lines):
            stripped = line.strip()
            if stripped.startswith(('import ', 'from ')):
                existing_imports.add(line)
            elif stripped.startswith('@pytest.fixture'):
                # 记录fixture位置
                if i + 1 < len(existing_lines):
                    func_line = existing_lines[i + 1].strip()
                    if func_line.startswith('def '):
                        fixture_name = func_line.split('(')[0].replace('def ', '')
                        existing_fixtures.add(fixture_name)
            elif stripped.startswith('def test_') and existing_tests_start == 0:
                existing_tests_start = i

        # 提取补充代码中的新导入和测试函数
        new_imports = []
        new_fixtures = []
        new_tests = []
        in_fixture = False
        in_test = False
        current_func = []

        for i, line in enumerate(additional_lines):
            stripped = line.strip()

            if stripped.startswith(('import ', 'from ')):
                if line not in existing_imports:
                    new_imports.append(line)
            elif stripped.startswith('@pytest.fixture'):
                in_fixture = True
                current_func = [line]
            elif in_fixture:
                current_func.append(line)
                if stripped and not stripped.startswith((' ', '\t', '#')) and i > 0:
                    # fixture定义结束
                    in_fixture = False
                    # 检查是否是新的fixture
                    func_line = current_func[1] if len(current_func) > 1 else ''
                    if 'def ' in func_line:
                        fixture_name = func_line.strip().split('(')[0].replace('def ', '')
                        if fixture_name not in existing_fixtures:
                            new_fixtures.extend(current_func)
                            new_fixtures.append('')  # 空行
                    current_func = []
            elif stripped.startswith('def test_'):
                in_test = True
                current_func = [line]
            elif in_test:
                current_func.append(line)
                # 检测函数结束（下一个函数开始或文件结束）
                if (i + 1 >= len(additional_lines) or
                    (additional_lines[i + 1].strip() and
                     not additional_lines[i + 1].startswith((' ', '\t', '#')))):
                    in_test = False
                    new_tests.extend(current_func)
                    new_tests.append('')  # 空行
                    current_func = []

        # 合并代码
        result_lines = []

        # 1. 添加所有导入
        result_lines.extend(existing_lines[:existing_tests_start])
        if new_imports:
            result_lines.extend(new_imports)
            result_lines.append('')

        # 2. 添加新的fixtures
        if new_fixtures:
            result_lines.extend(new_fixtures)

        # 3. 添加现有测试
        result_lines.extend(existing_lines[existing_tests_start:])

        # 4. 添加补充测试
        if new_tests:
            result_lines.append('')
            result_lines.append('# ===== 补充测试（迭代优化） =====')
            result_lines.append('')
            result_lines.extend(new_tests)

        return '\n'.join(result_lines)

    def _format_functions(self, functions: list) -> str:
        """格式化函数列表"""
        if not functions:
            return "  无"
        result = []
        for func in functions:
            args_str = ', '.join(func['args'])
            result.append(f"  - {func['name']}({args_str})")
            if func.get('docstring'):
                result.append(f"    文档: {func['docstring'][:50]}...")
        return '\n'.join(result)

    def _format_classes(self, classes: list) -> str:
        """格式化类列表"""
        if not classes:
            return "  无"
        result = []
        for cls in classes:
            method_names = [m['name'] for m in cls['methods']]
            result.append(f"  - {cls['name']}")
            result.append(f"    方法: {', '.join(method_names)}")
            if cls.get('docstring'):
                result.append(f"    文档: {cls['docstring'][:50]}...")
        return '\n'.join(result)

    def _normalize_indentation(self, code: str) -> str:
        """
        规范化代码缩进，修复常见的缩进问题

        Args:
            code: 原始代码

        Returns:
            规范化后的代码
        """
        import textwrap

        # 1. 将所有tab转换为4个空格
        code = code.replace('\t', '    ')

        # 2. 移除每行末尾的空白字符
        lines = [line.rstrip() for line in code.split('\n')]

        # 3. 检测并移除整体的多余缩进
        # 找到第一个非空行的缩进作为基准
        first_indent = None
        for line in lines:
            if line.strip():  # 非空行
                # 计算前导空格数
                indent = len(line) - len(line.lstrip())
                if first_indent is None or indent < first_indent:
                    first_indent = indent
                # 如果是顶层语句（import, from, def, class），缩进应该为0
                stripped = line.lstrip()
                if stripped.startswith(('import ', 'from ')):
                    first_indent = min(first_indent or 0, indent)
                    break

        # 4. 移除多余的基础缩进
        if first_indent and first_indent > 0:
            normalized_lines = []
            for line in lines:
                if line.strip():  # 非空行
                    # 移除基础缩进
                    if line.startswith(' ' * first_indent):
                        normalized_lines.append(line[first_indent:])
                    else:
                        normalized_lines.append(line)
                else:
                    normalized_lines.append('')  # 保留空行
            lines = normalized_lines

        # 5. 移除连续的多个空行，最多保留2个
        result_lines = []
        empty_count = 0
        for line in lines:
            if not line.strip():
                empty_count += 1
                if empty_count <= 2:
                    result_lines.append(line)
            else:
                empty_count = 0
                result_lines.append(line)

        # 6. 移除开头和结尾的空行
        while result_lines and not result_lines[0].strip():
            result_lines.pop(0)
        while result_lines and not result_lines[-1].strip():
            result_lines.pop()

        normalized_code = '\n'.join(result_lines)

        self.logger.debug(f"缩进规范化完成，处理了 {len(lines)} 行代码")

        return normalized_code

    def _validate_and_fix_syntax(self, code: str, module_name: str) -> str:
        """
        验证Python语法并尝试修复常见错误

        Args:
            code: 代码字符串
            module_name: 模块名

        Returns:
            验证/修复后的代码
        """
        import ast
        import re

        try:
            # 尝试编译代码检查语法
            ast.parse(code)
            self.logger.info("✓ 代码语法验证通过")
            return code

        except SyntaxError as e:
            self.logger.warning(f"检测到语法错误: {e}")

            # 尝试一些常见的修复

            # 修复1: 检查是否有未闭合的括号/引号
            # 计算括号平衡
            open_parens = code.count('(') - code.count(')')
            open_brackets = code.count('[') - code.count(']')
            open_braces = code.count('{') - code.count('}')

            if open_parens > 0:
                self.logger.info(f"检测到 {open_parens} 个未闭合的圆括号，尝试修复")
                code += ')' * open_parens
            if open_brackets > 0:
                self.logger.info(f"检测到 {open_brackets} 个未闭合的方括号，尝试修复")
                code += ']' * open_brackets
            if open_braces > 0:
                self.logger.info(f"检测到 {open_braces} 个未闭合的花括号，尝试修复")
                code += '}' * open_braces

            # 修复2: 移除明显错误的行（包含中文等）
            lines = code.split('\n')
            fixed_lines = []
            for i, line in enumerate(lines, 1):
                # 检查是否包含中文或其他非代码字符（除了注释和字符串）
                stripped = line.strip()
                # 保留注释
                if stripped.startswith('#'):
                    fixed_lines.append(line)
                    continue

                # 检查是否有中文字符在代码部分（不在字符串中）
                # 简单检查：如果包含中文但不在引号中，可能是错误
                has_chinese = bool(re.search(r'[\u4e00-\u9fff]', stripped))
                in_string = (stripped.count('"') % 2 == 1) or (stripped.count("'") % 2 == 1)

                if has_chinese and not in_string and not stripped.startswith(('#', '"""', "'''")):
                    self.logger.warning(f"行 {i} 包含疑似错误的中文字符，已移除: {line[:50]}")
                    continue

                fixed_lines.append(line)

            code = '\n'.join(fixed_lines)

            # 再次验证
            try:
                ast.parse(code)
                self.logger.info("✓ 语法修复成功")
                return code
            except SyntaxError as e2:
                self.logger.error(f"语法修复失败: {e2}")
                self.logger.warning("返回基础测试模板")

                # 返回一个基础的可工作模板
                return f"""import pytest
from {module_name} import *

def test_basic():
    '''基础测试 - 由于生成的代码存在语法错误，使用此占位测试'''
    assert True  # 占位测试
"""

        except Exception as e:
            self.logger.error(f"代码验证异常: {e}")
            # 如果验证过程本身出错，返回原代码
            return code
