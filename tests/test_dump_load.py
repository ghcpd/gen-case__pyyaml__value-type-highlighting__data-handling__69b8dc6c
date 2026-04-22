import pytest
import yaml


def test_dump():
    assert yaml.dump(['foo'])


def test_safe_dump_uses_canonical_bool_and_null_scalars():
    assert yaml.safe_dump(
        {'enabled': True, 'debug': False, 'timeout': None},
        sort_keys=False,
    ) == 'enabled: true\ndebug: false\ntimeout: null\n'


def test_load_no_loader():
    with pytest.raises(TypeError):
        yaml.load("- foo\n")


def test_load_safeloader():
    assert yaml.load("- foo\n", Loader=yaml.SafeLoader)
