import unittest
from datetime import datetime, timedelta, timezone

from app.services.telegram_linking import (
    CODIGO_ALFABETO,
    CODIGO_LONGITUD,
    VIGENCIA_CODIGO,
    generate_linking_code,
    hash_linking_code,
    is_linking_code_valid,
    linking_expiry,
)

SECRET = "secret-for-tests-only-0123456789abcdef"


class TelegramLinkingTests(unittest.TestCase):
    def test_generated_code_has_expected_length_and_alphabet(self) -> None:
        for _ in range(50):
            code = generate_linking_code()
            self.assertEqual(len(code), CODIGO_LONGITUD)
            self.assertTrue(set(code) <= set(CODIGO_ALFABETO))

    def test_alphabet_excludes_ambiguous_characters(self) -> None:
        for character in "01IO":
            self.assertNotIn(character, CODIGO_ALFABETO)

    def test_hash_ignores_case_and_surrounding_spaces(self) -> None:
        digest = hash_linking_code("ab12cd34", secret=SECRET)

        self.assertEqual(digest, hash_linking_code("  AB12CD34 ", secret=SECRET))

    def test_hash_depends_on_the_secret(self) -> None:
        self.assertNotEqual(
            hash_linking_code("AB12CD34", secret=SECRET),
            hash_linking_code("AB12CD34", secret="another-secret-0123456789abcdef0"),
        )

    def test_hash_never_equals_the_plain_code(self) -> None:
        code = generate_linking_code()

        self.assertNotIn(code, hash_linking_code(code, secret=SECRET))

    def test_code_is_valid_only_before_expiry(self) -> None:
        now = datetime.now(timezone.utc)
        expires_at = linking_expiry(now)

        self.assertEqual(expires_at - now, VIGENCIA_CODIGO)
        self.assertTrue(is_linking_code_valid(expires_at, now))
        self.assertFalse(is_linking_code_valid(expires_at, expires_at + timedelta(seconds=1)))

    def test_code_without_expiry_is_never_valid(self) -> None:
        self.assertFalse(is_linking_code_valid(None, datetime.now(timezone.utc)))


if __name__ == "__main__":
    unittest.main()
