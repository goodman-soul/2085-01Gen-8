import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from .models import (
    Umbrella,
    UmbrellaStatus,
    BorrowRecord,
    BorrowStatus,
)
from .umbrella_service import UmbrellaService
from .deposit_service import DepositService


class BorrowService:
    def __init__(
        self,
        umbrella_service: UmbrellaService,
        deposit_service: DepositService,
        loan_days: int = 7,
        deposit_amount: float = 30.0,
    ):
        self._umbrella_service = umbrella_service
        self._deposit_service = deposit_service
        self.loan_days = loan_days
        self.deposit_amount = deposit_amount
        self._records: Dict[str, BorrowRecord] = {}
        self._active_records_by_reader: Dict[str, str] = {}
        self._active_records_by_umbrella: Dict[str, str] = {}

    def borrow_umbrella(
        self,
        reader_id: str,
        station_id: str,
        umbrella_id: Optional[str] = None,
    ) -> BorrowRecord:
        reader = self._deposit_service.get_reader(reader_id)
        if not reader:
            raise ValueError(f"Reader {reader_id} not found")

        if reader_id in self._active_records_by_reader:
            active_record = self._records[self._active_records_by_reader[reader_id]]
            raise ValueError(
                f"Reader already has an active borrow: {active_record.umbrella_id}"
            )

        if not self._deposit_service.check_borrow_eligibility(reader_id, self.deposit_amount):
            raise ValueError(
                f"Insufficient deposit. Available: {reader.available_deposit:.2f}, "
                f"Required: {self.deposit_amount:.2f}"
            )

        if umbrella_id:
            umbrella = self._umbrella_service.get_umbrella(umbrella_id)
            if not umbrella:
                raise ValueError(f"Umbrella {umbrella_id} not found")
            if umbrella.status != UmbrellaStatus.AVAILABLE:
                raise ValueError(f"Umbrella {umbrella_id} is not available (status: {umbrella.status.value})")
            if umbrella.station_id != station_id:
                raise ValueError(
                    f"Umbrella {umbrella_id} is not at station {station_id}"
                )
        else:
            umbrella = self._umbrella_service.get_available_umbrella(station_id)
            if not umbrella:
                raise ValueError(f"No available umbrellas at station {station_id}")

        frozen_amount = self._deposit_service.freeze_deposit(reader_id, self.deposit_amount)

        borrow_time = datetime.now()
        due_time = borrow_time + timedelta(days=self.loan_days)
        record_id = str(uuid.uuid4())[:8]

        record = BorrowRecord(
            record_id=record_id,
            reader_id=reader_id,
            umbrella_id=umbrella.umbrella_id,
            borrow_station_id=station_id,
            borrow_time=borrow_time,
            due_time=due_time,
            status=BorrowStatus.ACTIVE,
            frozen_deposit=frozen_amount,
        )

        self._records[record_id] = record
        self._active_records_by_reader[reader_id] = record_id
        self._active_records_by_umbrella[umbrella.umbrella_id] = record_id

        self._umbrella_service.update_umbrella_status(
            umbrella.umbrella_id, UmbrellaStatus.BORROWED
        )

        return record

    def return_umbrella(
        self,
        umbrella_id: str,
        return_station_id: str,
        handle_code: str,
        is_damaged: bool = False,
        damage_description: Optional[str] = None,
    ) -> BorrowRecord:
        if umbrella_id not in self._active_records_by_umbrella:
            raise ValueError(f"Umbrella {umbrella_id} is not currently borrowed")

        record_id = self._active_records_by_umbrella[umbrella_id]
        record = self._records[record_id]

        handle_code_matched = self._umbrella_service.verify_handle_code(
            umbrella_id, handle_code
        )

        if not handle_code_matched:
            print(f"WARNING: Handle code mismatch for umbrella {umbrella_id}!")

        return_time = datetime.now()

        if is_damaged:
            record.status = BorrowStatus.DAMAGED_RETURN
            self._umbrella_service.update_umbrella_station(umbrella_id, return_station_id)
            self._umbrella_service.check_damage(umbrella_id, True, damage_description)
            self._deposit_service.deduct_deposit(
                record.reader_id, record.frozen_deposit, from_frozen=True
            )
        else:
            record.status = BorrowStatus.RETURNED
            self._umbrella_service.update_umbrella_status(
                umbrella_id, UmbrellaStatus.AVAILABLE
            )
            self._umbrella_service.update_umbrella_station(umbrella_id, return_station_id)
            self._deposit_service.unfreeze_deposit(record.reader_id, record.frozen_deposit)

        record.return_station_id = return_station_id
        record.return_time = return_time
        record.handle_code_matched = handle_code_matched
        record.damage_found = is_damaged
        record.damage_description = damage_description

        del self._active_records_by_reader[record.reader_id]
        del self._active_records_by_umbrella[umbrella_id]

        return record

    def get_active_borrow_by_reader(self, reader_id: str) -> Optional[BorrowRecord]:
        if reader_id in self._active_records_by_reader:
            return self._records[self._active_records_by_reader[reader_id]]
        return None

    def get_active_borrow_by_umbrella(self, umbrella_id: str) -> Optional[BorrowRecord]:
        if umbrella_id in self._active_records_by_umbrella:
            return self._records[self._active_records_by_umbrella[umbrella_id]]
        return None

    def get_record(self, record_id: str) -> Optional[BorrowRecord]:
        return self._records.get(record_id)

    def list_records(
        self,
        reader_id: Optional[str] = None,
        umbrella_id: Optional[str] = None,
        status: Optional[BorrowStatus] = None,
    ) -> List[BorrowRecord]:
        result = list(self._records.values())
        if reader_id:
            result = [r for r in result if r.reader_id == reader_id]
        if umbrella_id:
            result = [r for r in result if r.umbrella_id == umbrella_id]
        if status:
            result = [r for r in result if r.status == status]
        return result

    def list_active_records(self) -> List[BorrowRecord]:
        return [
            r for r in self._records.values()
            if r.status == BorrowStatus.ACTIVE
        ]

    def list_overdue_records(self) -> List[BorrowRecord]:
        overdue = []
        for record in self._records.values():
            if record.status == BorrowStatus.ACTIVE and record.is_overdue:
                record.status = BorrowStatus.OVERDUE
                overdue.append(record)
        return overdue

    def get_all_records(self) -> Dict[str, BorrowRecord]:
        return self._records
