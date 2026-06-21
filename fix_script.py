import sys

content = open('library_umbrella/exception_service.py').read()

# 1. 修复 perform_inventory：排除已借出雨伞
old_perform = """    def perform_inventory(
        self,
        station_id: str,
        actual_umbrella_ids: List[str],
    ) -> InventoryRecord:
        station = self._umbrella_service.get_station(station_id)
        if not station:
            raise ValueError(f"Station {station_id} not found")

        expected_umbrellas = self._umbrella_service.list_umbrellas(
            station_id=station_id
        )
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
        return record"""

new_perform = """    def perform_inventory(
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
        return record"""

if old_perform not in content:
    print("ERROR: old_perform not found!")
    sys.exit(1)

content = content.replace(old_perform, new_perform)
print("OK: perform_inventory fixed")

# 2. 修复 get_inventory_issues：系统中不存在的伞号也应记录
old_issues = """    def get_inventory_issues(self) -> List[InventoryIssueItem]:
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

            extra_umbrellas = []
            for umb_id in record.extra_umbrella_ids:
                umb = self._umbrella_service.get_umbrella(umb_id)
                if umb:
                    extra_umbrellas.append(umb)

            issues.append(
                InventoryIssueItem(
                    inventory=record,
                    station=station,
                    missing_umbrellas=missing_umbrellas,
                    extra_umbrellas=extra_umbrellas,
                )
            )

        return issues"""

new_issues = """    def get_inventory_issues(self) -> List[InventoryIssueItem]:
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

        return issues"""

if old_issues not in content:
    print("ERROR: old_issues not found!")
    sys.exit(1)

content = content.replace(old_issues, new_issues)
print("OK: get_inventory_issues fixed")

# 3. 修复 reconcile_inventory：完整处理对账
old_reconcile = """    def reconcile_inventory(self, inventory_id: str) -> InventoryRecord:
        record = self.get_inventory_record(inventory_id)
        if not record:
            raise ValueError(f"Inventory record {inventory_id} not found")

        for umb_id in record.extra_umbrella_ids:
            umbrella = self._umbrella_service.get_umbrella(umb_id)
            if umbrella:
                self._umbrella_service.update_umbrella_station(
                    umb_id, record.station_id
                )

        record.is_reconciled = True
        return record"""

new_reconcile = """    def reconcile_inventory(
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
        return record"""

if old_reconcile not in content:
    print("ERROR: old_reconcile not found!")
    sys.exit(1)

content = content.replace(old_reconcile, new_reconcile)
print("OK: reconcile_inventory fixed")

open('library_umbrella/exception_service.py', 'w').write(content)
print("\nAll fixes applied successfully!")
