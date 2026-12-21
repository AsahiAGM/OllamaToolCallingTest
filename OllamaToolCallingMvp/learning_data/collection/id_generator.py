from uuid import uuid7


class IdGenerator:
    """UUIDv7 ID Generator for generating session and record IDs.

    本クラスは Session ID と Record ID を一貫した UUIDv7 形式で生成するためのファサードを提供します。
    """

    VALID_RECORD_TYPES = frozenset({"R00", "R01", "R02", "R03", "R04"})

    def generate_session_id(self) -> str:
        """Generate a UUIDv7 session ID.

        標準的なハイフン区切りの UUIDv7 を生成し、文字列として返却します。

        Returns:
            str: A standard hyphenated UUID string with version 7.

            Example:
                "019b1234-5678-7abc-8def-0123456789ab"
        """
        return str(uuid7())

    def generate_record_id(self, record_type: str) -> str:
        """Generate a UUIDv7 record ID with prefix.

        Record Type の Prefix と UUIDv7 を結合した文字列を返却します。

        Args:
            record_type: One of "R00", "R01", "R02", "R03", "R04"

        Returns:
            str: A string in format {record_type}_{uuid7}

            Example:
                "R00_019b1234-5678-7abc-8def-0123456789ab"

        Raises:
            TypeError: If record_type is not a string.
            ValueError: If record_type is not one of the valid types.
        """
        # Type validation
        if not isinstance(record_type, str):
            raise TypeError(
                f"record_type must be a str, got {type(record_type).__name__}"
            )

        # Value validation - strict equality check without normalization
        if record_type not in self.VALID_RECORD_TYPES:
            valid_types = ", ".join(sorted(self.VALID_RECORD_TYPES))
            raise ValueError(
                f"Invalid record_type '{record_type}'. "
                f"Must be one of: {valid_types}"
            )

        return f"{record_type}_{uuid7()}"
