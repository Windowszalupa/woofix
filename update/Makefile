PREFIX ?= /usr
LIB = $(DESTDIR)$(PREFIX)/lib/woofix-update

install:
	install -d $(LIB)/woofix_update $(LIB)/qml
	install -m644 woofix_update/*.py $(LIB)/woofix_update/
	install -m644 qml/qmldir qml/*.qml $(LIB)/qml/
	install -Dm755 bin/woofix-update $(DESTDIR)$(PREFIX)/bin/woofix-update
	install -Dm755 bin/woofix-update-gui $(DESTDIR)$(PREFIX)/bin/woofix-update-gui
	install -Dm644 data/org.woofix.update.policy \
		$(DESTDIR)$(PREFIX)/share/polkit-1/actions/org.woofix.update.policy
	install -Dm644 data/woofix-update.desktop \
		$(DESTDIR)$(PREFIX)/share/applications/woofix-update.desktop

.PHONY: install
