PREFIX ?= /usr
LIB = $(DESTDIR)$(PREFIX)/lib/woofix-update

install:
	install -d $(LIB)/woofix_update
	install -m644 woofix_update/*.py $(LIB)/woofix_update/
	install -Dm755 bin/woofix-update $(DESTDIR)$(PREFIX)/bin/woofix-update

.PHONY: install
