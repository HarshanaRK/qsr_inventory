
from dataclasses import dataclass


@dataclass
class StockRecord:
    item: str
    quantity: int


@dataclass
class Transaction:
    transaction_id: str
    item: str
    transaction_type: str
    quantity: int
    date: str = ""

    def fingerprint(self):
        return (
            self.item.casefold(),
            self.transaction_type,
            self.quantity,
            self.date
        )
