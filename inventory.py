import csv
import logging
from collections import defaultdict
from statistics import median

from config import (
    OPENING_FILE,
    PHYSICAL_FILE,
    TRANSACTION_FILE,
    REPORT_FILE,
    MIN_UNUSUAL_CONSUMPTION,
    UNUSUAL_MULTIPLIER
)

from models import StockRecord, Transaction
from reporting import write_report

from validation import (
    DataValidationError,
    InputFileError,
    clean_text,
    parse_quantity
)

logger = logging.getLogger(__name__)


class CSVFileHandler:

    @staticmethod
    def read_rows(file_path, required_columns):

        if not file_path.exists():

            raise InputFileError(
                f"Input file not found: {file_path.name}"
            )

        try:

            with open(
                file_path,
                "r",
                newline="",
                encoding="utf-8-sig"
            ) as file:

                reader = csv.DictReader(file)

                if not reader.fieldnames:

                    raise DataValidationError(
                        f"{file_path.name} has no header"
                    )

                actual_columns = {
                    column.strip()
                    for column in reader.fieldnames
                    if column
                }

                missing_columns = (
                    required_columns - actual_columns
                )

                if missing_columns:

                    raise DataValidationError(
                        f"Missing columns: {missing_columns}"
                    )

                return list(reader)

        except OSError as error:

            raise InputFileError(
                f"Unable to read {file_path.name}: {error}"
            ) from error


class BaseAnalyzer:

    def calculate_expected_stock(
        self,
        opening,
        incoming,
        outgoing
    ):

        return opening + incoming - outgoing

    def calculate_variance(self, physical, expected):

        return physical - expected


