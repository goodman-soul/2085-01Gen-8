from typing import Optional
from .models import (
    Umbrella,
    Reader,
    Station,
    BorrowRecord,
    UmbrellaStatus,
    BorrowStatus,
    InventoryRecord,
)
from .umbrella_service import UmbrellaService
from .deposit_service import DepositService
from .borrow_service import BorrowService
from .exception_service import ExceptionService, OverdueItem, MisplacedItem, InventoryIssueItem


class LibraryUmbrellaSystem:
    def __init__(
        self,
        loan_days: int = 7,
        deposit_amount: float = 30.0,
        overdue_days_threshold: int = 30,
    ):
        self.umbrella_service = UmbrellaService()
        self.deposit_service = DepositService(default_deposit_amount=deposit_amount)
        self.borrow_service = BorrowService(
            umbrella_service=self.umbrella_service,
            deposit_service=self.deposit_service,
            loan_days=loan_days,
            deposit_amount=deposit_amount,
        )
        self.exception_service = ExceptionService(
            umbrella_service=self.umbrella_service,
            deposit_service=self.deposit_service,
            borrow_service=self.borrow_service,
            overdue_days_threshold=overdue_days_threshold,
        )

    def add_station(self, station_id: str, name: str, location: str) -> Station:
        return self.umbrella_service.add_station(station_id, name, location)

    def add_umbrella(self, umbrella_id: str, handle_code: str, station_id: str, home_station_id: Optional[str] = None) -> Umbrella:
        return self.umbrella_service.add_umbrella(umbrella_id, handle_code, station_id, home_station_id)

    def register_reader(self, reader_id: str, name: str, phone: str) -> Reader:
        return self.deposit_service.register_reader(reader_id, name, phone)

    def recharge_deposit(self, reader_id: str, amount: float) -> Reader:
        return self.deposit_service.recharge_deposit(reader_id, amount)

    def borrow_umbrella(
        self,
        reader_id: str,
        station_id: str,
        umbrella_id: Optional[str] = None,
    ) -> BorrowRecord:
        return self.borrow_service.borrow_umbrella(reader_id, station_id, umbrella_id)

    def return_umbrella(
        self,
        umbrella_id: str,
        return_station_id: str,
        handle_code: str,
        is_damaged: bool = False,
        damage_description: Optional[str] = None,
    ) -> BorrowRecord:
        return self.borrow_service.return_umbrella(
            umbrella_id,
            return_station_id,
            handle_code,
            is_damaged,
            damage_description,
        )

    def perform_inventory(self, station_id: str, actual_umbrella_ids: list) -> InventoryRecord:
        return self.exception_service.perform_inventory(station_id, actual_umbrella_ids)

    def get_exception_report(self) -> str:
        return self.exception_service.print_exception_report()

    def get_overdue_list(self) -> list:
        return self.exception_service.generate_overdue_list()

    def get_long_overdue_list(self) -> list:
        return self.exception_service.generate_long_overdue_list()

    def get_misplaced_list(self) -> list:
        return self.exception_service.detect_misplaced_umbrellas()

    def get_inventory_issues(self) -> list:
        return self.exception_service.get_inventory_issues()

    def reconcile_inventory(
        self,
        inventory_id: str,
        register_new_umbrellas: bool = False,
        handle_code_map: dict = None,
    ) -> InventoryRecord:
        return self.exception_service.reconcile_inventory(
            inventory_id, register_new_umbrellas, handle_code_map
        )
