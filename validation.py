class InventoryError(Exception):
    pass


class InputFileError(InventoryError):
    pass


class DataValidationError(InventoryError):
    pass


def clean_text(value):
    return (value or "").strip()


def parse_quantity(value, file_name, row_number):

    try:

        number = float(str(value).strip())

        if not number.is_integer():
            raise ValueError("Quantity must be a whole number")

        number = int(number)

        if number < 0:
            raise ValueError("Quantity cannot be negative")

        return number

    except (TypeError, ValueError) as error:

        raise DataValidationError(
            f"{file_name}, row {row_number}: "
            f"Invalid quantity detected {value!r}: {error}" #change made
        ) from error