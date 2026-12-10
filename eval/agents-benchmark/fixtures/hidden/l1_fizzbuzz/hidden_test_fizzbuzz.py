import pytest

from fizzbuzz import fizzbuzz


def test_first_fifteen():
    assert fizzbuzz(15) == ["1", "2", "Fizz", "4", "Buzz", "Fizz", "7", "8", "Fizz", "Buzz", "11", "Fizz", "13", "14",
                            "FizzBuzz"]


def test_zero_and_negative_give_empty_list():
    assert fizzbuzz(0) == []
    assert fizzbuzz(-4) == []


def test_large_n_counts():
    out = fizzbuzz(100)
    assert len(out) == 100
    assert out.count("FizzBuzz") == 6
    assert out.count("Fizz") == 27
    assert out.count("Buzz") == 14


def test_items_are_strings():
    assert all(isinstance(x, str) for x in fizzbuzz(20))


def test_non_int_raises_type_error():
    with pytest.raises(TypeError):
        fizzbuzz("10")
    with pytest.raises(TypeError):
        fizzbuzz(2.5)
