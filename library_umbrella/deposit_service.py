from typing import Dict, Optional, List
from .models import Reader


class DepositService:
    def __init__(self, default_deposit_amount: float = 30.0):
        self._readers: Dict[str, Reader] = {}
        self.default_deposit_amount = default_deposit_amount

    def register_reader(self, reader_id: str, name: str, phone: str) -> Reader:
        if reader_id in self._readers:
            raise ValueError(f"Reader {reader_id} already exists")
        reader = Reader(
            reader_id=reader_id,
            name=name,
            phone=phone,
            deposit_balance=0.0,
            frozen_deposit=0.0,
        )
        self._readers[reader_id] = reader
        return reader

    def get_reader(self, reader_id: str) -> Optional[Reader]:
        return self._readers.get(reader_id)

    def list_readers(self) -> List[Reader]:
        return list(self._readers.values())

    def recharge_deposit(self, reader_id: str, amount: float) -> Reader:
        if amount <= 0:
            raise ValueError("Recharge amount must be positive")
        reader = self.get_reader(reader_id)
        if not reader:
            raise ValueError(f"Reader {reader_id} not found")
        reader.deposit_balance += amount
        return reader

    def freeze_deposit(self, reader_id: str, amount: Optional[float] = None) -> float:
        reader = self.get_reader(reader_id)
        if not reader:
            raise ValueError(f"Reader {reader_id} not found")
        freeze_amount = amount if amount is not None else self.default_deposit_amount
        if reader.available_deposit < freeze_amount:
            raise ValueError(
                f"Insufficient available deposit. "
                f"Available: {reader.available_deposit:.2f}, Need: {freeze_amount:.2f}"
            )
        reader.frozen_deposit += freeze_amount
        return freeze_amount

    def unfreeze_deposit(self, reader_id: str, amount: float) -> float:
        reader = self.get_reader(reader_id)
        if not reader:
            raise ValueError(f"Reader {reader_id} not found")
        if amount > reader.frozen_deposit:
            raise ValueError(
                f"Cannot unfreeze more than frozen amount. "
                f"Frozen: {reader.frozen_deposit:.2f}, Requested: {amount:.2f}"
            )
        reader.frozen_deposit -= amount
        return amount

    def deduct_deposit(self, reader_id: str, amount: float, from_frozen: bool = True) -> float:
        reader = self.get_reader(reader_id)
        if not reader:
            raise ValueError(f"Reader {reader_id} not found")
        if from_frozen:
            if amount > reader.frozen_deposit:
                raise ValueError(
                    f"Cannot deduct more than frozen deposit. "
                    f"Frozen: {reader.frozen_deposit:.2f}, Requested: {amount:.2f}"
                )
            reader.frozen_deposit -= amount
            reader.deposit_balance -= amount
        else:
            if amount > reader.available_deposit:
                raise ValueError(
                    f"Insufficient available deposit. "
                    f"Available: {reader.available_deposit:.2f}, Requested: {amount:.2f}"
                )
            reader.deposit_balance -= amount
        return amount

    def check_borrow_eligibility(self, reader_id: str, deposit_amount: Optional[float] = None) -> bool:
        reader = self.get_reader(reader_id)
        if not reader:
            return False
        required = deposit_amount if deposit_amount is not None else self.default_deposit_amount
        return reader.available_deposit >= required
