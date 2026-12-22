from validation import InventoryError


def write_report(file_path, report_rows):

    try:

        with open(file_path, "w", encoding="utf-8") as file:

            file.write("=" * 90 + "\n")
            file.write("          QSR INVENTORY MISMATCH REPORT\n")
            file.write("=" * 90 + "\n\n")

            file.write(
                f"Total inventory items analyzed: {len(report_rows)}\n\n"
            )

            for index, row in enumerate(report_rows, start=1):

                file.write("-" * 90 + "\n")
                file.write(f"ITEM NUMBER: {index}\n")
                file.write("-" * 90 + "\n")

                file.write(f"Item Name              : {row['item']}\n")
                file.write(f"Opening Stock          : {row['opening_stock']}\n")
                file.write(f"Incoming Quantity      : {row['incoming']}\n")
                file.write(f"Outgoing Quantity      : {row['outgoing']}\n")
                file.write(f"Expected Stock         : {row['expected_stock']}\n")
                file.write(f"Physical Stock         : {row['physical_stock']}\n")
                file.write(f"Variance               : {row['variance']}\n")
                file.write(f"Status                 : {row['status']}\n")

                file.write(
                    f"Duplicate Transactions: {row['duplicate_transactions']}\n"
                )

                file.write(
                    f"Unusual Consumption    : {row['unusual_consumption']}\n"
                )

                file.write("\nPossible Reasons:\n")
                file.write(f"{row['possible_reasons']}\n")

                file.write("\nRecommended Actions:\n")
                file.write(f"{row['recommended_action']}\n")

                file.write("\n")

            file.write("=" * 90 + "\n")
            file.write("          END OF INVENTORY REPORT\n")
            file.write("=" * 90 + "\n")

    except OSError as error:

        raise InventoryError(
            f"Unable to generate report: {error}"
        ) from error