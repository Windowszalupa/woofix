from woofix_installer.app import Installer


def demo(**facts):
    inst = Installer(demo=True)
    inst._facts.update(facts)
    return inst


def check(inst, title):
    return next(c for c in inst.checks if c["title"] == title)


def test_4_gb_machine_passes_memory_check():
    # A VM with -m 4096 reports MemTotal of about 3.8 GiB: the kernel keeps some.
    assert check(demo(ram=3_990_000 * 1024), "Память")["ok"]


def test_2_gb_machine_fails_memory_check():
    assert not check(demo(ram=2 * 1024 ** 3), "Память")["ok"]


def user_row(inst):
    return dict(inst.summary())["Пользователь"]


def test_summary_without_full_name_shows_login_once():
    inst = demo()
    inst.set("login", "lana")
    inst.set("hostname", "lana-pc")
    assert user_row(inst) == "lana, компьютер lana-pc"


def test_summary_with_full_name_shows_both():
    inst = demo()
    for k, v in (("fullname", "Лана"), ("login", "lana"), ("hostname", "lana-pc")):
        inst.set(k, v)
    assert user_row(inst) == "Лана (lana), компьютер lana-pc"


def test_helper_that_exits_silently_ends_the_install():
    # pkexec cancelled or refused: the helper never runs and prints nothing.
    inst = demo()
    results = []
    inst.finished.connect(lambda ok, msg: results.append((ok, msg)))
    inst._ended(126, None)
    assert results and results[0][0] is False


def test_helper_that_reported_an_error_is_not_reported_twice():
    inst = demo()
    results = []
    inst.finished.connect(lambda ok, msg: results.append(ok))
    inst._handle({"error": "boom"})
    inst._ended(1, None)
    assert results == [False]


def test_demo_lists_partitions_of_the_chosen_disk():
    inst = demo()
    inst.set("disk", "/dev/nvme0n1")
    parts = inst.partitions
    assert [p["path"] for p in parts][:2] == ["/dev/nvme0n1p1", "/dev/nvme0n1p2"]
    assert all({"number", "title", "size", "fstype", "esp"} <= set(p) for p in parts)


def test_qml_numbers_become_partition_integers():
    inst = demo()
    inst.set("root_part", 7.0)
    assert inst.get("root_part") == 7 and type(inst.get("root_part")) is int


def test_manual_summary_names_what_gets_formatted():
    inst = demo()
    for k, v in dict(disk="/dev/nvme0n1", disk_mode="manual", boot_part=5, root_part=7,
                     home_part=6, keep_home=True).items():
        inst.set(k, v)
    assert inst.formatted() == ["/dev/nvme0n1p5", "/dev/nvme0n1p7"]
    inst.set("keep_home", False)
    assert inst.formatted() == ["/dev/nvme0n1p5", "/dev/nvme0n1p7", "/dev/nvme0n1p6"]


def test_manual_summary_lists_the_chosen_partitions():
    inst = demo()
    for k, v in dict(disk="/dev/nvme0n1", disk_mode="manual", boot_part=5, root_part=7,
                     home_part=6, keep_home=True).items():
        inst.set(k, v)
    assert dict(inst.summary())["Диск"].endswith(
        "система на nvme0n1p7, загрузка на nvme0n1p5, /home на nvme0n1p6 с файлами")
