from typing import Dict, List, Optional
from datetime import datetime
from .models import Umbrella, UmbrellaStatus, Station


class UmbrellaService:
    def __init__(self):
        self._umbrellas: Dict[str, Umbrella] = {}
        self._stations: Dict[str, Station] = {}

    def add_station(self, station_id: str, name: str, location: str) -> Station:
        station = Station(station_id=station_id, name=name, location=location)
        self._stations[station_id] = station
        return station

    def get_station(self, station_id: str) -> Optional[Station]:
        return self._stations.get(station_id)

    def list_stations(self) -> List[Station]:
        return list(self._stations.values())

    def add_umbrella(
        self,
        umbrella_id: str,
        handle_code: str,
        station_id: str,
        home_station_id: Optional[str] = None,
    ) -> Umbrella:
        if station_id not in self._stations:
            raise ValueError(f"Station {station_id} does not exist")
        if home_station_id and home_station_id not in self._stations:
            raise ValueError(f"Home station {home_station_id} does not exist")
        if umbrella_id in self._umbrellas:
            raise ValueError(f"Umbrella {umbrella_id} already exists")
        actual_home = home_station_id if home_station_id else station_id
        umbrella = Umbrella(
            umbrella_id=umbrella_id,
            handle_code=handle_code,
            station_id=station_id,
            home_station_id=actual_home,
            status=UmbrellaStatus.AVAILABLE,
            last_check_time=datetime.now(),
        )
        self._umbrellas[umbrella_id] = umbrella
        return umbrella

    def get_umbrella(self, umbrella_id: str) -> Optional[Umbrella]:
        return self._umbrellas.get(umbrella_id)

    def get_umbrella_by_handle_code(self, handle_code: str) -> Optional[Umbrella]:
        for umbrella in self._umbrellas.values():
            if umbrella.handle_code == handle_code:
                return umbrella
        return None

    def list_umbrellas(self, station_id: Optional[str] = None, status: Optional[UmbrellaStatus] = None) -> List[Umbrella]:
        result = list(self._umbrellas.values())
        if station_id:
            result = [u for u in result if u.station_id == station_id]
        if status:
            result = [u for u in result if u.status == status]
        return result

    def update_umbrella_status(self, umbrella_id: str, status: UmbrellaStatus, description: Optional[str] = None) -> Umbrella:
        umbrella = self.get_umbrella(umbrella_id)
        if not umbrella:
            raise ValueError(f"Umbrella {umbrella_id} not found")
        umbrella.status = status
        if description:
            umbrella.damaged_description = description
        umbrella.last_check_time = datetime.now()
        return umbrella

    def update_umbrella_station(self, umbrella_id: str, station_id: str) -> Umbrella:
        umbrella = self.get_umbrella(umbrella_id)
        if not umbrella:
            raise ValueError(f"Umbrella {umbrella_id} not found")
        if station_id not in self._stations:
            raise ValueError(f"Station {station_id} does not exist")
        umbrella.station_id = station_id
        return umbrella

    def verify_handle_code(self, umbrella_id: str, handle_code: str) -> bool:
        umbrella = self.get_umbrella(umbrella_id)
        if not umbrella:
            return False
        return umbrella.handle_code == handle_code

    def check_damage(self, umbrella_id: str, is_damaged: bool, description: Optional[str] = None) -> Umbrella:
        umbrella = self.get_umbrella(umbrella_id)
        if not umbrella:
            raise ValueError(f"Umbrella {umbrella_id} not found")
        if is_damaged:
            umbrella.status = UmbrellaStatus.DAMAGED
            umbrella.damaged_description = description
        else:
            if umbrella.status == UmbrellaStatus.DAMAGED:
                umbrella.status = UmbrellaStatus.AVAILABLE
            umbrella.damaged_description = None
        umbrella.last_check_time = datetime.now()
        return umbrella

    def get_available_umbrella(self, station_id: str) -> Optional[Umbrella]:
        umbrellas = self.list_umbrellas(station_id=station_id, status=UmbrellaStatus.AVAILABLE)
        return umbrellas[0] if umbrellas else None

    def check_umbrella_at_station(self, umbrella_id: str, station_id: str) -> bool:
        umbrella = self.get_umbrella(umbrella_id)
        if not umbrella:
            return False
        return umbrella.station_id == station_id and umbrella.status in (
            UmbrellaStatus.AVAILABLE,
            UmbrellaStatus.DAMAGED,
            UmbrellaStatus.MAINTENANCE,
        )
