# Thin wrapper over the playground's mise tasks (mise-tasks/), kept so the
# `make` commands in the guides keep working. `play <task>` is the short form.
#
#   make new PROJECT=<name> KIND=c|cpp|zig|rust   (default KIND: c)
#   make run|test|debug|limit PROJECT=<name>
#   make [build] [PROJECT=<name>] | make list | make clean
#
# KIND, not LANG: LANG is the locale variable, which make imports from the
# environment and would pass on to every compiler.

MISE ?= mise
PROJECT ?=
KIND ?= c

.PHONY: all build list run test debug limit new clean

all build:
	$(MISE) run build $(PROJECT)

list clean:
	@$(MISE) run --quiet $@

run test debug limit:
	$(MISE) run $@ $(PROJECT)

new:
	$(MISE) run new $(KIND) $(PROJECT)
