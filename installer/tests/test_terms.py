from woofix_installer import terms
from woofix_installer.app import Installer
from woofix_installer.steps import install_steps

from test_steps import ctx


def test_terms_split_into_titled_sections():
    parts = terms.sections("Первый\nтекст раз\nи два\n\nВторой\nтекст\n")
    assert parts == [{"title": "Первый", "body": "текст раз и два"},
                     {"title": "Второй", "body": "текст"}]


def test_shipped_terms_have_five_sections():
    assert [s["title"] for s in terms.sections(terms.TEXT)][0] == "Woofix бесплатный и открытый"
    assert len(terms.sections(terms.TEXT)) == 5


def test_interface_shows_the_shipped_terms():
    assert Installer(demo=True).terms == terms.sections(terms.TEXT)


def test_installed_system_keeps_a_copy_of_the_terms():
    step = next(s for s in install_steps(ctx()) if s.path == "/usr/share/woofix/terms.txt")
    assert step.kind == "write" and step.content == terms.TEXT
