"""
Embedding客户端插件包
自动导入所有已注册的客户端
"""
import importlib
import pkgutil
from pathlib import Path

# 自动导入当前目录下的所有模块（插件自动发现）
_current_dir = Path(__file__).parent
for _, module_name, _ in pkgutil.iter_modules([str(_current_dir)]):
    if not module_name.startswith('_'):
        importlib.import_module(f'.{module_name}', package=__name__)
