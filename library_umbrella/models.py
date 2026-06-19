from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional, List


class UmbrellaStatus(Enum):
    AVAILABLE = "available"
    BORROWED = "borrowed"
    DAMAGED = "damaged"
    LOST = "lost"
    MAINTENANCE = "maintenance"


class BorrowStatus(Enum):
    ACTIVE = "active"
    RETURNED = "returned"
    OVERDUE = "overdue"
    DAMAGED_RETURN = "damaged_return"
    LOST = "lost"


@dataclass
class Station:
    station_id: str
    name: str
    location: str

    def __repr__(self) -> str:
        return f"Station({self.station_id}: {self.name})"


@dataclass
class Reader:
    reader_id: str
    name: str
    phone: str
    deposit_balance: float = 0.0
    frozen_deposit: float = 0.0

    @property
    def available_deposit(self) -> float:
        return self.deposit_balance - self.frozen_deposit

    def __repr__(self) -> str:
        return f"Reader({self.reader_id}: {self.name})"


@dataclass
class Umbrella:
    umbrella_id: str
    handle_code: str
    station_id: str
    home_station_id: str
    status: UmbrellaStatus = UmbrellaStatus.AVAILABLE
    damaged_description: Optional[str] = None
    last_check_time: Optional[datetime] = None

    @property
    def is_misplaced(self) -> bool:
        if self.status == UmbrellaStatus.BORROWED:
            return False
        return self.station_id != self.home_station_id

    def __repr__(self) -> str:
        return f"Umbrella({self.umbrella_id}, handle={self.handle_code}, status={self.status.value})"


@dataclass
class BorrowRecord:
    record_id: str
    reader_id: str
    umbrella_id: str
    borrow_station_id: str
    borrow_time: datetime
    due_time: datetime
    status: BorrowStatus = BorrowStatus.ACTIVE
    return_station_id: Optional[str] = None
    return_time: Optional[datetime] = None
    frozen_deposit: float = 0.0
    damage_found: bool = False
    damage_description: Optional[str] = None
    handle_code_matched: Optional[bool] = None

    @property
    def is_overdue(self) -> bool:
        if self.status in (BorrowStatus.RETURNED, BorrowStatus.DAMAGED_RETURN, BorrowStatus.LOST):
            return False
        return datetime.now() > self.due_time

    @property
    def overdue_days(self) -> int:
        if not self.is_overdue:
            return 0
        delta = datetime.now() - self.due_time
        return delta.days

    def __repr__(self) -> str:
        return f"BorrowRecord({self.record_id}: reader={self.reader_id}, umbrella={self.umbrella_id}, status={self.status.value})"


@dataclass
class InventoryRecord:
    inventory_id: str
    station_id: str
    inventory_time: datetime
    expected_umbrella_ids: List[str]
    actual_umbrella_ids: List[str]
    missing_umbrella_ids: List[str] = field(default_factory=list)
    extra_umbrella_ids: List[str] = field(default_factory=list)
    is_reconciled: bool = False

    def __repr__(self) -> str:
        return f"InventoryRecord({self.inventory_id}: station={self.station_id}, missing={len(self.missing_umbrella_ids)}, extra={len(self.extra_umbrella_ids)})"
