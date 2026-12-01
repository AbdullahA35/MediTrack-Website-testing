"""Unit tests for app.validate_password (length >= 8, one ASCII letter, one digit)."""
import pytest

from app import validate_password

TOO_SHORT = "Password must be at least 8 characters long"
NO_LETTER = "Password must contain at least one letter"
NO_NUMBER = "Password must contain at least one number"
VALID = "Password is valid"


class TestValidPasswords:
    @pytest.mark.parametrize(
        "password",
        [
            pytest.param("abcd1234", id="exactly-8-chars-lower"),
            pytest.param("ABCDEFG1", id="uppercase-letters-count"),
            pytest.param("Passw0rd!", id="with-symbol"),
            pytest.param("pass word1", id="contains-space"),
            pytest.param("1234567a", id="letter-at-end"),
            pytest.param("a1" * 100, id="very-long-200-chars"),
        ],
    )
    def test_accepts(self, password):
        assert validate_password(password) == (True, VALID)


class TestLengthBoundary:
    def test_seven_characters_rejected(self):
        assert validate_password("abc1234") == (False, TOO_SHORT)

    def test_eight_characters_accepted(self):
        assert validate_password("abc12345") == (True, VALID)

    def test_empty_string_rejected(self):
        assert validate_password("") == (False, TOO_SHORT)

    def test_length_is_checked_before_character_classes(self):
        # Short AND missing a digit: the length message wins.
        assert validate_password("abc") == (False, TOO_SHORT)


class TestCharacterRules:
    def test_letters_only_rejected(self):
        assert validate_password("abcdefgh") == (False, NO_NUMBER)

    def test_digits_only_rejected(self):
        assert validate_password("12345678") == (False, NO_LETTER)

    def test_whitespace_only_rejected(self):
        assert validate_password("        ") == (False, NO_LETTER)

    def test_symbols_and_digits_without_letter_rejected(self):
        assert validate_password("!!!!!!11") == (False, NO_LETTER)

    def test_non_ascii_letters_do_not_count_as_letters(self):
        # Cyrillic word + digits: 9 chars, has digits, but no [a-zA-Z].
        assert validate_password("пароль123") == (False, NO_LETTER)

    def test_returns_tuple_of_bool_and_message(self):
        result = validate_password("abcd1234")
        assert isinstance(result, tuple) and len(result) == 2
        assert isinstance(result[0], bool) and isinstance(result[1], str)
