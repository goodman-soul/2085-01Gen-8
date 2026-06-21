import uuid
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from .models import (
    Umbrella,
    UmbrellaStatus,
    BorrowRecord,
    BorrowStatus,
    Station,
    InventoryRecord,
)
from .umbrella_service import UmbrellaService
from .deposit_service import DepositService
from .borrow_service import BorrowService


@dataclass
class OverdueItem:
    record: BorrowRecord
    reader_name: str
    reader_phone: str
    umbrella_handle_code: str
    overdue_days: int
    frozen_deposit: float


@dataclass
class MisplacedItem:
    umbrella: Umbrella
    current_station: Station
    expected_station: Optional[Station]
    reason: str


@dataclass
class InventoryIssueItem:
    inventory: InventoryRecord
    station: Station
    missing_umbrellas: List[Umbrella]
    extra_umbrellas: List[Umbrella]


class ExceptionService:
    def __init__(
        self,
        umbrella_service: UmbrellaService,
        deposit_service: DepositService,
        borrow_service: BorrowService,
        overdue_days_threshold: int = 30,
    ):
        self._umbrella_service = umbrella_service
        self._deposit_service = deposit_service
        self._borrow_service = borrow_service
        self.overdue_days_threshold = overdue_days_threshold
        self._inventory_records: Dict[str, InventoryRecord] = {}

    def generate_overdue_list(self) -> List[OverdueItem]:
        self._borrow_service.list_overdue_records()

        all_records = self._borrow_service.list_records()
        overdue_items = []

        for record in all_records:
            if record.is_overdue:
                reader = self._deposit_service.get_reader(record.reader_id)
                umbrella = self._umbrella_service.get_umbrella(record.umbrella_id)

                if reader and umbrella:
                    item = OverdueItem(
                        record=record,
                        reader_name=reader.name,
                        reader_phone=reader.phone,
                        umbrella_handle_code=umbrella.handle_code,
                        overdue_days=record.overdue_days,
                        frozen_deposit=record.frozen_deposit,
                    )
                    overdue_items.append(item)

        overdue_items.sort(key=lambda x: x.overdue_days, reverse=True)
        return overdue_items

    def generate_long_overdue_list(self) -> List[OverdueItem]:
        all_overdue = self.generate_overdue_list()
        return [
            item for item in all_overdue
            if item.overdue_days >= self.overdue_days_threshold
        ]

    def detect_misplaced_umbrellas(self) -> List[MisplacedItem]:
        misplaced = []
        stations = self._umbrella_service.list_stations()
        station_map = {s.station_id: s for s in stations}

        for umbrella in self._umbrella_service.list_umbrellas():
            if umbrella.is_misplaced:
                current_station = station_map.get(umbrella.station_id)
                expected_station = station_map.get(umbrella.home_station_id)

                reason = f"归属站点为 {umbrella.home_station_id}，当前在 {umbrella.station_id}"

                if not current_station:
                    current_station = Station(
                        station_id=umbrella.station_id,
                        name="未知站点",
                        location="未知",
                    )

                misplaced.append(
                    MisplacedItem(
                        umbrella=umbrella,
                        current_station=current_station,
                        expected_station=expected_station,
                        reason=reason,
                    )
                )

        return misplaced

    def perform_inventory(
        self,
        station_id: str,
        actual_umbrella_ids: List[str],
    ) -> InventoryRecord:
        station = self._umbrella_service.get_station(station_id)
        if not station:
            raise ValueError(f"Station {station_id} not found")

        all_station_umbrellas = self._umbrella_service.list_umbrellas(
            station_id=station_id
        )
        expected_umbrellas = [
            u for u in all_station_umbrellas
            if u.status != UmbrellaStatus.BORROWED
        ]
        expected_ids = [u.umbrella_id for u in expected_umbrellas]

        actual_set = set(actual_umbrella_ids)
        expected_set = set(expected_ids)

        missing = list(expected_set - actual_set)
        extra = list(actual_set - expected_set)

        inventory_id = str(uuid.uuid4())[:8]
        record = InventoryRecord(
            inventory_id=inventory_id,
            station_id=station_id,
            inventory_time=datetime.now(),
            expected_umbrella_ids=list(expected_set),
            actual_umbrella_ids=list(actual_set),
            missing_umbrella_ids=sorted(missing),
            extra_umbrella_ids=sorted(extra),
            is_reconciled=len(missing) == 0 and len(extra) == 0,
        )

        self._inventory_records[inventory_id] = record
        return record

    def get_inventory_issues(self) -> List[InventoryIssueItem]:
        issues = []
        for record in self._inventory_records.values():
            if record.is_reconciled:
                continue

            station = self._umbrella_service.get_station(record.station_id)
            if not station:
                continue

            missing_umbrellas = []
            for umb_id in record.missing_umbrella_ids:
                umb = self._umbrella_service.get_umbrella(umb_id)
                if umb:
                    missing_umbrellas.append(umb)
                else:
                    missing_umbrellas.append(Umbrella(
                        umbrella_id=umb_id,
                        handle_code="UNKNOWN",
                        station_id=record.station_id,
                        home_station_id=record.station_id,
                        status=UmbrellaStatus.LOST,
                        damaged_description=None,
                        last_check_time=datetime.now(),
                    ))

            extra_umbrellas = []
            for umb_id in record.extra_umbrella_ids:
                umb = self._umbrella_service.get_umbrella(umb_id)
                if umb:
                    extra_umbrellas.append(umb)
                else:
                    extra_umbrellas.append(Umbrella(
                        umbrella_id=umb_id,
                        handle_code="UNREGISTERED",
                        station_id=record.station_id,
                        home_station_id=record.station_id,
                        status=UmbrellaStatus.AVAILABLE,
                        damaged_description="系统中未注册的雨伞，需人工核查",
                        last_check_time=datetime.now(),
                    ))

            issues.append(
                InventoryIssueItem(
                    inventory=record,
                    station=station,
                    missing_umbrellas=missing_umbrellas,
                    extra_umbrellas=extra_umbrellas,
                )
            )

        return issues

    def get_inventory_record(self, inventory_id: str) -> Optional[InventoryRecord]:
        return self._inventory_records.get(inventory_id)

    def list_inventory_records(
        self, station_id: Optional[str] = None
    ) -> List[InventoryRecord]:
        records = list(self._inventory_records.values())
        if station_id:
            records = [r for r in records if r.station_id == station_id]
        records.sort(key=lambda r: r.inventory_time, reverse=True)
        return records

    def reconcile_inventory(
        self,
        inventory_id: str,
        register_new_umbrellas: bool = False,
        handle_code_map: Optional[Dict[str, str]] = None,
    ) -> InventoryRecord:
        record = self.get_inventory_record(inventory_id)
        if not record:
            raise ValueError(f"Inventory record {inventory_id} not found")

        handle_code_map = handle_code_map or {}

        for umb_id in record.extra_umbrella_ids:
            umbrella = self._umbrella_service.get_umbrella(umb_id)
            if umbrella:
                self._umbrella_service.update_umbrella_station(
                    umb_id, record.station_id
                )
            elif register_new_umbrellas:
                handle_code = handle_code_map.get(umb_id, f"AUTO-{umb_id}")
                self._umbrella_service.add_umbrella(
                    umbrella_id=umb_id,
                    handle_code=handle_code,
                    station_id=record.station_id,
                    home_station_id=record.station_id,
                )

        for umb_id in record.missing_umbrella_ids:
            umbrella = self._umbrella_service.get_umbrella(umb_id)
            if umbrella and umbrella.status != UmbrellaStatus.BORROWED:
                if umbrella.status == UmbrellaStatus.AVAILABLE:
                    self._umbrella_service.update_umbrella_status(
                        umb_id, UmbrellaStatus.LOST, "清点时发现缺失"
                    )

        record.is_reconciled = True
        return record

    def generate_exception_summary(self) -> Dict[str, int]:
        overdue_list = self.generate_overdue_list()
        long_overdue_list = self.generate_long_overdue_list()
        misplaced_list = self.detect_misplaced_umbrellas()
        inventory_issues = self.get_inventory_issues()

        return {
            "overdue_count": len(overdue_list),
            "long_overdue_count": len(long_overdue_list),
            "misplaced_count": len(misplaced_list),
            "inventory_issue_count": len(inventory_issues),
        }

    def print_exception_report(self) -> str:
        lines = []
        lines.append("=" * 60)
        lines.append("  图书馆雨伞借还机 - 异常处理清单")
        lines.append("=" * 60)

        lines.append("\n【一、长期未归还清单】")
        long_overdue = self.generate_long_overdue_list()
        if not long_overdue:
            lines.append("  暂无长期未归还的雨伞")
        else:
            for i, item in enumerate(long_overdue, 1):
                lines.append(f"  {i}. 读者: {item.reader_name} ({item.reader_phone})")
                lines.append(f"     雨伞编号: {item.record.umbrella_id}")
                lines.append(f"     伞柄编号: {item.umbrella_handle_code}")
                lines.append(f"     逾期天数: {item.overdue_days} 天")
                lines.append(f"     冻结押金: ¥{item.frozen_deposit:.2f}")
                lines.append(f"     借出站点: {item.record.borrow_station_id}")
                lines.append("")

        lines.append("\n【二、错放站点雨伞清单】")
        misplaced = self.detect_misplaced_umbrellas()
        if not misplaced:
            lines.append("  暂无错放站点的雨伞")
        else:
            for i, item in enumerate(misplaced, 1):
                lines.append(f"  {i}. 雨伞: {item.umbrella.umbrella_id}")
                lines.append(f"     伞柄编号: {item.umbrella.handle_code}")
                lines.append(f"     当前站点: {item.current_station.name}")
                expected = item.expected_station.name if item.expected_station else "未知"
                lines.append(f"     应属站点: {expected}")
                lines.append(f"     原因: {item.reason}")
                lines.append("")

        lines.append("\n【三、清点异常清单】")
        issues = self.get_inventory_issues()
        if not issues:
            lines.append("  暂无清点异常记录")
        else:
            for i, issue in enumerate(issues, 1):
                lines.append(f"  {i}. 站点: {issue.station.name}")
                lines.append(f"     清点时间: {issue.inventory.inventory_time.strftime('%Y-%m-%d %H:%M')}")
                lines.append(f"     缺失雨伞: {len(issue.missing_umbrellas)} 把")
                for umb in issue.missing_umbrellas:
                    lines.append(f"       - {umb.umbrella_id} (伞柄: {umb.handle_code})")
                lines.append(f"     多出雨伞: {len(issue.extra_umbrellas)} 把")
                for umb in issue.extra_umbrellas:
                    lines.append(f"       - {umb.umbrella_id} (伞柄: {umb.handle_code})")
                lines.append("")

        summary = self.generate_exception_summary()
        lines.append("\n【汇总】")
        lines.append(f"  逾期雨伞总数: {summary['overdue_count']}")
        lines.append(f"  长期未归还: {summary['long_overdue_count']}")
        lines.append(f"  错放站点: {summary['misplaced_count']}")
        lines.append(f"  清点异常: {summary['inventory_issue_count']}")
        lines.append("")
        lines.append("=" * 60)

        return "\n".join(lines)
