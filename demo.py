from datetime import datetime, timedelta
from library_umbrella import LibraryUmbrellaSystem, BorrowStatus, UmbrellaStatus


def demo_basic_flow():
    print("=" * 60)
    print("  演示一：基础借还流程")
    print("=" * 60)

    system = LibraryUmbrellaSystem(loan_days=7, deposit_amount=30.0)

    system.add_station("S001", "北门站", "图书馆北门")
    system.add_station("S002", "南门站", "图书馆南门")

    system.add_umbrella("U001", "HD-2024-0001", "S001")
    system.add_umbrella("U002", "HD-2024-0002", "S001")
    system.add_umbrella("U003", "HD-2024-0003", "S002")

    system.register_reader("R001", "张三", "13800138001")
    system.recharge_deposit("R001", 50.0)

    reader = system.deposit_service.get_reader("R001")
    print(f"\n读者信息: {reader.name}")
    print(f"押金余额: ¥{reader.deposit_balance:.2f}")
    print(f"可用押金: ¥{reader.available_deposit:.2f}")

    print("\n--- 借伞 ---")
    record = system.borrow_umbrella("R001", "S001", "U001")
    print(f"借出成功! 记录号: {record.record_id}")
    print(f"雨伞: {record.umbrella_id} (伞柄编号: HD-2024-0001)")
    print(f"借出站点: {record.borrow_station_id}")
    print(f"借出时间: {record.borrow_time.strftime('%Y-%m-%d %H:%M')}")
    print(f"应还时间: {record.due_time.strftime('%Y-%m-%d %H:%M')}")
    print(f"冻结押金: ¥{record.frozen_deposit:.2f}")

    reader = system.deposit_service.get_reader("R001")
    print(f"读者可用押金: ¥{reader.available_deposit:.2f}")
    print(f"已冻结押金: ¥{reader.frozen_deposit:.2f}")

    print("\n--- 还伞 ---")
    return_record = system.return_umbrella(
        umbrella_id="U001",
        return_station_id="S002",
        handle_code="HD-2024-0001",
        is_damaged=False,
    )
    print(f"归还成功! 状态: {return_record.status.value}")
    print(f"归还站点: {return_record.return_station_id}")
    print(f"伞柄编号匹配: {return_record.handle_code_matched}")
    print(f"是否有破损: {return_record.damage_found}")

    reader = system.deposit_service.get_reader("R001")
    print(f"读者可用押金: ¥{reader.available_deposit:.2f}")
    print(f"已冻结押金: ¥{reader.frozen_deposit:.2f}")

    print("\n")


def demo_damage_check():
    print("=" * 60)
    print("  演示二：破损雨伞归还")
    print("=" * 60)

    system = LibraryUmbrellaSystem(loan_days=7, deposit_amount=30.0)

    system.add_station("S001", "北门站", "图书馆北门")
    system.add_umbrella("U001", "HD-2024-0001", "S001")
    system.register_reader("R001", "张三", "13800138001")
    system.recharge_deposit("R001", 50.0)

    system.borrow_umbrella("R001", "S001", "U001")

    print("\n--- 破损雨伞归还 ---")
    return_record = system.return_umbrella(
        umbrella_id="U001",
        return_station_id="S001",
        handle_code="HD-2024-0001",
        is_damaged=True,
        damage_description="伞骨折断一根",
    )
    print(f"归还状态: {return_record.status.value}")
    print(f"破损标记: {return_record.damage_found}")
    print(f"破损描述: {return_record.damage_description}")

    reader = system.deposit_service.get_reader("R001")
    print(f"读者押金余额: ¥{reader.deposit_balance:.2f}")
    print(f"已冻结押金: ¥{reader.frozen_deposit:.2f}")
    print(f"可用押金: ¥{reader.available_deposit:.2f}")
    print("(破损雨伞押金已扣除)")

    umbrella = system.umbrella_service.get_umbrella("U001")
    print(f"\n雨伞状态: {umbrella.status.value}")
    print(f"破损描述: {umbrella.damaged_description}")

    print("\n")


def demo_handle_code_mismatch():
    print("=" * 60)
    print("  演示三：伞柄编号不匹配")
    print("=" * 60)

    system = LibraryUmbrellaSystem(loan_days=7, deposit_amount=30.0)

    system.add_station("S001", "北门站", "图书馆北门")
    system.add_umbrella("U001", "HD-2024-0001", "S001")
    system.register_reader("R001", "张三", "13800138001")
    system.recharge_deposit("R001", 50.0)

    system.borrow_umbrella("R001", "S001", "U001")

    print("\n--- 归还时伞柄编号不匹配 ---")
    return_record = system.return_umbrella(
        umbrella_id="U001",
        return_station_id="S001",
        handle_code="HD-2024-9999",
        is_damaged=False,
    )
    print(f"伞柄编号匹配: {return_record.handle_code_matched}")
    print(f"(系统记录了编号不匹配的情况)")

    print("\n")


def demo_exception_list():
    print("=" * 60)
    print("  演示四：异常处理清单")
    print("=" * 60)

    system = LibraryUmbrellaSystem(
        loan_days=7,
        deposit_amount=30.0,
        overdue_days_threshold=14,
    )

    system.add_station("S001", "北门站", "图书馆北门")
    system.add_station("S002", "南门站", "图书馆南门")
    system.add_station("S003", "东门站", "图书馆东门")

    system.add_umbrella("U001", "HD-2024-0001", "S001")
    system.add_umbrella("U002", "HD-2024-0002", "S001")
    system.add_umbrella("U003", "HD-2024-0003", "S002")
    system.add_umbrella("U004", "HD-2024-0004", "S002")
    system.add_umbrella("U005", "HD-2024-0005", "S003")

    system.register_reader("R001", "张三", "13800138001")
    system.register_reader("R002", "李四", "13800138002")
    system.register_reader("R003", "王五", "13800138003")
    system.register_reader("R004", "赵六", "13800138004")

    system.recharge_deposit("R001", 100.0)
    system.recharge_deposit("R002", 100.0)
    system.recharge_deposit("R003", 100.0)
    system.recharge_deposit("R004", 100.0)

    rec1 = system.borrow_umbrella("R001", "S001", "U001")
    rec2 = system.borrow_umbrella("R002", "S001", "U002")
    rec3 = system.borrow_umbrella("R003", "S002", "U003")
    rec4 = system.borrow_umbrella("R004", "S002", "U004")

    now = datetime.now()
    rec1.borrow_time = now - timedelta(days=45)
    rec1.due_time = now - timedelta(days=38)
    rec2.borrow_time = now - timedelta(days=20)
    rec2.due_time = now - timedelta(days=13)
    rec3.borrow_time = now - timedelta(days=3)
    rec3.due_time = now + timedelta(days=4)

    system.return_umbrella("U004", "S002", "HD-2024-0004", False)

    system.umbrella_service.update_umbrella_station("U005", "S002")

    system.perform_inventory("S001", ["U002", "U005", "U006"])

    print("\n" + system.get_exception_report())


def main():
    demo_basic_flow()
    demo_damage_check()
    demo_handle_code_mismatch()
    demo_exception_list()

    print("=" * 60)
    print("  所有演示完成!")
    print("=" * 60)


if __name__ == "__main__":
    main()