class InventoryAnalyzer(BaseAnalyzer):

    def __init__(self):

        self.opening_stock = {}
        self.physical_stock = {}

        self.transactions = defaultdict(list)

        self.duplicate_ids = defaultdict(list)
        self.duplicate_details = defaultdict(list)

        self.data_issues = defaultdict(list)

    def load_stock_file(
        self,
        file_path,
        destination,
        quantity_column
    ):

        rows = CSVFileHandler.read_rows(
            file_path,
            {"item", quantity_column}
        )

        for row_number, row in enumerate(rows, start=2):

            item = clean_text(row.get("item"))

            if not item:

                logger.warning(
                    "%s row %s: Blank item skipped",
                    file_path.name,
                    row_number
                )

                continue

            quantity = parse_quantity(
                row.get(quantity_column),
                file_path.name,
                row_number
            )

            key = item.casefold()

            if key in destination:

                raise DataValidationError(
                    f"Duplicate item '{item}' in "
                    f"{file_path.name}, row {row_number}"
                )

            destination[key] = StockRecord(
                item=item,
                quantity=quantity
            )

        logger.info(
            "%s loaded successfully",
            file_path.name
        )

    def load_transactions(self, file_path):

        rows = CSVFileHandler.read_rows(
            file_path,
            {
                "transaction_id",
                "item",
                "type",
                "quantity"
            }
        )

        seen_ids = set()
        seen_fingerprints = set()

        for row_number, row in enumerate(rows, start=2):

            transaction_id = clean_text(
                row.get("transaction_id")
            )

            item = clean_text(
                row.get("item")
            )

            transaction_type = clean_text(
                row.get("type")
            ).upper()

            date = clean_text(
                row.get("date")
            )

            if not transaction_id or not item:

                logger.warning(
                    "Transaction row %s: Missing ID or item. Skipped",
                    row_number
                )

                continue

            item_key = item.casefold()

            if transaction_type not in {"IN", "OUT"}:

                logger.warning(
                    "Invalid transaction type in %s. Skipped",
                    transaction_id
                )

                self.data_issues[item_key].append(
                    f"Invalid transaction type in {transaction_id}"
                )

                continue

            quantity = parse_quantity(
                row.get("quantity"),
                file_path.name,
                row_number
            )

            if quantity == 0:

                logger.warning(
                    "Zero quantity transaction %s skipped",
                    transaction_id
                )

                continue

            transaction = Transaction(
                transaction_id,
                item,
                transaction_type,
                quantity,
                date
            )

            # CHECK DUPLICATE TRANSACTION ID

            if transaction_id.casefold() in seen_ids:

                self.duplicate_ids[item_key].append(
                    transaction_id
                )

                logger.warning(
                    "Duplicate transaction ID %s skipped",
                    transaction_id
                )

                continue

            # CHECK DUPLICATE TRANSACTION DETAILS

            fingerprint = transaction.fingerprint()

            if fingerprint in seen_fingerprints:

                self.duplicate_details[item_key].append(
                    transaction_id
                )

                logger.warning(
                    "Possible duplicate transaction %s skipped",
                    transaction_id
                )

                continue

            seen_ids.add(
                transaction_id.casefold()
            )

            seen_fingerprints.add(fingerprint)

            self.transactions[item_key].append(
                transaction
            )

        logger.info(
            "Transaction file loaded successfully"
        )

    def validate_item_coverage(self):

        all_items = (
            set(self.opening_stock)
            | set(self.physical_stock)
            | set(self.transactions)
            | set(self.data_issues)
        )

        for item_key in all_items:

            if item_key not in self.opening_stock:

                self.data_issues[item_key].append(
                    "Opening stock record is missing"
                )

            if item_key not in self.physical_stock:

                self.data_issues[item_key].append(
                    "Physical stock count is missing"
                )

    def detect_unusual_consumption(
        self,
        outgoing_transactions
    ):

        quantities = [
            transaction.quantity
            for transaction in outgoing_transactions
        ]

        if not quantities:

            return []

        typical_quantity = median(quantities)

        threshold = max(
            MIN_UNUSUAL_CONSUMPTION,
            typical_quantity * UNUSUAL_MULTIPLIER
        )

        unusual = [
            transaction
            for transaction in outgoing_transactions
            if transaction.quantity > threshold
        ]

        for transaction in unusual:

            logger.warning(
                "Unusual consumption detected: %s, Quantity: %s",
                transaction.transaction_id,
                transaction.quantity
            )

        return unusual

    def analyze_item(self, item_key):

        opening_record = self.opening_stock.get(item_key)

        physical_record = self.physical_stock.get(item_key)

        opening = (
            opening_record.quantity
            if opening_record else 0
        )

        physical = (
            physical_record.quantity
            if physical_record else None
        )

        if opening_record:

            display_name = opening_record.item

        elif physical_record:

            display_name = physical_record.item

        elif self.transactions[item_key]:

            display_name = self.transactions[item_key][0].item

        else:

            display_name = item_key

        item_transactions = self.transactions.get(
            item_key, []
        )

        incoming_transactions = [
            transaction
            for transaction in item_transactions
            if transaction.transaction_type == "IN"
        ]

        outgoing_transactions = [
            transaction
            for transaction in item_transactions
            if transaction.transaction_type == "OUT"
        ]

        incoming = sum(
            transaction.quantity
            for transaction in incoming_transactions
        )

        outgoing = sum(
            transaction.quantity
            for transaction in outgoing_transactions
        )

        expected = self.calculate_expected_stock(
            opening,
            incoming,
            outgoing
        )

        unusual = self.detect_unusual_consumption(
            outgoing_transactions
        )

        duplicates = (
            self.duplicate_ids[item_key]
            + self.duplicate_details[item_key]
        )

        reasons = []
        actions = []

        # DUPLICATE TRANSACTIONS

        if duplicates:

            reasons.append(
                "Duplicate transaction(s) detected: "
                + ", ".join(duplicates)
            )

            actions.append(
                "Verify duplicate entries and retain only valid records"
            )

        # UNUSUAL CONSUMPTION

        if unusual:

            reasons.append(
                "Unusually high outgoing quantity in transaction(s): "
                + ", ".join(
                    transaction.transaction_id
                    for transaction in unusual
                )
            )

            actions.append(
                "Check sales, wastage, staff meals and bulk orders"
            )

        # MISSING PHYSICAL STOCK

        if physical is None:

            status = "INCOMPLETE - PHYSICAL COUNT MISSING"

            variance = ""

            reasons.append(
                "Physical stock count is unavailable"
            )

            actions.append(
                "Perform and record a physical stock count"
            )

        else:

            variance = self.calculate_variance(
                physical,
                expected
            )

            if variance == 0:

                status = "MATCH"

                if not reasons:

                    reasons.append(
                        "No discrepancy identified"
                    )

                actions.append(
                    "No adjustment required; retain supporting records"
                )

            elif variance < 0:

                status = "SHORTAGE"

                reasons.append(
                    "Physical stock is lower than expected. "
                    "Possible unrecorded sale, wastage, theft, "
                    "damage or counting error"
                )

                reasons.append(
                    "A missing outgoing transaction may have "
                    "caused system stock to be overstated"
                )

                actions.append(
                    "Recount stock and check POS sales, wastage, "
                    "returns and supplier receipts"
                )

            else:

                status = "SURPLUS"

                reasons.append(
                    "Physical stock is higher than expected. "
                    "Possible unrecorded delivery, customer return "
                    "or duplicate outgoing transaction"
                )

                actions.append(
                    "Check delivery notes, returns, transaction "
                    "history and stock adjustments"
                )

        # DATA VALIDATION ISSUES

        if self.data_issues[item_key]:

            reasons.extend(
                self.data_issues[item_key]
            )

            actions.append(
                "Correct incomplete or invalid source records"
            )

        if not actions:

            actions.append(
                "Investigate transaction history"
            )

        # PREPARE REPORT ROW

        return {

            "item": display_name,

            "opening_stock": (
                opening if opening_record else "MISSING"
            ),

            "incoming": incoming,

            "outgoing": outgoing,

            "expected_stock": expected,

            "physical_stock": (
                physical if physical is not None else "MISSING"
            ),

            "variance": variance,

            "status": status,

            "duplicate_transactions": (
                "; ".join(duplicates) or "None"
            ),

            "unusual_consumption": (
                "; ".join(
                    f"{transaction.transaction_id} "
                    f"({transaction.quantity})"
                    for transaction in unusual
                ) or "None"
            ),

            "possible_reasons": " | ".join(
                dict.fromkeys(reasons)
            ),

            "recommended_action": " | ".join(
                dict.fromkeys(actions)
            )
        }

    def generate_report(self):

        self.validate_item_coverage()

        all_items = sorted(
            set(self.opening_stock)
            | set(self.physical_stock)
            | set(self.transactions)
            | set(self.data_issues)
        )

        report_rows = []

        for item_key in all_items:

            report_rows.append(
                self.analyze_item(item_key)
            )

        return report_rows

    def run(self):

        logger.info("Starting QSR inventory analysis")

        # Load opening stock
        self.load_stock_file(
            OPENING_FILE,
            self.opening_stock,
            "opening_stock"
        )

        # Load physical stock
        self.load_stock_file(
            PHYSICAL_FILE,
            self.physical_stock,
            "physical_stock"
        )

        # Load transactions
        self.load_transactions(
            TRANSACTION_FILE
        )

        logger.info("All input files loaded successfully")

        # Calculate inventory
        logger.info("Calculating expected stock")

        report_rows = self.generate_report()

        logger.info("Inventory analysis done !!!") #change made

        # Generate separate TXT report
        logger.info("Generating text mismatch report")

        write_report(
            REPORT_FILE,
            report_rows
        )

        logger.info(
            "Report generated successfully: %s",
            REPORT_FILE
        )

        logger.info(
            "Total inventory items analyzed: %d",
            len(report_rows)
        )