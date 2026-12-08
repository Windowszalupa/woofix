# Installs the installer into DESTDIR the way the woofix-installer package does.
PREFIX ?= /usr
LIB = $(DESTDIR)$(PREFIX)/lib/woofix-installer

install:
	install -d $(LIB)/woofix_installer $(LIB)/qml
	install -m644 woofix_installer/*.py woofix_installer/terms.txt $(LIB)/woofix_installer/
	install -m644 qml/qmldir qml/*.qml qml/logo.png $(LIB)/qml/
	install -Dm755 bin/woofix-installer $(DESTDIR)$(PREFIX)/bin/woofix-installer
	install -Dm755 bin/woofix-installer-helper $(DESTDIR)$(PREFIX)/libexec/woofix-installer/helper
	install -Dm644 data/org.woofix.installer.policy \
		$(DESTDIR)$(PREFIX)/share/polkit-1/actions/org.woofix.installer.policy
	install -Dm644 data/woofix-installer.desktop \
		$(DESTDIR)$(PREFIX)/share/applications/woofix-installer.desktop

.PHONY: install
