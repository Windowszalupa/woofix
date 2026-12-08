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
