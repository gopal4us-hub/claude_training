"""Unit tests for src.privacy.masking.mask_identifier."""

from __future__ import annotations

from src.privacy.masking import mask_identifier


class TestMaskIdentifier:
    def test_masks_all_but_the_last_four_characters_by_default(self) -> None:
        assert mask_identifier("ACC000008777") == "XXXXXXXX8777"

    def test_length_equal_to_visible_suffix_is_masked_in_full(self) -> None:
        assert mask_identifier("8777", visible_suffix=4) == "XXXX"

    def test_shorter_than_visible_suffix_is_masked_in_full_not_left_exposed(self) -> None:
        assert mask_identifier("A1", visible_suffix=4) == "XX"

    def test_empty_string_returns_empty_string(self) -> None:
        assert mask_identifier("", visible_suffix=4) == ""

    def test_custom_visible_suffix(self) -> None:
        assert mask_identifier("ACC000008777", visible_suffix=2) == "XXXXXXXXXX77"
