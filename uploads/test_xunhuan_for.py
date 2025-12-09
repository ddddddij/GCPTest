import pytest
from xunhuan_for import xunhuan_for
@pytest.fixture(scope="function")
def instance():
    return xunhuan_for()
def test_prints_for_all_employees(instance):
    instance.run()
    assert instance.num_employees == 20
def test_does_not_pay_below_5(instance):
    instance.num_employees = 1
    instance.num_performance = 4
    instance.money = 10000
    instance.run()
    assert instance.money == 10000
def test_pays_above_5(instance):
    instance.num_employees = 1
    instance.num_performance = 6
    instance.money = 10000
    instance.run()
    assert instance.money == 9000
def test_ends_when_money_is_zero(instance):
    instance.num_employees = 1
    instance.num_performance = 6
    instance.money = 0
    instance.run()
    assert instance.money == 0
    assert instance.num_employees == 1
@pytest.mark.parametrize("num_performance,money,expected_money", [
    (1, 10000, 9000),
    (5, 10000, 10000),
    (10, 10000, 9000),
])
def test_payment_calculation(instance, num_performance, money, expected_money):
    instance.num_employees = 1
    instance.num_performance = num_performance
    instance.money = money
    instance.run()
    assert instance.money == expected_money
def test_breaks_when_no_money_left(instance):
    instance.num_employees = 1
    instance.num_performance = 6
    instance.money = 1000
    instance.run()
    assert instance.num_employees == 1