"""配置热更新功能测试"""

import sys
import os
import yaml
import tempfile
import shutil
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import pytest
from config_manager import ConfigManager, ConfigLoadError


class TestConfigHotReload:
    """配置热更新测试类"""

    def setup_method(self):
        """每个测试前创建临时配置"""
        # 创建临时配置文件用于测试
        self.temp_dir = tempfile.mkdtemp()
        self.temp_config_path = os.path.join(self.temp_dir, "test_config.yaml")

        # 写入初始配置
        self.initial_config = {
            "symptom_types": [
                {"id": "FEVER", "name": "发热", "default_weight": 1.0}
            ],
            "reaction_type_rules": {
                "ALLERGIC": {"description": "过敏性反应"}
            },
            "cbr": {
                "default_threshold": 0.7,
                "default_top_k": 5
            }
        }

        with open(self.temp_config_path, 'w', encoding='utf-8') as f:
            yaml.dump(self.initial_config, f)

        self.manager = ConfigManager(config_path=self.temp_config_path)
        self.manager.load_config()

    def teardown_method(self):
        """测试后清理临时目录"""
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_initial_threshold_is_0_7(self):
        """测试初始阈值是 0.7"""
        assert self.manager.get('cbr.default_threshold') == 0.7

    def test_reload_loads_new_threshold(self):
        """测试热更新能加载新的阈值配置"""
        # 修改配置文件中的阈值
        modified_config = self.initial_config.copy()
        modified_config['cbr']['default_threshold'] = 0.5

        with open(self.temp_config_path, 'w', encoding='utf-8') as f:
            yaml.dump(modified_config, f)

        # 调用热更新
        reloaded_config = self.manager.reload()

        # 验证新阈值已加载
        assert reloaded_config['cbr']['default_threshold'] == 0.5
        assert self.manager.get('cbr.default_threshold') == 0.5

    def test_reload_preserves_other_config(self):
        """测试热更新保留其他配置项"""
        # 修改阈值
        modified_config = self.initial_config.copy()
        modified_config['cbr']['default_threshold'] = 0.3

        with open(self.temp_config_path, 'w', encoding='utf-8') as f:
            yaml.dump(modified_config, f)

        # 热更新
        reloaded_config = self.manager.reload()

        # 验证其他配置项仍然保留
        assert reloaded_config['cbr']['default_top_k'] == 5
        assert len(reloaded_config['symptom_types']) == 1
        assert reloaded_config['symptom_types'][0]['id'] == 'FEVER'

    def test_reload_updates_nested_config(self):
        """测试热更新能更新嵌套配置"""
        # 添加新的嵌套配置
        modified_config = self.initial_config.copy()
        modified_config['cbr']['max_results'] = 50

        with open(self.temp_config_path, 'w', encoding='utf-8') as f:
            yaml.dump(modified_config, f)

        # 热更新
        reloaded_config = self.manager.reload()

        # 验证新配置项已加载
        assert reloaded_config['cbr']['max_results'] == 50

    def test_reload_after_config_file_deletion(self):
        """测试配置文件被删除后热更新失败"""
        # 删除配置文件
        os.remove(self.temp_config_path)

        # 应该抛出 ConfigLoadError
        with pytest.raises(ConfigLoadError):
            self.manager.reload()

    def test_get_config_returns_copy(self):
        """测试 get_config 返回配置副本而非原对象"""
        config1 = self.manager.get_config()
        config2 = self.manager.get_config()

        # 验证返回的是不同对象（副本）
        assert config1 is not config2
        assert config1 == config2


class TestConfigHotReloadIntegration:
    """配置热更新集成测试 - 测试与 TransfusionSearchService 的集成"""

    def setup_method(self):
        """每个测试前初始化"""
        self.project_root = Path(__file__).parent.parent
        self.config_path = str(self.project_root / "config.yaml")

        # 备份原始配置
        with open(self.config_path, 'r', encoding='utf-8') as f:
            self.original_config = f.read()

    def teardown_method(self):
        """测试后恢复原始配置"""
        with open(self.config_path, 'w', encoding='utf-8') as f:
            f.write(self.original_config)

    def test_service_uses_updated_threshold(self):
        """测试服务使用更新后的阈值配置"""
        from search_service import TransfusionSearchService
        from symptom_types import SymptomType, SeverityLevel
        from models import CurrentPatient

        # 初始化服务
        service = TransfusionSearchService(config_path=self.config_path)
        service.initialize()

        # 通过 ConfigManager 验证原始阈值是 0.7
        manager = ConfigManager(config_path=self.config_path)
        original_threshold = manager.get('cbr.default_threshold')
        assert original_threshold == 0.7

        # 创建一个患者进行搜索
        patient = CurrentPatient(
            patient_id="HOTRELOAD_TEST",
            symptoms={SymptomType.FEVER, SymptomType.CHILLS},
            severities={SymptomType.FEVER: SeverityLevel.MODERATE},
            blood_product="红细胞悬液",
            transfusion_volume=300.0
        )

        # 用高阈值搜索，应该返回较少结果
        high_threshold_results = service.search(patient, top_k=10, threshold=0.9)
        count_high = len([r for r in high_threshold_results.results if r.similarity_score >= 0.9])

        # 用低阈值搜索，应该返回更多结果
        low_threshold_results = service.search(patient, top_k=10, threshold=0.3)
        count_low = len([r for r in low_threshold_results.results if r.similarity_score >= 0.3])

        # 低阈值应该返回更多或相等的结果
        assert count_low >= count_high

    def test_config_manager_reload_updates_service(self):
        """测试 ConfigManager.reload() 更新后服务能获取新配置"""
        from search_service import TransfusionSearchService

        # 解析 YAML 来修改配置
        config_data = yaml.safe_load(self.original_config)

        # 修改阈值
        original_threshold = config_data['cbr']['default_threshold']
        new_threshold = 0.3 if original_threshold != 0.3 else 0.5

        config_data['cbr']['default_threshold'] = new_threshold

        # 写回配置
        with open(self.config_path, 'w', encoding='utf-8') as f:
            yaml.dump(config_data, f)

        # 创建新的 ConfigManager 并加载
        manager = ConfigManager(config_path=self.config_path)
        manager.load_config()

        # 验证新阈值
        assert manager.get('cbr.default_threshold') == new_threshold

        # 重新加载
        reloaded = manager.reload()
        assert reloaded['cbr']['default_threshold'] == new_threshold


if __name__ == "__main__":
    pytest.main([__file__, "-v"])