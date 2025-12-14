"""
状态管理模块 - 定义测试生成过程中的状态
"""

from typing import List, Dict, Optional
from dataclasses import dataclass, field


@dataclass
class CodeAnalysis:
    """代码分析结果"""
    functions: List[Dict] = field(default_factory=list)      # 函数列表
    classes: List[Dict] = field(default_factory=list)        # 类列表
    branches: List[Dict] = field(default_factory=list)       # 分支列表
    complexity: Dict[str, int] = field(default_factory=dict) # 复杂度
    edge_cases: List[str] = field(default_factory=list)      # 边界条件
    exceptions: List[str] = field(default_factory=list)      # 异常类型


@dataclass
class CoverageGap:
    """覆盖率缺口"""
    uncovered_lines: List[int] = field(default_factory=list)
    uncovered_branches: List[str] = field(default_factory=list)
    uncovered_functions: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)


@dataclass
class TestGenerationState:
    """测试生成状态"""

    # ===== 输入参数 =====
    source_code: str                              # 源代码
    original_requirements: str = ""               # 原始需求（功能规格）- 用于确定正确的断言值
    test_requirements: str = ""                   # 测试策略需求（可选）- 用于定制测试策略
    module_name: str = ""                         # 模块名
    target_coverage: float = 90.0                 # 目标覆盖率

    # ===== 处理过程数据 =====
    code_analysis: Optional[CodeAnalysis] = None  # 代码分析结果
    test_code: str = ""                           # 生成的测试代码
    coverage_report: Dict = field(default_factory=dict)  # 覆盖率报告
    coverage_gaps: Optional[CoverageGap] = None   # 覆盖率缺口
    pytest_output: str = ""                       # pytest执行输出

    # ===== 控制参数 =====
    iteration: int = 0                            # 当前迭代次数
    max_iterations: int = 3                       # 最大迭代次数
    is_complete: bool = False                     # 是否完成

    # ===== 日志和错误 =====
    agent_messages: List[Dict] = field(default_factory=list)  # Agent消息
    error_messages: List[str] = field(default_factory=list)   # 错误消息

    def add_message(self, agent: str, message: str, data: dict = None):
        """
        添加Agent消息

        Args:
            agent: Agent名称
            message: 消息内容
            data: 附加数据
        """
        self.agent_messages.append({
            'agent': agent,
            'iteration': self.iteration,
            'message': message,
            'data': data or {}
        })

    def get_current_coverage(self) -> float:
        """
        获取当前覆盖率

        Returns:
            当前覆盖率百分比
        """
        if not self.coverage_report or 'summary' not in self.coverage_report:
            return 0.0

        # 从summary中提取行覆盖率
        line_rate = self.coverage_report['summary'].get('line_rate', '0%')

        # 移除百分号并转换为浮点数
        if isinstance(line_rate, str):
            line_rate = line_rate.rstrip('%')

        try:
            return float(line_rate)
        except (ValueError, TypeError):
            return 0.0

    def should_continue(self) -> bool:
        """
        判断是否应该继续迭代

        Returns:
            是否继续
        """
        # 如果已完成，不继续
        if self.is_complete:
            return False

        # 如果达到最大迭代次数，不继续
        if self.iteration >= self.max_iterations:
            return False

        # 如果有严重错误，不继续
        if self.error_messages:
            return False

        # 如果已达到目标覆盖率，不继续
        if self.get_current_coverage() >= self.target_coverage:
            self.is_complete = True
            return False

        return True

    def get_summary(self) -> Dict:
        """
        获取状态摘要

        Returns:
            状态摘要字典
        """
        return {
            'iteration': self.iteration,
            'current_coverage': f"{self.get_current_coverage():.1f}%",
            'target_coverage': f"{self.target_coverage}%",
            'is_complete': self.is_complete,
            'has_errors': len(self.error_messages) > 0,
            'functions_count': len(self.code_analysis.functions) if self.code_analysis else 0,
            'test_functions_count': self.test_code.count('def test_') if self.test_code else 0
        }
